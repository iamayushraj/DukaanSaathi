from decimal import Decimal
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func

from app.database import get_db
from app.models import Product, Sale, SaleItem
from app.schemas import DashboardResponse, DashboardTransaction, LowStockItem
from app.utils import ist_today_start_utc

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("", response_model=DashboardResponse)
def get_dashboard(db: Session = Depends(get_db)):
    today_start = ist_today_start_utc()

    # Today's sales sum
    today_sales = (
        db.query(func.coalesce(func.sum(Sale.total_amount), 0))
        .filter(Sale.created_at >= today_start, Sale.status == "completed")
        .scalar()
    )

    # Today's transaction count
    total_transactions = (
        db.query(func.count(Sale.id))
        .filter(Sale.created_at >= today_start, Sale.status == "completed")
        .scalar()
    )

    # Total products
    total_products = db.query(func.count(Product.id)).scalar()

    # Low stock products
    low_stock_products = (
        db.query(func.count(Product.id))
        .filter(Product.quantity <= Product.minimum_stock)
        .scalar()
    )

    # Estimated profit today using actual transaction selling price (si.unit_price)
    today_sale_items = (
        db.query(SaleItem)
        .join(Sale)
        .join(Product, SaleItem.product_id == Product.id)
        .filter(Sale.created_at >= today_start, Sale.status == "completed")
        .all()
    )
    estimated_profit = Decimal("0")
    for si in today_sale_items:
        product = si.product
        if product and product.purchase_price is not None:
            profit = (si.unit_price - product.purchase_price) * si.quantity
            estimated_profit += profit

    # Recent transactions (last 10)
    recent_sales = (
        db.query(Sale)
        .options(
            joinedload(Sale.customer),
            joinedload(Sale.items).joinedload(SaleItem.product),
        )
        .filter(Sale.status == "completed")
        .order_by(Sale.created_at.desc())
        .limit(10)
        .all()
    )
    seen = set()
    unique_sales = []
    for s in recent_sales:
        if s.id not in seen:
            seen.add(s.id)
            unique_sales.append(s)

    recent_transactions = []
    for sale in unique_sales:
        product_names = ", ".join(
            [si.product.name for si in sale.items if si.product]
        )
        recent_transactions.append(DashboardTransaction(
            id=sale.id,
            customer_name=sale.customer.name if sale.customer else None,
            products=product_names,
            amount=sale.total_amount,
            payment_method=sale.payment_method,
            date=sale.created_at,
        ))

    low_stock_query = (
        db.query(Product)
        .filter(Product.quantity <= Product.minimum_stock)
        .order_by(Product.quantity.asc())
        .all()
    )
    low_stock_items = [LowStockItem.model_validate(p) for p in low_stock_query]

    return DashboardResponse(
        today_sales=Decimal(str(today_sales)),
        total_transactions=total_transactions,
        total_products=total_products,
        low_stock_products=low_stock_products,
        estimated_profit=estimated_profit,
        recent_transactions=recent_transactions,
        low_stock_items=low_stock_items,
    )
