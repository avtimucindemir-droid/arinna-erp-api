"""
Arinna ERP - Veritabanı Modelleri
SQLAlchemy ORM - ERP'ye dönüşüm için hazır mimari
"""
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, DateTime,
    ForeignKey, Text, Boolean
)
from sqlalchemy.orm import relationship, declarative_base

Base = declarative_base()


class Category(Base):
    """Ürün kategorisi (Bikini Üst, Bikini Alt, Tek Parça, vb.)"""
    __tablename__ = 'categories'

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False, unique=True)
    description = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

    products = relationship('Product', back_populates='category')

    def __repr__(self):
        return f"<Category(id={self.id}, name='{self.name}')>"


class Product(Base):
    """Ana ürün (model adı, kategori, açıklama)"""
    __tablename__ = 'products'

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False)
    category_id = Column(Integer, ForeignKey('categories.id'), nullable=True)
    description = Column(Text)
    season = Column(String(50))          # 2024 SS, 2024 FW, vb.
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    category = relationship('Category', back_populates='products')
    variants = relationship(
        'Variant', back_populates='product',
        cascade='all, delete-orphan'
    )

    def __repr__(self):
        return f"<Product(id={self.id}, name='{self.name}')>"


class Variant(Base):
    """
    Ürün varyantı — her renk+beden kombinasyonu ayrı bir SKU.
    Stok, bu seviyede tutulur.
    """
    __tablename__ = 'variants'

    id = Column(Integer, primary_key=True, autoincrement=True)
    product_id = Column(Integer, ForeignKey('products.id'), nullable=False)
    color = Column(String(80))
    size = Column(String(20))           # XS, S, M, L, XL, One Size
    sku = Column(String(100), unique=True, nullable=False)
    cost_price = Column(Float, default=0.0)   # Maliyet
    sale_price = Column(Float, default=0.0)   # Satış fiyatı
    low_stock_threshold = Column(Integer, default=5)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    product = relationship('Product', back_populates='variants')
    stock_level = relationship(
        'StockLevel', back_populates='variant',
        uselist=False, cascade='all, delete-orphan'
    )
    stock_movements = relationship('StockMovement', back_populates='variant')
    sale_items = relationship('SaleItem', back_populates='variant')

    @property
    def current_stock(self):
        if self.stock_level:
            return self.stock_level.quantity
        return 0

    @property
    def is_low_stock(self):
        return self.current_stock <= self.low_stock_threshold

    @property
    def stock_value(self):
        return self.current_stock * self.cost_price

    def __repr__(self):
        return f"<Variant(sku='{self.sku}', color='{self.color}', size='{self.size}')>"


class StockLevel(Base):
    """Anlık stok seviyesi — varyant başına tek kayıt"""
    __tablename__ = 'stock_levels'

    id = Column(Integer, primary_key=True, autoincrement=True)
    variant_id = Column(Integer, ForeignKey('variants.id'), nullable=False, unique=True)
    quantity = Column(Integer, default=0, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow)

    variant = relationship('Variant', back_populates='stock_level')

    def __repr__(self):
        return f"<StockLevel(variant_id={self.variant_id}, qty={self.quantity})>"


class StockMovement(Base):
    """
    Tüm stok hareketleri (giriş/çıkış/düzeltme).
    Tam audit trail — ERP geçişi için kritik.
    """
    __tablename__ = 'stock_movements'

    id = Column(Integer, primary_key=True, autoincrement=True)
    variant_id = Column(Integer, ForeignKey('variants.id'), nullable=False)
    movement_type = Column(String(20), nullable=False)  # IN, OUT, ADJUSTMENT
    quantity = Column(Integer, nullable=False)           # + giriş, - çıkış
    reference = Column(String(100))                     # PO no, sipariş no, vb.
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    sale_item_id = Column(Integer, ForeignKey('sale_items.id'), nullable=True)

    variant = relationship('Variant', back_populates='stock_movements')

    def __repr__(self):
        return (
            f"<StockMovement(type='{self.movement_type}', "
            f"qty={self.quantity}, variant_id={self.variant_id})>"
        )


class Customer(Base):
    """Müşteri kaydı"""
    __tablename__ = 'customers'

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False)
    email = Column(String(200))
    phone = Column(String(50))
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

    sales = relationship('Sale', back_populates='customer')

    def __repr__(self):
        return f"<Customer(id={self.id}, name='{self.name}')>"


class Sale(Base):
    """Satış başlığı"""
    __tablename__ = 'sales'

    id = Column(Integer, primary_key=True, autoincrement=True)
    customer_id = Column(Integer, ForeignKey('customers.id'), nullable=True)
    sale_date = Column(DateTime, default=datetime.utcnow)
    channel = Column(String(50), default='WEB')  # WEB, STORE, WHOLESALE, OTHER
    notes = Column(Text)
    status = Column(String(20), default='COMPLETED')  # PENDING, COMPLETED, CANCELLED

    customer = relationship('Customer', back_populates='sales')
    items = relationship(
        'SaleItem', back_populates='sale',
        cascade='all, delete-orphan'
    )

    @property
    def total_amount(self):
        return sum(item.subtotal for item in self.items)

    @property
    def total_items(self):
        return sum(item.quantity for item in self.items)

    def __repr__(self):
        return f"<Sale(id={self.id}, date='{self.sale_date}', status='{self.status}')>"


class SaleItem(Base):
    """Satış kalemi — hangi varyant, kaç adet, ne fiyata"""
    __tablename__ = 'sale_items'

    id = Column(Integer, primary_key=True, autoincrement=True)
    sale_id = Column(Integer, ForeignKey('sales.id'), nullable=False)
    variant_id = Column(Integer, ForeignKey('variants.id'), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Float, nullable=False)

    sale = relationship('Sale', back_populates='items')
    variant = relationship('Variant', back_populates='sale_items')

    @property
    def subtotal(self):
        return self.quantity * self.unit_price

    def __repr__(self):
        return (
            f"<SaleItem(sale_id={self.sale_id}, "
            f"variant_id={self.variant_id}, qty={self.quantity})>"
        )
