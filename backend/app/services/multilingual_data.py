"""
Multilingual language rules, script/digit normalisation, Hinglish STT corrections,
regional number/unit/intent lexicons, and localized response templates for all 13
registered Indian languages:
en, hi, hing, bn, ta, te, mr, gu, pa, kn, ml, or, bho.
"""

import re

# All Indic Unicode blocks + ASCII letters (excluding Devanagari danda \u0964 \u0965)
INDIC_LETTERS = (
    r"\u0900-\u0963\u0966-\u097F"  # Devanagari (hi, mr, bho)
    r"\u0980-\u09FF"               # Bengali / Assamese (bn)
    r"\u0A00-\u0A7F"               # Gurmukhi (pa)
    r"\u0A80-\u0AFF"               # Gujarati (gu)
    r"\u0B00-\u0B7F"               # Odia (or)
    r"\u0B80-\u0BFF"               # Tamil (ta)
    r"\u0C00-\u0C7F"               # Telugu (te)
    r"\u0C80-\u0CFF"               # Kannada (kn)
    r"\u0D00-\u0D7F"               # Malayalam (ml)
)

WORD_CHARS = rf"A-Za-z{INDIC_LETTERS}"
BOUNDARY_CHARS = rf"A-Za-z0-9{INDIC_LETTERS}"

# Native script numerals -> ASCII digits
INDIC_DIGITS = str.maketrans(
    "०१२३४५६७८९"
    "০১২৩৪৫৬৭৮৯"
    "੦੧੨੩੪੫੬੭੮੯"
    "૦૧૨૩૪૫૬૭૮૯"
    "୦୧୨୩୪୫୬୭୮୯"
    "௦௧௨௩௪௫௬௭௮௯"
    "౦౧౨౩౪౫౬౭౮౯"
    "೦೧೨೩೪೫೬೭೮೯"
    "൦൧൨൩൪൫൬൭൮൯",
    "0123456789" * 9,
)

# Careful, context-safe Web Speech API (en-IN) STT corrections for Hinglish
_UNIT_LOOKAHEAD = (
    r"(?:kilo|kilos|kg|kgs|kilogram|kilograms|gram|grams|gm|gms|g|"
    r"litre|litres|liter|liters|ltr|packet|packets|pack|packs|pkt|pkts|"
    r"piece|pieces|pc|pcs|dozen|box)\b"
)

HINGLISH_STT_RULES: list[tuple[re.Pattern[str], str]] = [
    # "Ramesh go 2 kilo..." / "Ramesh go to kilo..." -> "Ramesh ko ..."
    (re.compile(rf"(?i)^([A-Za-z]{{2,}})\s+go\s+(?=\d|to\b|two\b|do\b|ek\b|aadha\b|{_UNIT_LOOKAHEAD})"), r"\1 ko "),
    # Homophone numbers ONLY right before a shop unit
    (re.compile(rf"(?i)\b(?:to|too)\s+(?={_UNIT_LOOKAHEAD})"), "2 "),
    (re.compile(rf"(?i)\bfor\s+(?={_UNIT_LOOKAHEAD})"), "4 "),
    (re.compile(rf"(?i)\b(?:tree|free)\s+(?={_UNIT_LOOKAHEAD})"), "3 "),
    (re.compile(rf"(?i)\bwon\s+(?={_UNIT_LOOKAHEAD})"), "1 "),
    # "2 kill" -> "2 kilo"
    (re.compile(r"(?i)(\d+(?:\.\d+)?)\s*kill\b"), r"\1 kilo"),
    # Clear Hinglish verb / noun STT misrecognitions
    (re.compile(r"(?i)\b(?:beach|beech|beacha|bheja)\b"), "becha"),
    (re.compile(r"(?i)\bcardo\b"), "kardo"),
    (re.compile(r"(?i)\bbatado\b"), "batao"),
    (re.compile(r"(?i)\b(?:ketna|katna)\b"), "kitna"),
    (re.compile(r"(?i)\b(?:chaval|chabal)\b"), "chawal"),
    (re.compile(r"(?i)\b(?:genie|chini|cini|chidi)\b"), "cheeni"),
    (re.compile(r"(?i)\b(?:khareed[aei]?|karid[aei]?|kareed[aei]?)\b"), "kharida"),
    (re.compile(r"(?i)\b(?:rupaiye|rupay|rupy|rupiya|rupiye|rupaiya)\b"), "rupaye"),
    # "aaj kitni sail/cell hui" -> "aaj kitni sale hui"
    (re.compile(r"(?i)\b(aaj\s+(?:ki|ka|kitni|kitna)\s+)(?:sail|cell)\b"), r"\1sale"),
]


def normalise_hinglish_stt(text: str) -> str:
    """Fix common en-IN Web Speech API phonetic errors in Hinglish without mangling pure English."""
    out = text
    for pattern, repl in HINGLISH_STT_RULES:
        out = pattern.sub(repl, out)
    return out


# Number words across all 13 languages
NUMBER_WORDS: dict[str, float] = {
    # English
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "fifteen": 15, "twenty": 20,
    "twenty five": 25, "thirty": 30, "forty": 40, "fifty": 50,
    "hundred": 100, "thousand": 1000, "half": 0.5,
    # Romanized Hindi / Hinglish / Bhojpuri
    "ek": 1, "do": 2, "teen": 3, "char": 4, "chaar": 4, "paanch": 5, "panch": 5,
    "chhe": 6, "chhah": 6, "saat": 7, "aath": 8, "nau": 9, "das": 10,
    "gyarah": 11, "barah": 12, "terah": 13, "chaudah": 14, "pandrah": 15,
    "solah": 16, "satrah": 17, "atharah": 18, "unnees": 19,
    "bees": 20, "pachees": 25, "tees": 30, "paintees": 35,
    "chalis": 40, "pachas": 50, "saath": 60, "sattar": 70, "assi": 80, "nabbe": 90,
    "sau": 100, "hazaar": 1000, "hazar": 1000,
    "aadha": 0.5, "aadhi": 0.5, "aadhe": 0.5, "dedh": 1.5, "dhai": 2.5, "sawa": 1.25,
    # Devanagari (Hindi / Marathi / Bhojpuri)
    "एक": 1, "दो": 2, "दोन": 2, "दु": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5,
    "छह": 6, "छः": 6, "छे": 6, "सहा": 6, "छव": 6, "सात": 7, "आठ": 8, "नौ": 9, "नऊ": 9,
    "दस": 10, "दहा": 10, "ग्यारह": 11, "बारह": 12, "तेरह": 13, "चौदह": 14,
    "पंद्रह": 15, "पंधरा": 15, "सोलह": 16, "सत्रह": 17, "अठारह": 18, "उन्नीस": 19,
    "बीस": 20, "वीस": 20, "पच्चीस": 25, "पंचवीस": 25, "तीस": 30, "पैंतीस": 35,
    "चालीस": 40, "चाळीस": 40, "पचास": 50, "पन्नास": 50, "साठ": 60, "सत्तर": 70,
    "अस्सी": 80, "नब्बे": 90, "सौ": 100, "शंभर": 100, "हजार": 1000, "हज़ार": 1000,
    "आधा": 0.5, "आधी": 0.5, "आधे": 0.5, "अर्धा": 0.5, "अर्धी": 0.5, "अध": 0.5,
    "डेढ़": 1.5, "दीड": 1.5, "ढाई": 2.5, "अडीच": 2.5, "सवा": 1.25,
    # Bengali (bn)
    "এক": 1, "দুই": 2, "দু": 2, "তিন": 3, "চার": 4, "পাঁচ": 5, "ছয়": 6, "সাত": 7,
    "আট": 8, "নয়": 9, "দশ": 10, "পনেরো": 15, "কুড়ি": 20, "বিশ": 20, "পঁচিশ": 25,
    "ত্রিশ": 30, "চল্লিশ": 40, "পঞ্চাশ": 50, "একশ": 100, "শত": 100, "হাজার": 1000,
    "আধা": 0.5, "দেড়": 1.5, "আড়াই": 2.5,
    # Tamil (ta)
    "ஒன்று": 1, "ஒரு": 1, "இரண்டு": 2, "மூன்று": 3, "நான்கு": 4, "ஐந்து": 5,
    "ஆறு": 6, "ஏழு": 7, "எட்டு": 8, "ஒன்பது": 9, "பத்து": 10, "பதினைந்து": 15,
    "இருபது": 20, "முப்பது": 30, "நாற்பது": 40, "ஐம்பது": 50, "நூறு": 100,
    "ஆயிரம்": 1000, "அரை": 0.5,
    # Telugu (te)
    "ఒక": 1, "ఒకటి": 1, "రెండు": 2, "మూడు": 3, "నాలుగు": 4, "ఐదు": 5,
    "ఆరు": 6, "ఏడు": 7, "ఎనిమిది": 8, "తొమ్మిది": 9, "పది": 10, "పదిహేను": 15,
    "ఇరవై": 20, "ముప్పై": 30, "నలభై": 40, "యాభై": 50, "వంద": 100,
    "వెయ్యి": 1000, "అర": 0.5,
    # Gujarati (gu)
    "એક": 1, "બે": 2, "ત્રણ": 3, "ચાર": 4, "પાંચ": 5, "છ": 6, "સાત": 7,
    "આઠ": 8, "નવ": 9, "દસ": 10, "પંદર": 15, "વીસ": 20, "પચીસ": 25,
    "ત્રીસ": 30, "ચાલીસ": 40, "પચાસ": 50, "સો": 100, "હજાર": 1000, "અડધો": 0.5,
    # Punjabi (pa)
    "ਇੱਕ": 1, "ਇਕ": 1, "ਦੋ": 2, "ਤਿੰਨ": 3, "ਚਾਰ": 4, "ਪੰਜ": 5, "ਛੇ": 6,
    "ਸੱਤ": 7, "ਅੱਠ": 8, "ਨੌਂ": 9, "ਦਸ": 10, "ਪੰਦਰਾਂ": 15, "ਵੀਹ": 20, "ਪੱਚੀ": 25,
    "ਤੀਹ": 30, "ਚਾਲੀ": 40, "ਪੰਜਾਹ": 50, "ਸੌ": 100, "ਹਜ਼ਾਰ": 1000, "ਅੱਧਾ": 0.5,
    # Kannada (kn)
    "ಒಂದು": 1, "ಎರಡು": 2, "ಮೂರು": 3, "ನಾಲ್ಕು": 4, "ಐದು": 5, "ಆರು": 6,
    "ಏಳು": 7, "ಎಂಟು": 8, "ಒಂಬತ್ತು": 9, "ಹತ್ತು": 10, "ಹದಿನೈದು": 15, "ಇಪ್ಪತ್ತು": 20,
    "ಮೂವತ್ತು": 30, "ನಲವತ್ತು": 40, "ಐವತ್ತು": 50, "ನೂರು": 100, "ಸಾವಿರ": 1000, "ಅರ್ಧ": 0.5,
    # Malayalam (ml)
    "ഒന്ന്": 1, "ഒരു": 1, "രണ്ട്": 2, "മൂന്ന്": 3, "നാല്": 4, "അഞ്ച്": 5,
    "ആറ്": 6, "ഏഴ്": 7, "എട്ട്": 8, "ഒമ്പത്": 9, "പത്ത്": 10, "പതിനഞ്ച്": 15,
    "ഇരുപത്": 20, "മുപ്പത്": 30, "നാല്പത്": 40, "അമ്പത്": 50, "നൂറ്": 100,
    "ആയിരം": 1000, "അര": 0.5,
    # Odia (or)
    "ଏକ": 1, "ଦୁଇ": 2, "ତିନି": 3, "ଚାରି": 4, "ପାଞ୍ଚ": 5, "ଛଅ": 6,
    "ସାତ": 7, "ଆଠ": 8, "ନଅ": 9, "ଦଶ": 10, "ପନ୍ଦର": 15, "କୋଡ଼ିଏ": 20,
    "ତିରିଶ": 30, "ଚାଳିଶ": 40, "ପଚାଶ": 50, "ଶହ": 100, "ହଜାର": 1000, "ଅଧା": 0.5,
}

