"""
Arinna ERP - Satış Servisi
Satış ve sipariş yönetimi
"""
from datetime import datetime, timedelta
from typing import List, Optional, Dict
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import desc, func

from core.models import Sale, SaleItem, Variant, Customer, Product
from core.database import session_scope
from services.stock_service import StockService


class SalesService:

    @staticmethod
    def get_all_sales(session: Session, limit: int = 200) -> List[Sale]:
        return session.query(Sale).options(
            joinedload(Sale.customer),
            joinedload(Sale.items).joinedload(SaleItem.variant).joinedload(Variant.product)
        ).order_by(desc(Sale.sale_date)).limit(limit).all()

    @staticmethod
    def get_sale(session: Session, sale_id: int) -> Optional[Sale]:
        return session.query(Sale).options(
            joinedload(Sale.customer),
            joinedload(Sale.items).joinedload(SaleItem.variant).joinedload(Variant.product)
        ).filter(Sale.id == sale_id).first()

    @staticmethod
    def create_sale(
        session: Session,
        items: List[Dict],       # [{"variant_id": ..., "quantity": ..., "unit_price": ...}]
        customer_id: Optional[int] = None,
        channel: str = "WEB",
        notes: str = "",
        sale_date: Optional[datetime] = None
    ) -> Sale:
        """
        Satış oluştur ve stoktan otomatik düş.
        items: [{"variant_id": int, "quantity": int, "unit_price": float}]
        """
        sale = Sale(
            customer_id=customer_id,
            channel=channel,
            notes=notes,
            status="COMPLETED",
            sale_date=sale_date or datetime.utcnow()
        )
        session.add(sale)
        session.flush()

        for item_data in items:
            sale_item = SaleItem(
                sale_id=sale.id,
                variant_id=item_data["variant_id"],
                quantity=item_data["quantity"],
                unit_price=item_data["unit_price"]
            )
            session.add(sale_item)
            session.flush()

            # Stoktan düş
            StockService.remove_stock(
                session,
                variant_id=item_data["variant_id"],
                quantity=item_data["quantity"],
                reference=f"SAT-{sale.id}",
                notes=f"Satış #{sale.id}",
                sale_item_id=sale_item.id
            )

        return sale

    @staticmethod
    def cancel_sale(session: Session, sale_id: int) -> bool:
        """Satışı iptal et ve stoku geri yükle"""
        sale = session.query(Sale).options(
            joinedload(Sale.items)
        ).filter(Sale.id == sale_id).first()

        if not sale or sale.status == "CANCELLED":
            return False

        for item in sale.items:
            StockService.add_stock(
                session,
                variant_id=item.variant_id,
                quantity=item.quantity,
                reference=f"İPTAL-SAT-{sale_id}",
                notes=f"Satış #{sale_id} iptali"
            )

        sale.status = "CANCELLED"
        return True

    @staticmethod
    def get_all_customers(session: Session) -> List[Customer]:
        return session.query(Customer).order_by(Customer.name).all()

    @staticmethod
    def create_customer(
        session: Session,
        name: str,
        email: str = "",
        phone: str = "",
        notes: str = ""
    ) -> Customer:
        customer = Customer(name=name, email=email, phone=phone, notes=notes)
        session.add(customer)
        session.flush()
        return customer

    # ---------- Raporlama ----------

    @staticmethod
    def get_sales_summary(session: Session, days: int = 30) -> Dict:
        """Son N günün satış özeti"""
        since = datetime.utcnow() - timedelta(days=days)
        sales = session.query(Sale).options(
            joinedload(Sale.items)
        ).filter(
            Sale.sale_date >= since,
            Sale.status == "COMPLETED"
        ).all()

        total_revenue = sum(s.total_amount for s in sales)
        total_orders = len(sales)
        total_units = sum(s.total_items for s in sales)
        avg_order = total_revenue / total_orders if total_orders else 0

        return {
            "total_revenue": total_revenue,
            "total_orders": total_orders,
            "total_units": total_units,
            "avg_order_value": avg_order,
            "period_days": days
        }

    @staticmethod
    def get_daily_sales(session: Session, days: int = 30) -> List[Dict]:
        """Günlük satış verisi (grafik için)"""
        since = datetime.utcnow() - timedelta(days=days)

        # SQLite için date fonksiyonu
        results = (
            session.query(
                func.date(Sale.sale_date).label("date"),
                func.count(Sale.id).label("order_count"),
                func.sum(SaleItem.quantity * SaleItem.unit_price).label("revenue")
            )
            .join(SaleItem, SaleItem.sale_id == Sale.id)
            .filter(Sale.sale_date >= since, Sale.status == "COMPLETED")
            .group_by(func.date(Sale.sale_date))
            .order_by(func.date(Sale.sale_date))
            .all()
        )

        return [
            {
                "date": str(r.date),
                "orders": r.order_count,
                "revenue": float(r.revenue or 0)
            }
            for r in results
        ]

    @staticmethod
    def get_top_products(session: Session, limit: int = 10, days: int = 30) -> List[Dict]:
        """En çok satan ürünler"""
        since = datetime.utcnow() - timedelta(days=days)

        results = (
            session.query(
                Product.name,
                func.sum(SaleItem.quantity).label("total_qty"),
                func.sum(SaleItem.quantity * SaleItem.unit_price).label("total_revenue")
            )
            .join(Variant, Variant.product_id == Product.id)
            .join(SaleItem, SaleItem.variant_id == Variant.id)
            .join(Sale, Sale.id == SaleItem.sale_id)
            .filter(Sale.sale_date >= since, Sale.status == "COMPLETED")
            .group_by(Product.name)
            .order_by(desc("total_qty"))
            .limit(limit)
            .all()
        )

        return [
            {
                "product": r.name,
                "qty": int(r.total_qty or 0),
                "revenue": float(r.total_revenue or 0)
            }
            for r in results
        ]

    @staticmethod
    def get_channel_breakdown(session: Session, days: int = 30) -> List[Dict]:
        """Kanala göre satış dağılımı"""
        since = datetime.utcnow() - timedelta(days=days)

        results = (
            session.query(
                Sale.channel,
                func.count(Sale.id).label("order_count"),
                func.sum(SaleItem.quantity * SaleItem.unit_price).label("revenue")
            )
            .join(SaleItem, SaleItem.sale_id == Sale.id)
            .filter(Sale.sale_date >= since, Sale.status == "COMPLETED")
            .group_by(Sale.channel)
            .all()
        )

        return [
            {
                "channel": r.channel,
                "orders": r.order_count,
                "revenue": float(r.revenue or 0)
            }
            for r in results
        ]
