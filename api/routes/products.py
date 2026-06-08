"""
Arinna ERP API - Ürün & Stok endpoint'leri

GET  /api/v1/products              → tüm ürünler + stok durumu
GET  /api/v1/products/{id}         → tek ürün detayı
GET  /api/v1/stock/check/{sku}     → tek SKU stok sorgulama
GET  /api/v1/stock                 → tüm SKU stok durumu
GET  /api/v1/prices                → tüm fiyatlar
"""
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import joinedload

from api.auth import require_api_key
from api.schemas import ProductOut, VariantOut, StockCheckOut, PriceOut
from core.database import get_session
from core.models import Product, Variant, Category
from services.product_service import ProductService
from services.stock_service import StockService

router = APIRouter()


def _variant_to_out(v: Variant) -> VariantOut:
    return VariantOut(
        sku=v.sku,
        size=v.size or "",
        color=v.color or "",
        sale_price=v.sale_price,
        stock=v.current_stock,
        available=v.current_stock > 0
    )


def _product_to_out(p: Product) -> ProductOut:
    return ProductOut(
        id=p.id,
        name=p.name,
        category=p.category.name if p.category else None,
        season=p.season,
        variants=[_variant_to_out(v) for v in p.variants if v.is_active]
    )


@router.get(
    "/products",
    response_model=List[ProductOut],
    summary="Tüm ürünleri stok ve fiyat bilgisiyle getir",
    dependencies=[Depends(require_api_key)]
)
def get_all_products():
    """
    Sitenizin ürün sayfası için kullanın.
    Her ürünün varyantlarını (beden, stok, fiyat) döner.
    """
    session = get_session()
    try:
        products = ProductService.get_all_products(session)
        return [_product_to_out(p) for p in products]
    finally:
        session.close()


@router.get(
    "/products/{product_id}",
    response_model=ProductOut,
    summary="Tek ürün detayı",
    dependencies=[Depends(require_api_key)]
)
def get_product(product_id: int):
    session = get_session()
    try:
        p = ProductService.get_product(session, product_id)
        if not p:
            raise HTTPException(status_code=404, detail="Ürün bulunamadı")
        return _product_to_out(p)
    finally:
        session.close()


@router.get(
    "/stock",
    response_model=List[StockCheckOut],
    summary="Tüm SKU'ların stok durumu",
    dependencies=[Depends(require_api_key)]
)
def get_all_stock():
    """
    Sitenizde anlık stok göstergesi için kullanın.
    Tükenen ürünlerde 'available: false' döner.
    """
    session = get_session()
    try:
        variants = StockService.get_all_stock(session)
        return [
            StockCheckOut(
                sku=v.sku,
                stock=v.current_stock,
                available=v.current_stock > 0,
                low_stock=v.is_low_stock
            )
            for v in variants
        ]
    finally:
        session.close()


@router.get(
    "/stock/check/{sku}",
    response_model=StockCheckOut,
    summary="Tek SKU stok sorgulama",
    dependencies=[Depends(require_api_key)]
)
def check_stock(sku: str):
    """
    Sepete eklemeden önce stok kontrolü için kullanın.
    Örnek: GET /api/v1/stock/check/ARN-BV-TOP-M
    """
    session = get_session()
    try:
        v = ProductService.get_variant_by_sku(session, sku)
        if not v:
            raise HTTPException(status_code=404, detail=f"SKU bulunamadı: {sku}")
        return StockCheckOut(
            sku=v.sku,
            stock=v.current_stock,
            available=v.current_stock > 0,
            low_stock=v.is_low_stock
        )
    finally:
        session.close()


@router.get(
    "/prices",
    response_model=List[PriceOut],
    summary="Tüm SKU fiyatları",
    dependencies=[Depends(require_api_key)]
)
def get_prices():
    """
    Sitede fiyatları senkronize etmek için kullanın.
    ERP'de fiyat güncellediğinizde site bu endpoint'ten çeker.
    """
    session = get_session()
    try:
        variants = StockService.get_all_stock(session)
        return [
            PriceOut(
                sku=v.sku,
                product_name=v.product.name if v.product else "",
                size=v.size or "",
                sale_price=v.sale_price,
                currency="TRY"
            )
            for v in variants
        ]
    finally:
        session.close()