# Unit words across all 13 languages -> canonical unit
UNIT_MAP: dict[str, str] = {
    # English & Romanized
    "kilo": "kg", "kilos": "kg", "kg": "kg", "kgs": "kg", "kilogram": "kg", "kilograms": "kg",
    "g": "g", "gm": "g", "gms": "g", "gram": "g", "grams": "g",
    "litre": "litre", "liter": "litre", "litres": "litre", "liters": "litre", "ltr": "litre", "ltrs": "litre", "l": "litre",
    "ml": "ml",
    "packet": "packets", "packets": "packets", "pack": "packets", "packs": "packets", "pkt": "packets", "pkts": "packets",
    "piece": "pieces", "pieces": "pieces", "pc": "pieces", "pcs": "pieces",
    "dozen": "dozen", "darjan": "dozen", "box": "box", "dabba": "box",
    # Devanagari (hi, mr, bho)
    "किलो": "kg", "किलोग्राम": "kg", "केजी": "kg",
    "ग्राम": "g",
    "लीटर": "litre", "लिटर": "litre",
    "मि.ली.": "ml", "एमएल": "ml",
    "पैकेट": "packets", "पैकेट्स": "packets", "पैक": "packets", "पॅकेट": "packets", "पॅकेट्स": "packets",
    "पीस": "pieces", "नग": "pieces",
    "दर्जन": "dozen", "बॉक्स": "box", "डब्बा": "box",
    # Bengali
    "কেজি": "kg", "কিলো": "kg", "কিলোগ্রাম": "kg", "গ্রাম": "g",
    "লিটার": "litre", "মিলি": "ml",
    "প্যাকেট": "packets", "প্যাক": "packets", "পিস": "pieces", "টি": "pieces",
    "ডজন": "dozen", "বাক্স": "box",
    # Tamil
    "கிலோ": "kg", "கிலோகிராம்": "kg", "கேஜி": "kg", "கிராம்": "g",
    "லிட்டர்": "litre", "மில்லி": "ml",
    "பாக்கெட்": "packets", "பாக்கெட்டுகள்": "packets", "பீஸ்": "pieces", "எண்ணிக்கை": "pieces",
    "டஜன்": "dozen", "பெட்டி": "box",
    # Telugu
    "కిలో": "kg", "కిలోగ్రామ్": "kg", "కేజీ": "kg", "గ్రాము": "g", "గ్రాములు": "g",
    "లీటర్": "litre", "లీటర్లు": "litre", "మిల్లీ": "ml",
    "ప్యాకెట్": "packets", "ప్యాకెట్లు": "packets", "పీస్": "pieces", "నగలు": "pieces",
    "డజను": "dozen", "బాక్స్": "box",
    # Gujarati
    "કિલો": "kg", "કિલોગ્રામ": "kg", "કેજી": "kg", "ગ્રામ": "g",
    "લિટર": "litre", "લીટર": "litre", "મિલી": "ml",
    "પેકેટ": "packets", "પેકેટ્સ": "packets", "પીસ": "pieces", "નંગ": "pieces",
    "ડઝન": "dozen", "બોક્સ": "box",
    # Punjabi
    "ਕਿਲੋ": "kg", "ਕਿਲੋਗ੍ਰਾਮ": "kg", "ਕੇਜੀ": "kg", "ਗ੍ਰਾਮ": "g",
    "ਲੀਟਰ": "litre", "ਲਿਟਰ": "litre", "ਮਿਲੀ": "ml",
    "ਪੈਕਟ": "packets", "ਪੈਕੇਟ": "packets", "ਪੀਸ": "pieces", "ਨਗ": "pieces",
    "ਦਰਜਨ": "dozen", "ਡੱਬਾ": "box",
    # Kannada
    "ಕಿಲೋ": "kg", "ಕೆಜಿ": "kg", "ಕಿಲೋಗ್ರಾಂ": "kg", "ಗ್ರಾಂ": "g",
    "ಲೀಟರ್": "litre", "ಮಿಲಿ": "ml",
    "ಪ್ಯಾಕೆಟ್": "packets", "ಪ್ಯಾಕೆಟ್ಗಳು": "packets", "ಪೀಸ್": "pieces",
    "ಡಜನ್": "dozen", "ಬಾಕ್ಸ್": "box",
    # Malayalam
    "കിലോ": "kg", "കിലോഗ്രാം": "kg", "കെജി": "kg", "ഗ്രാം": "g",
    "ലിറ്റർ": "litre", "ലീറ്റർ": "litre", "മില്ലി": "ml",
    "പാക്കറ്റ്": "packets", "പാക്കറ്റുകൾ": "packets", "പീസ്": "pieces",
    "ഡസൻ": "dozen", "ബോക്സ്": "box",
    # Odia
    "କିଲୋ": "kg", "କେଜି": "kg", "କିଲୋଗ୍ରାମ": "kg", "ଗ୍ରାମ": "g",
    "ଲିଟର": "litre", "ମିଲି": "ml",
    "ପ୍ୟାକେଟ": "packets", "ପ୍ୟାକେଟ୍": "packets", "ପିସ୍": "pieces",
    "ଡଜନ": "dozen", "ବାକ୍ସ": "box",
}

HUNDRED_WORDS = {"hundred", "sau", "सौ", "शंभर", "শত", "একশ", "நூறு", "వంద", "સો", "ਸੌ", "ನೂರು", "നൂറ്", "ଶହ"}
THOUSAND_WORDS = {"thousand", "hazar", "hazaar", "हजार", "हज़ार", "হাজার", "ஆயிரம்", "వెయ్యి", "હજાર", "ਹਜ਼ਾਰ", "ಸಾವಿರ", "ആയിരം", "ହଜାର"}

RUPEE_WORDS = (
    r"(?:rupaye|rupaiye|rupees|rupee|rs\.?|रुपये|रुपए|रुपया|रूपये|रूपए|रुपय|रु\.?|रुपिया|"
    r"টাকা|টাকায়|টাকায়|"
    r"ரூபாய்|ரூ\.?|"
    r"రూపాయలు|రూపాయి|రూ\.?|"
    r"રૂપિયા|રૂપિયો|રૂ\.?|"
    r"ਰੁਪਏ|ਰੁਪਈਏ|"
    r"ರೂಪಾಯಿ|ರೂ\.?|"
    r"രൂപ|രൂപയ്ക്ക്|"
    r"ଟଙ୍କା|ଟଙ୍କାରେ)"
)

PAYMENT_KEYWORDS: dict[str, str] = {
    "upi": "upi", "यूपीआई": "upi", "ইউপিআই": "upi", "யுபிஐ": "upi", "యూపీఐ": "upi",
    "યુપીઆઈ": "upi", "ਯੂਪੀਆਈ": "upi", "ಯುಪಿಐ": "upi", "യുപിഐ": "upi", "ୟୁପିଆଇ": "upi",
    "paytm": "upi", "पेटीएम": "upi", "phonepe": "upi", "फोनपे": "upi", "gpay": "upi", "google pay": "upi", "गूगल पे": "upi",
    "online": "online", "ऑनलाइन": "online", "अनलाइन": "online", "অনলাইন": "online", "ஆன்லைன்": "online", "ఆన్‌లైన్": "online", "ઓનલાઇન": "online",
    "card": "card", "कार्ड": "card", "কার্ড": "card", "கார்டு": "card", "కార్డు": "card", "કાર્ડ": "card",
    "credit": "credit", "udhar": "credit", "udhaar": "credit", "उधार": "credit", "क्रेडिट": "credit",
    "বাকি": "credit", "ধার": "credit", "கடன்": "credit", "అప్పు": "credit", "ઉધાર": "credit",
    "ਉਧਾਰ": "credit", "ಸಾಲ": "credit", "കടം": "credit", "ବାକି": "credit",
    "cash": "cash", "naqad": "cash", "nagad": "cash", "कैश": "cash", "नकद": "cash", "नक़द": "cash", "रोख": "cash",
    "নগদ": "cash", "রொக்கம்": "cash", "నగదు": "cash", "રોકડ": "cash",
    "ਨਕਦ": "cash", "ನಗದು": "cash", "പണം": "cash", "ନଗଦ": "cash",
}

