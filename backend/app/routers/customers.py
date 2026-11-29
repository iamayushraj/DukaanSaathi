from decimal import Decimal
from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Customer, Sale
from app.schemas import CustomerOut

router = APIRouter(prefix="/api/customers", tags=["customers"])


@router.get("", response_model=list[CustomerOut])
def list_customers(db: Session = Depends(get_db)):
    rows = (
        db.query(
            Customer,
            func.count(Sale.id).label("total_orders"),
            func.coalesce(func.sum(Sale.total_amount), 0).label("total_spent"),
            func.max(Sale.created_at).label("last_purchase_at"),
        )
        .outerjoin(Sale, (Sale.customer_id == Customer.id) & (Sale.status == "completed"))
        .group_by(Customer.id)
        .order_by(Customer.name)
        .all()
    )
    result = []
    for customer, total_orders, total_spent, last_purchase_at in rows:
        result.append(CustomerOut(
            id=customer.id,
            name=customer.name,
            phone_number=customer.phone_number,
            created_at=customer.created_at,
            total_orders=int(total_orders or 0),
            total_spent=Decimal(str(total_spent or 0)),
            last_purchase_at=last_purchase_at,
        ))
    return result
