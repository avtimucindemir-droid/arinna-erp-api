"""
Arinna ERP API - Sipariş endpoint'leri

POST /api/v1/orders          → yeni sipariş oluştur (stok otomatik düşer)
GET  /api/v1/orders          → sipariş listesi
GET  /api/v1/orders/{id}     → sipariş detayı
POST /api/v1/orders/{id}/cancel → sipariş iptal (stok geri yüklenir)
"""
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query

from api.auth import require_api_key
from api.schemas import OrderIn, OrderOut, OrderListOut, OrderItemOut
from core.database import get_session
from core.models import Variant, Sale, SaleItem, Customer
from services.product_service import ProductService
from services.sales_service import SalesService
from services.stock_service import StockService

router = APIRouter()


def _sale_to_detail(sale: Sale, external_id: str = None) -> OrderOut:
    items_out = []
    for item in sale.items:
        v = item.variant
        items_out.append(OrderItemOut(
            sku=v.sku if v else "—",
            product_name=v.product.name if (v and v.product) else "—",
            size=v.size or "" if v else "",
            quantity=item.quantity,
            unit_price=item.unit_price,
            subtotal=item.subtotal
        ))

    cname = sale.customer.name if sale.customer else None
    cemail = sale.customer.email if sale.customer else None

    return OrderOut(
        order_id=sale.id,
        external_order_id=external_id,
        status=sale.status,
        channel=sale.channel,
        customer_name=cname,
        customer_email=cemail,
        items=items_out,
        total_amount=sale.total_amount,
        created_at=sale.sale_date or datetime.utcnow()
    )


@router.post(
    "/orders",
    response_model=OrderOut,
    status_code=201,
    summary="Yeni sipariş oluştur",
    dependencies=[Depends(require_api_key)]
)
def create_order(order: OrderIn):
    """
    Siteden gelen siparişi ERP'ye kaydeder ve stoktan otomatik düşer.

    - Stok yetersizse 409 hatası döner
    - Her SKU için ayrı stok kontrolü yapılır
    - Sipariş kaydedilir, ERP'nin Satışlar ekranında görünür
    """
    session = get_session()
    try:
        # SKU → variant_id çevir + stok kontrolü
        items_for_service = []
        stock_errors = []

        for order_item in order.items:
            v = ProductService.get_variant_by_sku(session, order_item.sku)
            if not v:
                raise HTTPException(
                    status_code=404,
                    detail=f"SKU bulunamadı: {order_item.sku}"
                )
            if v.current_stock < order_item.quantity:
                stock_errors.append(
                    f"{order_item.sku}: istenen {order_item.quantity}, mevcut {v.current_stock}"
                )
            items_for_service.append({
                "variant_id": v.id,
                "quantity": order_item.quantity,
                "unit_price": order_item.unit_price
            })

        if stock_errors:
            raise HTTPException(
                status_code=409,
                detail=f"Yetersiz stok: {'; '.join(stock_errors)}"
            )

        # Müşteri oluştur (email varsa benzersiz tut)
        customer_id = None
        if order.customer_name or order.customer_email:
            # Aynı email'li müşteri var mı?
            existing = None
            if order.customer_email:
                existing = session.query(Customer).filter(
                    Customer.email == order.customer_email
                ).first()

            if existing:
                customer_id = existing.id
            else:
                customer = SalesService.create_customer(
                    session,
                    name=order.customer_name or order.customer_email or "Web Müşterisi",
                    email=order.customer_email or "",
                    phone=order.customer_phone or "",
                    notes=f"Web siparişi - harici ID: {order.external_order_id or '—'}"
                )
                customer_id = customer.id

        # Notu harici sipariş ID'si ile zenginleştir
        notes = order.notes or ""
        if order.external_order_id:
            notes = f"[WEB #{order.external_order_id}] {notes}".strip()

        # Satış oluştur (servis stoktan otomatik düşer)
        sale = SalesService.create_sale(
            session,
            items=items_for_service,
            customer_id=customer_id,
            channel=order.channel,
            notes=notes
        )
        session.commit()

        # Detayları döndürmek için yeniden yükle
        sale = SalesService.get_sale(session, sale.id)
        return _sale_to_detail(sale, order.external_order_id)

    except HTTPException:
        session.rollback()
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        session.close()


@router.get(
    "/orders",
    response_model=List[OrderListOut],
    summary="Sipariş listesi",
    dependencies=[Depends(require_api_key)]
)
def list_orders(
    limit: int = Query(default=50, le=200),
    channel: Optional[str] = Query(default=None)
):
    session = get_session()
    try:
        sales = SalesService.get_all_sales(session, limit=limit)
        result = []
        for s in sales:
            if channel and s.channel != channel:
                continue
            result.append(OrderListOut(
                order_id=s.id,
                status=s.status,
                channel=s.channel,
                customer_name=s.customer.name if s.customer else None,
                total_amount=s.total_amount,
                total_items=s.total_items,
                created_at=s.sale_date or datetime.utcnow()
            ))
        return result
    finally:
        session.close()


@router.get(
    "/orders/{order_id}",
    response_model=OrderOut,
    summary="Sipariş detayı",
    dependencies=[Depends(require_api_key)]
)
def get_order(order_id: int):
    session = get_session()
    try:
        sale = SalesService.get_sale(session, order_id)
        if not sale:
            raise HTTPException(status_code=404, detail="Sipariş bulunamadı")
        return _sale_to_detail(sale)
    finally:
        session.close()


@router.post(
    "/orders/{order_id}/cancel",
    response_model=dict,
    summary="Sipariş iptali (stok geri yüklenir)",
    dependencies=[Depends(require_api_key)]
)
def cancel_order(order_id: int):
    session = get_session()
    try:
        success = SalesService.cancel_sale(session, order_id)
        if not success:
            raise HTTPException(
                status_code=400,
                detail="Sipariş bulunamadı veya zaten iptal edilmiş"
            )
        session.commit()
        return {"success": True, "message": f"Sipariş #{order_id} iptal edildi, stok geri yüklendi"}
    except HTTPException:
        session.rollback()
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        session.close()
