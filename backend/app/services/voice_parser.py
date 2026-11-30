"""
Voice command parser for all 13 supported Indian languages:
English (India), Hindi, Hinglish, Bengali, Tamil, Telugu, Marathi,
Gujarati, Punjabi, Kannada, Malayalam, Odia, and Bhojpuri.
Uses deterministic regex, script/number/unit normalisation, and multilingual alias matching.
"""

import re
from decimal import Decimal
from typing import Optional
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models import Product, Sale, ProductAlias
from app.utils import ist_today_start_utc
from app.services.multilingual_data import (
    ADD_STOCK_KEYWORDS,
    BOUNDARY_CHARS,
    CREATE_PRODUCT_PHRASES,
    EXPLICIT_SALE_VERBS,
    EXTRA_SALE_KEYWORDS,
    HINGLISH_MARKERS,
    HUNDRED_WORDS,
    INDIC_DIGITS,
    LANG_META,
    NUMBER_WORDS,
    PAYMENT_KEYWORDS,
    REPLY_TEMPLATES,
    RUPEE_WORDS,
    STOCK_KEYWORDS,
    STOCK_QUERY_NOISE,
    STOP_WORDS,
    SUMMARY_KEYWORDS,
    THOUSAND_WORDS,
    UNIT_MAP,
    WORD_CHARS,
    detect_language,
    normalise_hinglish_stt,
    normalise_lang_code,
)
from app.services.product_matcher import (
    match_product,
    BUILTIN_ALIAS_TO_PRODUCT,
    PRODUCT_HINDI_DISPLAY,
    PRODUCT_HINGLISH_DISPLAY,
    UNIT_HINDI_DISPLAY,
    UNIT_HINGLISH_DISPLAY,
    get_product_display_name,
    get_unit_display_name,
)

# Backward-compatible aliases
DEVANAGARI_DIGITS = INDIC_DIGITS
LETTER_CHARS = WORD_CHARS
HINDI_NUMBERS = NUMBER_WORDS

# Common Devanagari customer names -> standard display name
KNOWN_HINDI_CUSTOMERS: dict[str, str] = {
    "रमेश": "Ramesh",
    "सुरेश": "Suresh",
    "अमित": "Amit",
    "प्रिया": "Priya",
    "सीता": "Sita",
    "राहुल": "Rahul",
    "मोहन": "Mohan",
    "रोहन": "Rohan",
    "विकास": "Vikas",
    "अनिल": "Anil",
    "सुनील": "Sunil",
    "मनोज": "Manoj",
    "राजेश": "Rajesh",
    "महेश": "Mahesh",
    "दिनेश": "Dinesh",
    "विजय": "Vijay",
    "अजय": "Ajay",
    "संजय": "Sanjay",
    "पूजा": "Pooja",
    "नेहा": "Neha",
    "गीता": "Geeta",
    "रीता": "Reeta",
}

CUSTOMER_HINDI_DISPLAY = {v.lower(): k for k, v in KNOWN_HINDI_CUSTOMERS.items()}

# Customer patterns across all 13 languages (both space-separated and agglutinative suffixes)
CUSTOMER_PATTERNS = re.compile(
    rf"(?:^|\s)([{WORD_CHARS}]{{2,}}?)"
    rf"(?:"
    rf"\s+(?:ko|ne|ka|ki|ke|se|bought|sold|wants|needs|को|ने|का|की|के|से|ला|ना|के|खातिर|কে|এর|র|নু|ਨੂੰ|ને|નું|ക്കു|க்கு|కు|కి|ಗೆ|ന്|നു|କୁ|ଙ୍କୁ)"
    rf"|(?:ला|কে|க்கு|ுக்கு|కు|కి|ને|ಗೆ|ന്|ിന്|ന്|କୁ|ଙ୍କୁ)"
    rf")(?![{BOUNDARY_CHARS}])",
    re.IGNORECASE,
)

# English customer pattern: "... to <Name> [for ...]"
ENGLISH_TO_CUSTOMER_PATTERN = re.compile(
    rf"(?:^|\s)to\s+(?:customer\s+|mr\.?\s+|mrs\.?\s+|ms\.?\s+)?([{WORD_CHARS}]{{2,}})(?![{BOUNDARY_CHARS}])",
    re.IGNORECASE,
)


