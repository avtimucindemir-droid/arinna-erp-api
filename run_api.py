"""
Arinna ERP - API Sunucusunu Başlat
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import uvicorn
from api.config import API_KEY

if __name__ == "__main__":
    print("=" * 55)
    print("  Arinna ERP API Sunucusu Başlatılıyor")
    print("=" * 55)
    print(f"\n  Adres  :  http://localhost:8000")
    print(f"  Docs   :  http://localhost:8000/docs")
    print(f"\n  API Key:  {API_KEY}")
    print(f"\n  Bu anahtarı sitenizin .env dosyasına ekleyin:")
    print(f"  ARINNA_API_KEY={API_KEY}")
    print("=" * 55 + "\n")

    uvicorn.run(
        "api.app:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        reload_dirs=["."]
    )
