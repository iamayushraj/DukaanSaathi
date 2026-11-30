import logging
import re
from decimal import Decimal
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query

logger = logging.getLogger(__name__)
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Product, ProductAlias, StockMovement
from app.routers.products import _stock_status
from app.schemas import (
    BatchStockInConfirmRequest,
    CreateProductConfirmRequest,
    ProductOut,
    ProductStockDetailOut,
    StockInConfirmRequest,
    StockInConfirmResponse,
    StockMovementOut,
    VoiceRequest,
    VoiceResponse,
)
from app.services.voice_parser import parse_voice_command_with_alternatives

router = APIRouter(prefix="/api/inventory", tags=["inventory"])


def _product_to_out(product: Product) -> ProductOut:
    out = ProductOut.model_validate(product)
    out.stock_status = _stock_status(product)
    return out


def _movement_to_out(movement: StockMovement, product_name: Optional[str] = None) -> StockMovementOut:
    return StockMovementOut(
        id=movement.id,
        product_id=movement.product_id,
        product_name=product_name if product_name is not None else (movement.product.name if movement.product else None),
        transaction_type=movement.transaction_type,
        quantity=movement.quantity,
        unit=movement.unit,
        purchase_price=movement.purchase_price,
        total_purchase_amount=movement.total_purchase_amount,
        supplier_name=movement.supplier_name,
        reference_type=movement.reference_type,
        reference_id=movement.reference_id,
        created_at=movement.created_at,
    )


@router.post("/parse", response_model=VoiceResponse)
def parse_inventory(payload: VoiceRequest, db: Session = Depends(get_db)):
    """Parse an inventory/voice command preview without modifying the database."""
    return parse_voice_command_with_alternatives(
        payload.transcript,
        db,
        payload.alternatives,
        preferred_language=payload.preferred_language,
        voice_response_language=payload.voice_response_language,
    )


@router.post("/products/parse", response_model=VoiceResponse)
def parse_new_product(payload: VoiceRequest, db: Session = Depends(get_db)):
    """Parse a new product creation preview without modifying the database."""
    return parse_voice_command_with_alternatives(
        payload.transcript,
        db,
        payload.alternatives,
        preferred_language=payload.preferred_language,
        voice_response_language=payload.voice_response_language,
        force_intent="CREATE_PRODUCT",
    )


def _apply_stock_in_item(
    item: StockInConfirmRequest,
    idem_key: Optional[str],
    db: Session,
) -> tuple[Product, StockMovement]:
    """Apply a single stock-in update inside an open transaction without committing."""
    if idem_key:
        existing = (
            db.query(StockMovement)
            .filter(StockMovement.idempotency_key == idem_key)
            .first()
        )
        if existing:
            raise HTTPException(
                status_code=409,
                detail="Stock-in has already been confirmed (duplicate idempotency_key)",
            )

    product = (
        db.query(Product)
        .filter(Product.id == item.product_id)
        .with_for_update()
        .first()
    )
    if not product:
        raise HTTPException(status_code=404, detail=f"Product id {item.product_id} not found")

    product.quantity = Decimal(str(product.quantity)) + item.quantity
    if item.purchase_price is not None:
        product.purchase_price = item.purchase_price

    supplier_clean = item.supplier_name.strip() if item.supplier_name else None
    if supplier_clean == "":
        supplier_clean = None

    movement = StockMovement(
        product_id=product.id,
        transaction_type="STOCK_IN",
        quantity=item.quantity,
        unit=item.unit.strip() if item.unit and item.unit.strip() else product.unit,
        purchase_price=item.purchase_price,
        total_purchase_amount=item.total_purchase_amount,
        supplier_name=supplier_clean,
        reference_type="VOICE_STOCK_IN",
        reference_id=product.id,
        idempotency_key=idem_key,
    )
    db.add(movement)
    return product, movement


@router.post("/stock-in/confirm", response_model=StockInConfirmResponse, status_code=201)
def confirm_stock_in(payload: StockInConfirmRequest, db: Session = Depends(get_db)):
    """Atomically increase product stock and record a STOCK_IN movement."""
    try:
        product, movement = _apply_stock_in_item(payload, payload.idempotency_key, db)
        db.commit()
        db.refresh(product)
        db.refresh(movement)

        return StockInConfirmResponse(
            product=_product_to_out(product),
            movement=_movement_to_out(movement, product_name=product.name),
        )
    except HTTPException:
        db.rollback()
        raise
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Stock-in has already been confirmed (duplicate idempotency_key)",
        )
    except Exception:
        db.rollback()
        logger.exception("Unexpected error confirming stock-in")
        raise HTTPException(status_code=500, detail="Unable to complete stock-in transaction")


