"""
Arinna ERP API - Pydantic Şemaları
Website ile API arasındaki veri kontratı
"""
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


# ---------- Ürün & Stok ----------

class VariantOut(BaseModel):
    sku: str
    size: str
    color: Optional[str] = ""
    sale_price: float
    stock: int
    available: bool          # stock > 0

    class Config:
        from_attributes = True


class ProductOut(BaseModel):
    id: int
    name: str
    category: Optional[str] = None
    season: Optional[str] = None
    variants: List[VariantOut]

    class Config:
        from_attributes = True


class StockCheckOut(BaseModel):
    sku: str
    stock: int
    available: bool
    low_stock: bool


class PriceOut(BaseModel):
    sku: str
    product_name: str
    size: str
    sale_price: float
    currency: str = "TRY"


# ---------- Sipariş ----------

class OrderItemIn(BaseModel):
    sku: str = Field(..., description="Varyant SKU kodu")
    quantity: int = Field(..., ge=1, description="Sipariş miktarı")
    unit_price: float = Field(..., ge=0, description="Satış fiyatı (KDV dahil)")


class OrderIn(BaseModel):
    items: List[OrderItemIn] = Field(..., min_length=1)
    customer_name: Optional[str] = None
    customer_email: Optional[str] = None
    customer_phone: Optional[str] = None
    channel: str = Field(default="WEB", pattern="^(WEB|STORE|WHOLESALE|OTHER)$")
    notes: Optional[str] = None
    external_order_id: Optional[str] = Field(None, description="Sitenin kendi sipariş numarası")


class OrderItemOut(BaseModel):
    sku: str
    product_name: str
    size: str
    quantity: int
    unit_price: float
    subtotal: float


class OrderOut(BaseModel):
    order_id: int
    external_order_id: Optional[str] = None
    status: str
    channel: str
    customer_name: Optional[str] = None
    customer_email: Optional[str] = None
    items: List[OrderItemOut]
    total_amount: float
    created_at: datetime


class OrderListOut(BaseModel):
    order_id: int
    status: str
    channel: str
    customer_name: Optional[str]
    total_amount: float
    total_items: int
    created_at: datetime


# ---------- Genel ----------

class ErrorOut(BaseModel):
    error: str
    detail: Optional[str] = None


class SuccessOut(BaseModel):
    success: bool
    message: str
