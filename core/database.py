"""
Arinna ERP - Veritabanı Bağlantısı
SQLite (demo) → PostgreSQL (prodüksiyon) geçişi için hazır
"""
import os
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from contextlib import contextmanager

from core.models import Base

DATABASE_URL = os.environ.get("DATABASE_URL")

if DATABASE_URL and DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

if not DATABASE_URL:
    DB_DIR = Path("/tmp/arinna_erp")
    DB_DIR.mkdir(exist_ok=True)
    DB_PATH = DB_DIR / "arinna.db"
    DATABASE_URL = f"sqlite:///{DB_PATH}"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {},
    echo=False
)

SessionFactory = sessionmaker(bind=engine, autoflush=False)


def init_db():
    Base.metadata.create_all(engine)
    _seed_initial_data()


def get_session() -> Session:
    return SessionFactory()


@contextmanager
def session_scope():
    session = SessionFactory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def _seed_initial_data():
    from core.models import Category, Product, Variant, StockLevel
    with session_scope() as session:
        if session.query(Category).count() > 0:
            return

        # Kategoriler
        cats = {
            "Bikini Üst": Category(name="Bikini Üst", description="Bikini üst parçaları"),
            "Bikini Alt": Category(name="Bikini Alt", description="Bikini alt parçaları"),
            "Tek Parça":  Category(name="Tek Parça",  description="Tek parça mayo"),
            "Cover-Up":   Category(name="Cover-Up",   description="Pareo, kaftan ve üst giysiler"),
            "Aksesuar":   Category(name="Aksesuar",   description="Şapka, çanta ve aksesuarlar"),
        }
        session.add_all(cats.values())
        session.flush()

        # Ürün + varyant + stok
        items = [
            ("Arinna Bikini Üst - Coral", "Bikini Üst", [
                ("ARN-BU-CORAL-XS", "Coral", "XS", 299.0, 30),
                ("ARN-BU-CORAL-S",  "Coral", "S",  299.0, 50),
                ("ARN-BU-CORAL-M",  "Coral", "M",  299.0, 60),
                ("ARN-BU-CORAL-L",  "Coral", "L",  299.0, 40),
                ("ARN-BU-CORAL-XL", "Coral", "XL", 299.0, 20),
            ]),
            ("Arinna Bikini Alt - Coral", "Bikini Alt", [
                ("ARN-BA-CORAL-XS", "Coral", "XS", 249.0, 30),
                ("ARN-BA-CORAL-S",  "Coral", "S",  249.0, 50),
                ("ARN-BA-CORAL-M",  "Coral", "M",  249.0, 70),
                ("ARN-BA-CORAL-L",  "Coral", "L",  249.0, 35),
                ("ARN-BA-CORAL-XL", "Coral", "XL", 249.0, 15),
            ]),
            ("Arinna Tek Parça - Navy", "Tek Parça", [
                ("ARN-TP-NAVY-XS", "Navy", "XS", 449.0, 20),
                ("ARN-TP-NAVY-S",  "Navy", "S",  449.0, 45),
                ("ARN-TP-NAVY-M",  "Navy", "M",  449.0, 55),
                ("ARN-TP-NAVY-L",  "Navy", "L",  449.0, 35),
                ("ARN-TP-NAVY-XL", "Navy", "XL", 449.0, 15),
            ]),
            ("Arinna Bikini Üst - Turquoise", "Bikini Üst", [
                ("ARN-BU-TURQ-S",  "Turquoise", "S",  329.0, 40),
                ("ARN-BU-TURQ-M",  "Turquoise", "M",  329.0, 45),
                ("ARN-BU-TURQ-L",  "Turquoise", "L",  329.0, 30),
            ]),
            ("Arinna Cover-Up - White", "Cover-Up", [
                ("ARN-CU-WHITE-OS", "White", "One Size", 399.0, 60),
            ]),
        ]

        for prod_name, cat_name, variants in items:
            product = Product(name=prod_name, category_id=cats[cat_name].id, season="2025 SS", is_active=True)
            session.add(product)
            session.flush()
            for sku, color, size, price, qty in variants:
                variant = Variant(product_id=product.id, sku=sku, color=color, size=size, sale_price=price, cost_price=price*0.4, is_active=True)
                session.add(variant)
                session.flush()
                session.add(StockLevel(variant_id=variant.id, quantity=qty))