SUMMARY_KEYWORDS = [
    # English
    "today sale", "today's sale", "today's total sales", "todays total sales",
    "daily summary", "today total", "how much sale today", "total sale today",
    # Hinglish
    "aaj kitni sale", "aaj ki sale", "aaj ka sale", "aaj total sale",
    "aaj ki bikri", "aaj kitni bikri", "aaj ka summary", "kitni sale hui",
    "kitna sale hua", "sale batao", "bikri batao", "hisab batao",
    "aaj kitna", "aaj ka total", "aaj ki kamai",
    "aaj kitne transactions", "kitna paisa aaya", "dukaan mein kitna paisa",
    # Hindi & Bhojpuri
    "आज कितनी सेल", "आज की सेल", "आज की बिक्री", "आज का टोटल",
    "आज कितना पैसा", "दुकान में कितना पैसा", "कितने ट्रांजैक्शन",
    "आज की कमाई", "आज का हिसाब", "आज कितनी बिक्री", "कुल बिक्री",
    "आज केतना बिक्री", "आज के बिक्री", "आज के सेल",
    # Marathi
    "आजची विक्री", "आज किती विक्री", "आजचे एकूण", "आजची कमाई", "आजचा हिशोब",
    # Bengali
    "আজ কত বিক্রি", "আজকের বিক্রি", "আজকের মোট বিক্রি", "আজ কত টাকা", "আজকের হিসাব",
    # Tamil
    "இன்றைய விற்பனை", "இன்று எவ்வளவு விற்பனை", "மொத்த விற்பனை", "இன்றைய கணக்கு",
    # Telugu
    "ఈరోజు అమ్మకం", "ఈరోజు అమ్మకాలు", "ఈరోజు ఎంత అమ్మకం", "మొత్తం అమ్మకాలు",
    # Gujarati
    "આજનું વેચાણ", "આજે કેટલું વેચાણ", "કુલ વેચાણ", "આજનો હિસાબ",
    # Punjabi
    "ਅੱਜ ਦੀ ਵਿਕਰੀ", "ਅੱਜ ਕਿੰਨੀ ਵਿਕਰੀ", "ਕੁੱਲ ਵਿਕਰੀ", "ਅੱਜ ਦਾ ਹਿਸਾਬ",
    # Kannada
    "ಇಂದಿನ ಮಾರಾಟ", "ಇಂದು ಎಷ್ಟು ಮಾರಾಟ", "ಒಟ್ಟು ಮಾರಾಟ",
    # Malayalam
    "ഇന്നത്തെ വിൽപ്പന", "ഇന്ന് എത്ര വിൽപ്പന", "ആകെ വിൽപ്പന",
    # Odia
    "ଆଜିର ବିକ୍ରି", "ଆଜି କେତେ ବିକ୍ରି", "ମୋଟ ବିକ୍ରି",
]

CREATE_PRODUCT_PHRASES = [
    # English / Hinglish
    "new product", "naya product", "nayi product", "create product",
    "add product", "add a new product", "add new product",
    "new item", "naya item", "nayi item", "naya saman",
    # Hindi / Marathi / Bhojpuri
    "नया प्रोडक्ट", "नई प्रोडक्ट", "नया सामान", "नया आइटम", "प्रोडक्ट जोड़ो", "प्रोडक्ट बनाओ", "प्रोडक्ट ऐड",
    "नवीन प्रॉडक्ट", "नवीन वस्तू", "नया चीज", "नवका प्रोडक्ट",
    # Bengali
    "নতুন প্রোডাক্ট", "নতুন পণ্য", "নতুন আইটেম",
    # Tamil
    "புதிய பொருள்", "புதிய தயாரிப்பு",
    # Telugu
    "కొత్త ప్రొడక్ట్", "కొత్త వస్తువు", "కొత్త ఐటమ్",
    # Gujarati
    "નવી પ્રોડક્ટ", "નવી વસ્તુ", "નવો માલ",
    # Punjabi
    "ਨਵਾਂ ਪ੍ਰੋਡਕਟ", "ਨਵੀਂ ਵਸਤੂ",
    # Kannada
    "ಹೊಸ ಪ್ರಾಡಕ್ಟ್", "ಹೊಸ ವಸ್ತು",
    # Malayalam
    "പുതിയ പ്രോഡക്റ്റ്", "പുതിയ സാധനം",
    # Odia
    "ନୂଆ ପ୍ରଡକ୍ଟ", "ନୂଆ ସାମଗ୍ରୀ",
]

ADD_STOCK_KEYWORDS = [
    # English / Hinglish
    "add", "added", "add karo", "add kar", "add kar do", "add kardo",
    "restock", "restocked", "stock in", "stock-in", "inventory",
    "kharidi", "kharida", "khareedi", "khareeda", "kharid", "khareed", "kharide",
    "purchased", "purchase", "bought", "mangaya", "mangwaya", "mangwayi", "mangayi",
    "aaya hai", "aayi hai", "laaye", "laya", "dalo", "daalo", "jodo",
    # Hindi / Marathi / Bhojpuri
    "ऐड", "खरीदी", "खरीदा", "खरीदे", "खरीद", "मंगाया", "मंगवाया", "डालो", "जोड़ो", "स्टॉक में",
    "खरेदी", "वाढवा", "टाका", "भरला", "किनाइल", "खरीदनी", "किना",
    # Bengali
    "যোগ করো", "যোগ করুন", "কিনেছি", "কিনলাম", "স্টকে যোগ", "আনা হয়েছে", "ভরো",
    # Tamil
    "சேர்க்கவும்", "சேர்", "வாங்கினேன்", "வாங்கியது", "ஸ்டாக்கில் சேர்",
    # Telugu
    "జోడించు", "యాడ్ చేయి", "కొన్నాను", "కొనుగోలు", "స్టాక్‌లో వేయి",
    # Gujarati
    "ઉમેરો", "ખરીદી", "ખરીદ્યું", "સ્ટોકમાં ઉમેરો", "નાખો",
    # Punjabi
    "ਜੋੜੋ", "ਸ਼ਾਮਲ ਕਰੋ", "ਖਰੀਦਿਆ", "ਖਰੀਦੀ", "ਸਟਾਕ ਵਿੱਚ ਪਾਓ",
    # Kannada
    "ಸೇರಿಸಿ", "ಖರೀದಿಸಿದೆ", "ಸ್ಟಾಕ್‌ಗೆ ಸೇರಿಸಿ",
    # Malayalam
    "ചേർക്കുക", "വാങ്ങി", "സ്റ്റോക്കിൽ ചേർക്കുക",
    # Odia
    "ଯୋଡ଼", "ଯୋଡନ୍ତୁ", "କିଣିଲି", "ଷ୍ଟକରେ ଯୋଡ଼",
]

STOCK_KEYWORDS = [
    # English / Hinglish
    "stock", "kitna", "kitni", "kitne", "bacha", "bachi", "bache",
    "available", "remaining", "how much", "how many", "current stock", "left",
    "padi hai", "pda hai", "rakha hai",
    # Hindi / Marathi / Bhojpuri
    "स्टॉक", "स्टाक", "कितना", "कितनी", "कितने", "बचा", "बची", "बचे", "बाकी", "उपलब्ध",
    "शिल्लक", "किती", "आहे", "आहेत", "केतना", "बाचल", "बा", "बाटे",
    # Bengali
    "স্টক", "কত", "বাকি", "আছে", "রয়েছে",
    # Tamil
    "ஸ்டாக்", "இருப்பு", "எவ்வளவு", "உள்ளது", "இருக்கு", "மீதி",
    # Telugu
    "స్టాక్", "నిల్వ", "ఎంత", "ఉంది", "ఉన్నాయి", "మిగిలి",
    # Gujarati
    "સ્ટોક", "કેટલો", "કેટલી", "કેટલા", "બાકી", "છે", "ઉપલબ્ધ",
    # Punjabi
    "ਸਟਾਕ", "ਕਿੰਨਾ", "ਕਿੰਨੀ", "ਕਿੰਨੇ", "ਬਾਕੀ", "ਹੈ", "ਪਿਆ",
    # Kannada
    "ಸ್ಟಾಕ್", "ಎಷ್ಟು", "ಉಳಿದಿದೆ", "ಇದೆ",
    # Malayalam
    "സ്റ്റോക്ക്", "എത്ര", "ബാക്കി", "ഉണ്ട്",
    # Odia
    "ଷ୍ଟକ୍", "ଷ୍ଟକ", "କେତେ", "ବାକି", "ଅଛି",
]

EXPLICIT_SALE_VERBS = [
    "becha", "bech", "bechi", "beche", "becho", "bheja", "beacha",
    "बेचा", "बेची", "बेच", "बेचे", "बेचो", "भेजा", "बिका",
    "sold", "sell", "sell kiya", "sale kiya", "bech diya", "bech di", "bik gaya", "bik gayi", "bik gaye",
    "विकले", "विकली", "विकला", "विक्री केले", "बेचल", "बेचनी",
    "বিক্রি", "বেচেছি", "বিক্রি করেছি", "দিলাম", "দিয়েছি",
    "விற்றேன்", "விற்பனை", "கொடுத்தேன்",
    "అమ్మాను", "అమ్మిన", "అమ్మకం", "ఇచ్చాను",
    "વેચ્યું", "વેચી", "વેચ્યા", "આપ્યું",
    "ਵੇਚਿਆ", "ਵੇਚੀ", "ਵੇਚੇ", "ਦਿੱਤਾ",
    "ಮಾರಿದೆ", "ಮಾರಾಟ", "ಕೊಟ್ಟೆ",
    "വിറ്റു", "കൊടുത്തു", "വിൽപ്പന",
    "ବିକିଲି", "ବିକ୍ରି କଲି", "ଦେଲି",
]

