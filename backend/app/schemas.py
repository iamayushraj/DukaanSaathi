from __future__ import annotations
from datetime import datetime
from decimal import Decimal
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


# ---------- Product ----------
class ProductCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    category: Optional[str] = Field(default=None, max_length=80)
    quantity: Decimal = Field(default=Decimal("0"), ge=0)
    unit: str = Field(..., min_length=1, max_length=40)
    selling_price: Decimal = Field(..., ge=0)
    purchase_price: Optional[Decimal] = Field(default=None, ge=0)
    minimum_stock: Decimal = Field(default=Decimal("10"), ge=0)


class ProductUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    category: Optional[str] = Field(default=None, max_length=80)
    quantity: Optional[Decimal] = Field(default=None, ge=0)
    unit: Optional[str] = Field(default=None, min_length=1, max_length=40)
    selling_price: Optional[Decimal] = Field(default=None, ge=0)
    purchase_price: Optional[Decimal] = Field(default=None, ge=0)
    minimum_stock: Optional[Decimal] = Field(default=None, ge=0)


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    category: Optional[str] = None
    quantity: Decimal
    unit: str
    selling_price: Decimal
    purchase_price: Optional[Decimal] = None
    minimum_stock: Decimal
    stock_status: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


# ---------- Customer ----------
class CustomerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    phone_number: Optional[str] = None
    created_at: Optional[datetime] = None
    total_orders: int = 0
    total_spent: Decimal = Decimal("0")
    last_purchase_at: Optional[datetime] = None


# ---------- Sale ----------
class SaleItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    product_name: Optional[str] = None
    quantity: Decimal
    unit_price: Decimal
    subtotal: Decimal


class SaleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_id: Optional[int] = None
    customer_name: Optional[str] = None
    total_amount: Decimal
    payment_method: str
    status: str
    created_at: Optional[datetime] = None
    items: List[SaleItemOut] = []


# ---------- Voice ----------
class VoiceRequest(BaseModel):
    transcript: str = Field(..., min_length=1, max_length=1000)
    alternatives: Optional[List[str]] = Field(default=None, max_length=10)
    preferred_language: Optional[str] = Field(default=None, max_length=20)
    voice_response_language: Optional[str] = Field(default=None, max_length=20)


class VoiceItemOut(BaseModel):
    product_name: str
    product_id: Optional[int] = None
    quantity: Decimal
    unit: str
    available_stock: Optional[Decimal] = None
    unit_price: Optional[Decimal] = None


class VoiceResponse(BaseModel):
    intent: str
    customer_name: Optional[str] = None
    items: List[VoiceItemOut] = []
    total_amount: Optional[Decimal] = None
    payment_method: str = "cash"
    missing_fields: List[str] = []
    warnings: List[str] = []
    message: str = ""
    tts_message: Optional[str] = None
    detected_language: str = "en"
    reply_language: str = "en"
    price_auto_calculated: bool = False
    needs_confirmation: bool = False
    product: Optional[dict] = None
    today_sales: Optional[Decimal] = None
    transaction_count: Optional[int] = None
    inventory_preview: Optional[dict] = None
    new_product_preview: Optional[dict] = None


class VoiceTranscribeResponse(BaseModel):
    status: str  # "ok" | "empty" | "error"
    transcript: str = ""
    detected_language: Optional[str] = None
    raw_whisper_language: Optional[str] = None
    language_probability: Optional[float] = None
    duration_seconds: Optional[float] = None
    model: str = "small"
    error: Optional[str] = None


class WhisperStatusResponse(BaseModel):
    status: str
    available: bool
    model_size: str
    device: str
    compute_type: str
    cache_dir: str
    error: Optional[str] = None


# ---------- Sale Confirm ----------
class ConfirmItemIn(BaseModel):
    product_id: int
    quantity: Decimal = Field(..., gt=0)
    unit_price: Decimal = Field(..., ge=0)


class SaleConfirmRequest(BaseModel):
    customer_name: Optional[str] = Field(default=None, max_length=120)
    items: List[ConfirmItemIn] = Field(..., min_length=1, max_length=100)
    total_amount: Decimal = Field(..., ge=0)
    payment_method: str = Field(default="cash", pattern=r"^(cash|upi|card|credit|online)$")
    idempotency_key: Optional[str] = Field(default=None, max_length=128)


# ---------- Dashboard ----------
class DashboardTransaction(BaseModel):
    id: int
    customer_name: Optional[str] = None
    products: str
    amount: Decimal
    payment_method: str
    date: Optional[datetime] = None


class LowStockItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    quantity: Decimal
    unit: str
    minimum_stock: Decimal


class DashboardResponse(BaseModel):
    today_sales: Decimal
    total_transactions: int
    total_products: int
    low_stock_products: int
    estimated_profit: Decimal
    recent_transactions: List[DashboardTransaction] = []
    low_stock_items: List[LowStockItem] = []


# ---------- Reports ----------
class ProductSoldItem(BaseModel):
    product_name: str
    quantity_sold: Decimal
    unit: str


class PaymentBreakdownItem(BaseModel):
    payment_method: str
    count: int
    total_amount: Decimal


class DailyReportResponse(BaseModel):
    today_sales: Decimal
    transaction_count: int
    products_sold: List[ProductSoldItem] = []
    estimated_gross_profit: Decimal
    payment_breakdown: List[PaymentBreakdownItem] = []


# ---------- Settings ----------
class SettingsOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    preferred_language: str
    voice_response_language: str = "auto"
    onboarding_completed: bool
    updated_at: Optional[datetime] = None


class SettingsUpdate(BaseModel):
    preferred_language: Optional[str] = None
    voice_response_language: Optional[str] = None
    onboarding_completed: Optional[bool] = None


# ---------- Inventory & Stock Movements ----------
class StockInConfirmRequest(BaseModel):
    product_id: int
    quantity: Decimal = Field(..., gt=0)
    unit: Optional[str] = None
    purchase_price: Optional[Decimal] = Field(default=None, ge=0)
    total_purchase_amount: Optional[Decimal] = Field(default=None, ge=0)
    supplier_name: Optional[str] = None
    idempotency_key: Optional[str] = None


class BatchStockInConfirmRequest(BaseModel):
    items: List[StockInConfirmRequest] = Field(..., min_length=1, max_length=100)
    idempotency_key: Optional[str] = None


class CreateProductConfirmRequest(BaseModel):
    name: str = Field(..., min_length=1)
    category: Optional[str] = "General"
    quantity: Decimal = Field(..., ge=0)
    unit: str = Field(..., min_length=1)
    selling_price: Decimal = Field(..., ge=0)
    purchase_price: Optional[Decimal] = Field(default=None, ge=0)
    minimum_stock: Optional[Decimal] = Field(default=Decimal("10"), ge=0)
    idempotency_key: Optional[str] = None


class StockMovementOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    product_name: Optional[str] = None
    transaction_type: str
    quantity: Decimal
    unit: str
    purchase_price: Optional[Decimal] = None
    total_purchase_amount: Optional[Decimal] = None
    supplier_name: Optional[str] = None
    reference_type: Optional[str] = None
    reference_id: Optional[int] = None
    created_at: Optional[datetime] = None


class StockInConfirmResponse(BaseModel):
    product: ProductOut
    movement: StockMovementOut


class ProductStockDetailOut(BaseModel):
    product: ProductOut
    recent_movements: List[StockMovementOut] = []
