"""
Arinna ERP - Stok Servisi
Stok hareketleri ve seviye yönetimi
"""
from datetime import datetime
from typing import List, Optional, Dict
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import desc, func

from core.models import Variant, StockLevel, StockMovement, Product, Category
from core.database import session_scope


class StockService:

    @staticmethod
    def get_all_stock(session: Session) -> List[Variant]:
        """Tüm aktif varyantları stok bilgisiyle getir"""
        return session.query(Variant).options(
            joinedload(Variant.product).joinedload(Product.category),
            joinedload(Variant.stock_level)
        ).filter(Variant.is_active == True).order_by(Variant.sku).all()

    @staticmethod
    def get_low_stock_variants(session: Session) -> List[Variant]:
        """Kritik stok seviyesindeki varyantlar"""
        variants = StockService.get_all_stock(session)
        return [v for v in variants if v.is_low_stock]

    @staticmethod
    def add_stock(
        session: Session,
        variant_id: int,
        quantity: int,
        reference: str = "",
        notes: str = ""
    ) -> StockMovement:
        """Stok girişi (mal alımı, iade, vb.)"""
        return StockService._create_movement(
            session, variant_id, quantity,
            movement_type="IN",
            reference=reference,
            notes=notes
        )

    @staticmethod
    def remove_stock(
        session: Session,
        variant_id: int,
        quantity: int,
        reference: str = "",
        notes: str = "",
        sale_item_id: Optional[int] = None
    ) -> StockMovement:
        """Stok çıkışı (satış, kayıp, vb.)"""
        return StockService._create_movement(
            session, variant_id, -abs(quantity),
            movement_type="OUT",
            reference=reference,
            notes=notes,
            sale_item_id=sale_item_id
        )

    @staticmethod
    def adjust_stock(
        session: Session,
        variant_id: int,
        new_quantity: int,
        notes: str = ""
    ) -> StockMovement:
        """Stok sayım düzeltmesi"""
        variant = session.query(Variant).options(
            joinedload(Variant.stock_level)
        ).filter(Variant.id == variant_id).first()

        current = variant.current_stock
        diff = new_quantity - current

        return StockService._create_movement(
            session, variant_id, diff,
            movement_type="ADJUSTMENT",
            notes=notes or f"Sayım düzeltmesi: {current} → {new_quantity}"
        )

    @staticmethod
    def _create_movement(
        session: Session,
        variant_id: int,
        quantity: int,
        movement_type: str,
        reference: str = "",
        notes: str = "",
        sale_item_id: Optional[int] = None
    ) -> StockMovement:
        # Stok seviyesini güncelle
        stock = session.query(StockLevel).filter(
            StockLevel.variant_id == variant_id
        ).first()

        if not stock:
            stock = StockLevel(variant_id=variant_id, quantity=0)
            session.add(stock)

        stock.quantity = max(0, stock.quantity + quantity)
        stock.updated_at = datetime.utcnow()

        # Hareket kaydı oluştur
        movement = StockMovement(
            variant_id=variant_id,
            movement_type=movement_type,
            quantity=quantity,
            reference=reference,
            notes=notes,
            sale_item_id=sale_item_id
        )
        session.add(movement)
        session.flush()
        return movement

    @staticmethod
    def get_movements(
        session: Session,
        variant_id: Optional[int] = None,
        limit: int = 100
    ) -> List[StockMovement]:
        q = session.query(StockMovement).options(
            joinedload(StockMovement.variant).joinedload(Variant.product)
        )
        if variant_id:
            q = q.filter(StockMovement.variant_id == variant_id)
        return q.order_by(desc(StockMovement.created_at)).limit(limit).all()

    @staticmethod
    def get_stock_summary(session: Session) -> Dict:
        """Dashboard için özet istatistikler"""
        all_variants = StockService.get_all_stock(session)

        total_sku = len(all_variants)
        total_units = sum(v.current_stock for v in all_variants)
        total_value = sum(v.stock_value for v in all_variants)
        low_stock_count = len([v for v in all_variants if v.is_low_stock])
        out_of_stock_count = len([v for v in all_variants if v.current_stock == 0])

        return {
            "total_sku": total_sku,
            "total_units": total_units,
            "total_value": total_value,
            "low_stock_count": low_stock_count,
            "out_of_stock_count": out_of_stock_count,
        }

    @staticmethod
    def get_stock_by_category(session: Session) -> List[Dict]:
        """Kategoriye göre stok dağılımı"""
        results = (
            session.query(
                Category.name,
                func.sum(StockLevel.quantity).label("total_units"),
                func.count(Variant.id).label("variant_count")
            )
            .join(Product, Product.category_id == Category.id)
            .join(Variant, Variant.product_id == Product.id)
            .join(StockLevel, StockLevel.variant_id == Variant.id)
            .filter(Variant.is_active == True, Product.is_active == True)
            .group_by(Category.name)
            .all()
        )
        return [
            {"category": r.name, "units": int(r.total_units or 0), "variants": r.variant_count}
            for r in results
        ]
