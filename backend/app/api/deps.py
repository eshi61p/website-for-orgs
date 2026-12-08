# backend/app/api/deps.py
from typing import Annotated
from fastapi import Depends, Header, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models import Admin

async def get_admin_from_headers(
    x_client_verify: str = Header(...),
    x_client_fingerprint: str = Header(...),
    db: AsyncSession = Depends(get_db)
) -> Admin:
    """
    Проверяет заголовки от Nginx (mTLS) и находит админа в БД.
    """
    if x_client_verify != "SUCCESS":
        raise HTTPException(status_code=403, detail="Invalid client certificate")

    # Ищем админа по отпечатку сертификата
    from sqlalchemy import select
    stmt = select(Admin).where(
        Admin.cert_fingerprint == x_client_fingerprint,
        Admin.is_active == True
    )
    result = await db.execute(stmt)
    admin = result.scalar_one_or_none()

    if not admin:
        raise HTTPException(status_code=403, detail="Admin not found or inactive")
    
    return admin

# Типы для аннотаций, чтобы было удобно писать в роутах
DbSession = Annotated[AsyncSession, Depends(get_db)]
CurrentAdmin = Annotated[Admin, Depends(get_admin_from_headers)]
