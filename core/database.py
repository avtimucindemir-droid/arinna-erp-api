"""
Arinna ERP - Veritabanı Bağlantısı
SQLite (geliştirme) → PostgreSQL (prodüksiyon) geçişi için hazır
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
        cat_bikini_ust = Category(name="Bikini Üst", description="Bikini üst parçaları")
        cat_bikini_alt = Category(name="Bikini Alt", description="Bikini alt parçaları")
        cat_tek_parca = Category(name="Tek Parça", description="Tek parça mayo")
        cat_coverup = Category(name="Cover-Up", description="Pareo, kaftan ve üst giysiler")
        cat_aksesuar = Category(name="Aksesuar", description="Şapka, çanta ve aksesuarlar")
        session.add_all([cat_bikini_ust, cat_bikini_alt, cat_tek_parca, cat_coverup, cat_aksesuar])
        session.flush()

        # Ürünler ve varyantlar
        products_data = [
            {
                "name": "Blue Voyage – Bikini Üst",
                "category": cat_bikini_ust,
                "season": "2025 SS",
                "sku_prefix": "ARN-BV-TOP",
                "price": 18000.0,
                "sizes": [("XS", 10), ("S", 40), ("M", 35), ("L", 15)]
            },
            {
                "name": "Blue Voyage – Bikini Alt",
                "category": cat_bikini_alt,
                "season": "2025 SS",
                "sku_prefix": "ARN-BV-BTM",
                "price": 18000.0,
                "sizes": [("XS", 10), ("S", 30), ("M", 40), ("L", 20)]
            },
            {
                "name": "Coral Kingdom – Bikini Üst",
                "category": cat_bikini_ust,
                "season": "2025 SS",
                "sku_prefix": "ARN-CK-TOP",
                "price": 18000.0,
                "sizes": [("XS", 10), ("S", 40), ("M", 35), ("L", 15)]
            },
            {
                "name": "Coral Kingdom – Bikini Alt",
                "category": cat_bikini_alt,
                "season": "2025 SS",
                "sku_prefix": "ARN-CK-BTM",
                "price": 18000.0,
                "sizes": [("XS", 10), ("S", 30), ("M", 40), ("L", 20)]
            },
            {
                "name": "Lost Isles – Bikini Üst",
                "category": cat_bikini_ust,
                "season": "2025 SS",
                "sku_prefix": "ARN-LI-TOP",
                "price": 18000.0,
                "sizes": [("XS", 10), ("S", 40), ("M", 35), ("L", 15)]
            },
            {
                "name": "Lost Isles – Bikini Alt",
                "category": cat_bikini_alt,
                "season": "2025 SS",
                "sku_prefix": "ARN-LI-BTM",
                "price": 18000.0,
                "sizes": [("XS", 10), ("S", 30), ("M", 40), ("L", 20)]
            },
            {
                "name": "Dancing Tides – Mayo",
                "category": cat_tek_parca,
                "season": "2025 SS",
                "sku_prefix": "ARN-DT",
                "price": 20000.0,
                "sizes": [("XS", 10), ("S", 40), ("M", 35), ("L", 15)]
            },
            {
                "name": "Sea of Wonder – Mayo",
                "category": cat_tek_parca,
                "season": "2025 SS",
                "sku_prefix": "ARN-SOW",
                "price": 20000.0,
                "sizes": [("XS", 10), ("S", 40), ("M", 35), ("L", 15)]
            },
        ]

        for pd in products_data:
            product = Product(
                name=pd["name"],
                category=pd["category"],
                season=pd["season"],
                description="",
                is_active=True
            )
            session.add(product)
            session.flush()

            for size, qty in pd["sizes"]:
                variant = Variant(
                    product=product,
                    sku=f"{pd['sku_prefix']}-{size}",
                    size=size,
                    color="",
                    sale_price=pd["price"],
                    cost_price=0.0,
                    low_stock_threshold=5,
                    is_active=True
                )
                session.add(variant)
                session.flush()

                stock = StockLevel(variant=variant, quantity=qty)
                session.add(stock)
