from hashlib import sha256
from time import time
from typing import Annotated

from fastapi import Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import AdminSession


DbSession = Annotated[AsyncSession, Depends(get_db)]
SESSION_COOKIE = "org_admin_session"


async def get_admin(request: Request, db: DbSession) -> AdminSession:
    token = request.cookies.get(SESSION_COOKIE, "")
    session = await db.get(AdminSession, sha256(token.encode()).hexdigest()) if token else None
    if not session or session.expires_at <= time():
        raise HTTPException(401, "Войдите в панель управления.")
    return session


CurrentAdmin = Annotated[AdminSession, Depends(get_admin)]