def _normalise_transcript(text: str) -> str:
    """Normalise Indic script numerals, punctuation, and common Hinglish en-IN STT errors."""
    text = text.translate(INDIC_DIGITS)
    text = text.replace("।", " ").replace("॥", " ")
    text = normalise_hinglish_stt(text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _has_keyword(kw: str, lower_text: str) -> bool:
    if " " in kw:
        return kw in lower_text
    pattern = rf"(?<![{BOUNDARY_CHARS}]){re.escape(kw)}(?![{BOUNDARY_CHARS}])"
    return bool(re.search(pattern, lower_text))


def _format_qty(val: Decimal | float) -> str:
    d = Decimal(str(val))
    return str(int(d)) if d == int(d) else str(d.normalize())


def _parse_number(text: str) -> Optional[Decimal]:
    """Parse a numeric string or Hindi/English number word to Decimal."""
    text = text.strip().lower().translate(DEVANAGARI_DIGITS)
    if text in HINDI_NUMBERS:
        return Decimal(str(HINDI_NUMBERS[text]))
    try:
        return Decimal(text)
    except Exception:
        return None


def _parse_compound_hindi_amount(phrase: str) -> Optional[Decimal]:
    """Parse spoken Hindi compound numbers like 'दो सौ पचास', 'ढाई सौ', 'डेढ़ सौ', 'do sau pachas'."""
    tokens = [t.strip().lower() for t in phrase.split() if t.strip()]
    if not tokens:
        return None

    total = Decimal("0")
    current = Decimal("0")
    matched_any = False

    for tok in tokens:
        if tok in HUNDRED_WORDS:
            matched_any = True
            base = current if current > 0 else Decimal("1")
            total += base * Decimal("100")
            current = Decimal("0")
        elif tok in THOUSAND_WORDS:
            matched_any = True
            base = current if current > 0 else Decimal("1")
            total += base * Decimal("1000")
            current = Decimal("0")
        else:
            val = _parse_number(tok)
            if val is not None:
                matched_any = True
                current += val
            else:
                return None

    total += current
    return total if matched_any and total > 0 else None


def _normalise_unit(raw: str) -> str:
    return UNIT_MAP.get(raw.strip().lower(), raw.strip().lower())


def _clean_product_phrase(raw: str, strip_leading: bool = False) -> str:
    words = raw.strip().split()
    if strip_leading:
        while words and words[0].lower() in STOP_WORDS:
            words.pop(0)
    cleaned: list[str] = []
    for w in words:
        if w.lower() in STOP_WORDS:
            break
        cleaned.append(w)
    return " ".join(cleaned)


def _detect_intent(text: str) -> str:
    lower = text.lower()

    # 1. Daily summary first (more specific)
    for kw in SUMMARY_KEYWORDS:
        if kw in lower:
            return "daily_summary"

    # 2. New product creation
    if any(phrase in lower for phrase in CREATE_PRODUCT_PHRASES):
        return "CREATE_PRODUCT"
    if re.search(
        rf"(?:^|[^{BOUNDARY_CHARS}])(?:naya|nayi|new|नया|नई|नवीन|नवका)\s+(?:product|item|प्रोडक्ट|प्रॉडक्ट|सामान|आइटम|वस्तू)(?![{BOUNDARY_CHARS}])",
        lower,
    ) or re.search(
        rf"(?:^|[^{BOUNDARY_CHARS}])(?:create|बनाओ)\s+(?:a\s+|new\s+|एक\s+)?(?:product|item|प्रोडक्ट|सामान|आइटम)(?![{BOUNDARY_CHARS}])",
        lower,
    ):
        return "CREATE_PRODUCT"

    # 3. Explicit sale verbs always stay sales
    has_explicit_sale = any(_has_keyword(kw, lower) for kw in EXPLICIT_SALE_VERBS)

    # 4. Add stock / purchase / restock (when NOT an explicit sale)
    has_add_stock = any(_has_keyword(kw, lower) for kw in ADD_STOCK_KEYWORDS)
    if has_add_stock and not has_explicit_sale:
        return "ADD_STOCK"

    explicit_stock = any(
        _has_keyword(kw, lower)
        for kw in [
            "stock", "स्टॉक", "स्टाक", "bacha", "bachi", "bache", "बचा", "बची", "बचे",
            "available", "remaining", "left", "उपलब्ध", "शिल्लक", "बाचल",
            "স্টক", "বাকি", "ஸ்டாக்", "இருப்பு", "స్టాక్", "నిల్వ",
            "સ્ટોક", "ਸਟਾਕ", "ಸ್ಟಾಕ್", "സ്റ്റോക്ക്", "ଷ୍ଟକ୍", "ଷ୍ଟକ",
        ]
    )
    has_sale_verb = has_explicit_sale or any(
        _has_keyword(kw, lower)
        for kw in [
            "kiya", "kiye", "diya", "diye", "दिया", "दिए", "लिया", "लिए",
            "दिले", "दिली", "দিলাম", "দিয়েছি", "கொடுத்தேன்", "ఇచ్చాను",
            "આપ્યું", "ਦਿੱਤਾ", "ಕೊಟ್ಟೆ", "കൊടുത്തു", "ଦେଲି",
        ]
    )

    if explicit_stock and not has_sale_verb:
        return "stock_check"

    # Generic stock question ("Cheeni kitni hai?", "চিনি কত আছে?", etc.)
    for kw in STOCK_KEYWORDS:
        if _has_keyword(kw, lower) and not has_sale_verb:
            return "stock_check"

    # Sale indicators (including compact "20kg" or "20l" across all Indic unit words)
    unit_alts = "|".join(sorted(UNIT_MAP.keys(), key=len, reverse=True))
    if re.search(rf"\d+(?:\.\d+)?\s*(?:{unit_alts})(?![{BOUNDARY_CHARS}])", lower):
        return "sale"

    sale_kws = list(EXTRA_SALE_KEYWORDS) + list(UNIT_MAP.keys()) + [
        "rupaye", "rupaiye", "rupees", "rs", "₹", "total",
        "रुपये", "रुपए", "रुपया", "रूपये", "रूपए", "रुपय", "रुपिया", "टोटल", "कुल", "एकूण",
        "টাকা", "মোট", "ரூபாய்", "மொத்தம்", "రూపాయలు", "మొత్తం",
        "રૂપિયા", "કુલ", "ਰੁਪਏ", "ਕੁੱਲ", "ರೂಪಾಯಿ", "ಒಟ್ಟು",
        "രൂപ", "ആകെ", "ଟଙ୍କା", "ମୋଟ",
    ]
    for kw in sale_kws:
        if kw in lower:
            return "sale"

    return "unknown"


def _extract_customer_name(text: str, db: Session) -> Optional[str]:
    """Extract customer name from text (English, Hinglish, or Devanagari)."""
    from app.models import Customer
    customers = db.query(Customer).all()
    customer_names = {c.name.lower(): c.name for c in customers}

    lower = text.lower()
    for hi_name, en_name in KNOWN_HINDI_CUSTOMERS.items():
        if _has_keyword(hi_name, lower):
            return en_name

    for cname_lower, cname in customer_names.items():
        if _has_keyword(cname_lower, lower):
            return cname

    skip = {
        "sold", "total", "sugar", "rice", "wheat", "cooking", "salt",
        "biscuit", "biscuits", "milk", "tea", "dal", "soap", "packet",
        "packets", "kilo", "litre", "liter", "piece", "pieces", "stock",
        "today", "cash", "upi", "online", "aaj", "kitni", "kitna",
        "buy", "sell", "check", "take", "give", "get", "make", "add", "customer",
        "आज", "कितनी", "कितना", "कितने", "स्टॉक", "टोटल", "कुल",
        *UNIT_MAP.keys(),
        *STOP_WORDS,
        *HINDI_NUMBERS.keys(),
        *BUILTIN_ALIAS_TO_PRODUCT.keys(),
    }
    aliases = {a.alias for a in db.query(ProductAlias).all()}

    def _accept_candidate(raw_name: str) -> Optional[str]:
        if raw_name.lower() not in skip and raw_name.lower() not in aliases:
            if raw_name in KNOWN_HINDI_CUSTOMERS:
                return KNOWN_HINDI_CUSTOMERS[raw_name]
            return raw_name.title() if raw_name.isascii() else raw_name
        return None

    for m in CUSTOMER_PATTERNS.finditer(text):
        accepted = _accept_candidate(m.group(1))
        if accepted:
            return accepted

    for m in ENGLISH_TO_CUSTOMER_PATTERN.finditer(text):
        accepted = _accept_candidate(m.group(1))
        if accepted:
            return accepted

    return None


def _extract_payment_method(text: str) -> str:
    lower = text.lower()
    for kw, method in PAYMENT_KEYWORDS.items():
        if _has_keyword(kw, lower):
            return method
    return "cash"


def _extract_total_amount(text: str) -> Optional[Decimal]:
    """Extract total/amount from text (digits or spoken number words across all 13 languages)."""
    total_labels = r"(?:total|टोटल|कुल|एकूण|মোট|மொத்தம்|మొత్తం|કુલ|ਕੁੱਲ|ಒಟ್ಟು|ആകെ|ମୋଟ)"
    for_labels = r"(?:for|mein|में|ला|তে|க்கு|కు|కి|માં|ਵਿੱਚ|ಗೆ|യ്ക്ക്|ରେ)"
    unit_alts = "|".join(sorted(UNIT_MAP.keys(), key=len, reverse=True))
    not_followed_by_unit = rf"(?!\s*(?:{unit_alts})(?![{BOUNDARY_CHARS}]))"
    patterns = [
        rf"{total_labels}\s+(?:amount\s+)?(?:rs\.?\s*|₹\s*)?(\d+(?:\.\d+)?){not_followed_by_unit}",
        rf"(?:rs\.?\s*|₹\s*)(\d+(?:\.\d+)?)\s*{RUPEE_WORDS}?",
        rf"(\d+(?:\.\d+)?)\s*{RUPEE_WORDS}",
        rf"{for_labels}\s+(?:rs\.?\s*|₹\s*)(\d+(?:\.\d+)?)\s*{RUPEE_WORDS}?",
        rf"{for_labels}\s+(\d+(?:\.\d+)?)\s*{RUPEE_WORDS}",
        rf"{total_labels}\s*[:=]?\s*(\d+(?:\.\d+)?){not_followed_by_unit}",
    ]
    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            return Decimal(m.group(1))

    # Compound spoken amounts before rupee word (e.g., "दो सौ पचास रुपये", "do sau rupaye", "২৫০ টাকা")
    num_tokens = "|".join(sorted(HINDI_NUMBERS.keys(), key=len, reverse=True))
    token_alt = rf"(?:\d+(?:\.\d+)?|(?<![{BOUNDARY_CHARS}])(?:{num_tokens})(?![{BOUNDARY_CHARS}]))"
    m_words = re.search(
        rf"({token_alt}(?:\s+{token_alt}){{0,3}})\s+{RUPEE_WORDS}(?![{BOUNDARY_CHARS}])",
        text.lower(),
    )
    if m_words:
        val = _parse_compound_hindi_amount(m_words.group(1))
        if val is not None:
            return val

    # Or after total word
    m_total_words = re.search(
        rf"{total_labels}\s+({token_alt}(?:\s+{token_alt}){{0,3}})",
        text.lower(),
    )
    if m_total_words:
        val = _parse_compound_hindi_amount(m_total_words.group(1))
        if val is not None:
            return val

    return None


def _extract_items(text: str, db: Session, allow_unknown_pattern2: bool = False) -> list[dict]:
    """Extract product items with quantities and units from English/Hinglish/Devanagari text."""
    items: list[dict] = []
    lower = text.lower()

    num_alts = "|".join(sorted(HINDI_NUMBERS.keys(), key=len, reverse=True))
    unit_alts = "|".join(sorted(UNIT_MAP.keys(), key=len, reverse=True))
    stop_alts = "|".join(
        sorted(
            STOP_WORDS | set(HINDI_NUMBERS.keys()) | set(UNIT_MAP.keys()),
            key=len,
            reverse=True,
        )
    )
    num_pat = rf"(?:\d+(?:\.\d+)?|(?<![{BOUNDARY_CHARS}])(?:{num_alts})(?![{BOUNDARY_CHARS}]))"
    # Allow compact "20kg" or "20l" without a space after digits, while preventing matching inside words like "oil"
    unit_pat = rf"(?<![{LETTER_CHARS}])(?:{unit_alts})(?![{BOUNDARY_CHARS}])"
    prod_word = rf"(?<![{BOUNDARY_CHARS}])(?!(?:{stop_alts})(?![{BOUNDARY_CHARS}]))[{WORD_CHARS}]+"
    prod_pat = rf"{prod_word}(?:\s+{prod_word})?"

    found_keys: set[tuple] = set()
    consumed_spans: list[tuple[int, int]] = []

    def _overlaps_consumed(start: int, end: int) -> bool:
        return any(not (end <= cs or start >= ce) for cs, ce in consumed_spans)

    def _add_item(raw_name: str, qty: Decimal, unit: str, require_db_match: bool = False, strip_leading: bool = False) -> bool:
        cleaned = _clean_product_phrase(raw_name, strip_leading=strip_leading)
        if not cleaned:
            return False
        product = match_product(cleaned, db)
        if require_db_match and product is None:
            return False
        dedup_key = ("id", product.id) if product else ("raw", cleaned.lower())
        if dedup_key in found_keys:
            return False
        found_keys.add(dedup_key)
        items.append({
            "product_name": product.name if product else (cleaned.title() if cleaned.isascii() else cleaned),
            "product_id": product.id if product else None,
            "quantity": qty,
            "unit": product.unit if product else unit,
            "available_stock": float(product.quantity) if product else None,
            "unit_price": float(product.selling_price) if product else None,
        })
        return True

    # Pattern 1: "NUM UNIT [of|ka|ki|ke|...] PRODUCT"
    conn_words = r"(?:of|ka|ki|ke|का|की|के|चे|चा|ची|এর|র|ਦਾ|ਦੀ|ਦੇ|ના|ની|નું|નો)"
    for m in re.finditer(
        rf"({num_pat})\s*({unit_pat})\s+(?:{conn_words}\s+)?({prod_pat})",
        lower,
    ):
        qty = _parse_number(m.group(1))
        unit = _normalise_unit(m.group(2))
        if qty is not None and _add_item(m.group(3), qty, unit):
            consumed_spans.append((m.start(), m.end()))

    # Pattern 2: "PRODUCT [ke|ka|ki|...] NUM UNIT"
    for m in re.finditer(
        rf"({prod_pat})\s+(?:{conn_words}\s+)?({num_pat})\s*({unit_pat})",
        lower,
    ):
        if _overlaps_consumed(m.start(), m.end()):
            continue
        qty = _parse_number(m.group(2))
        unit = _normalise_unit(m.group(3))
        if qty is not None and _add_item(
            m.group(1), qty, unit, require_db_match=not allow_unknown_pattern2, strip_leading=True
        ):
            consumed_spans.append((m.start(), m.end()))

    # Pattern 3: fallback "NUM PRODUCT" without explicit unit (only for known DB products)
    for m in re.finditer(
        rf"({num_pat})\s+({prod_pat})",
        lower,
    ):
        if _overlaps_consumed(m.start(), m.end()):
            continue
        qty = _parse_number(m.group(1))
        raw_prod = m.group(2).strip()
        if qty is not None:
            _add_item(raw_prod, qty, "units", require_db_match=True)

    return items


def _get_stock_product(text: str, db: Session) -> Optional[Product]:
    """Find the product mentioned in a stock check query."""
    cleaned = text.lower()
    noise = STOCK_QUERY_NOISE + list(UNIT_MAP.keys())
    for kw in sorted(noise, key=len, reverse=True):
        if " " in kw:
            cleaned = cleaned.replace(kw, " ")
        else:
            cleaned = re.sub(rf"(?<![{BOUNDARY_CHARS}]){re.escape(kw)}(?![{BOUNDARY_CHARS}])", " ", cleaned)
    cleaned = re.sub(rf"[^{BOUNDARY_CHARS}\s]", " ", cleaned)

    phrase = re.sub(r"\s+", " ", cleaned).strip()
    if phrase:
        product = match_product(phrase, db)
        if product:
            return product

    words = [w.strip() for w in cleaned.split() if len(w.strip()) > 1]
    for word in words:
        product = match_product(word, db)
        if product:
            return product
    return None


def _get_daily_summary(db: Session) -> dict:
    """Get today's sales summary (IST day boundary)."""
    today_start = ist_today_start_utc()

    total_sales = (
        db.query(func.coalesce(func.sum(Sale.total_amount), 0))
        .filter(Sale.created_at >= today_start, Sale.status == "completed")
        .scalar()
    )

    transaction_count = (
        db.query(func.count(Sale.id))
        .filter(Sale.created_at >= today_start, Sale.status == "completed")
        .scalar()
    )

    return {
        "today_sales": float(total_sales),
        "transaction_count": int(transaction_count),
    }


HINGLISH_MARKERS = {
    "ko", "ka", "ki", "ke", "se", "mein", "me", "aur", "hai", "hain", "hua", "hui", "hue",
    "becha", "bechi", "bech", "becho", "bheja", "beacha", "diya", "diye", "khareed", "kharid",
    "kharidi", "kharida", "khareedi", "khareeda", "maine", "naya", "nayi", "bik", "gaya", "gayi", "gaye",
    "kiya", "kiye", "karo", "kar", "kardo", "nagad", "bikri", "hisab", "hisaab",
    "rupaye", "rupaiye", "kitna", "kitni", "kitne", "bacha", "bachi", "bache", "batao", "bata",
    "aaj", "dukaan", "paisa", "aaya", "mere", "paas", "udhar", "naqad", "kilo",
    "dalo", "daalo", "jodo", "mangaya", "mangwaya", "naam", "kimat", "daam",
    "cheeni", "chini", "shakkar", "chawal", "chaawal", "chaval", "aata", "atta", "tel", "tail",
    "doodh", "dudh", "chai", "chay", "namak", "dal", "daal", "sabun", "biskut",
    "haldi", "mirchi", "jeera", "makkhan", "bhujia", "namkeen", "kalam",
    "ek", "do", "teen", "char", "chaar", "paanch", "panch", "chhe", "saat",
    "aath", "nau", "das", "bees", "pachas", "sau", "aadha", "aadhi", "dedh", "dhai",
}

def _detect_reply_language(text: str, preferred_language: Optional[str] = None) -> str:
    """Detect language across all 13 supported Indian languages."""
    return detect_language(text, preferred_language=preferred_language)


def _resolve_languages(
    text: str,
    preferred_language: Optional[str] = None,
    voice_response_language: Optional[str] = None,
) -> tuple[str, str]:
    """Return (detected_language, reply_language). 'auto' or None uses detected_language."""
    detected = _detect_reply_language(text, preferred_language=preferred_language)

    if voice_response_language:
        v_clean = voice_response_language.strip().lower()
        if v_clean == "auto":
            return detected, detected
        norm = normalise_lang_code(v_clean)
        if norm:
            return detected, norm

    if preferred_language:
        p_clean = preferred_language.strip().lower()
        if p_clean == "auto":
            return detected, detected
        norm = normalise_lang_code(p_clean)
        if norm:
            return detected, norm

    return detected, detected


def _resolve_reply_language(text: str, preferred_language: Optional[str] = None) -> str:
    """Backward-compatible helper returning resolved reply_language."""
    return _resolve_languages(text, preferred_language=preferred_language)[1]


def _hindi_product_label(name: str) -> str:
    return get_product_display_name(name, "hi")


def _hinglish_product_label(name: str) -> str:
    return get_product_display_name(name, "hing")


def _hindi_unit_label(unit: str) -> str:
    return get_unit_display_name(unit, "hi")


def _hinglish_unit_label(unit: str) -> str:
    return get_unit_display_name(unit, "hing")


def _hindi_customer_label(name: str) -> str:
    return CUSTOMER_HINDI_DISPLAY.get(name.lower(), name)


def _extract_supplier_name(text: str) -> Optional[str]:
    """Extract supplier name from Hinglish/Hindi ('<Supplier> se/से') or English ('from <Supplier>')."""
    raw_tokens = text.split()
    tokens = [t.strip(".,!?;:\"'()[]{}") for t in raw_tokens]
    non_supplier_words = (
        STOP_WORDS
        | set(UNIT_MAP.keys())
        | set(HINDI_NUMBERS.keys())
        | set(BUILTIN_ALIAS_TO_PRODUCT.keys())
        | {"dukaan", "shop", "store", "market", "bazaar", "bazar", "paisa", "paise"}
    )

    def _is_valid_supplier_tok(tok: str) -> bool:
        if not tok:
            return False
        if re.fullmatch(r"\d+(?:\.\d+)?", tok):
            return False
        return tok.lower() not in non_supplier_words

    # Pattern 1: "... <Supplier Name> se/से"
    for idx, tok in enumerate(tokens):
        if tok.lower() in ("se", "से") and idx > 0:
            collected: list[str] = []
            j = idx - 1
            while j >= 0 and len(collected) < 4:
                cand = tokens[j]
                if not _is_valid_supplier_tok(cand):
                    break
                collected.append(cand)
                j -= 1
            if collected:
                name = " ".join(reversed(collected))
                return name.title() if name.isascii() and name.islower() else name

    # Pattern 2: "... from/supplier/vendor <Supplier Name>"
    for idx, tok in enumerate(tokens):
        if tok.lower() in ("from", "supplier", "vendor") and idx + 1 < len(tokens):
            collected = []
            j = idx + 1
            while j < len(tokens) and len(collected) < 4:
                raw_cand = raw_tokens[j]
                cand = tokens[j]
                if not _is_valid_supplier_tok(cand):
                    break
                collected.append(cand)
                if raw_cand.endswith((",", ".", ";")):
                    break
                j += 1
            if collected:
                name = " ".join(collected)
                return name.title() if name.isascii() and name.islower() else name

    return None


def _extract_purchase_costs(text: str, qty: Optional[Decimal]) -> tuple[Optional[Decimal], Optional[Decimal]]:
    """Extract (purchase_price_per_unit, total_purchase_amount) without guessing."""
    purchase_price: Optional[Decimal] = None
    remaining_text = text

    unit_alt = r"(?:kg|kilo|kilogram|kilograms|litre|liter|litres|liters|l|packet|packets|pack|piece|pieces|pc|pcs|unit|units|किलो|लीटर|लिटर|पैकेट|पीस)"
    per_unit_patterns = [
        rf"(?:purchase\s+price|cost\s+price|buying\s+price|buy\s+price|rate|खरीद\s+मूल्य|खरीद\s+रेट|लागत)\s*(?:is|hai|of|:|=|rs\.?|₹)?\s*(\d+(?:\.\d+)?)",
        rf"(?:@|at\s+)?(?:rs\.?\s*|₹\s*)?(\d+(?:\.\d+)?)\s*(?:rupaye|rupees|rupee|rs\.?|₹|रुपये|रुपए)?\s*(?:per|prati|प्रति|/)\s*{unit_alt}(?![{BOUNDARY_CHARS}])",
    ]
    for pat in per_unit_patterns:
        m = re.search(pat, remaining_text, re.IGNORECASE)
        if m:
            purchase_price = Decimal(m.group(1))
            remaining_text = remaining_text[: m.start()] + " " + remaining_text[m.end() :]
            break

    total_purchase_amount = _extract_total_amount(remaining_text)
    if purchase_price is not None and total_purchase_amount is None and qty is not None and qty > 0:
        total_purchase_amount = (purchase_price * qty).quantize(Decimal("0.01"))

    return purchase_price, total_purchase_amount


def _extract_add_stock_details(text: str, db: Session) -> dict:
    """Extract single or multi-item ADD_STOCK preview fields from voice transcript."""
    items = _extract_items(text, db, allow_unknown_pattern2=True)

    inv_items: list[dict] = []
    missing_fields: list[str] = []
    warnings: list[str] = []

    if items:
        for item in items:
            item_qty = Decimal(str(item["quantity"]))
            curr = item["available_stock"]
            item_new = (
                float((Decimal(str(curr)) + item_qty).quantize(Decimal("0.01")))
                if curr is not None
                else None
            )
            inv_items.append({
                "product_id": item["product_id"],
                "product_name": item["product_name"],
                "current_stock": curr,
                "quantity_added": float(item_qty),
                "new_stock": item_new,
                "unit": item["unit"],
            })
            if item["product_id"] is None:
                warnings.append(f"Product not found: {item['product_name']}")
        first = inv_items[0]
        product_id = first["product_id"]
        product_name = first["product_name"]
        current_stock = first["current_stock"]
        qty: Optional[Decimal] = Decimal(str(first["quantity_added"]))
        unit = first["unit"]
        new_stock = first["new_stock"]
    else:
        product_id = None
        product_name = ""
        current_stock = None
        qty = None
        unit = ""
        new_stock = None
        # Try finding product even when quantity/unit is missing
        cleaned = re.sub(rf"[^{BOUNDARY_CHARS}\s]", " ", text.lower())
        tokens = [
            t for t in cleaned.split()
            if t not in STOP_WORDS and t not in UNIT_MAP and t not in HINDI_NUMBERS and not re.fullmatch(r"\d+(?:\.\d+)?", t)
        ]
        candidate = " ".join(tokens).strip()
        if candidate:
            matched = match_product(candidate, db)
            if matched:
                product_id = matched.id
                product_name = matched.name
                current_stock = float(matched.quantity)
                unit = matched.unit
            else:
                product_name = candidate.title() if candidate.isascii() else candidate
                unit = "units"
        if not product_name:
            missing_fields.append("product")
        if qty is None or qty <= 0:
            missing_fields.append("quantity")
        if product_name and product_id is None:
            warnings.append(f"Product not found: {product_name}")

    # Only compute per-unit * qty automatically when adding 1 item
    cost_qty = qty if len(inv_items) == 1 else None
    purchase_price, total_purchase_amount = _extract_purchase_costs(text, cost_qty)
    supplier_name = _extract_supplier_name(text)

    inventory_preview = {
        "product_id": product_id,
        "product_name": product_name,
        "current_stock": current_stock,
        "quantity_added": float(qty) if qty is not None else None,
        "new_stock": new_stock,
        "unit": unit,
        "purchase_price": float(purchase_price) if purchase_price is not None else None,
        "total_purchase_amount": float(total_purchase_amount) if total_purchase_amount is not None else None,
        "supplier_name": supplier_name,
        "purchase_date": datetime.utcnow().date().isoformat(),
        "items": inv_items,
    }

    return {
        "inventory_preview": inventory_preview,
        "missing_fields": missing_fields,
        "warnings": warnings,
    }


def _extract_create_product_details(text: str, db: Session) -> dict:
    """Extract CREATE_PRODUCT preview fields and check for duplicates via match_product."""
    # Strip create-product trigger phrase
    trigger_pat = re.compile(
        r"^(?:please\s+)?(?:"
        r"add\s+a\s+new\s+product|add\s+new\s+product|add\s+product|"
        r"create\s+a\s+new\s+product|create\s+new\s+product|create\s+product|"
        r"naya\s+product\s+(?:add\s+karo|add\s+kar\s+do|banao)|nayi\s+product\s+(?:add\s+karo|banao)|"
        r"naya\s+product|nayi\s+product|new\s+product|"
        r"naya\s+item\s+(?:add\s+karo|banao)|naya\s+item|new\s+item|"
        r"नया\s+प्रोडक्ट\s+(?:जोड़ो|बनाओ|ऐड\s+करो)|नया\s+प्रोडक्ट|नई\s+प्रोडक्ट|"
        r"नया\s+सामान|नया\s+आइटम|प्रोडक्ट\s+(?:जोड़ो|बनाओ|ऐड\s+करो)"
        r")[\s,:\-]*(?:(?:named|called|naam|नाम)\s+)?",
        re.IGNORECASE,
    )
    remainder = trigger_pat.sub("", text.strip()).strip()
    if not remainder:
        remainder = text.strip()

    masked = remainder
    attr_starts: list[int] = []

    def _mask_span(start: int, end: int):
        nonlocal masked
        attr_starts.append(start)
        masked = masked[:start] + (" " * (end - start)) + masked[end:]

    # 1. Purchase price
    purchase_price: Optional[Decimal] = None
    m_pp = re.search(
        r"(?:purchase\s+price|cost\s+price|buying\s+price|buy\s+price|खरीद\s+मूल्य|खरीद\s+रेट|लागत)\s*(?:is|hai|of|:|=|rs\.?|₹)?\s*(\d+(?:\.\d+)?)\s*(?:rupaye|rupees|rupee|rs\.?|रुपये|रुपए)?",
        masked,
        re.IGNORECASE,
    )
    if m_pp:
        purchase_price = Decimal(m_pp.group(1))
        _mask_span(m_pp.start(), m_pp.end())

    # 2. Selling price
    selling_price: Optional[Decimal] = None
    m_sp = re.search(
        r"(?:selling\s+price|sell\s+price|sale\s+price|mrp|बिक्री\s+मूल्य|विक्रय\s+मूल्य|सेल\s+प्राइस|कीमत|दाम|price|rate)\s*(?:is|hai|of|:|=|rs\.?|₹)?\s*(\d+(?:\.\d+)?)\s*(?:rupaye|rupees|rupee|rs\.?|रुपये|रुपए)?",
        masked,
        re.IGNORECASE,
    )
    if m_sp:
        selling_price = Decimal(m_sp.group(1))
        _mask_span(m_sp.start(), m_sp.end())

    # 3. Minimum stock
    minimum_stock: Decimal = Decimal("10")
    m_ms = re.search(
        r"(?:minimum\s+stock|min\s+stock|न्यूनतम\s+स्टॉक)\s*(?:is|hai|of|:|=)?\s*(\d+(?:\.\d+)?)",
        masked,
        re.IGNORECASE,
    )
    if m_ms:
        minimum_stock = Decimal(m_ms.group(1))
        _mask_span(m_ms.start(), m_ms.end())

    # 4. Category
    category: str = "General"
    m_cat = re.search(
        rf"(?:category|कैटेगरी|श्रेणी)\s*(?:is|hai|:|=)?\s*([{WORD_CHARS}]+(?:\s+[{WORD_CHARS}]+)?)",
        masked,
        re.IGNORECASE,
    )
    if m_cat:
        cat_raw = m_cat.group(1).strip()
        # Trim at stop/attribute keywords if captured
        cat_words = []
        for w in cat_raw.split():
            if w.lower() in STOP_WORDS or w.lower() in UNIT_MAP or w.lower() in ("quantity", "selling", "purchase", "price", "minimum"):
                break
            cat_words.append(w)
        if cat_words:
            cat_str = " ".join(cat_words)
            category = cat_str.title() if cat_str.isascii() else cat_str
        _mask_span(m_cat.start(), m_cat.end())

    # 5. Quantity & unit
    num_alts = "|".join(sorted(HINDI_NUMBERS.keys(), key=len, reverse=True))
    unit_alts = "|".join(sorted(UNIT_MAP.keys(), key=len, reverse=True))
    num_pat = rf"(?:\d+(?:\.\d+)?|(?<![{BOUNDARY_CHARS}])(?:{num_alts})(?![{BOUNDARY_CHARS}]))"
    # Allow compact "20kg" or "20l" without a space after digits, while preventing matching inside words like "oil"
    unit_pat = rf"(?<![{LETTER_CHARS}])(?:{unit_alts})(?![{BOUNDARY_CHARS}])"

    quantity: Optional[Decimal] = None
    unit: Optional[str] = None
    m_qu = re.search(rf"({num_pat})\s*({unit_pat})", masked, re.IGNORECASE)
    if m_qu:
        quantity = _parse_number(m_qu.group(1))
        unit = _normalise_unit(m_qu.group(2))
        _mask_span(m_qu.start(), m_qu.end())

    # Fallback selling_price if user just wrote "15 rupees" / "15 টাকা" / etc.
    if selling_price is None:
        m_rupee = re.search(
            rf"(\d+(?:\.\d+)?)\s*{RUPEE_WORDS}",
            masked,
            re.IGNORECASE,
        )
        if m_rupee:
            selling_price = Decimal(m_rupee.group(1))
            _mask_span(m_rupee.start(), m_rupee.end())

    # 6. Product name: text before earliest attribute span or comma
    comma_idx = remainder.find(",")
    cut_candidates = [idx for idx in attr_starts if idx > 0]
    if comma_idx > 0:
        cut_candidates.append(comma_idx)
    cut_idx = min(cut_candidates) if cut_candidates else len(remainder)
    raw_name = remainder[:cut_idx].strip(" ,.:;-")
    # Remove trailing/leading connectors
    name_tokens = raw_name.split()
    while name_tokens and name_tokens[0].lower() in (STOP_WORDS | {"add", "karo", "with", "of", "named", "called"}):
        name_tokens.pop(0)
    while name_tokens and name_tokens[-1].lower() in (STOP_WORDS | {"with", "of", "add", "karo"}):
        name_tokens.pop()
    clean_name = " ".join(name_tokens).strip(" ,.:;-")
    if clean_name and clean_name.isascii() and clean_name.islower():
        clean_name = clean_name.title()

    missing_fields: list[str] = []
    warnings: list[str] = []
    duplicate_product: Optional[dict] = None

    if not clean_name:
        missing_fields.append("name")
    else:
        existing = match_product(clean_name, db)
        if existing:
            duplicate_product = {
                "id": existing.id,
                "name": existing.name,
                "quantity": float(existing.quantity),
                "unit": existing.unit,
            }
            warnings.append(f"Product '{existing.name}' already exists in inventory")

    if quantity is None:
        missing_fields.append("quantity")
    if not unit:
        missing_fields.append("unit")
    if selling_price is None:
        missing_fields.append("selling_price")

    new_product_preview = {
        "name": clean_name,
        "category": category,
        "quantity": float(quantity) if quantity is not None else None,
        "unit": unit,
        "selling_price": float(selling_price) if selling_price is not None else None,
        "purchase_price": float(purchase_price) if purchase_price is not None else None,
        "minimum_stock": float(minimum_stock),
        "duplicate_product": duplicate_product,
    }

    return {
        "new_product_preview": new_product_preview,
        "missing_fields": missing_fields,
        "warnings": warnings,
    }


def _format_messages_by_lang(
    lang: str,
    intent: str,
    *,
    product_name: str = "",
    qty_str: str = "",
    unit: str = "",
    today_sales_str: str = "",
    tx_count: int = 0,
    customer_name: Optional[str] = None,
    items: Optional[list[dict]] = None,
    total_amount: Optional[Decimal] = None,
    warnings: Optional[list[str]] = None,
    missing_fields: Optional[list[str]] = None,
    inventory_preview: Optional[dict] = None,
    new_product_preview: Optional[dict] = None,
) -> tuple[str, str]:
    """Return (display_message, tts_message) in any of the 13 supported languages."""
    warnings = warnings or []
    missing_fields = missing_fields or []
    items = items or []

    lang_key = lang if lang in REPLY_TEMPLATES else "en"
    tpl = REPLY_TEMPLATES[lang_key]
    meta = LANG_META.get(lang_key, LANG_META["en"])

    def _p_label(name: str) -> str:
        return get_product_display_name(name, lang_key) if name else ""

    def _u_label(u_val: str) -> str:
        return get_unit_display_name(u_val, lang_key) if u_val else ""

    def _cust_label(cname: Optional[str]) -> str:
        if not cname:
            return ""
        shown = _hindi_customer_label(cname) if lang_key in ("hi", "mr", "bho") else cname
        return tpl["cust_prefix"].format(cust=shown)

    if intent == "ADD_STOCK":
        inv = inventory_preview or {}
        inv_items = inv.get("items") or []
        if len(inv_items) > 1:
            parts_str = meta["join"].join(
                f"{_format_qty(it['quantity_added'])} {_u_label(it.get('unit') or '')} {_p_label(it.get('product_name') or '')}"
                for it in inv_items
            )
            if warnings:
                msg = tpl["sale_warnings"].format(cust="", parts=parts_str, warnings="; ".join(warnings))
                tts = tpl["sale_warnings_tts"].format(cust="", parts=parts_str)
                return msg, tts
            if lang_key == "hi":
                msg = f"{parts_str} स्टॉक में जोड़ें। कृपया पुष्टि करें।"
            elif lang_key == "hing":
                msg = f"{parts_str} stock mein add karein. Confirm karein?"
            else:
                msg = f"Add {parts_str} to inventory. Please confirm."
            return msg, msg

        pname = inv.get("product_name") or product_name
        pid = inv.get("product_id")
        qty_added = inv.get("quantity_added")
        new_stock = inv.get("new_stock")
        u = inv.get("unit") or unit

        if pname and pid is None:
            msg = tpl["add_stock_not_found"].format(pname=pname)
            return msg, msg

        if not pname or qty_added is None:
            fallback_p = _p_label(pname) if pname else ("सामान" if lang_key == "hi" else "product")
            msg = tpl["add_stock_missing_qty"].format(pname=fallback_p)
            return msg, msg

        q_str = _format_qty(qty_added)
        ns_str = _format_qty(new_stock) if new_stock is not None else ""
        msg = tpl["add_stock_confirm"].format(
            qty=q_str,
            unit=_u_label(u),
            pname=_p_label(pname),
            new_stock=ns_str,
        )
        return msg, msg

    if intent == "CREATE_PRODUCT":
        np = new_product_preview or {}
        dup = np.get("duplicate_product")
        pname = np.get("name") or ""
        qty = np.get("quantity")
        u = np.get("unit") or ""
        sp = np.get("selling_price")

        if dup:
            msg = tpl["create_dup"].format(
                dup_name=dup["name"],
                dup_qty=_format_qty(dup["quantity"]),
                dup_unit=_u_label(dup["unit"]),
            )
            return msg, msg

        if missing_fields:
            fields_str = ", ".join(missing_fields)
            name_part = f" '{pname}'" if pname else ""
            msg = tpl["create_missing"].format(name_part=name_part, missing=fields_str)
            return msg, msg

        q_str = _format_qty(qty)
        sp_str = _format_qty(sp)
        loc_u = _u_label(u)
        msg = tpl["create_confirm"].format(pname=pname, qty=q_str, unit=loc_u, price=sp_str)
        tts = tpl["create_confirm_tts"].format(pname=pname, qty=q_str, unit=loc_u, price=sp_str)
        return msg, tts

    if intent == "stock_check":
        if product_name:
            msg = tpl["stock_found"].format(
                pname=_p_label(product_name),
                qty=qty_str,
                unit=_u_label(unit),
            )
            return msg, msg
        msg = tpl["stock_not_found"]
        return msg, msg

    if intent == "daily_summary":
        tx_word = (
            tpl.get("tx_singular", "transaction")
            if tx_count == 1
            else tpl.get("tx_plural", "transactions")
        )
        msg = tpl["summary"].format(sales=today_sales_str, tx_count=tx_count, tx_word=tx_word)
        tts = tpl["summary_tts"].format(sales=today_sales_str, tx_count=tx_count, tx_word=tx_word)
        return msg, tts

    if intent == "sale":
        if not items:
            msg = tpl["sale_no_items"]
            return msg, msg

        item_parts = [
            f"{_format_qty(i['quantity'])} {_u_label(i['unit'])} {_p_label(i['product_name'])}"
            for i in items
        ]
        parts = meta["join"].join(item_parts)
        cust = _cust_label(customer_name)

        if warnings:
            msg = tpl["sale_warnings"].format(cust=cust, parts=parts, warnings="; ".join(warnings))
            tts = tpl["sale_warnings_tts"].format(cust=cust, parts=parts)
            return msg, tts
        if total_amount is not None:
            amt = _format_qty(total_amount)
            msg = tpl["sale_confirm"].format(cust=cust, parts=parts, amt=amt)
            tts = tpl["sale_confirm_tts"].format(cust=cust, parts=parts, amt=amt)
            return msg, tts
        msg = tpl["sale_missing_total"].format(cust=cust, parts=parts)
        return msg, msg

    msg = tpl["unknown"]
    return msg, msg


def parse_voice_command(
    transcript: str,
    db: Session,
    preferred_language: Optional[str] = None,
    voice_response_language: Optional[str] = None,
    force_intent: Optional[str] = None,
) -> dict:
    """Parse a voice transcript and return structured data + detected_language + reply_language."""
    norm_text = _normalise_transcript(transcript)
    detected_lang, reply_lang = _resolve_languages(
        norm_text,
        preferred_language=preferred_language,
        voice_response_language=voice_response_language,
    )
    intent = force_intent if force_intent else _detect_intent(norm_text)

    if intent == "ADD_STOCK":
        parsed_inv = _extract_add_stock_details(norm_text, db)
        inv_preview = parsed_inv["inventory_preview"]
        missing_fields = parsed_inv["missing_fields"]
        warnings = parsed_inv["warnings"]
        msg, tts = _format_messages_by_lang(
            reply_lang,
            "ADD_STOCK",
            warnings=warnings,
            missing_fields=missing_fields,
            inventory_preview=inv_preview,
        )
        inv_items = inv_preview.get("items") or []
        has_valid_items = (
            all(it.get("product_id") is not None and (it.get("quantity_added") or 0) > 0 for it in inv_items)
            if inv_items
            else (inv_preview.get("product_id") is not None and inv_preview.get("quantity_added") is not None)
        )
        return {
            "intent": "ADD_STOCK",
            "customer_name": None,
            "items": [],
            "total_amount": (
                Decimal(str(inv_preview["total_purchase_amount"]))
                if inv_preview.get("total_purchase_amount") is not None
                else None
            ),
            "payment_method": "cash",
            "missing_fields": missing_fields,
            "warnings": warnings,
            "message": msg,
            "tts_message": tts,
            "detected_language": detected_lang,
            "reply_language": reply_lang,
            "needs_confirmation": (
                len(warnings) == 0
                and len(missing_fields) == 0
                and has_valid_items
            ),
            "inventory_preview": inv_preview,
        }

    if intent == "CREATE_PRODUCT":
        parsed_new = _extract_create_product_details(norm_text, db)
        np_preview = parsed_new["new_product_preview"]
        missing_fields = parsed_new["missing_fields"]
        warnings = parsed_new["warnings"]
        msg, tts = _format_messages_by_lang(
            reply_lang,
            "CREATE_PRODUCT",
            warnings=warnings,
            missing_fields=missing_fields,
            new_product_preview=np_preview,
        )
        return {
            "intent": "CREATE_PRODUCT",
            "customer_name": None,
            "items": [],
            "total_amount": None,
            "payment_method": "cash",
            "missing_fields": missing_fields,
            "warnings": warnings,
            "message": msg,
            "tts_message": tts,
            "detected_language": detected_lang,
            "reply_language": reply_lang,
            "needs_confirmation": (
                len(warnings) == 0
                and len(missing_fields) == 0
                and np_preview.get("duplicate_product") is None
            ),
            "new_product_preview": np_preview,
        }

    if intent == "stock_check":
        product = _get_stock_product(norm_text, db)
        if product:
            qty_str = _format_qty(product.quantity)
            msg, tts = _format_messages_by_lang(
                reply_lang,
                "stock_check",
                product_name=product.name,
                qty_str=qty_str,
                unit=product.unit,
            )
            return {
                "intent": "stock_check",
                "customer_name": None,
                "items": [],
                "total_amount": None,
                "payment_method": "cash",
                "missing_fields": [],
                "warnings": [],
                "message": msg,
                "tts_message": tts,
                "detected_language": detected_lang,
                "reply_language": reply_lang,
                "needs_confirmation": False,
                "product": {
                    "id": product.id,
                    "name": product.name,
                    "quantity": float(product.quantity),
                    "unit": product.unit,
                    "selling_price": float(product.selling_price),
                },
            }
        msg, tts = _format_messages_by_lang(reply_lang, "stock_check")
        return {
            "intent": "stock_check",
            "customer_name": None,
            "items": [],
            "total_amount": None,
            "payment_method": "cash",
            "missing_fields": [],
            "warnings": ["Product not found"],
            "message": msg,
            "tts_message": tts,
            "detected_language": detected_lang,
            "reply_language": reply_lang,
            "needs_confirmation": False,
            "product": None,
        }

    if intent == "daily_summary":
        summary = _get_daily_summary(db)
        total_str = _format_qty(summary["today_sales"])
        tx_count = summary["transaction_count"]
        msg, tts = _format_messages_by_lang(
            reply_lang,
            "daily_summary",
            today_sales_str=total_str,
            tx_count=tx_count,
        )
        return {
            "intent": "daily_summary",
            "customer_name": None,
            "items": [],
            "total_amount": Decimal(str(summary["today_sales"])),
            "payment_method": "cash",
            "missing_fields": [],
            "warnings": [],
            "message": msg,
            "tts_message": tts,
            "detected_language": detected_lang,
            "reply_language": reply_lang,
            "needs_confirmation": False,
            "today_sales": Decimal(str(summary["today_sales"])),
            "transaction_count": tx_count,
        }

    if intent == "sale":
        customer_name = _extract_customer_name(norm_text, db)
        items = _extract_items(norm_text, db)
        total_amount = _extract_total_amount(norm_text)
        payment_method = _extract_payment_method(norm_text)

        warnings: list[str] = []
        missing_fields: list[str] = []
        price_auto_calculated = False

        for item in items:
            if item["product_id"] is None:
                warnings.append(f"Product not found: {item['product_name']}")
            elif item["available_stock"] is not None and float(item["quantity"]) > float(item["available_stock"]):
                warnings.append(f"Insufficient stock for {item['product_name']}")

        if (
            total_amount is None
            and items
            and all(item["product_id"] is not None and item["unit_price"] is not None for item in items)
        ):
            total_amount = sum(
                (Decimal(str(item["quantity"])) * Decimal(str(item["unit_price"])) for item in items),
                Decimal("0"),
            ).quantize(Decimal("0.01"))
            price_auto_calculated = True

        if total_amount is None:
            missing_fields.append("total_amount")

        if not items:
            missing_fields.append("items")

        msg, tts = _format_messages_by_lang(
            reply_lang,
            "sale",
            customer_name=customer_name,
            items=items,
            total_amount=total_amount,
            warnings=warnings,
        )

        formatted_items = []
        for item in items:
            formatted_items.append({
                "product_name": item["product_name"],
                "product_id": item["product_id"],
                "quantity": Decimal(str(item["quantity"])),
                "unit": item["unit"],
                "available_stock": Decimal(str(item["available_stock"])) if item["available_stock"] is not None else None,
                "unit_price": Decimal(str(item["unit_price"])) if item["unit_price"] is not None else None,
            })

        return {
            "intent": "sale",
            "customer_name": customer_name,
            "items": formatted_items,
            "total_amount": total_amount,
            "payment_method": payment_method,
            "missing_fields": missing_fields,
            "warnings": warnings,
            "message": msg,
            "tts_message": tts,
            "detected_language": detected_lang,
            "reply_language": reply_lang,
            "price_auto_calculated": price_auto_calculated,
            "needs_confirmation": len(warnings) == 0 and len(missing_fields) == 0 and len(items) > 0,
        }

    msg, tts = _format_messages_by_lang(reply_lang, "unknown")
    return {
        "intent": "unknown",
        "customer_name": None,
        "items": [],
        "total_amount": None,
        "payment_method": "cash",
        "missing_fields": [],
        "warnings": [],
        "message": msg,
        "tts_message": tts,
        "detected_language": detected_lang,
        "reply_language": reply_lang,
        "needs_confirmation": False,
    }


def _score_parsed_result(res: dict) -> tuple[int, int, int, int]:
    """Rank STT alternatives: prefer valid confirmation, matched items/product, extracted total, known intent."""
    matched_items = sum(1 for item in res.get("items", []) if item.get("product_id") is not None)
    if res.get("inventory_preview") and res["inventory_preview"].get("product_id") is not None:
        matched_items += 1
    if res.get("product") is not None:
        matched_items += 1
    return (
        1 if res.get("needs_confirmation") else 0,
        1 if res.get("intent") != "unknown" else 0,
        matched_items,
        1 if res.get("total_amount") is not None else 0,
    )


def parse_voice_command_with_alternatives(
    transcript: str,
    db: Session,
    alternatives: Optional[list[str]] = None,
    preferred_language: Optional[str] = None,
    voice_response_language: Optional[str] = None,
    force_intent: Optional[str] = None,
) -> dict:
    """Parse primary transcript, and if alternatives are provided from Web Speech API, pick the clearest match."""
    best = parse_voice_command(
        transcript,
        db,
        preferred_language=preferred_language,
        voice_response_language=voice_response_language,
        force_intent=force_intent,
    )
    if best.get("needs_confirmation") or not alternatives:
        return best

    best_score = _score_parsed_result(best)
    for alt in alternatives:
        alt_clean = (alt or "").strip()
        if not alt_clean or alt_clean == transcript.strip():
            continue
        candidate = parse_voice_command(
            alt_clean,
            db,
            preferred_language=preferred_language,
            voice_response_language=voice_response_language,
            force_intent=force_intent,
        )
        cand_score = _score_parsed_result(candidate)
        if cand_score > best_score:
            best = candidate
            best_score = cand_score
    return best
