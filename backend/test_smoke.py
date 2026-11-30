"""Smoke test for DukaanSaathi backend: tests lifespan seeding, settings, multilingual voice parser, and transactions."""
import os
import sys

os.chdir(r"e:\DukaanSaathi\backend")
if os.path.exists("data/dukaansaathi.db"):
    os.remove("data/dukaansaathi.db")

from fastapi.testclient import TestClient
from app.database import engine
from app.main import app
from app.seed import seed_database

errors: list[str] = []


def check(label: str, resp, expected_status: int = 200) -> bool:
    if resp.status_code != expected_status:
        errors.append(
            f"FAIL {label}: expected {expected_status}, got {resp.status_code} - {resp.text[:200]}"
        )
        return False
    print(f"  OK  {label} [{resp.status_code}]")
    return True


def _item_signature(vr: dict) -> list[tuple[str, float, str]]:
    return [(i["product_name"], float(i["quantity"]), i["unit"]) for i in vr["items"]]


with TestClient(app) as client:
    print("=== Health ===")
    r = client.get("/api/health")
    check("GET /api/health", r)
    assert r.json()["status"] == "healthy"

    print("\n=== Settings (GET / PUT Persistence) ===")
    r = client.get("/api/settings")
    check("GET /api/settings (default)", r)
    s = r.json()
    assert s["preferred_language"] == "en", f"Expected default 'en', got {s}"
    assert s["voice_response_language"] == "auto", f"Expected default 'auto', got {s}"
    assert s["onboarding_completed"] is False

    r = client.put(
        "/api/settings",
        json={"preferred_language": "hi", "voice_response_language": "hing", "onboarding_completed": True},
    )
    check("PUT /api/settings (hi, voice=hing, onboarding=True)", r)
    assert r.json()["preferred_language"] == "hi"
    assert r.json()["voice_response_language"] == "hing"
    assert r.json()["onboarding_completed"] is True

    r = client.get("/api/settings")
    check("GET /api/settings (persisted)", r)
    assert r.json()["preferred_language"] == "hi"
    assert r.json()["voice_response_language"] == "hing"
    assert r.json()["onboarding_completed"] is True

    r = client.put("/api/settings", json={"preferred_language": "bn", "voice_response_language": "auto"})
    check("PUT /api/settings (extensible registered lang bn, voice=auto)", r)
    assert r.json()["preferred_language"] == "bn"
    assert r.json()["voice_response_language"] == "auto"

    r = client.put("/api/settings", json={"preferred_language": "xx"})
    check("PUT /api/settings (invalid lang rejected)", r, 400)

    r = client.put("/api/settings", json={"voice_response_language": "xx"})
    check("PUT /api/settings (invalid voice_response_language rejected)", r, 400)

    r = client.put("/api/settings", json={"preferred_language": "en", "voice_response_language": "auto"})
    check("PUT /api/settings (reset to en, auto)", r)

    print("\n=== Products & Idempotent Seeding ===")
    seed_database()  # Verify second run on already-seeded DB is idempotent
    r = client.get("/api/products")
    check("GET /api/products", r)
    products = r.json()
    assert len(products) == 25, f"Expected 25 seeded products, got {len(products)}"

    r = client.get("/api/products?search=Sugar")
    check("GET /api/products?search=Sugar", r)
    assert len(r.json()) == 1

    r = client.get("/api/products?search=cheeni")
    check("GET /api/products?search=cheeni (alias search)", r)
    assert len(r.json()) == 1 and r.json()[0]["name"] == "Sugar"

    r = client.get("/api/products?search=चीनी")
    check("GET /api/products?search=चीनी (Hindi alias search)", r)
    assert len(r.json()) == 1 and r.json()[0]["name"] == "Sugar"

    r = client.post(
        "/api/products",
        json={
            "name": "Chips",
            "category": "Snacks",
            "quantity": "20",
            "unit": "packets",
            "selling_price": "15",
            "purchase_price": "10",
            "minimum_stock": "5",
        },
    )
    check("POST /api/products (create Chips)", r, 201)
    chips_id = r.json()["id"]

    r = client.put(f"/api/products/{chips_id}", json={"quantity": "25"})
    check("PUT /api/products/{id}", r)
    assert float(r.json()["quantity"]) == 25

    print("\n=== Customers ===")
    r = client.get("/api/customers")
    check("GET /api/customers", r)
    assert len(r.json()) == 5

    print("\n=== Dashboard ===")
    r = client.get("/api/dashboard")
    check("GET /api/dashboard", r)
    dash = r.json()
    for key in [
        "today_sales",
        "total_transactions",
        "total_products",
        "low_stock_products",
        "estimated_profit",
        "recent_transactions",
        "low_stock_items",
    ]:
        assert key in dash, f"Missing dashboard key: {key}"

    print("\n=== Multilingual Equivalent Sale Commands ===")
    expected_items = [("Sugar", 2.0, "kg"), ("Rice", 1.0, "kg")]

    r_hi = client.post(
        "/api/voice/parse",
        json={"transcript": "रमेश को 2 किलो चीनी और 1 किलो चावल बेचा, कुल 250 रुपये।"},
    )
    check("POST /api/voice/parse (Hindi equivalent sale)", r_hi)
    vr_hi = r_hi.json()
    assert vr_hi["intent"] == "sale"
    assert vr_hi["reply_language"] == "hi"
    assert vr_hi["customer_name"] == "Ramesh"
    assert _item_signature(vr_hi) == expected_items, f"Got {_item_signature(vr_hi)}"
    assert float(vr_hi["total_amount"]) == 250
    assert vr_hi["needs_confirmation"] is True

    r_hing = client.post(
        "/api/voice/parse",
        json={"transcript": "Ramesh ko 2 kilo sugar aur 1 kilo rice sell kiya, total 250 rupees."},
    )
    check("POST /api/voice/parse (Hinglish sell kiya equivalent sale)", r_hing)
    vr_hing = r_hing.json()
    assert vr_hing["intent"] == "sale"
    assert vr_hing["reply_language"] == "hing"
    assert vr_hing["customer_name"] == "Ramesh"
    assert _item_signature(vr_hing) == expected_items, f"Got {_item_signature(vr_hing)}"
    assert float(vr_hing["total_amount"]) == 250
    assert vr_hing["needs_confirmation"] is True

    r_en = client.post(
        "/api/voice/parse",
        json={"transcript": "Sold 2 kg sugar and 1 kg rice to Ramesh for 250 rupees."},
    )
    check("POST /api/voice/parse (English to Ramesh equivalent sale)", r_en)
    vr_en = r_en.json()
    assert vr_en["intent"] == "sale"
    assert vr_en["reply_language"] == "en"
    assert vr_en["customer_name"] == "Ramesh"
    assert _item_signature(vr_en) == expected_items, f"Got {_item_signature(vr_en)}"
    assert float(vr_en["total_amount"]) == 250
    assert vr_en["needs_confirmation"] is True

    # Non-seeded customer in English ("to Mohan")
    r = client.post(
        "/api/voice/parse",
        json={"transcript": "Sold 2 kg sugar to Mohan for 90 rupees"},
    )
    check("POST /api/voice/parse (English non-seeded customer to Mohan)", r)
    vr = r.json()
    assert vr["intent"] == "sale"
    assert vr["reply_language"] == "en"
    assert vr["customer_name"] == "Mohan", f"Expected Mohan, got {vr['customer_name']}"
    assert _item_signature(vr) == [("Sugar", 2.0, "kg")]
    assert float(vr["total_amount"]) == 90
    assert vr["needs_confirmation"] is True

    print("\n=== Preferred Language Override (hi / en / hing) ===")
    # English transcript -> reply forced in Hindi ('hi')
    r = client.post(
        "/api/voice/parse",
        json={
            "transcript": "Sold 2 kg sugar and 1 kg rice to Ramesh for 250 rupees.",
            "preferred_language": "hi",
        },
    )
    check("POST /api/voice/parse (preferred_language=hi on English input)", r)
    vr = r.json()
    assert vr["reply_language"] == "hi"
    assert vr["customer_name"] == "Ramesh"
    assert _item_signature(vr) == expected_items
    assert "रमेश" in vr["message"] and "चीनी" in vr["message"] and "चावल" in vr["message"]
    assert "सेल" not in vr["tts_message"] and "कन्फर्म" not in vr["tts_message"]

    # Hindi transcript -> reply forced in English ('en')
    r = client.post(
        "/api/voice/parse",
        json={
            "transcript": "रमेश को 2 किलो चीनी और 1 किलो चावल बेचा, कुल 250 रुपये।",
            "preferred_language": "en",
        },
    )
    check("POST /api/voice/parse (preferred_language=en on Hindi input)", r)
    vr = r.json()
    assert vr["reply_language"] == "en"
    assert "Sale to Ramesh" in vr["message"]
    assert "Sugar" in vr["message"] and "Rice" in vr["message"]

    # English transcript -> reply forced in Hinglish ('hing')
    r = client.post(
        "/api/voice/parse",
        json={
            "transcript": "Sold 2 kg sugar and 1 kg rice to Ramesh for 250 rupees.",
            "preferred_language": "hing",
        },
    )
    check("POST /api/voice/parse (preferred_language=hing on English input)", r)
    vr = r.json()
    assert vr["reply_language"] == "hing"
    assert "Ramesh ko" in vr["message"] and "Cheeni" in vr["message"]

    print("\n=== Stock Check, Daily Summary, Compound Numbers & Alternatives ===")
    r = client.post(
        "/api/voice/parse",
        json={"transcript": "चीनी का स्टॉक कितना बचा है?"},
    )
    check("POST /api/voice/parse (Devanagari stock_check)", r)
    vr = r.json()
    assert vr["intent"] == "stock_check", f"Got {vr}"
    assert vr["reply_language"] == "hi"
    assert vr["product"]["name"] == "Sugar"

    r = client.post(
        "/api/voice/parse",
        json={"transcript": "आज कितनी सेल हुई?"},
    )
    check("POST /api/voice/parse (Devanagari daily_summary)", r)
    assert r.json()["intent"] == "daily_summary"
    assert r.json()["reply_language"] == "hi"
    assert "बिक्री" in r.json()["message"]

    r = client.post(
        "/api/voice/parse",
        json={"transcript": "रमेश को बिस्कुट के 3 पैकेट और दो किलो चीनी बेचा ढाई सौ रुपये में"},
    )
    check("POST /api/voice/parse (Hindi compound amount & PRODUCT ke NUM UNIT)", r)
    vr = r.json()
    assert vr["intent"] == "sale"
    assert vr["reply_language"] == "hi"
    assert vr["customer_name"] == "Ramesh"
    assert len(vr["items"]) == 2
    assert float(vr["total_amount"]) == 250
    assert vr["tts_message"]

    r = client.post(
        "/api/voice/parse",
        json={
            "transcript": "रमेश को 2 किलो सिनी बेचा टोटल 90 रुपये",
            "alternatives": ["रमेश को 2 किलो चीनी बेचा टोटल 90 रुपये"],
        },
    )
    check("POST /api/voice/parse (STT alternatives selection)", r)
    vr = r.json()
    assert vr["items"][0]["product_name"] == "Sugar"
    assert vr["needs_confirmation"] is True

    r = client.post(
        "/api/voice/parse",
        json={"transcript": "Cheeni ka stock kitna bacha hai?"},
    )
    check("POST /api/voice/parse (stock_check)", r)
    vr = r.json()
    assert vr["intent"] == "stock_check"
    assert vr["reply_language"] == "hing"
    assert vr["product"]["name"] == "Sugar"

    r = client.post("/api/voice/parse", json={"transcript": "Aaj kitni sale hui?"})
    check("POST /api/voice/parse (daily_summary)", r)
    assert r.json()["intent"] == "daily_summary"
    assert r.json()["reply_language"] == "hing"

    r = client.post(
        "/api/voice/parse",
        json={"transcript": "Sold 3 packets of biscuits for 30 rupees"},
    )
    check("POST /api/voice/parse (english)", r)
    vr = r.json()
    assert vr["intent"] == "sale"
    assert vr["reply_language"] == "en"
    assert vr["items"][0]["product_name"] == "Biscuits"
    assert float(vr["total_amount"]) == 30

    print("\n=== Auto-Calculated Sale Prices & Compact Units (20kg / 20l) ===")
    r = client.post(
        "/api/voice/parse",
        json={"transcript": "20kg sugar sold"},
    )
    check("POST /api/voice/parse (20kg sugar sold auto-price)", r)
    vr = r.json()
    assert vr["intent"] == "sale"
    assert vr["items"][0]["product_name"] == "Sugar"
    assert float(vr["items"][0]["quantity"]) == 20
    assert vr["items"][0]["unit"] == "kg"
    assert vr["price_auto_calculated"] is True
    assert float(vr["total_amount"]) == 900, f"Expected 900, got {vr['total_amount']}"
    assert vr["needs_confirmation"] is True

    r = client.post(
        "/api/voice/parse",
        json={"transcript": "20l cooking oil becha"},
    )
    check("POST /api/voice/parse (20l cooking oil becha auto-price Hinglish)", r)
    vr = r.json()
    assert vr["intent"] == "sale"
    assert vr["reply_language"] == "hing"
    assert vr["items"][0]["product_name"] == "Cooking Oil"
    assert float(vr["items"][0]["quantity"]) == 20
    assert vr["items"][0]["unit"] == "litre"
    assert vr["price_auto_calculated"] is True
    assert float(vr["total_amount"]) == 2400, f"Expected 2400, got {vr['total_amount']}"
    assert vr["needs_confirmation"] is True

    r = client.post(
        "/api/voice/parse",
        json={"transcript": "Ramesh ko ek kilo cheeni aur do kilo chawal becha"},
    )
    check("POST /api/voice/parse (Hindi numbers & auto-calculated total)", r)
    vr = r.json()
    assert vr["intent"] == "sale"
    assert vr["reply_language"] == "hing"
    assert vr["price_auto_calculated"] is True
    assert float(vr["total_amount"]) == 165, f"Expected 165, got {vr['total_amount']}"
    assert vr["needs_confirmation"] is True
    assert float(vr["items"][0]["quantity"]) == 1
    assert float(vr["items"][1]["quantity"]) == 2

    r = client.post(
        "/api/voice/parse",
        json={"transcript": "Sold 2 kg sugar to Mohan", "preferred_language": "hi"},
    )
    check("POST /api/voice/parse (auto-calculated price in preferred hi)", r)
    vr = r.json()
    assert vr["intent"] == "sale"
    assert vr["reply_language"] == "hi"
    assert vr["customer_name"] == "Mohan"
    assert vr["price_auto_calculated"] is True
    assert float(vr["total_amount"]) == 90
    assert vr["needs_confirmation"] is True

    r = client.post(
        "/api/voice/parse",
        json={"transcript": "Ramesh ko 2 kilo mango becha"},
    )
    check("POST /api/voice/parse (unknown product missing total clarification)", r)
    vr = r.json()
    assert vr["price_auto_calculated"] is False
    assert "total_amount" in vr["missing_fields"]
    assert vr["needs_confirmation"] is False
    assert any("Product not found" in w for w in vr["warnings"])

    r = client.post(
        "/api/voice/parse",
        json={"transcript": "Ramesh ko 200 kilo cheeni becha, total 9000 rupaye"},
    )
    check("POST /api/voice/parse (insufficient stock warning)", r)
    vr = r.json()
    assert any("Insufficient stock" in w for w in vr["warnings"])
    assert vr["needs_confirmation"] is False

    r = client.post(
        "/api/voice/parse",
        json={"transcript": "Ramesh ko 2 kilo mango becha, total 200 rupaye"},
    )
    check("POST /api/voice/parse (unknown product warning)", r)
    vr = r.json()
    assert any("Product not found" in w for w in vr["warnings"])
    assert vr["items"][0]["product_name"] == "Mango"

    # Verify voice parse did NOT create any sales
    r = client.get("/api/sales")
    assert len(r.json()) == 0, "voice/parse must NOT save sales"

    print("\n=== Sale Confirm & Idempotency ===")
    sugar = [p for p in products if p["name"] == "Sugar"][0]
    rice = [p for p in products if p["name"] == "Rice"][0]
    confirm_payload = {
        "customer_name": "Ramesh",
        "items": [
            {"product_id": sugar["id"], "quantity": "2", "unit_price": "45"},
            {"product_id": rice["id"], "quantity": "1", "unit_price": "60"},
        ],
        "total_amount": "150",
        "payment_method": "cash",
        "idempotency_key": "test-idem-key-1",
    }
    r = client.post("/api/sales/confirm", json=confirm_payload)
    check("POST /api/sales/confirm", r, 201)
    sale = r.json()
    assert sale["status"] == "completed"
    assert len(sale["items"]) == 2

    # Double-confirmation with same idempotency_key must fail with 409
    r_dup = client.post("/api/sales/confirm", json=confirm_payload)
    check("POST /api/sales/confirm (double-confirm blocked)", r_dup, 409)

    r = client.get("/api/products?search=Sugar")
    assert float(r.json()[0]["quantity"]) == 48

    print("\n=== Insufficient stock & Rollback ===")
    r = client.post(
        "/api/sales/confirm",
        json={
            "customer_name": "Test",
            "items": [{"product_id": sugar["id"], "quantity": "9999", "unit_price": "45"}],
            "total_amount": "999",
            "payment_method": "cash",
        },
    )
    check("POST /api/sales/confirm (insufficient stock)", r, 400)

    # Duplicate product_id lines exceeding stock in total
    r = client.post(
        "/api/sales/confirm",
        json={
            "customer_name": "Test",
            "items": [
                {"product_id": sugar["id"], "quantity": "30", "unit_price": "45"},
                {"product_id": sugar["id"], "quantity": "30", "unit_price": "45"},
            ],
            "total_amount": "2700",
            "payment_method": "cash",
        },
    )
    check("POST /api/sales/confirm (duplicate lines exceeding stock)", r, 400)

    print("\n=== Sales List & Detail ===")
    r = client.get("/api/sales")
    check("GET /api/sales (today)", r)
    assert len(r.json()) == 1
    r = client.get("/api/sales?filter=all")
    check("GET /api/sales?filter=all", r)
    r = client.get(f"/api/sales/{sale['id']}")
    check(f"GET /api/sales/{sale['id']}", r)

    print("\n=== Reports ===")
    r = client.get("/api/reports/daily")
    check("GET /api/reports/daily", r)
    rpt = r.json()
    assert float(rpt["today_sales"]) == 150
    assert rpt["transaction_count"] == 1
    assert float(rpt["estimated_gross_profit"]) == 24

    print("\n=== Dashboard after sale ===")
    r = client.get("/api/dashboard")
    check("GET /api/dashboard (after sale)", r)
    dash = r.json()
    assert float(dash["today_sales"]) == 150
    assert dash["total_transactions"] == 1

    print("\n=== Sales Audit Trail (STOCK_OUT without double deduction) ===")
    r = client.get(f"/api/inventory/products/{sugar['id']}/stock")
    check("GET /api/inventory/products/{sugar_id}/stock", r)
    sugar_stock_detail = r.json()
    assert float(sugar_stock_detail["product"]["quantity"]) == 48
    assert any(
        m["transaction_type"] == "STOCK_OUT" and m["reference_type"] == "SALE" and float(m["quantity"]) == 2
        for m in sugar_stock_detail["recent_movements"]
    ), f"Missing STOCK_OUT movement for sale: {sugar_stock_detail}"

    print("\n=== Auto Language Detection & Explicit Voice Response Language Override ===")
    # UI preferred_language='en', voice_response_language='auto' -> responds in detected command language
    r = client.post(
        "/api/voice/parse",
        json={
            "transcript": "आज 20 किलो चीनी खरीदी।",
            "preferred_language": "en",
            "voice_response_language": "auto",
        },
    )
    check("POST /api/voice/parse (auto detects hi even when UI is en)", r)
    vr = r.json()
    assert vr["detected_language"] == "hi"
    assert vr["reply_language"] == "hi"
    assert vr["intent"] == "ADD_STOCK"
    assert vr["inventory_preview"]["product_name"] == "Sugar"
    assert float(vr["inventory_preview"]["quantity_added"]) == 20

    # Explicit voice_response_language override ('en' on Hinglish command)
    r = client.post(
        "/api/voice/parse",
        json={
            "transcript": "Aaj 20 kilo sugar kharidi.",
            "preferred_language": "hi",
            "voice_response_language": "en",
        },
    )
    check("POST /api/voice/parse (explicit voice_response_language='en' override)", r)
    vr = r.json()
    assert vr["detected_language"] == "hing"
    assert vr["reply_language"] == "en"
    assert vr["intent"] == "ADD_STOCK"

    print("\n=== Mixed-Language ADD_STOCK Parsing (No DB Mutation on Parse) ===")
    add_stock_cases = [
        ("आज 20 किलो चीनी खरीदी।", "hi", "Sugar", 20.0, "kg"),
        ("Aaj 20 kilo sugar kharidi.", "hing", "Sugar", 20.0, "kg"),
        ("Add 20 kg sugar to my inventory.", "en", "Sugar", 20.0, "kg"),
        ("Aaj 20 kilo sugar add karo.", "hing", "Sugar", 20.0, "kg"),
        ("Add karo 5 litre cooking oil.", "hing", "Cooking Oil", 5.0, "litre"),
        ("चीनी के 10 किलो stock में add कर दो।", "hi", "Sugar", 10.0, "kg"),
    ]
    for transcript, exp_lang, exp_prod, exp_qty, exp_unit in add_stock_cases:
        r = client.post("/api/inventory/parse", json={"transcript": transcript})
        check(f"POST /api/inventory/parse ({transcript[:32]}...)", r)
        vr = r.json()
        assert vr["intent"] == "ADD_STOCK", f"Failed intent for '{transcript}': {vr}"
        assert vr["detected_language"] == exp_lang, f"Lang mismatch for '{transcript}': {vr}"
        assert vr["reply_language"] == exp_lang, f"Reply lang mismatch for '{transcript}': {vr}"
        inv = vr["inventory_preview"]
        assert inv["product_name"] == exp_prod, f"Product mismatch for '{transcript}': {inv}"
        assert float(inv["quantity_added"]) == exp_qty, f"Qty mismatch for '{transcript}': {inv}"
        assert inv["unit"] == exp_unit, f"Unit mismatch for '{transcript}': {inv}"
        assert vr["needs_confirmation"] is True

    # Supplier + total_purchase_amount extraction
    r = client.post(
        "/api/inventory/parse",
        json={"transcript": "Aaj 20 kilo sugar kharidi 800 rupaye mein Sharma Traders se"},
    )
    check("POST /api/inventory/parse (ADD_STOCK with cost & supplier)", r)
    inv = r.json()["inventory_preview"]
    assert float(inv["total_purchase_amount"]) == 800
    assert inv["supplier_name"] == "Sharma Traders", f"Got supplier: {inv['supplier_name']}"

    # Unknown product ADD_STOCK ("Maine 10 packet Maggi kharida.") -> warning, no DB mutation
    r = client.post(
        "/api/inventory/parse",
        json={"transcript": "Maine 10 packet Maggi kharida."},
    )
    check("POST /api/inventory/parse (unknown product Maggi ADD_STOCK)", r)
    vr = r.json()
    assert vr["intent"] == "ADD_STOCK"
    assert vr["detected_language"] == "hing"
    assert vr["inventory_preview"]["product_id"] is None
    assert vr["inventory_preview"]["product_name"] == "Maggi"
    assert float(vr["inventory_preview"]["quantity_added"]) == 10
    assert vr["needs_confirmation"] is False
    assert any("Product not found" in w for w in vr["warnings"])

    # Verify parse without confirm left Sugar unchanged (still 48 kg)
    r = client.get("/api/products?search=Sugar")
    assert float(r.json()[0]["quantity"]) == 48, "Parse must NOT mutate stock"

    print("\n=== CREATE_PRODUCT Parsing & Duplicate Warning ===")
    r = client.post(
        "/api/inventory/products/parse",
        json={"transcript": "Add a new product Maggi, 50 packets, selling price 15 rupees."},
    )
    check("POST /api/inventory/products/parse (English Maggi)", r)
    vr = r.json()
    assert vr["intent"] == "CREATE_PRODUCT"
    assert vr["detected_language"] == "en"
    assert vr["needs_confirmation"] is True
    np = vr["new_product_preview"]
    assert np["name"] == "Maggi"
    assert float(np["quantity"]) == 50
    assert np["unit"] == "packets"
    assert float(np["selling_price"]) == 15

    r = client.post(
        "/api/inventory/parse",
        json={"transcript": "Naya product add karo, toothpaste, 20 pieces, selling price 40 rupaye."},
    )
    check("POST /api/inventory/parse (Hinglish Toothpaste)", r)
    vr = r.json()
    assert vr["intent"] == "CREATE_PRODUCT"
    assert vr["detected_language"] == "hing"
    assert vr["needs_confirmation"] is True
    np = vr["new_product_preview"]
    assert np["name"] == "Toothpaste"
    assert float(np["quantity"]) == 20
    assert np["unit"] == "pieces"
    assert float(np["selling_price"]) == 40

    # Duplicate product warning
    r = client.post(
        "/api/inventory/products/parse",
        json={"transcript": "Add a new product Cheeni, 10 kg, selling price 48 rupees."},
    )
    check("POST /api/inventory/products/parse (duplicate product warning)", r)
    vr = r.json()
    assert vr["needs_confirmation"] is False
    assert vr["new_product_preview"]["duplicate_product"]["name"] == "Sugar"

    print("\n=== Confirm CREATE_PRODUCT + Idempotency + Use in Sale + Stock Check ===")
    create_payload = {
        "name": "Maggi",
        "category": "Snacks",
        "quantity": "50",
        "unit": "packets",
        "selling_price": "15",
        "purchase_price": "12",
        "minimum_stock": "10",
        "idempotency_key": "create-maggi-1",
    }
    r = client.post("/api/inventory/products/confirm", json=create_payload)
    check("POST /api/inventory/products/confirm (Maggi 50 packets)", r, 201)
    maggi = r.json()
    assert maggi["name"] == "Maggi"
    assert float(maggi["quantity"]) == 50

    # Duplicate idempotency_key -> 409
    r_dup_prod = client.post("/api/inventory/products/confirm", json=create_payload)
    check("POST /api/inventory/products/confirm (duplicate idempotency_key -> 409)", r_dup_prod, 409)

    # Case-insensitive duplicate name -> 409
    r_dup_name = client.post(
        "/api/inventory/products/confirm",
        json={
            "name": "maggi",
            "quantity": "10",
            "unit": "packets",
            "selling_price": "15",
            "idempotency_key": "create-maggi-2",
        },
    )
    check("POST /api/inventory/products/confirm (case-insensitive duplicate name -> 409)", r_dup_name, 409)

    # Stock check for Maggi & Rice in English/Hinglish
    r = client.post("/api/voice/parse", json={"transcript": "How many packets of Maggi are available?"})
    check("POST /api/voice/parse (stock_check English Maggi)", r)
    vr = r.json()
    assert vr["intent"] == "stock_check"
    assert vr["detected_language"] == "en"
    assert vr["product"]["name"] == "Maggi"
    assert float(vr["product"]["quantity"]) == 50

    r = client.post("/api/voice/parse", json={"transcript": "Rice ka current stock batao."})
    check("POST /api/voice/parse (stock_check Hinglish Rice)", r)
    vr = r.json()
    assert vr["intent"] == "stock_check"
    assert vr["detected_language"] == "hing"
    assert vr["product"]["name"] == "Rice"

    # Use newly created Maggi in a sale command + confirm
    r = client.post(
        "/api/voice/parse",
        json={"transcript": "Sold 5 packets of Maggi to Ramesh for 75 rupees."},
    )
    check("POST /api/voice/parse (sale using newly created Maggi)", r)
    vr = r.json()
    assert vr["intent"] == "sale"
    assert vr["needs_confirmation"] is True
    assert vr["items"][0]["product_id"] == maggi["id"]

    r = client.post(
        "/api/sales/confirm",
        json={
            "customer_name": "Ramesh",
            "items": [{"product_id": maggi["id"], "quantity": "5", "unit_price": "15"}],
            "total_amount": "75",
            "payment_method": "cash",
        },
    )
    check("POST /api/sales/confirm (Maggi sale)", r, 201)
    r = client.get(f"/api/inventory/products/{maggi['id']}/stock")
    assert float(r.json()["product"]["quantity"]) == 45

    print("\n=== Stock-In Confirm + Idempotency + Stock Movements ===")
    stock_in_payload = {
        "product_id": sugar["id"],
        "quantity": "20",
        "unit": "kg",
        "total_purchase_amount": "800",
        "supplier_name": "Sharma Traders",
        "idempotency_key": "stock-in-sugar-1",
    }
    r = client.post("/api/inventory/stock-in/confirm", json=stock_in_payload)
    check("POST /api/inventory/stock-in/confirm (+20 kg Sugar)", r, 201)
    res_in = r.json()
    assert float(res_in["product"]["quantity"]) == 68  # 48 + 20
    assert res_in["movement"]["transaction_type"] == "STOCK_IN"
    assert res_in["movement"]["supplier_name"] == "Sharma Traders"

    # Duplicate idempotency_key -> 409 without adding twice
    r_dup_in = client.post("/api/inventory/stock-in/confirm", json=stock_in_payload)
    check("POST /api/inventory/stock-in/confirm (duplicate idempotency_key -> 409)", r_dup_in, 409)
    r = client.get("/api/products?search=Sugar")
    assert float(r.json()[0]["quantity"]) == 68

    r = client.get("/api/inventory/stock-movements?limit=20")
    check("GET /api/inventory/stock-movements", r)
    movements = r.json()
    assert any(m["transaction_type"] == "STOCK_IN" and m["product_name"] == "Sugar" for m in movements)
    assert any(m["transaction_type"] == "STOCK_OUT" and m["product_name"] == "Maggi" for m in movements)
    assert any(m["reference_type"] == "PRODUCT_CREATE" and m["product_name"] == "Maggi" for m in movements)

    # Missing quantity in ADD_STOCK -> missing_fields=['quantity'], needs_confirmation=False
    r = client.post("/api/inventory/parse", json={"transcript": "Add sugar to my inventory."})
    check("POST /api/inventory/parse (ADD_STOCK missing quantity)", r)
    vr = r.json()
    assert vr["intent"] == "ADD_STOCK"
    assert "quantity" in vr["missing_fields"]
    assert vr["needs_confirmation"] is False

    # Missing selling_price in CREATE_PRODUCT -> missing_fields=['selling_price']
    r = client.post("/api/inventory/products/parse", json={"transcript": "Add a new product Parle G, 20 packets"})
    check("POST /api/inventory/products/parse (missing selling_price)", r)
    vr = r.json()
    assert vr["intent"] == "CREATE_PRODUCT"
    assert "selling_price" in vr["missing_fields"]
    assert vr["needs_confirmation"] is False

    # 404 on unknown product_id in stock-in/confirm
    r = client.post("/api/inventory/stock-in/confirm", json={"product_id": 99999, "quantity": "10"})
    check("POST /api/inventory/stock-in/confirm (missing product -> 404)", r, 404)

    # Multi-item ADD_STOCK ("Inventory mein 2 kilo cheeni aur 5 kilo aata aaya.") without false ₹2 cost
    r_multi_parse = client.post(
        "/api/inventory/parse",
        json={"transcript": "Inventory mein 2 kilo cheeni aur 5 kilo aata aaya."},
    )
    check("POST /api/inventory/parse (multi-item ADD_STOCK)", r_multi_parse)
    mvr = r_multi_parse.json()
    assert mvr["intent"] == "ADD_STOCK"
    assert mvr["needs_confirmation"] is True
    assert mvr["inventory_preview"]["total_purchase_amount"] is None, f"Unexpected cost: {mvr['inventory_preview']}"
    multi_items = mvr["inventory_preview"]["items"]
    assert len(multi_items) == 2
    assert {i["product_name"] for i in multi_items} == {"Sugar", "Wheat Flour"}

    r_batch = client.post(
        "/api/inventory/stock-in/confirm-batch",
        json={
            "items": [
                {"product_id": it["product_id"], "quantity": str(it["quantity_added"]), "unit": it["unit"]}
                for it in multi_items
            ],
            "idempotency_key": "batch-multi-stock-1",
        },
    )
    check("POST /api/inventory/stock-in/confirm-batch", r_batch, 201)
    assert len(r_batch.json()) == 2
    r_batch_dup = client.post(
        "/api/inventory/stock-in/confirm-batch",
        json={
            "items": [
                {"product_id": it["product_id"], "quantity": str(it["quantity_added"]), "unit": it["unit"]}
                for it in multi_items
            ],
            "idempotency_key": "batch-multi-stock-1",
        },
    )
    check("POST /api/inventory/stock-in/confirm-batch (duplicate -> 409)", r_batch_dup, 409)

    print("\n=== Security, Validation, Customer Stats & Payment Breakdown ===")
    # Negative quantity / selling_price rejected with 422
    r = client.post(
        "/api/products",
        json={"name": "BadItem", "quantity": "-5", "unit": "kg", "selling_price": "10"},
    )
    check("POST /api/products (negative quantity -> 422)", r, 422)

    r = client.post(
        "/api/products",
        json={"name": "BadPrice", "quantity": "5", "unit": "kg", "selling_price": "-10"},
    )
    check("POST /api/products (negative selling_price -> 422)", r, 422)

    # Invalid payment_method rejected with 422
    r = client.post(
        "/api/sales/confirm",
        json={
            "customer_name": "Ramesh",
            "items": [{"product_id": sugar["id"], "quantity": "1", "unit_price": "45"}],
            "total_amount": "45",
            "payment_method": "bitcoin",
        },
    )
    check("POST /api/sales/confirm (invalid payment_method -> 422)", r, 422)

    # CORS allows localhost:3000 and rejects untrusted origin
    r_cors_ok = client.options(
        "/api/health",
        headers={"Origin": "http://localhost:3000", "Access-Control-Request-Method": "GET"},
    )
    assert r_cors_ok.headers.get("access-control-allow-origin") == "http://localhost:3000"
    r_cors_bad = client.options(
        "/api/health",
        headers={"Origin": "https://untrusted.example", "Access-Control-Request-Method": "GET"},
    )
    assert "access-control-allow-origin" not in r_cors_bad.headers
    print("  OK  CORS origin restriction verified")

    # Customers include real total_orders & total_spent
    r = client.get("/api/customers")
    check("GET /api/customers (enriched stats)", r)
    ramesh = [c for c in r.json() if c["name"] == "Ramesh"][0]
    assert ramesh["total_orders"] >= 1
    assert float(ramesh["total_spent"]) > 0

    # Daily report includes payment_breakdown
    r = client.get("/api/reports/daily")
    check("GET /api/reports/daily (payment_breakdown)", r)
    assert len(r.json()["payment_breakdown"]) >= 1

    print("\n=== Hinglish Phonetic STT Fixes & All 10 Regional Indian Languages ===")
    hinglish_cases = [
        ("Ramesh go to kilo genie beacha total 90 rupaye", "sale", "hing", "Sugar"),
        ("aaj kitni sail hui", "daily_summary", "hing", None),
        ("biscuit ke 3 packet beche", "sale", "hing", "Biscuits"),
        ("20 kilo chaval add kardo", "ADD_STOCK", "hing", "Rice"),
    ]
    for cmd, exp_intent, exp_lang, exp_prod in hinglish_cases:
        r = client.post("/api/voice/parse", json={"transcript": cmd})
        check(f"POST /api/voice/parse ({cmd})", r)
        vr = r.json()
        assert vr["intent"] == exp_intent, f"Cmd '{cmd}' expected {exp_intent}, got {vr}"
        assert vr["reply_language"] == exp_lang, f"Cmd '{cmd}' expected lang {exp_lang}, got {vr['reply_language']}"
        if exp_prod:
            if exp_intent == "ADD_STOCK":
                assert vr["inventory_preview"]["product_name"] == exp_prod, f"Got {vr}"
            else:
                assert vr["items"][0]["product_name"] == exp_prod, f"Got {vr}"

    regional_cases = [
        ("bn", "রামেশকে ২ কেজি চিনি বিক্রি করেছি মোট ৯০ টাকা", "Sugar", 90),
        ("ta", "ரமேஷுக்கு 2 கிலோ சர்க்கரை விற்றேன் மொத்தம் 90 ரூபாய்", "Sugar", 90),
        ("te", "రమేష్‌కు 2 కిలో చక్కెర అమ్మాను మొత్తం 90 రూపాయలు", "Sugar", 90),
        ("mr", "रमेशला २ किलो साखर विकली एकूण ९० रुपये", "Sugar", 90),
        ("gu", "રમેશને ૨ કિલો ખાંડ વેચી કુલ ૯૦ રૂપિયા", "Sugar", 90),
        ("pa", "ਰਮੇਸ਼ ਨੂੰ 2 ਕਿਲੋ ਖੰਡ ਵੇਚੀ ਕੁੱਲ 90 ਰੁਪਏ", "Sugar", 90),
        ("kn", "ರಮೇಶ್‌ಗೆ 2 ಕಿಲೋ ಸಕ್ಕರೆ ಮಾರಿದೆ ಒಟ್ಟು 90 ರೂಪಾಯಿ", "Sugar", 90),
        ("ml", "രമേഷിന് 2 കിലോ പഞ്ചസാര വിറ്റു ആകെ 90 രൂപ", "Sugar", 90),
        ("or", "ରମେଶଙ୍କୁ ୨ କିଲୋ ଚିନି ବିକିଲି ମୋଟ ୯୦ ଟଙ୍କା", "Sugar", 90),
        ("bho", "रमेश के 2 किलो चीनी बेचनी कुल 90 रुपिया", "Sugar", 90),
    ]
    for code, cmd, exp_prod, exp_total in regional_cases:
        r = client.post("/api/voice/parse", json={"transcript": cmd})
        check(f"POST /api/voice/parse (regional '{code}')", r)
        vr = r.json()
        assert vr["detected_language"] == code, f"[{code}] detected={vr['detected_language']}"
        assert vr["reply_language"] == code, f"[{code}] reply={vr['reply_language']}"
        assert vr["intent"] == "sale", f"[{code}] intent={vr['intent']}"
        assert vr["items"] and vr["items"][0]["product_name"] == exp_prod, f"[{code}] items={vr['items']}"
        assert float(vr["total_amount"]) == exp_total, f"[{code}] total={vr['total_amount']}"
        assert vr["needs_confirmation"] is True

    # Verify settings accepts regional language
    r = client.put("/api/settings", json={"preferred_language": "bn", "voice_response_language": "bn"})
    check("PUT /api/settings (regional language 'bn')", r)
    assert r.json()["preferred_language"] == "bn"
    client.put("/api/settings", json={"preferred_language": "en", "voice_response_language": "auto"})

    print("\n=== Self-Hosted Whisper STT (/api/voice/transcribe & /whisper-status) ===")
    from types import SimpleNamespace
    from app.services.whisper_stt import whisper_service

    # Status endpoint always responds cleanly
    r_st = client.get("/api/voice/whisper-status")
    check("GET /api/voice/whisper-status", r_st)
    assert r_st.json()["model_size"] == "small"
    assert r_st.json()["compute_type"] == "int8"

    class _FakeWhisperModel:
        def __init__(self):
            self.calls = []

        def transcribe(self, path, language=None, **kwargs):
            with open(path, "rb") as fh:
                payload = fh.read().decode("utf-8", errors="ignore")
            self.calls.append((language, payload))
            if "SILENCE_UNCLEAR" in payload:
                return ([SimpleNamespace(text="", no_speech_prob=0.95)], SimpleNamespace(language="en", language_probability=0.51, duration=1.2))
            if "URDU_MISDETECT_CMD" in payload and language is None:
                return ([SimpleNamespace(text="رمیش کو 2 کلو چینی", no_speech_prob=0.05)], SimpleNamespace(language="ur", language_probability=0.72, duration=2.0))
            if "URDU_MISDETECT_CMD" in payload and language == "hi":
                return ([SimpleNamespace(text="रमेश को 2 किलो चीनी बेचा कुल 90 रुपये", no_speech_prob=0.04)], SimpleNamespace(language="hi", language_probability=0.95, duration=2.0))
            if "HINDI_CMD" in payload:
                return ([SimpleNamespace(text="रमेश को 2 किलो चीनी बेचा कुल 90 रुपये", no_speech_prob=0.05)], SimpleNamespace(language="hi", language_probability=0.97, duration=2.4))
            if "HINGLISH_CMD" in payload:
                return ([SimpleNamespace(text="Ramesh ko 2 kilo sugar becha total 90 rupaye", no_speech_prob=0.04)], SimpleNamespace(language="hi", language_probability=0.88, duration=2.7))
            return ([SimpleNamespace(text="Sold 2 kg sugar to Ramesh for 90 rupees", no_speech_prob=0.03)], SimpleNamespace(language="en", language_probability=0.98, duration=2.1))

    fake_model = _FakeWhisperModel()
    whisper_service.set_model_for_testing(fake_model)

    sales_before = len(client.get("/api/sales?filter=all").json())

    # 1. Empty upload -> 400
    r_empty_file = client.post("/api/voice/transcribe", files={"file": ("empty.webm", b"", "audio/webm")})
    check("POST /api/voice/transcribe (empty 0-byte -> 400)", r_empty_file, 400)

    # 2. Unsupported extension -> 415
    r_bad_fmt = client.post("/api/voice/transcribe", files={"file": ("notes.txt", b"not audio" * 20, "text/plain")})
    check("POST /api/voice/transcribe (unsupported format -> 415)", r_bad_fmt, 415)

    # 3. Hindi transcription -> status ok + detected 'hi' -> parse preview (no auto-save!)
    hindi_audio = b"OggS_HINDI_CMD_" + b"x" * 128
    r_hi = client.post("/api/voice/transcribe", files={"file": ("hi.webm", hindi_audio, "audio/webm")})
    check("POST /api/voice/transcribe (Hindi)", r_hi)
    tr_hi = r_hi.json()
    assert tr_hi["status"] == "ok" and tr_hi["detected_language"] == "hi"
    p_hi = client.post("/api/voice/parse", json={"transcript": tr_hi["transcript"]}).json()
    assert p_hi["intent"] == "sale" and p_hi["needs_confirmation"] is True

    # 4. English transcription -> status ok + detected 'en'
    en_audio = b"OggS_EN_CMD_" + b"x" * 128
    r_en = client.post("/api/voice/transcribe", files={"file": ("en.webm", en_audio, "audio/webm")})
    check("POST /api/voice/transcribe (English)", r_en)
    tr_en = r_en.json()
    assert tr_en["status"] == "ok" and tr_en["detected_language"] == "en"
    p_en = client.post("/api/voice/parse", json={"transcript": tr_en["transcript"]}).json()
    assert p_en["intent"] == "sale" and p_en["needs_confirmation"] is True

    # 5. Hinglish transcription -> status ok + detected 'hing'
    hing_audio = b"OggS_HINGLISH_CMD_" + b"x" * 128
    r_hg = client.post("/api/voice/transcribe", files={"file": ("hing.webm", hing_audio, "audio/webm")})
    check("POST /api/voice/transcribe (Hinglish)", r_hg)
    tr_hg = r_hg.json()
    assert tr_hg["status"] == "ok" and tr_hg["detected_language"] == "hing"
    p_hg = client.post("/api/voice/parse", json={"transcript": tr_hg["transcript"]}).json()
    assert p_hg["intent"] == "sale" and p_hg["needs_confirmation"] is True

    # 6. Unclear / silence -> status 'empty'
    sil_audio = b"OggS_SILENCE_UNCLEAR_" + b"x" * 128
    r_sil = client.post("/api/voice/transcribe", files={"file": ("silence.webm", sil_audio, "audio/webm")})
    check("POST /api/voice/transcribe (unclear/silence -> empty)", r_sil)
    assert r_sil.json()["status"] == "empty" and r_sil.json()["transcript"] == ""

    # Confirm auto-detect passed language=None to Whisper for all 4 transcriptions
    assert all(call_lang is None for call_lang, _ in fake_model.calls), f"Unexpected language locks: {fake_model.calls}"

    # 7. Urdu/Arabic script misdetection auto-recovery -> falls back once to 'hi'
    ur_audio = b"OggS_URDU_MISDETECT_CMD_" + b"x" * 128
    r_ur = client.post("/api/voice/transcribe", files={"file": ("ur.webm", ur_audio, "audio/webm")})
    check("POST /api/voice/transcribe (Urdu script recovery -> hi)", r_ur)
    assert r_ur.json()["detected_language"] == "hi"
    assert "रमेश" in r_ur.json()["transcript"]

    # Confirm zero sales were auto-saved during transcription or parsing
    sales_after = len(client.get("/api/sales?filter=all").json())
    assert sales_after == sales_before, f"Sales changed unexpectedly from {sales_before} to {sales_after}"
    whisper_service.set_model_for_testing(None)

print("\n=== Fresh DB Exact 50 kg -> 70 kg Sugar Stock-In Test ===")
engine.dispose()
if os.path.exists("data/dukaansaathi.db"):
    os.remove("data/dukaansaathi.db")

with TestClient(app) as client2:
    products2 = client2.get("/api/products").json()
    sugar2 = [p for p in products2 if p["name"] == "Sugar"][0]
    assert float(sugar2["quantity"]) == 50
    r = client2.post(
        "/api/inventory/stock-in/confirm",
        json={"product_id": sugar2["id"], "quantity": "20", "idempotency_key": "fresh-50-to-70"},
    )
    check("POST /api/inventory/stock-in/confirm (50 kg -> 70 kg)", r, 201)
    assert float(r.json()["product"]["quantity"]) == 70
    assert r.json()["movement"]["transaction_type"] == "STOCK_IN"
engine.dispose()

print("\n" + "=" * 50)
if errors:
    print(f"FAILURES ({len(errors)}):")
    for e in errors:
        print(f"  {e}")
    sys.exit(1)
else:
    print("ALL TESTS PASSED!")