EXTRA_SALE_KEYWORDS = EXPLICIT_SALE_VERBS + [
    "de de", "de do", "dena", "diya", "diye", "di", "दिया", "दिए", "लिया", "लिए",
    "दिली", "दिले", "दिलं", "घेतले", "दीली", "लिहिली", "निले",
]

# Common stop words across all 13 languages stripped from product captures
STOP_WORDS: set[str] = {
    # English & Hinglish
    "aur", "and", "for", "to", "becha", "bech", "bechi", "beche", "bheja", "beacha", "becho", "sold", "sell",
    "sale", "kiya", "kiye", "kar", "karo", "kardo", "do", "bik", "gaya", "gayi", "gaye",
    "total", "rupaye", "rupaiye", "rupees", "rupee", "rs", "ko", "ka", "ki", "ke",
    "se", "with", "via", "by", "in", "on", "from", "diya", "diye", "di", "de",
    "hai", "hain", "hua", "hui", "hue", "amount", "payment", "cash",
    "upi", "online", "card", "credit", "udhar", "mein", "me", "liya", "liye",
    "add", "added", "inventory", "stock", "restock", "restocked",
    "kharidi", "kharida", "khareedi", "khareeda", "khareed", "kharid", "kharide",
    "bought", "buy", "purchased", "purchase", "my", "the", "a", "an",
    "new", "product", "item", "aaj", "kal", "today", "maine", "chahiye", "batao", "batado", "dikhao",
    "mangaya", "mangwaya", "mangwayi", "dalo", "daalo", "jodo", "laaye", "laya", "wala", "wali",
    # Devanagari (Hindi / Marathi / Bhojpuri)
    "और", "को", "का", "की", "के", "से", "में", "ने", "बेचा", "बेची", "बेच", "बेचे", "बेचो",
    "भेजा", "बिका", "दिया", "दिए", "दी", "लिया", "लिए", "खरीदा", "खरीदी", "खरीदे",
    "किया", "किये", "कर", "दो", "ऐड", "स्टॉक", "स्टाक", "इन्वेंटरी", "मंगाया", "मंगवाया",
    "डालो", "जोड़ो", "नया", "नई", "प्रोडक्ट", "सामान", "आइटम", "आज", "कल", "मैंने", "हमने",
    "टोटल", "कुल", "रुपये", "रुपए", "रुपया", "रूपये", "रूपए", "रुपय", "रु", "रुपिया",
    "है", "हैं", "हुआ", "हुई", "हुए", "पेमेंट", "कैश", "नकद", "उधार", "यूपीआई", "ऑनलाइन", "कार्ड",
    "आणि", "ला", "विकले", "विकली", "विकला", "खरेदी", "वाढवा", "टाका", "भरला", "आहे", "आहेत",
    "शिल्लक", "एकूण", "रोख", "नवीन", "बा", "बाटे", "केतना", "बेचल", "बेचनी", "किनाइल", "आउर",
    # Bengali
    "এবং", "ও", "কে", "এর", "র", "থেকে", "বিক্রি", "বেচেছি", "করেছি", "দিলাম", "দিয়েছি",
    "টাকা", "মোট", "আজ", "কিনেছি", "কিনলাম", "যোগ", "করো", "করুন", "নতুন", "পণ্য", "স্টক",
    "আছে", "নগদ", "বাকি", "ধার",
    # Tamil
    "மற்றும்", "க்கு", "விற்றேன்", "விற்பனை", "கொடுத்தேன்", "ரூபாய்", "மொத்தம்", "இன்று",
    "வாங்கினேன்", "சேர்", "சேர்க்கவும்", "புதிய", "பொருள்", "ஸ்டாக்", "உள்ளது", "இருக்கு", "ரொக்கம்",
    # Telugu
    "మరియు", "కు", "కి", "అమ్మాను", "అమ్మిన", "అమ్మకం", "రూపాయలు", "మొత్తం", "ఈరోజు",
    "కొన్నాను", "జోడించు", "కొత్త", "వస్తువు", "స్టాక్", "ఉంది", "నగదు", "అప్పు",
    # Gujarati
    "અને", "ને", "નું", "ના", "ની", "વેચ્યું", "વેચી", "વેચ્યા", "રૂપિયા", "કુલ", "આજે",
    "ખરીદી", "ઉમેરો", "નવી", "પ્રોડક્ટ", "સ્ટોક", "છે", "રોકડ", "ઉધાર",
    # Punjabi
    "ਅਤੇ", "ਨੂੰ", "ਦਾ", "ਦੀ", "ਦੇ", "ਵੇਚਿਆ", "ਵੇਚੀ", "ਦਿੱਤਾ", "ਰੁਪਏ", "ਕੁੱਲ", "ਅੱਜ",
    "ਖਰੀਦਿਆ", "ਜੋੜੋ", "ਨਵਾਂ", "ਸਟਾਕ", "ਹੈ", "ਨਕਦ", "ਉਧਾਰ",
    # Kannada
    "ಮತ್ತು", "ಗೆ", "ಮಾರಿದೆ", "ಮಾರಾಟ", "ಕೊಟ್ಟೆ", "ರೂಪಾಯಿ", "ಒಟ್ಟು", "ಇಂದು",
    "ಖರೀದಿಸಿದೆ", "ಸೇರಿಸಿ", "ಹೊಸ", "ಸ್ಟಾಕ್", "ಇದೆ", "ನಗದು", "ಸಾಲ",
    # Malayalam
    "ഉം", "ന്", "നു", "വിറ്റു", "കൊടുത്തു", "രൂപ", "ആകെ", "ഇന്ന്",
    "വാങ്ങി", "ചേർക്കുക", "പുതിയ", "സ്റ്റോക്ക്", "ഉണ്ട്", "പണം", "കടം",
    # Odia
    "ଓ", "ଏବଂ", "କୁ", "ଙ୍କୁ", "ବିକିଲି", "ବିକ୍ରି", "ଟଙ୍କା", "ମୋଟ", "ଆଜି",
    "କିଣିଲି", "ଯୋଡ଼", "ଯୋଡନ୍ତୁ", "ନୂଆ", "ଷ୍ଟକ୍", "ଷ୍ଟକ", "ଅଛି", "ନଗଦ", "ବାକି",
}

# Extra noise stripped from stock-check queries
STOCK_QUERY_NOISE = STOCK_KEYWORDS + [
    "ka", "ki", "ke", "ko", "?", "hai", "hain", "kya", "check", "bata", "batao", "batado",
    "mere", "paas", "mein", "me", "current", "how", "many", "much", "are", "is", "of",
    "the", "my", "in", "please", "tell",
    "का", "की", "के", "को", "है", "हैं", "क्या", "बताओ", "बता", "मेरे", "पास", "में",
    "चीज", "सामान", "वस्तू", "अजून", "सध्या",
    "কতটা", "কতগুলো", "কত", "রয়েছে", "পড়ে",
    "எத்தனை", "இருக்கிறது", "உள்ளன",
    "ఎన్ని", "ఉన్నాయి", "నిల్వలో",
    "કેટલા", "પડ્યું", "મારી", "પાસે",
    "ਕਿੰਨੇ", "ਪਏ", "ਮੇਰੇ", "ਕੋਲ",
    "ಎಷ್ಟಿದೆ", "ಎಷ್ಟು",
    "എത്രയുണ്ട്", "ബാക്കിയുണ്ട്",
    "କେତେ", "ଅଛି", "ରହିଛି",
]

# Lexical markers for languages sharing scripts
HINGLISH_MARKERS = {
    "ko", "ka", "ki", "ke", "se", "mein", "me", "aur", "hai", "hain", "hua", "hui", "hue",
    "becha", "bechi", "bech", "beche", "becho", "bheja", "beacha", "diya", "diye", "di",
    "khareed", "kharid", "kharidi", "kharida", "kharide", "khareedi", "khareeda",
    "maine", "naya", "nayi", "bik", "gaya", "gayi", "gaye",
    "kiya", "kiye", "karo", "kar", "kardo", "nagad", "bikri", "hisab", "hisaab",
    "rupaye", "rupaiye", "kitna", "kitni", "kitne", "bacha", "bachi", "bache",
    "batao", "bata", "batado", "bataiye", "batayein", "dikhao", "chahiye",
    "aaj", "dukaan", "paisa", "paise", "aaya", "aayi", "mere", "paas", "udhar", "naqad", "kilo",
    "dalo", "daalo", "jodo", "mangaya", "mangwaya", "mangwayi", "naam", "kimat", "daam", "wala", "wali",
    "cheeni", "chini", "shakkar", "chawal", "chaawal", "chaval", "aata", "atta", "tel", "tail",
    "doodh", "dudh", "chai", "chay", "namak", "dal", "daal", "sabun", "biskut",
    "haldi", "mirchi", "jeera", "makkhan", "bhujia", "namkeen", "kalam",
    "ek", "do", "teen", "char", "chaar", "paanch", "panch", "chhe", "saat",
    "aath", "nau", "das", "bees", "pachas", "sau", "aadha", "aadhi", "dedh", "dhai",
}

MARATHI_MARKERS = {
    "आहे", "आहेत", "किती", "विकले", "विकली", "विकला", "विक्री", "तांदूळ", "साखर", "गहू",
    "मीठ", "बिस्किट", "शिल्लक", "खरेदी", "नवीन", "जोडा", "टाका", "भरला", "एकूण", "रोख",
    "आणि", "ला", "मध्ये", "आजची", "आजचे", "दोन", "वीस", "शंभर", "कमी", "जास्त",
}

BHOJPURI_MARKERS = {
    "बा", "बाटे", "बानी", "केतना", "किनाइल", "बेचल", "बेचनी", "खरीदनी", "चाउर",
    "रउआ", "हमरा", "राउर", "हवे", "रुपिया", "आउर", "नवका", "बाचल", "ह",
}

