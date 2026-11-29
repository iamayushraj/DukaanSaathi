from decimal import Decimal
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models import Product, Sale, SaleItem
from app.schemas import DailyReportResponse, PaymentBreakdownItem, ProductSoldItem
from app.utils import ist_today_start_utc

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("/daily", response_model=DailyReportResponse)
def daily_report(db: Session = Depends(get_db)):
    today_start = ist_today_start_utc()

    # Today's total sales
    today_sales = (
        db.query(func.coalesce(func.sum(Sale.total_amount), 0))
        .filter(Sale.created_at >= today_start, Sale.status == "completed")
        .scalar()
    )

    # Transaction count
    transaction_count = (
        db.query(func.count(Sale.id))
        .filter(Sale.created_at >= today_start, Sale.status == "completed")
        .scalar()
    )

    # Products sold today (grouped) and estimated gross profit from actual sale item unit_price
    sold_rows = (
        db.query(
            Product.name,
            Product.unit,
            func.sum(SaleItem.quantity).label("qty_sold"),
            func.sum(
                (SaleItem.unit_price - Product.purchase_price) * SaleItem.quantity
            ).label("est_profit"),
            Product.purchase_price,
        )
        .join(SaleItem, SaleItem.product_id == Product.id)
        .join(Sale, SaleItem.sale_id == Sale.id)
        .filter(Sale.created_at >= today_start, Sale.status == "completed")
        .group_by(Product.id)
        .order_by(func.sum(SaleItem.quantity).desc())
        .all()
    )

    products_sold = []
    estimated_gross_profit = Decimal("0")
    for row in sold_rows:
        products_sold.append(ProductSoldItem(
            product_name=row.name,
            quantity_sold=row.qty_sold,
            unit=row.unit,
        ))
        if row.purchase_price is not None and row.est_profit is not None:
            estimated_gross_profit += Decimal(str(row.est_profit))

    # Payment method breakdown for today
    pay_rows = (
        db.query(
            Sale.payment_method,
            func.count(Sale.id).label("tx_count"),
            func.coalesce(func.sum(Sale.total_amount), 0).label("total_amt"),
        )
        .filter(Sale.created_at >= today_start, Sale.status == "completed")
        .group_by(Sale.payment_method)
        .order_by(func.sum(Sale.total_amount).desc())
        .all()
    )
    payment_breakdown = [
        PaymentBreakdownItem(
            payment_method=row.payment_method or "cash",
            count=int(row.tx_count),
            total_amount=Decimal(str(row.total_amt)),
        )
        for row in pay_rows
    ]

    return DailyReportResponse(
        today_sales=Decimal(str(today_sales)),
        transaction_count=transaction_count,
        products_sold=products_sold,
        estimated_gross_profit=estimated_gross_profit.quantize(Decimal("0.01")),
        payment_breakdown=payment_breakdown,
    )