@router.post("/stock-in/confirm-batch", response_model=list[StockInConfirmResponse], status_code=201)
def confirm_stock_in_batch(payload: BatchStockInConfirmRequest, db: Session = Depends(get_db)):
    """Atomically increase stock and record STOCK_IN movements for multiple products at once."""
    try:
        applied: list[tuple[Product, StockMovement]] = []
        base_key = payload.idempotency_key
        for idx, item in enumerate(payload.items):
            item_key = f"{base_key}:{idx}" if base_key else item.idempotency_key
            applied.append(_apply_stock_in_item(item, item_key, db))

        db.commit()
        results: list[StockInConfirmResponse] = []
        for product, movement in applied:
            db.refresh(product)
            db.refresh(movement)
            results.append(
                StockInConfirmResponse(
                    product=_product_to_out(product),
                    movement=_movement_to_out(movement, product_name=product.name),
                )
            )
        return results
    except HTTPException:
        db.rollback()
        raise
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Stock-in has already been confirmed (duplicate idempotency_key)",
        )
    except Exception:
        db.rollback()
        logger.exception("Unexpected error confirming batch stock-in")
        raise HTTPException(status_code=500, detail="Unable to complete batch stock-in transaction")


@router.post("/products/confirm", response_model=ProductOut, status_code=201)
def confirm_create_product(payload: CreateProductConfirmRequest, db: Session = Depends(get_db)):
    """Atomically create a new product, default lowercase alias, and initial STOCK_IN movement."""
    try:
        if payload.idempotency_key:
            existing_mv = (
                db.query(StockMovement)
                .filter(StockMovement.idempotency_key == payload.idempotency_key)
                .first()
            )
            if existing_mv:
                raise HTTPException(
                    status_code=409,
                    detail="Product creation has already been confirmed (duplicate idempotency_key)",
                )

        name_clean = re.sub(r"\s+", " ", payload.name.strip())
        if not name_clean:
            raise HTTPException(status_code=400, detail="Product name cannot be empty")

        existing_product = (
            db.query(Product)
            .filter(func.lower(Product.name) == name_clean.lower())
            .first()
        )
        if existing_product:
            raise HTTPException(
                status_code=409,
                detail=f"Product '{existing_product.name}' already exists",
            )

        unit_clean = payload.unit.strip()
        if not unit_clean:
            raise HTTPException(status_code=400, detail="Product unit cannot be empty")

        category_clean = payload.category.strip() if payload.category and payload.category.strip() else "General"
        min_stock = payload.minimum_stock if payload.minimum_stock is not None else Decimal("10")

        product = Product(
            name=name_clean,
            category=category_clean,
            quantity=payload.quantity,
            unit=unit_clean,
            selling_price=payload.selling_price,
            purchase_price=payload.purchase_price,
            minimum_stock=min_stock,
        )
        db.add(product)
        db.flush()

        db.add(ProductAlias(product_id=product.id, alias=name_clean.lower()))

        if payload.quantity > 0:
            total_purchase = (
                (payload.purchase_price * payload.quantity).quantize(Decimal("0.01"))
                if payload.purchase_price is not None
                else None
            )
            db.add(StockMovement(
                product_id=product.id,
                transaction_type="STOCK_IN",
                quantity=payload.quantity,
                unit=product.unit,
                purchase_price=payload.purchase_price,
                total_purchase_amount=total_purchase,
                reference_type="PRODUCT_CREATE",
                reference_id=product.id,
                idempotency_key=payload.idempotency_key,
            ))

        db.commit()
        db.refresh(product)
        return _product_to_out(product)
    except HTTPException:
        db.rollback()
        raise
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Product already exists or duplicate idempotency_key",
        )
    except Exception:
        db.rollback()
        logger.exception("Unexpected error creating product")
        raise HTTPException(status_code=500, detail="Unable to complete product creation")


@router.get("/products/{product_id}/stock", response_model=ProductStockDetailOut)
def get_product_stock(product_id: int, db: Session = Depends(get_db)):
    """Return current product stock and its recent stock movements."""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail=f"Product id {product_id} not found")

    movements = (
        db.query(StockMovement)
        .filter(StockMovement.product_id == product_id)
        .order_by(StockMovement.created_at.desc(), StockMovement.id.desc())
        .limit(50)
        .all()
    )
    return ProductStockDetailOut(
        product=_product_to_out(product),
        recent_movements=[_movement_to_out(m, product_name=product.name) for m in movements],
    )


@router.get("/stock-movements", response_model=list[StockMovementOut])
def list_stock_movements(
    limit: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """Return recent stock movements with product names."""
    movements = (
        db.query(StockMovement)
        .options(joinedload(StockMovement.product))
        .order_by(StockMovement.created_at.desc(), StockMovement.id.desc())
        .limit(limit)
        .all()
    )
    return [_movement_to_out(m) for m in movements]