_LANG_NORMALIZE = {
    "hi": "hi", "hindi": "hi", "hi-in": "hi",
    "en": "en", "english": "en", "en-in": "en",
    "hing": "hing", "hinglish": "hing",
    "bn": "bn", "bengali": "bn", "bangla": "bn", "bn-in": "bn",
    "ta": "ta", "tamil": "ta", "ta-in": "ta",
    "te": "te", "telugu": "te", "te-in": "te",
    "mr": "mr", "marathi": "mr", "mr-in": "mr",
    "gu": "gu", "gujarati": "gu", "gu-in": "gu",
    "pa": "pa", "punjabi": "pa", "pa-in": "pa",
    "kn": "kn", "kannada": "kn", "kn-in": "kn",
    "ml": "ml", "malayalam": "ml", "ml-in": "ml",
    "or": "or", "odia": "or", "oriya": "or", "or-in": "or",
    "bho": "bho", "bhojpuri": "bho",
}

_SCRIPT_LANG_DETECT: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"[\u0980-\u09FF]"), "bn"),
    (re.compile(r"[\u0A00-\u0A7F]"), "pa"),
    (re.compile(r"[\u0A80-\u0AFF]"), "gu"),
    (re.compile(r"[\u0B00-\u0B7F]"), "or"),
    (re.compile(r"[\u0B80-\u0BFF]"), "ta"),
    (re.compile(r"[\u0C00-\u0C7F]"), "te"),
    (re.compile(r"[\u0C80-\u0CFF]"), "kn"),
    (re.compile(r"[\u0D00-\u0D7F]"), "ml"),
]


def detect_language(text: str, preferred_language: str | None = None) -> str:
    """Detect user's language across all 13 supported Indian languages."""
    for pat, code in _SCRIPT_LANG_DETECT:
        if pat.search(text):
            return code

    if re.search(r"[\u0900-\u097F]", text):
        # Marathi has unique Unicode 'ळ' (\u0933) and clear lexical markers
        dev_words = set(re.findall(r"[\u0900-\u097F]+", text))
        if "\u0933" in text or (dev_words & MARATHI_MARKERS):
            return "mr"
        if dev_words & BHOJPURI_MARKERS:
            return "bho"
        # Disambiguate ambiguous Devanagari when UI preference is mr/bho
        pref = _LANG_NORMALIZE.get((preferred_language or "").strip().lower())
        if pref in ("mr", "bho"):
            return pref
        return "hi"

    words = set(re.findall(r"[a-z]+", text.lower()))
    if words & HINGLISH_MARKERS:
        return "hing"

    return "en"


def normalise_lang_code(code: str | None) -> str | None:
    if not code:
        return None
    return _LANG_NORMALIZE.get(code.strip().lower())


# Language-specific formatting metadata & response templates (uniform across all 13 languages)
LANG_META: dict[str, dict[str, str]] = {
    "en": {"join": ", ", "rupee_word": "rupees"},
    "hi": {"join": " और ", "rupee_word": "रुपये"},
    "hing": {"join": ", ", "rupee_word": "rupaye"},
    "bn": {"join": " এবং ", "rupee_word": "টাকা"},
    "ta": {"join": " மற்றும் ", "rupee_word": "ரூபாய்"},
    "te": {"join": " మరియు ", "rupee_word": "రూపాయలు"},
    "mr": {"join": " आणि ", "rupee_word": "रुपये"},
    "gu": {"join": " અને ", "rupee_word": "રૂપિયા"},
    "pa": {"join": " ਅਤੇ ", "rupee_word": "ਰੁਪਏ"},
    "kn": {"join": " ಮತ್ತು ", "rupee_word": "ರೂಪಾಯಿ"},
    "ml": {"join": " ഉം ", "rupee_word": "രൂപ"},
    "or": {"join": " ଓ ", "rupee_word": "ଟଙ୍କା"},
    "bho": {"join": " आउर ", "rupee_word": "रुपिया"},
}

