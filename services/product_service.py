"""
Arinna ERP - Ürün Servisi
Ürün ve varyant CRUD operasyonları
"""
from typing import List, Optional
from sqlalchemy.orm import Session, joinedload

from core.models import Product, Variant, Category, StockLevel
from core.database import session_scope


class ProductService:

    @staticmethod
    def get_all_categories(session: Session) -> List[Category]:
        return session.query(Category).order_by(Category.name).all()

    @staticmethod
    def get_all_products(session: Session, include_inactive: bool = False) -> List[Product]:
        q = session.query(Product).options(
            joinedload(Product.category),
            joinedload(Product.variants).joinedload(Variant.stock_level)
        )
        if not include_inactive:
            q = q.filter(Product.is_active == True)
        return q.order_by(Product.name).all()

    @staticmethod
    def get_product(session: Session, product_id: int) -> Optional[Product]:
        return session.query(Product).options(
            joinedload(Product.category),
            joinedload(Product.variants).joinedload(Variant.stock_level)
        ).filter(Product.id == product_id).first()

    @staticmethod
    def create_product(
        session: Session,
        name: str,
        category_id: Optional[int],
        description: str = "",
        season: str = ""
    ) -> Product:
        product = Product(
            name=name,
            category_id=category_id or None,
            description=description,
            season=season
        )
        session.add(product)
        session.flush()
        return product

    @staticmethod
    def update_product(
        session: Session,
        product_id: int,
        name: str,
        category_id: Optional[int],
        description: str = "",
        season: str = "",
        is_active: bool = True
    ) -> Optional[Product]:
        product = session.query(Product).filter(Product.id == product_id).first()
        if product:
            product.name = name
            product.category_id = category_id or None
            product.description = description
            product.season = season
            product.is_active = is_active
        return product

    @staticmethod
    def delete_product(session: Session, product_id: int) -> bool:
        product = session.query(Product).filter(Product.id == product_id).first()
        if product:
            product.is_active = False
            return True
        return False

    @staticmethod
    def get_variants(session: Session, product_id: int) -> List[Variant]:
        return session.query(Variant).options(
            joinedload(Variant.stock_level)
        ).filter(
            Variant.product_id == product_id,
            Variant.is_active == True
        ).all()

    @staticmethod
    def create_variant(
        session: Session,
        product_id: int,
        color: str,
        size: str,
        sku: str,
        cost_price: float,
        sale_price: float,
        low_stock_threshold: int = 5,
        initial_stock: int = 0
    ) -> Variant:
        variant = Variant(
            product_id=product_id,
            color=color,
            size=size,
            sku=sku,
            cost_price=cost_price,
            sale_price=sale_price,
            low_stock_threshold=low_stock_threshold
        )
        session.add(variant)
        session.flush()

        # Stok kaydı oluştur
        stock = StockLevel(variant_id=variant.id, quantity=initial_stock)
        session.add(stock)
        return variant

    @staticmethod
    def update_variant(
        session: Session,
        variant_id: int,
        color: str,
        size: str,
        sku: str,
        cost_price: float,
        sale_price: float,
        low_stock_threshold: int = 5
    ) -> Optional[Variant]:
        variant = session.query(Variant).filter(Variant.id == variant_id).first()
        if variant:
            variant.color = color
            variant.size = size
            variant.sku = sku
            variant.cost_price = cost_price
            variant.sale_price = sale_price
            variant.low_stock_threshold = low_stock_threshold
        return variant

    @staticmethod
    def delete_variant(session: Session, variant_id: int) -> bool:
        variant = session.query(Variant).filter(Variant.id == variant_id).first()
        if variant:
            variant.is_active = False
            return True
        return False

    @staticmethod
    def search_products(session: Session, query: str) -> List[Product]:
        q = f"%{query}%"
        return session.query(Product).options(
            joinedload(Product.category),
            joinedload(Product.variants).joinedload(Variant.stock_level)
        ).filter(
            Product.is_active == True,
            (Product.name.ilike(q) | Product.description.ilike(q))
        ).all()

    @staticmethod
    def get_variant_by_sku(session: Session, sku: str) -> Optional[Variant]:
        return session.query(Variant).options(
            joinedload(Variant.product),
            joinedload(Variant.stock_level)
        ).filter(Variant.sku == sku).first()
