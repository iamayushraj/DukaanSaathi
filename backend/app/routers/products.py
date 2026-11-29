from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_
from sqlalchemy.orm import Session
from typing import Optional
from app.database import get_db
from app.models import Product, ProductAlias, StockMovement
from app.schemas import ProductCreate, ProductUpdate, ProductOut

router = APIRouter(prefix="/api/products", tags=["products"])


def _stock_status(product: Product) -> str:
    if product.quantity <= 0:
        return "out_of_stock"
    if product.quantity <= product.minimum_stock:
        return "low"
    return "in_stock"


@router.get("", response_model=list[ProductOut])
def list_products(search: Optional[str] = Query(None, max_length=100), db: Session = Depends(get_db)):
    query = db.query(Product)
    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Product.name.ilike(term),
                Product.category.ilike(term),
                Product.aliases.any(ProductAlias.alias.ilike(term)),
            )
        )
    products = query.order_by(Product.name).all()
    result = []
    for p in products:
        out = ProductOut.model_validate(p)
        out.stock_status = _stock_status(p)
        result.append(out)
    return result


@router.post("", response_model=ProductOut, status_code=201)
def create_product(payload: ProductCreate, db: Session = Depends(get_db)):
    name_clean = " ".join(payload.name.strip().split())
    if not name_clean:
        raise HTTPException(status_code=400, detail="Product name cannot be empty")
    existing = db.query(Product).filter(func.lower(Product.name) == name_clean.lower()).first()
    if existing:
        raise HTTPException(status_code=400, detail="Product with this name already exists")

    data = payload.model_dump()
    data["name"] = name_clean
    data["unit"] = payload.unit.strip()
    if not data["unit"]:
        raise HTTPException(status_code=400, detail="Product unit cannot be empty")
    if data.get("category"):
        data["category"] = data["category"].strip()

    product = Product(**data)
    db.add(product)
    db.flush()
    db.add(ProductAlias(product_id=product.id, alias=name_clean.lower()))
    if product.quantity and Decimal(str(product.quantity)) > 0:
        db.add(StockMovement(
            product_id=product.id,
            transaction_type="STOCK_IN",
            quantity=product.quantity,
            unit=product.unit,
            purchase_price=product.purchase_price,
            reference_type="MANUAL",
            reference_id=product.id,
        ))
    db.commit()
    db.refresh(product)
    out = ProductOut.model_validate(product)
    out.stock_status = _stock_status(product)
    return out


@router.put("/{product_id}", response_model=ProductOut)
def update_product(product_id: int, payload: ProductUpdate, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    old_qty = Decimal(str(product.quantity))
    update_data = payload.model_dump(exclude_unset=True)

    if "name" in update_data and update_data["name"] is not None:
        name_clean = " ".join(update_data["name"].strip().split())
        if not name_clean:
            raise HTTPException(status_code=400, detail="Product name cannot be empty")
        dup = (
            db.query(Product)
            .filter(func.lower(Product.name) == name_clean.lower(), Product.id != product_id)
            .first()
        )
        if dup:
            raise HTTPException(status_code=400, detail="Another product with this name already exists")
        update_data["name"] = name_clean

    if "unit" in update_data and update_data["unit"] is not None:
        unit_clean = update_data["unit"].strip()
        if not unit_clean:
            raise HTTPException(status_code=400, detail="Product unit cannot be empty")
        update_data["unit"] = unit_clean

    for key, value in update_data.items():
        setattr(product, key, value)

    new_qty = Decimal(str(product.quantity))
    if new_qty != old_qty:
        delta = abs(new_qty - old_qty)
        db.add(StockMovement(
            product_id=product.id,
            transaction_type="ADJUSTMENT",
            quantity=delta,
            unit=product.unit,
            reference_type="MANUAL",
            reference_id=product.id,
        ))

    db.commit()
    db.refresh(product)
    out = ProductOut.model_validate(product)
    out.stock_status = _stock_status(product)
    return out
