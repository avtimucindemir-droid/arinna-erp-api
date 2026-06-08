"""
Arinna ERP API - Konfigürasyon
API key'i ilk çalıştırmada otomatik üretir ve .env dosyasına kaydeder.
"""
import os
import secrets
from pathlib import Path

ENV_FILE = Path(__file__).parent.parent / ".env"


def _load_env():
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text().splitlines():
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def _generate_api_key() -> str:
    key = secrets.token_urlsafe(32)
    with open(ENV_FILE, "a") as f:
        f.write(f"\nARINNA_API_KEY={key}\n")
    return key


_load_env()

# API key: .env'de yoksa otomatik üret
API_KEY: str = os.environ.get("ARINNA_API_KEY") or _generate_api_key()

# CORS — sitenizin domain'ini buraya yazın
ALLOWED_ORIGINS: list = os.environ.get(
    "ALLOWED_ORIGINS",
    "http://localhost:3000,https://arinnaswimwear.com,https://www.arinnaswimwear.com"
).split(",")

# API versiyonu
API_VERSION = "v1"
API_PREFIX = f"/api/{API_VERSION}"