REPLY_TEMPLATES: dict[str, dict[str, str]] = {
    "en": {
        "add_stock_not_found": "Product '{pname}' was not found in your inventory. Would you like to create it as a new product?",
        "add_stock_missing_qty": "How much {pname} would you like to add to inventory?",
        "add_stock_confirm": "Add {qty} {unit} {pname} to inventory (New stock: {new_stock} {unit}). Please confirm.",
        "create_dup": "A similar product '{dup_name}' already exists (Stock: {dup_qty} {dup_unit}). Would you like to add stock to it instead?",
        "create_missing": "To add the new product{name_part}, please provide: {missing}.",
        "create_confirm": "Create new product '{pname}' with {qty} {unit} at ₹{price}. Please confirm.",
        "create_confirm_tts": "Create new product {pname} with {qty} {unit} at {price} rupees. Please confirm.",
        "stock_found": "{pname} stock remaining is {qty} {unit}.",
        "stock_not_found": "Product not found. Please say the product name clearly.",
        "summary": "Today's total sales are ₹{sales} across {tx_count} {tx_word}.",
        "summary_tts": "Today's total sales are {sales} rupees across {tx_count} {tx_word}.",
        "sale_no_items": "No products were detected. Please say the items and quantities again.",
        "sale_warnings": "{cust}{parts} (Warning: {warnings})",
        "sale_warnings_tts": "Please check the warnings. {cust}{parts}.",
        "sale_confirm": "{cust}{parts}, total ₹{amt}",
        "sale_confirm_tts": "{cust}{parts}, total {amt} rupees. Please confirm the sale.",
        "sale_missing_total": "{cust}{parts}. What is the total sale amount?",
        "unknown": "Sorry, I didn't understand that. Please try again.",
        "cust_prefix": "Sale to {cust}: ",
        "tx_singular": "transaction",
        "tx_plural": "transactions",
    },
    "hi": {
        "add_stock_not_found": "'{pname}' आपकी इन्वेंटरी में नहीं मिला। कृपया पहले इसे नया प्रोडक्ट बनाकर जोड़ें।",
        "add_stock_missing_qty": "{pname} की कितनी मात्रा स्टॉक में जोड़नी है?",
        "add_stock_confirm": "{qty} {unit} {pname} स्टॉक में जोड़ें (नया स्टॉक: {new_stock} {unit})।",
        "create_dup": "मिलता-जुलता प्रोडक्ट '{dup_name}' पहले से मौजूद है (स्टॉक: {dup_qty} {dup_unit})। क्या आप इसी में स्टॉक जोड़ना चाहेंगे?",
        "create_missing": "नया प्रोडक्ट{name_part} जोड़ने के लिए कृपया {missing} बताएं।",
        "create_confirm": "नया प्रोडक्ट '{pname}' ({qty} {unit}, विक्रय मूल्य ₹{price}) जोड़ने की पुष्टि करें।",
        "create_confirm_tts": "नया प्रोडक्ट {pname}, {qty} {unit}, कीमत {price} रुपये जोड़ने की पुष्टि करें।",
        "stock_found": "{pname} अभी {qty} {unit} उपलब्ध है।",
        "stock_not_found": "यह सामान नहीं मिला। कृपया सही नाम बताएं।",
        "summary": "आज की कुल बिक्री ₹{sales} है, और {tx_count} लेनदेन हुए हैं।",
        "summary_tts": "आज की कुल बिक्री {sales} रुपये है, और {tx_count} लेनदेन हुए हैं।",
        "sale_no_items": "कोई सामान समझ नहीं आया। कृपया सामान और मात्रा दोबारा बोलें।",
        "sale_warnings": "{cust}{parts} — कृपया चेतावनी जांचें।",
        "sale_warnings_tts": "सावधान: कृपया सामान की उपलब्धता जांचें। {cust}{parts}।",
        "sale_confirm": "{cust}{parts}, कुल ₹{amt}",
        "sale_confirm_tts": "{cust}{parts}, कुल {amt} रुपये। कृपया बिक्री की पुष्टि करें।",
        "sale_missing_total": "{cust}{parts}। कुल राशि कितनी हुई?",
        "unknown": "माफ़ कीजिए, मुझे समझ नहीं आया। कृपया दोबारा बोलें।",
        "cust_prefix": "{cust} को ",
    },
    "hing": {
        "add_stock_not_found": "'{pname}' inventory mein nahi mila. Kripya pehle ise naya product banayein.",
        "add_stock_missing_qty": "{pname} ki kitni quantity stock mein add karni hai?",
        "add_stock_confirm": "{qty} {unit} {pname} stock mein add karein (Naya stock: {new_stock} {unit}). Confirm karein?",
        "create_dup": "Milti-julti item '{dup_name}' pehle se hai (Stock: {dup_qty} {dup_unit}). Kya ismein stock add karna chahenge?",
        "create_missing": "Naya product{name_part} add karne ke liye kripya {missing} batayein.",
        "create_confirm": "Naya product '{pname}' ({qty} {unit}, selling price ₹{price}) add karein. Confirm karein?",
        "create_confirm_tts": "Naya product {pname}, {qty} {unit}, rate {price} rupaye add karein. Confirm karein?",
        "stock_found": "{pname} ka stock {qty} {unit} bacha hai.",
        "stock_not_found": "Product nahi mila. Kripya sahi naam batayein.",
        "summary": "Aaj ki total sale ₹{sales} hai, {tx_count} transactions hue.",
        "summary_tts": "Aaj ki total sale {sales} rupaye hai, {tx_count} transactions hue.",
        "sale_no_items": "Koi product samajh nahi aaya. Kripya dubara bolein.",
        "sale_warnings": "{cust}{parts} (Warning: {warnings})",
        "sale_warnings_tts": "Kripya check karein. {cust}{parts}.",
        "sale_confirm": "{cust}{parts}, total ₹{amt}",
        "sale_confirm_tts": "{cust}{parts}, total {amt} rupaye. Confirm karein?",
        "sale_missing_total": "{cust}{parts}. Sale ka total amount kitna hua?",
        "unknown": "Samajh nahi aaya. Kripya dubara bolein.",
        "cust_prefix": "{cust} ko ",
    },
    "bn": {
        "add_stock_not_found": "'{pname}' আপনার ইনভেন্টরিতে পাওয়া যায়নি। অনুগ্রহ করে আগে নতুন পণ্য হিসেবে যোগ করুন।",
        "add_stock_missing_qty": "{pname} কত পরিমাণ স্টকে যোগ করতে হবে?",
        "add_stock_confirm": "স্টকে {qty} {unit} {pname} যোগ করুন (নতুন স্টক: {new_stock} {unit})। নিশ্চিত করবেন?",
        "create_dup": "একই ধরনের পণ্য '{dup_name}' আগে থেকেই আছে (স্টক: {dup_qty} {dup_unit})। আপনি কি এতেই স্টক যোগ করবেন?",
        "create_missing": "নতুন পণ্য{name_part} যোগ করতে অনুগ্রহ করে {missing} বলুন।",
        "create_confirm": "নতুন পণ্য '{pname}' ({qty} {unit}, বিক্রয়মূল্য ₹{price}) যোগ করুন। নিশ্চিত করবেন?",
        "create_confirm_tts": "নতুন পণ্য {pname}, {qty} {unit}, দাম {price} টাকা যোগ করুন। নিশ্চিত করবেন?",
        "stock_found": "{pname} এখন {qty} {unit} স্টকে আছে।",
        "stock_not_found": "পণ্যটি পাওয়া যায়নি। অনুগ্রহ করে সঠিক নাম বলুন।",
        "summary": "আজকের মোট বিক্রি ₹{sales}, মোট {tx_count} টি লেনদেন হয়েছে।",
        "summary_tts": "আজকের মোট বিক্রি {sales} টাকা, মোট {tx_count} টি লেনদেন হয়েছে।",
        "sale_no_items": "কোনো পণ্য বোঝা যায়নি। অনুগ্রহ করে পণ্য ও পরিমাণ আবার বলুন।",
        "sale_warnings": "{cust}{parts} — অনুগ্রহ করে সতর্কতা দেখুন।",
        "sale_warnings_tts": "সতর্কতা: অনুগ্রহ করে স্টক যাচাই করুন। {cust}{parts}।",
        "sale_confirm": "{cust}{parts}, মোট ₹{amt}",
        "sale_confirm_tts": "{cust}{parts}, মোট {amt} টাকা। বিক্রি নিশ্চিত করুন।",
        "sale_missing_total": "{cust}{parts}। মোট কত টাকা হয়েছে?",
        "unknown": "দুঃখিত, বুঝতে পারিনি। অনুগ্রহ করে আবার বলুন।",
        "cust_prefix": "{cust}-কে ",
    },
    "ta": {
        "add_stock_not_found": "'{pname}' உங்கள் இருப்பில் இல்லை. முதலில் புதிய பொருளாக சேர்க்கவும்.",
        "add_stock_missing_qty": "{pname} எவ்வளவு அளவு ஸ்டாக்கில் சேர்க்க வேண்டும்?",
        "add_stock_confirm": "ஸ்டாக்கில் {qty} {unit} {pname} சேர்க்கவும் (புதிய இருப்பு: {new_stock} {unit}). உறுதிப்படுத்தவா?",
        "create_dup": "'{dup_name}' ஏற்கனவே உள்ளது (இருப்பு: {dup_qty} {dup_unit}). இதில் ஸ்டாக் சேர்க்கவா?",
        "create_missing": "புதிய பொருள்{name_part} சேர்க்க {missing} கூறவும்.",
        "create_confirm": "புதிய பொருள் '{pname}' ({qty} {unit}, விலை ₹{price}) சேர்க்கவும். உறுதிப்படுத்தவா?",
        "create_confirm_tts": "புதிய பொருள் {pname}, {qty} {unit}, விலை {price} ரூபாய் சேர்க்கவும்.",
        "stock_found": "{pname} இப்போது {qty} {unit} கையிருப்பில் உள்ளது.",
        "stock_not_found": "பொருள் கிடைக்கவில்லை. பெயரைத் தெளிவாகக் கூறவும்.",
        "summary": "இன்றைய மொத்த விற்பனை ₹{sales}, மொத்தம் {tx_count} பரிவர்த்தனைகள்.",
        "summary_tts": "இன்றைய மொத்த விற்பனை {sales} ரூபாய், மொத்தம் {tx_count} பரிவர்த்தனைகள்.",
        "sale_no_items": "பொருள் புரியவில்லை. பொருள் மற்றும் அளவை மீண்டும் கூறவும்.",
        "sale_warnings": "{cust}{parts} — எச்சரிக்கையை சரிபார்க்கவும்.",
        "sale_warnings_tts": "தயவுசெய்து இருப்பை சரிபார்க்கவும். {cust}{parts}.",
        "sale_confirm": "{cust}{parts}, மொத்தம் ₹{amt}",
        "sale_confirm_tts": "{cust}{parts}, மொத்தம் {amt} ரூபாய். விற்பனையை உறுதிப்படுத்தவும்.",
        "sale_missing_total": "{cust}{parts}. மொத்த தொகை எவ்வளவு?",
        "unknown": "மன்னிக்கவும், புரியவில்லை. மீண்டும் கூறவும்.",
        "cust_prefix": "{cust}-க்கு ",
    },
    "te": {
        "add_stock_not_found": "'{pname}' మీ ఇన్వెంటరీలో లేదు. దయచేసి ముందుగా కొత్త వస్తువుగా జోడించండి.",
        "add_stock_missing_qty": "{pname} ఎంత పరిమాణం స్టాక్‌లో కలపాలి?",
        "add_stock_confirm": "స్టాక్‌లో {qty} {unit} {pname} కలపండి (కొత్త స్టాక్: {new_stock} {unit}). నిర్ధారించాలా?",
        "create_dup": "'{dup_name}' ఇప్పటికే ఉంది (స్టాక్: {dup_qty} {dup_unit}). దీనికే స్టాక్ కలపాలా?",
        "create_missing": "కొత్త వస్తువు{name_part} జోడించడానికి దయచేసి {missing} చెప్పండి.",
        "create_confirm": "కొత్త వస్తువు '{pname}' ({qty} {unit}, ధర ₹{price}) జోడించండి. నిర్ధారించాలా?",
        "create_confirm_tts": "కొత్త వస్తువు {pname}, {qty} {unit}, ధర {price} రూపాయలు జోడించండి.",
        "stock_found": "{pname} ప్రస్తుతం {qty} {unit} అందుబాటులో ఉంది.",
        "stock_not_found": "వస్తువు కనుగొనబడలేదు. దయచేసి పేరు స్పష్టంగా చెప్పండి.",
        "summary": "ఈరోజు మొత్తం అమ్మకాలు ₹{sales}, {tx_count} లావాదేవీలు జరిగాయి.",
        "summary_tts": "ఈరోజు మొత్తం అమ్మకాలు {sales} రూపాయలు, {tx_count} లావాదేవీలు జరిగాయి.",
        "sale_no_items": "వస్తువు అర్థం కాలేదు. దయచేసి వస్తువు మరియు పరిమాణం మళ్లీ చెప్పండి.",
        "sale_warnings": "{cust}{parts} — దయచేసి హెచ్చరికను తనిఖీ చేయండి.",
        "sale_warnings_tts": "దయచేసి స్టాక్‌ను తనిఖీ చేయండి. {cust}{parts}.",
        "sale_confirm": "{cust}{parts}, మొత్తం ₹{amt}",
        "sale_confirm_tts": "{cust}{parts}, మొత్తం {amt} రూపాయలు. దయచేసి అమ్మకాన్ని నిర్ధారించండి.",
        "sale_missing_total": "{cust}{parts}. మొత్తం బిల్ ఎంత అయింది?",
        "unknown": "క్షమించండి, అర్థం కాలేదు. దయచేసి మళ్లీ చెప్పండి.",
        "cust_prefix": "{cust}కు ",
    },
    "mr": {
        "add_stock_not_found": "'{pname}' तुमच्या इन्व्हेंटरीमध्ये सापडले नाही. कृपया आधी नवीन वस्तू म्हणून जोडा.",
        "add_stock_missing_qty": "{pname} किती प्रमाणात स्टॉकमध्ये जोडायचे आहे?",
        "add_stock_confirm": "{qty} {unit} {pname} स्टॉकमध्ये जोडा (नवीन स्टॉक: {new_stock} {unit}). खात्री करायची?",
        "create_dup": "'{dup_name}' ही वस्तू आधीपासून आहे (स्टॉक: {dup_qty} {dup_unit}). त्यातच स्टॉक जोडायचा का?",
        "create_missing": "नवीन वस्तू{name_part} जोडण्यासाठी कृपया {missing} सांगा.",
        "create_confirm": "नवीन वस्तू '{pname}' ({qty} {unit}, विक्री किंमत ₹{price}) जोडा. खात्री करायची?",
        "create_confirm_tts": "नवीन वस्तू {pname}, {qty} {unit}, किंमत {price} रुपये जोडा.",
        "stock_found": "{pname} सध्या {qty} {unit} शिल्लक आहे.",
        "stock_not_found": "वस्तू सापडली नाही. कृपया नाव स्पष्ट सांगा.",
        "summary": "आजची एकूण विक्री ₹{sales} आहे आणि {tx_count} व्यवहार झाले आहेत.",
        "summary_tts": "आजची एकूण विक्री {sales} रुपये आहे आणि {tx_count} व्यवहार झाले आहेत.",
        "sale_no_items": "कोणतीही वस्तू समजली नाही. कृपया वस्तू आणि प्रमाण पुन्हा सांगा.",
        "sale_warnings": "{cust}{parts} — कृपया सूचना तपासा.",
        "sale_warnings_tts": "कृपया स्टॉक तपासा. {cust}{parts}.",
        "sale_confirm": "{cust}{parts}, एकूण ₹{amt}",
        "sale_confirm_tts": "{cust}{parts}, एकूण {amt} रुपये. कृपया विक्रीची पुष्टी करा.",
        "sale_missing_total": "{cust}{parts}. एकूण रक्कम किती झाली?",
        "unknown": "माफ करा, समजले नाही. कृपया पुन्हा सांगा.",
        "cust_prefix": "{cust}ला ",
    },
    "gu": {
        "add_stock_not_found": "'{pname}' તમારી ઇન્વેન્ટરીમાં મળ્યું નથી. કૃપા કરીને પહેલા નવી પ્રોડક્ટ તરીકે ઉમેરો.",
        "add_stock_missing_qty": "{pname} કેટલું સ્ટોકમાં ઉમેરવું છે?",
        "add_stock_confirm": "સ્ટોકમાં {qty} {unit} {pname} ઉમેરો (નવો સ્ટોક: {new_stock} {unit}). કન્ફર્મ કરવું?",
        "create_dup": "'{dup_name}' પહેલેથી જ ઉપલબ્ધ છે (સ્ટોક: {dup_qty} {dup_unit}). શું તેમાં જ સ્ટોક ઉમેરવો છે?",
        "create_missing": "નવી પ્રોડક્ટ{name_part} ઉમેરવા માટે કૃપા કરીને {missing} જણાવો.",
        "create_confirm": "નવી પ્રોડક્ટ '{pname}' ({qty} {unit}, વેચાણ ભાવ ₹{price}) ઉમેરો. કન્ફર્મ કરવું?",
        "create_confirm_tts": "નવી પ્રોડક્ટ {pname}, {qty} {unit}, ભાવ {price} રૂપિયા ઉમેરો.",
        "stock_found": "{pname} હાલમાં {qty} {unit} ઉપલબ્ધ છે.",
        "stock_not_found": "પ્રોડક્ટ મળી નથી. કૃપા કરીને નામ સ્પષ્ટ બોલો.",
        "summary": "આજનું કુલ વેચાણ ₹{sales} છે અને {tx_count} વ્યવહારો થયા છે.",
        "summary_tts": "આજનું કુલ વેચાણ {sales} રૂપિયા છે અને {tx_count} વ્યવહારો થયા છે.",
        "sale_no_items": "કોઈ વસ્તુ સમજાઈ નહીં. કૃપા કરીને વસ્તુ અને જથ્થો ફરી બોલો.",
        "sale_warnings": "{cust}{parts} — કૃપા કરીને ચેતવણી તપાસો.",
        "sale_warnings_tts": "કૃપા કરીને સ્ટોક તપાસો. {cust}{parts}.",
        "sale_confirm": "{cust}{parts}, કુલ ₹{amt}",
        "sale_confirm_tts": "{cust}{parts}, કુલ {amt} રૂપિયા. કૃપા કરીને વેચાણ કન્ફર્મ કરો.",
        "sale_missing_total": "{cust}{parts}. કુલ રકમ કેટલી થઈ?",
        "unknown": "માફ કરશો, સમજાયું નહીં. કૃપા કરીને ફરી બોલો.",
        "cust_prefix": "{cust}ને ",
    },
    "pa": {
        "add_stock_not_found": "'{pname}' ਤੁਹਾਡੀ ਇਨਵੈਂਟਰੀ ਵਿੱਚ ਨਹੀਂ ਮਿਲਿਆ। ਕਿਰਪਾ ਕਰਕੇ ਪਹਿਲਾਂ ਇਸਨੂੰ ਨਵੇਂ ਉਤਪਾਦ ਵਜੋਂ ਜੋੜੋ।",
        "add_stock_missing_qty": "{pname} ਦੀ ਕਿੰਨੀ ਮਾਤਰਾ ਸਟਾਕ ਵਿੱਚ ਜੋੜਨੀ ਹੈ?",
        "add_stock_confirm": "ਸਟਾਕ ਵਿੱਚ {qty} {unit} {pname} ਜੋੜੋ (ਨਵਾਂ ਸਟਾਕ: {new_stock} {unit})। ਪੁਸ਼ਟੀ ਕਰੀਏ?",
        "create_dup": "'{dup_name}' ਪਹਿਲਾਂ ਹੀ ਮੌਜੂਦ ਹੈ (ਸਟਾਕ: {dup_qty} {dup_unit})। ਕੀ ਤੁਸੀਂ ਇਸ ਵਿੱਚ ਸਟਾਕ ਜੋੜਨਾ ਚਾਹੋਗੇ?",
        "create_missing": "ਨਵਾਂ ਉਤਪਾਦ{name_part} ਜੋੜਨ ਲਈ ਕਿਰਪਾ ਕਰਕੇ {missing} ਦੱਸੋ।",
        "create_confirm": "ਨਵਾਂ ਉਤਪਾਦ '{pname}' ({qty} {unit}, ਕੀਮਤ ₹{price}) ਜੋੜੋ। ਪੁਸ਼ਟੀ ਕਰੀਏ?",
        "create_confirm_tts": "ਨਵਾਂ ਉਤਪਾਦ {pname}, {qty} {unit}, ਕੀਮਤ {price} ਰੁਪਏ ਜੋੜੋ।",
        "stock_found": "{pname} ਇਸ ਵੇਲੇ {qty} {unit} ਉਪਲਬਧ ਹੈ।",
        "stock_not_found": "ਉਤਪਾਦ ਨਹੀਂ ਮਿਲਿਆ। ਕਿਰਪਾ ਕਰਕੇ ਸਹੀ ਨਾਮ ਬੋਲੋ।",
        "summary": "ਅੱਜ ਦੀ ਕੁੱਲ ਵਿਕਰੀ ₹{sales} ਹੈ, ਅਤੇ {tx_count} ਲੈਣ-ਦੇਣ ਹੋਏ ਹਨ।",
        "summary_tts": "ਅੱਜ ਦੀ ਕੁੱਲ ਵਿਕਰੀ {sales} ਰੁਪਏ ਹੈ, ਅਤੇ {tx_count} ਲੈਣ-ਦੇਣ ਹੋਏ ਹਨ।",
        "sale_no_items": "ਕੋਈ ਸਮਾਨ ਸਮਝ ਨਹੀਂ ਆਇਆ। ਕਿਰਪਾ ਕਰਕੇ ਸਮਾਨ ਅਤੇ ਮਾਤਰਾ ਦੁਬਾਰਾ ਬੋਲੋ।",
        "sale_warnings": "{cust}{parts} — ਕਿਰਪਾ ਕਰਕੇ ਚੇਤਾਵਨੀ ਜਾਂਚੋ।",
        "sale_warnings_tts": "ਕਿਰਪਾ ਕਰਕੇ ਸਟਾਕ ਦੀ ਜਾਂਚ ਕਰੋ। {cust}{parts}।",
        "sale_confirm": "{cust}{parts}, ਕੁੱਲ ₹{amt}",
        "sale_confirm_tts": "{cust}{parts}, ਕੁੱਲ {amt} ਰੁਪਏ। ਕਿਰਪਾ ਕਰਕੇ ਵਿਕਰੀ ਦੀ ਪੁਸ਼ਟੀ ਕਰੋ।",
        "sale_missing_total": "{cust}{parts}। ਕੁੱਲ ਰਕਮ ਕਿੰਨੀ ਹੋਈ?",
        "unknown": "ਮਾਫ਼ ਕਰਨਾ, ਸਮਝ ਨਹੀਂ ਆਇਆ। ਕਿਰਪਾ ਕਰਕੇ ਦੁਬਾਰਾ ਬੋਲੋ।",
        "cust_prefix": "{cust} ਨੂੰ ",
    },
    "kn": {
        "add_stock_not_found": "'{pname}' ನಿಮ್ಮ ದಾಸ್ತಾನಿನಲ್ಲಿ ಕಂಡುಬಂದಿಲ್ಲ. ದಯವಿಟ್ಟು ಮೊದಲು ಹೊಸ ಉತ್ಪನ್ನವಾಗಿ ಸೇರಿಸಿ.",
        "add_stock_missing_qty": "{pname} ಎಷ್ಟು ಪ್ರಮಾಣದಲ್ಲಿ ಸ್ಟಾಕ್‌ಗೆ ಸೇರಿಸಬೇಕು?",
        "add_stock_confirm": "ಸ್ಟಾಕ್‌ಗೆ {qty} {unit} {pname} ಸೇರಿಸಿ (ಹೊಸ ಸ್ಟಾಕ್: {new_stock} {unit}). ದೃಢೀಕರಿಸುವಿರಾ?",
        "create_dup": "'{dup_name}' ಈಗಾಗಲೇ ಇದೆ (ಸ್ಟಾಕ್: {dup_qty} {dup_unit}). ಅದಕ್ಕೆ ಸ್ಟಾಕ್ ಸೇರಿಸಲೇ?",
        "create_missing": "ಹೊಸ ಉತ್ಪನ್ನ{name_part} ಸೇರಿಸಲು ದಯವಿಟ್ಟು {missing} ತಿಳಿಸಿ.",
        "create_confirm": "ಹೊಸ ಉತ್ಪನ್ನ '{pname}' ({qty} {unit}, ಬೆಲೆ ₹{price}) ಸೇರಿಸಿ. ದೃಢೀಕರಿಸುವಿರಾ?",
        "create_confirm_tts": "ಹೊಸ ಉತ್ಪನ್ನ {pname}, {qty} {unit}, ಬೆಲೆ {price} ರೂಪಾಯಿ ಸೇರಿಸಿ.",
        "stock_found": "{pname} ಪ್ರಸ್ತುತ {qty} {unit} ಲಭ್ಯವಿದೆ.",
        "stock_not_found": "ಉತ್ಪನ್ನ ಕಂಡುಬಂದಿಲ್ಲ. ದಯವಿಟ್ಟು ಸರಿಯಾದ ಹೆಸರು ಹೇಳಿ.",
        "summary": "ಇಂದಿನ ಒಟ್ಟು ಮಾರಾಟ ₹{sales}, ಒಟ್ಟು {tx_count} ವಹಿವಾಟುಗಳು ನಡೆದಿವೆ.",
        "summary_tts": "ಇಂದಿನ ಒಟ್ಟು ಮಾರಾಟ {sales} ರೂಪಾಯಿ, ಒಟ್ಟು {tx_count} ವಹಿವಾಟುಗಳು ನಡೆದಿವೆ.",
        "sale_no_items": "ಯಾವುದೇ ವಸ್ತು ಅರ್ಥವಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೊಮ್ಮೆ ಹೇಳಿ.",
        "sale_warnings": "{cust}{parts} — ದಯವಿಟ್ಟು ಎಚ್ಚರಿಕೆಯನ್ನು ಪರಿಶೀಲಿಸಿ.",
        "sale_warnings_tts": "ದಯವಿಟ್ಟು ಸ್ಟಾಕ್ ಪರಿಶೀಲಿಸಿ. {cust}{parts}.",
        "sale_confirm": "{cust}{parts}, ಒಟ್ಟು ₹{amt}",
        "sale_confirm_tts": "{cust}{parts}, ಒಟ್ಟು {amt} ರೂಪಾಯಿ. ದಯವಿಟ್ಟು ಮಾರಾಟವನ್ನು ದೃಢೀಕರಿಸಿ.",
        "sale_missing_total": "{cust}{parts}. ಒಟ್ಟು ಮೊತ್ತ ಎಷ್ಟು?",
        "unknown": "ಕ್ಷಮಿಸಿ, ಅರ್ಥವಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೊಮ್ಮೆ ಹೇಳಿ.",
        "cust_prefix": "{cust}ಗೆ ",
    },
    "ml": {
        "add_stock_not_found": "'{pname}' നിങ്ങളുടെ സ്റ്റോക്കിൽ കണ്ടെത്തിയില്ല. ദയവായി ആദ്യം പുതിയ ഇനമായി ചേർക്കുക.",
        "add_stock_missing_qty": "{pname} എത്ര അളവാണ് സ്റ്റോക്കിൽ ചേർക്കേണ്ടത്?",
        "add_stock_confirm": "സ്റ്റോക്കിലേക്ക് {qty} {unit} {pname} ചേർക്കുക (പുതിയ സ്റ്റോക്ക്: {new_stock} {unit}). സ്ഥിരീകരിക്കണോ?",
        "create_dup": "'{dup_name}' ഇതിനകം ഉണ്ട് (സ്റ്റോക്ക്: {dup_qty} {dup_unit}). ഇതിലേക്ക് സ്റ്റോക്ക് ചേർക്കണോ?",
        "create_missing": "പുതിയ ഇനം{name_part} ചേർക്കാൻ ദയവായി {missing} നൽകുക.",
        "create_confirm": "പുതിയ ഇനം '{pname}' ({qty} {unit}, വില ₹{price}) ചേർക്കുക. സ്ഥിരീകരിക്കണോ?",
        "create_confirm_tts": "പുതിയ ഇനം {pname}, {qty} {unit}, വില {price} രൂപ ചേർക്കുക.",
        "stock_found": "{pname} ഇപ്പോൾ {qty} {unit} സ്റ്റോക്കിൽ ഉണ്ട്.",
        "stock_not_found": "ഇനം കണ്ടെത്തിയില്ല. ദയവായി പേര് വ്യക്തമായി പറയുക.",
        "summary": "ഇന്നത്തെ ആകെ വിൽപ്പന ₹{sales}, ആകെ {tx_count} ഇടപാടുകൾ നടന്നു.",
        "summary_tts": "ഇന്നത്തെ ആകെ വിൽപ്പന {sales} രൂപ, ആകെ {tx_count} ഇടപാടുകൾ നടന്നു.",
        "sale_no_items": "ഇനങ്ങൾ മനസ്സിലായില്ല. ദയവായി വീണ്ടും പറയുക.",
        "sale_warnings": "{cust}{parts} — ദയവായി മുന്നറിയിപ്പ് പരിശോധിക്കുക.",
        "sale_warnings_tts": "ദയവായി സ്റ്റോക്ക് പരിശോധിക്കുക. {cust}{parts}.",
        "sale_confirm": "{cust}{parts}, ആകെ ₹{amt}",
        "sale_confirm_tts": "{cust}{parts}, ആകെ {amt} രൂപ. വിൽപ്പന സ്ഥിരീകരിക്കുക.",
        "sale_missing_total": "{cust}{parts}. ആകെ തുക എത്രയാണ്?",
        "unknown": "ക്ഷമിക്കണം, മനസ്സിലായില്ല. ദയവായി വീണ്ടും പറയുക.",
        "cust_prefix": "{cust}ന് ",
    },
    "or": {
        "add_stock_not_found": "'{pname}' ଆପଣଙ୍କ ଇନଭେଣ୍ଟୋରୀରେ ମିଳିଲା ନାହିଁ। ଦୟାକରି ପ୍ରଥମେ ନୂଆ ସାମଗ୍ରୀ ଭାବରେ ଯୋଡନ୍ତୁ।",
        "add_stock_missing_qty": "{pname} କେତେ ପରିମାଣ ଷ୍ଟକରେ ଯୋଡିବାକୁ ହେବ?",
        "add_stock_confirm": "ଷ୍ଟକରେ {qty} {unit} {pname} ଯୋଡନ୍ତୁ (ନୂଆ ଷ୍ଟକ: {new_stock} {unit})। ନିଶ୍ଚିତ କରିବେ?",
        "create_dup": "'{dup_name}' ଆଗରୁ ଅଛି (ଷ୍ଟକ: {dup_qty} {dup_unit})। ଏଥିରେ ଷ୍ଟକ ଯୋଡିବେ କି?",
        "create_missing": "ନୂଆ ସାମଗ୍ରୀ{name_part} ଯୋଡିବା ପାଇଁ ଦୟାକରି {missing} କୁହନ୍ତୁ।",
        "create_confirm": "ନୂଆ ସାମଗ୍ରୀ '{pname}' ({qty} {unit}, ମୂଲ୍ୟ ₹{price}) ଯୋଡନ୍ତୁ। ନିଶ୍ଚିତ କରିବେ?",
        "create_confirm_tts": "ନୂଆ ସାମଗ୍ରୀ {pname}, {qty} {unit}, ମୂଲ୍ୟ {price} ଟଙ୍କା ଯୋଡନ୍ତୁ।",
        "stock_found": "{pname} ବର୍ତ୍ତମାନ {qty} {unit} ଉପଲବ୍ଧ ଅଛି।",
        "stock_not_found": "ସାମଗ୍ରୀ ମିଳିଲା ନାହିଁ। ଦୟାକରି ସଠିକ୍ ନାମ କୁହନ୍ତୁ।",
        "summary": "ଆଜିର ମୋଟ ବିକ୍ରି ₹{sales} ଏବଂ {tx_count} ଟି କାରବାର ହୋଇଛି।",
        "summary_tts": "ଆଜିର ମୋଟ ବିକ୍ରି {sales} ଟଙ୍କା ଏବଂ {tx_count} ଟି କାରବାର ହୋଇଛି।",
        "sale_no_items": "କୌଣସି ସାମଗ୍ରୀ ବୁଝାପଡିଲା ନାହିଁ। ଦୟାକରି ପୁଣି କୁହନ୍ତୁ।",
        "sale_warnings": "{cust}{parts} — ଦୟାକରି ସତର୍କତା ଯାଞ୍ଚ କରନ୍ତୁ।",
        "sale_warnings_tts": "ଦୟାକରି ଷ୍ଟକ ଯାଞ୍ଚ କରନ୍ତୁ। {cust}{parts}।",
        "sale_confirm": "{cust}{parts}, ମୋଟ ₹{amt}",
        "sale_confirm_tts": "{cust}{parts}, ମୋଟ {amt} ଟଙ୍କା। ଦୟାକରି ବିକ୍ରି ନିଶ୍ଚିତ କରନ୍ତୁ।",
        "sale_missing_total": "{cust}{parts}। ମୋଟ କେତେ ଟଙ୍କା ହେଲା?",
        "unknown": "କ୍ଷମା କରିବେ, ବୁଝିପାରିଲି ନାହିଁ। ଦୟାକରି ପୁଣି କୁହନ୍ତୁ।",
        "cust_prefix": "{cust}ଙ୍କୁ ",
    },
    "bho": {
        "add_stock_not_found": "'{pname}' राउर इन्वेंटरी में नइखे मिलल। कृपया पहिले नया सामान बना के जोड़ीं।",
        "add_stock_missing_qty": "{pname} केतना मात्रा स्टॉक में जोड़े के बा?",
        "add_stock_confirm": "{qty} {unit} {pname} स्टॉक में जोड़ीं (नया स्टॉक: {new_stock} {unit})। पक्का करीं?",
        "create_dup": "मिलत-जुलत सामान '{dup_name}' पहिले से बा (स्टॉक: {dup_qty} {dup_unit})। का एही में स्टॉक जोड़ल जाव?",
        "create_missing": "नया सामान{name_part} जोड़े खातिर कृपया {missing} बताईं।",
        "create_confirm": "नया सामान '{pname}' ({qty} {unit}, दाम ₹{price}) जोड़े के पक्का करीं।",
        "create_confirm_tts": "नया सामान {pname}, {qty} {unit}, दाम {price} रुपिया जोड़े के पक्का करीं।",
        "stock_found": "{pname} अभी {qty} {unit} बचल बा।",
        "stock_not_found": "ई सामान ना मिलल। कृपया सही नाम बताईं।",
        "summary": "आज के कुल बिक्री ₹{sales} बा, आउर {tx_count} लेनदेन भइल बा।",
        "summary_tts": "आज के कुल बिक्री {sales} रुपिया बा, आउर {tx_count} लेनदेन भइल बा।",
        "sale_no_items": "कवनो सामान समझ में ना आइल। कृपया सामान आउर मात्रा फेर से बोलीं।",
        "sale_warnings": "{cust}{parts} — कृपया चेतावनी जाँच लीं।",
        "sale_warnings_tts": "कृपया स्टॉक जाँच लीं। {cust}{parts}।",
        "sale_confirm": "{cust}{parts}, कुल ₹{amt}",
        "sale_confirm_tts": "{cust}{parts}, कुल {amt} रुपिया। कृपया बिक्री पक्का करीं।",
        "sale_missing_total": "{cust}{parts}। कुल केतना रुपिया भइल?",
        "unknown": "माफ करीं, समझ ना आइल। कृपया फेर से बोलीं।",
        "cust_prefix": "{cust} के ",
    },
}
