from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api import public, admin
from app.config import settings
from app.content import seed_content
from app.database import AsyncSessionLocal, engine
from app.models import Base


@asynccontextmanager
async def lifespan(app: FastAPI):
    Path(settings.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with AsyncSessionLocal() as db:
        await seed_content(db)
    yield
    await engine.dispose()


app = FastAPI(title="Krylya Podderzhki API", lifespan=lifespan)


@app.middleware("http")
async def protect_admin_requests(request: Request, call_next):
    if request.url.path.startswith("/api/v1/admin/"):
        if request.method not in {"GET", "HEAD", "OPTIONS"} and request.headers.get("X-Admin-Request") != "1":
            return JSONResponse({"detail": "Запрос отклонён."}, status_code=403)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        return response
    return await call_next(request)


app.include_router(public.router, prefix="/api/v1")
app.include_router(admin.router, prefix="/api/v1")
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR, check_dir=False), name="uploads")
