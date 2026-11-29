from decimal import Decimal
from app.database import SessionLocal
from app.models import Product, ProductAlias, Customer, UserSetting
from app.services.product_matcher import get_flattened_aliases


PRODUCTS = [
    {"name": "Sugar", "category": "Grocery", "quantity": Decimal("50"), "unit": "kg", "selling_price": Decimal("45"), "purchase_price": Decimal("38"), "minimum_stock": Decimal("10")},
    {"name": "Rice", "category": "Grocery", "quantity": Decimal("100"), "unit": "kg", "selling_price": Decimal("60"), "purchase_price": Decimal("50"), "minimum_stock": Decimal("15")},
    {"name": "Wheat Flour", "category": "Grocery", "quantity": Decimal("40"), "unit": "kg", "selling_price": Decimal("35"), "purchase_price": Decimal("28"), "minimum_stock": Decimal("10")},
    {"name": "Cooking Oil", "category": "Grocery", "quantity": Decimal("30"), "unit": "litre", "selling_price": Decimal("120"), "purchase_price": Decimal("100"), "minimum_stock": Decimal("5")},
    {"name": "Biscuits", "category": "Snacks", "quantity": Decimal("80"), "unit": "packets", "selling_price": Decimal("10"), "purchase_price": Decimal("7"), "minimum_stock": Decimal("20")},
    {"name": "Milk", "category": "Dairy", "quantity": Decimal("25"), "unit": "litre", "selling_price": Decimal("60"), "purchase_price": Decimal("50"), "minimum_stock": Decimal("10")},
    {"name": "Tea", "category": "Beverages", "quantity": Decimal("20"), "unit": "kg", "selling_price": Decimal("200"), "purchase_price": Decimal("160"), "minimum_stock": Decimal("5")},
    {"name": "Salt", "category": "Grocery", "quantity": Decimal("35"), "unit": "kg", "selling_price": Decimal("20"), "purchase_price": Decimal("15"), "minimum_stock": Decimal("10")},
    {"name": "Dal", "category": "Grocery", "quantity": Decimal("45"), "unit": "kg", "selling_price": Decimal("90"), "purchase_price": Decimal("75"), "minimum_stock": Decimal("10")},
    {"name": "Soap", "category": "Personal Care", "quantity": Decimal("60"), "unit": "pieces", "selling_price": Decimal("35"), "purchase_price": Decimal("25"), "minimum_stock": Decimal("15")},
    {"name": "Turmeric Powder", "category": "Grocery", "quantity": Decimal("18"), "unit": "kg", "selling_price": Decimal("180"), "purchase_price": Decimal("145"), "minimum_stock": Decimal("5")},
    {"name": "Chilli Powder", "category": "Grocery", "quantity": Decimal("14"), "unit": "kg", "selling_price": Decimal("220"), "purchase_price": Decimal("180"), "minimum_stock": Decimal("5")},
    {"name": "Cumin Seeds", "category": "Grocery", "quantity": Decimal("12"), "unit": "kg", "selling_price": Decimal("320"), "purchase_price": Decimal("270"), "minimum_stock": Decimal("4")},
    {"name": "Ghee", "category": "Dairy", "quantity": Decimal("8"), "unit": "litre", "selling_price": Decimal("580"), "purchase_price": Decimal("510"), "minimum_stock": Decimal("10")},
    {"name": "Butter", "category": "Dairy", "quantity": Decimal("15"), "unit": "packets", "selling_price": Decimal("56"), "purchase_price": Decimal("48"), "minimum_stock": Decimal("8")},
    {"name": "Namkeen", "category": "Snacks", "quantity": Decimal("55"), "unit": "packets", "selling_price": Decimal("20"), "purchase_price": Decimal("15"), "minimum_stock": Decimal("15")},
    {"name": "Potato Chips", "category": "Snacks", "quantity": Decimal("50"), "unit": "packets", "selling_price": Decimal("20"), "purchase_price": Decimal("15"), "minimum_stock": Decimal("15")},
    {"name": "Coffee", "category": "Beverages", "quantity": Decimal("22"), "unit": "packets", "selling_price": Decimal("120"), "purchase_price": Decimal("98"), "minimum_stock": Decimal("8")},
    {"name": "Cold Drink", "category": "Beverages", "quantity": Decimal("40"), "unit": "pieces", "selling_price": Decimal("40"), "purchase_price": Decimal("32"), "minimum_stock": Decimal("12")},
    {"name": "Hair Oil", "category": "Personal Care", "quantity": Decimal("24"), "unit": "pieces", "selling_price": Decimal("90"), "purchase_price": Decimal("72"), "minimum_stock": Decimal("8")},
    {"name": "Shampoo", "category": "Personal Care", "quantity": Decimal("6"), "unit": "pieces", "selling_price": Decimal("165"), "purchase_price": Decimal("135"), "minimum_stock": Decimal("10")},
    {"name": "Detergent Powder", "category": "Household", "quantity": Decimal("28"), "unit": "kg", "selling_price": Decimal("95"), "purchase_price": Decimal("78"), "minimum_stock": Decimal("8")},
    {"name": "Dishwash Bar", "category": "Household", "quantity": Decimal("45"), "unit": "pieces", "selling_price": Decimal("20"), "purchase_price": Decimal("15"), "minimum_stock": Decimal("12")},
    {"name": "Notebook", "category": "Stationery", "quantity": Decimal("36"), "unit": "pieces", "selling_price": Decimal("45"), "purchase_price": Decimal("34"), "minimum_stock": Decimal("10")},
    {"name": "Pen", "category": "Stationery", "quantity": Decimal("90"), "unit": "pieces", "selling_price": Decimal("10"), "purchase_price": Decimal("7"), "minimum_stock": Decimal("25")},
]

ALIASES = get_flattened_aliases()

CUSTOMERS = ["Ramesh", "Suresh", "Amit", "Priya", "Sita"]


def seed_database():
    """Idempotently seed default products, multilingual aliases, customers, and settings."""
    db = SessionLocal()
    try:
        # 1. Ensure default products exist by name (adds new defaults without altering existing stock)
        existing_products = {p.name: p for p in db.query(Product).all()}
        added_new = False
        for p_data in PRODUCTS:
            if p_data["name"] not in existing_products:
                product = Product(**p_data)
                db.add(product)
                existing_products[p_data["name"]] = product
                added_new = True
        if added_new:
            db.flush()

        # 2. Idempotently ensure multilingual ProductAlias rows exist even if products were seeded earlier
        existing_aliases = {
            (a.product_id, a.alias.lower())
            for a in db.query(ProductAlias).all()
        }
        for product_name, alias_list in ALIASES.items():
            product = existing_products.get(product_name)
            if not product:
                continue
            for alias in alias_list:
                norm_alias = alias.strip().lower()
                if norm_alias and (product.id, norm_alias) not in existing_aliases:
                    db.add(ProductAlias(product_id=product.id, alias=norm_alias))
                    existing_aliases.add((product.id, norm_alias))

        # 3. Seed default customers if none exist yet
        if not db.query(Customer).first():
            for name in CUSTOMERS:
                db.add(Customer(name=name))

        # 4. Ensure default UserSetting exists
        if not db.query(UserSetting).first():
            db.add(UserSetting(preferred_language="en", voice_response_language="auto", onboarding_completed=False))

        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
