from decimal import Decimal
import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from typing import Optional

from app.database import get_db
from app.models import Product, Customer, Sale, SaleItem, StockMovement
from app.schemas import SaleOut, SaleItemOut, SaleConfirmRequest
from app.utils import ist_today_start_utc

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/sales", tags=["sales"])


def _sale_to_out(sale: Sale) -> SaleOut:
    items_out = []
    for si in sale.items:
        items_out.append(SaleItemOut(
            id=si.id,
            product_id=si.product_id,
            product_name=si.product.name if si.product else None,
            quantity=si.quantity,
            unit_price=si.unit_price,
            subtotal=si.subtotal,
        ))
    return SaleOut(
        id=sale.id,
        customer_id=sale.customer_id,
        customer_name=sale.customer.name if sale.customer else None,
        total_amount=sale.total_amount,
        payment_method=sale.payment_method,
        status=sale.status,
        created_at=sale.created_at,
        items=items_out,
    )


@router.get("", response_model=list[SaleOut])
def list_sales(filter: Optional[str] = Query("today"), db: Session = Depends(get_db)):
    query = db.query(Sale).options(
        joinedload(Sale.customer),
        joinedload(Sale.items).joinedload(SaleItem.product),
    )
    if filter == "today":
        today_start = ist_today_start_utc()
        query = query.filter(Sale.created_at >= today_start)
    sales = query.order_by(Sale.created_at.desc()).all()
    # deduplicate due to joinedload
    seen = set()
    unique = []
    for s in sales:
        if s.id not in seen:
            seen.add(s.id)
            unique.append(s)
    return [_sale_to_out(s) for s in unique]


@router.get("/{sale_id}", response_model=SaleOut)
def get_sale(sale_id: int, db: Session = Depends(get_db)):
    sale = (
        db.query(Sale)
        .options(
            joinedload(Sale.customer),
            joinedload(Sale.items).joinedload(SaleItem.product),
        )
        .filter(Sale.id == sale_id)
        .first()
    )
    if not sale:
        raise HTTPException(status_code=404, detail="Sale not found")
    return _sale_to_out(sale)


@router.post("/confirm", response_model=SaleOut, status_code=201)
def confirm_sale(payload: SaleConfirmRequest, db: Session = Depends(get_db)):
    """Create a sale in a single DB transaction. Validates stock, deducts inventory."""
    try:
        # Prevent double-confirmation when an idempotency key is provided
        if payload.idempotency_key:
            existing_sale = (
                db.query(Sale)
                .filter(Sale.idempotency_key == payload.idempotency_key)
                .first()
            )
            if existing_sale:
                raise HTTPException(
                    status_code=409,
                    detail="Sale has already been confirmed (duplicate idempotency_key)",
                )

        # Aggregate requested quantities per product_id so duplicate lines can't bypass stock checks
        requested_totals: dict[int, Decimal] = {}
        for item in payload.items:
            requested_totals[item.product_id] = (
                requested_totals.get(item.product_id, Decimal("0")) + item.quantity
            )

        product_map: dict[int, Product] = {}
        for product_id, total_qty in requested_totals.items():
            product = db.query(Product).filter(Product.id == product_id).with_for_update().first()
            if not product:
                raise HTTPException(status_code=404, detail=f"Product id {product_id} not found")
            if product.quantity < total_qty:
                raise HTTPException(
                    status_code=400,
                    detail=f"Insufficient stock for {product.name}: available {product.quantity}, requested {total_qty}",
                )
            product_map[product_id] = product

        # Find or create customer
        customer = None
        if payload.customer_name:
            customer_name = payload.customer_name.strip()
            if customer_name:
                customer = db.query(Customer).filter(Customer.name == customer_name).first()
                if not customer:
                    customer = Customer(name=customer_name)
                    db.add(customer)
                    db.flush()

        # Create sale
        sale = Sale(
            customer_id=customer.id if customer else None,
            total_amount=payload.total_amount,
            payment_method=payload.payment_method,
            status="completed",
            idempotency_key=payload.idempotency_key,
        )
        db.add(sale)
        db.flush()

        # Create sale items, deduct inventory, and record STOCK_OUT movement
        for item in payload.items:
            product = product_map[item.product_id]
            subtotal = item.quantity * item.unit_price
            sale_item = SaleItem(
                sale_id=sale.id,
                product_id=product.id,
                quantity=item.quantity,
                unit_price=item.unit_price,
                subtotal=subtotal,
            )
            db.add(sale_item)
            product.quantity = product.quantity - item.quantity
            if product.quantity < 0:
                raise HTTPException(
                    status_code=400,
                    detail=f"Negative inventory prevented for {product.name}",
                )
            db.add(StockMovement(
                product_id=product.id,
                transaction_type="STOCK_OUT",
                quantity=item.quantity,
                unit=product.unit,
                reference_type="SALE",
                reference_id=sale.id,
            ))

        db.commit()
        db.refresh(sale)

        # Reload with relationships
        sale = (
            db.query(Sale)
            .options(
                joinedload(Sale.customer),
                joinedload(Sale.items).joinedload(SaleItem.product),
            )
            .filter(Sale.id == sale.id)
            .first()
        )
        return _sale_to_out(sale)

    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        logger.exception("Unexpected error confirming sale")
        raise HTTPException(status_code=500, detail="Unable to complete sale transaction")
