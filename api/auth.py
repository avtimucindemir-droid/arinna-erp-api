"""
Arinna ERP API - Kimlik Doğrulama
Header: X-API-Key: <key>
"""
from fastapi import Security, HTTPException, status
from fastapi.security import APIKeyHeader

from api.config import API_KEY

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def require_api_key(key: str = Security(api_key_header)):
    if not key or key != API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Geçersiz veya eksik API anahtarı. Header: X-API-Key"
        )
    return key
