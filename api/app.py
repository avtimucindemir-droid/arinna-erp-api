"""
Arinna ERP - FastAPI Uygulaması
Website entegrasyonu için REST API sunucusu

Çalıştırmak için:
    python run_api.py
    veya: uvicorn api.app:app --host 0.0.0.0 --port 8000 --reload

Dokümantasyon:
    http://localhost:8000/docs      (Swagger UI)
    http://localhost:8000/redoc     (ReDoc)
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.config import API_PREFIX, ALLOWED_ORIGINS, API_KEY
from api.routes import products, orders
from core.database import init_db

# DB başlat
init_db()

app = FastAPI(
    title="Arinna ERP API",
    description="""
## Arinna Swimwear - ERP Entegrasyon API'si

Bu API sitenizin ERP sistemiyle konuşmasını sağlar.

### Kimlik Doğrulama
Tüm endpoint'ler `X-API-Key` header'ı gerektirir.
```
X-API-Key: <api-key>
```

### Temel Akış
1. `GET /api/v1/products` → ürün + stok listesi çek
2. `GET /api/v1/stock/check/{sku}` → satın alma öncesi stok doğrula
3. `POST /api/v1/orders` → sipariş oluştur (stok otomatik düşer)
4. `POST /api/v1/orders/{id}/cancel` → iptal (stok geri yüklenir)
""",
    version="1.0.0",
    contact={"name": "Arinna ERP", "email": "info@arinnaswimwear.com"},
)

# CORS — sitenizin domain'inden gelen isteklere izin ver
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

# Router'ları ekle
app.include_router(products.router, prefix=API_PREFIX, tags=["Ürün & Stok"])
app.include_router(orders.router,   prefix=API_PREFIX, tags=["Siparişler"])


@app.get("/", tags=["Genel"])
def root():
    return {
        "service": "Arinna ERP API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs"
    }


@app.get("/health", tags=["Genel"])
def health():
    return {"status": "ok"}
