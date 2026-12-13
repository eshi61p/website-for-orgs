from hashlib import sha256
from hmac import compare_digest
from io import BytesIO
from pathlib import Path
from secrets import token_urlsafe
from time import time
from uuid import uuid4

import aiofiles
from fastapi import APIRouter, File, HTTPException, Request, Response, UploadFile
from PIL import Image, UnidentifiedImageError
from sqlalchemy import delete, select
from starlette.concurrency import run_in_threadpool

from app.api.deps import CurrentAdmin, DbSession, SESSION_COOKIE
from app.config import settings
from app.models import AdminSession, GalleryItem, News, SiteLink
from app.schemas import Login, PhotoInput, NewsInput, LinkInput, NewsPublic, ContactIntro
from app.content import set_contact_intro

router = APIRouter(prefix="/admin", tags=["Admin"])
SESSION_SECONDS = 8 * 60 * 60
MAX_IMAGE_BYTES = 8 * 1024 * 1024
IMAGE_EXTENSIONS = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp"}


@router.post("/login", status_code=204)
async def login(data: Login, response: Response, db: DbSession):
    if not settings.ADMIN_PASSWORD:
        raise HTTPException(503, "Пароль администратора ещё не настроен.")
    if not compare_digest(data.password.encode(), settings.ADMIN_PASSWORD.encode()):
        raise HTTPException(401, "Неверный пароль.")
    now = int(time())
    token = token_urlsafe(32)
    await db.execute(delete(AdminSession).where(AdminSession.expires_at <= now))
    db.add(AdminSession(token_hash=sha256(token.encode()).hexdigest(), expires_at=now + SESSION_SECONDS))
    await db.commit()
    response.set_cookie(
        SESSION_COOKIE, token, max_age=SESSION_SECONDS, httponly=True,
        secure=settings.ADMIN_SECURE_COOKIE, samesite="strict", path="/api/v1/admin",
    )


@router.post("/logout", status_code=204)
async def logout(request: Request, response: Response, db: DbSession):
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        await db.execute(delete(AdminSession).where(AdminSession.token_hash == sha256(token.encode()).hexdigest()))
        await db.commit()
    response.delete_cookie(SESSION_COOKIE, path="/api/v1/admin", secure=settings.ADMIN_SECURE_COOKIE, httponly=True, samesite="strict")


@router.get("/me", status_code=204)
async def get_me(admin: CurrentAdmin):
    return Response(status_code=204)


@router.get("/news", response_model=list[NewsPublic])
async def list_news(admin: CurrentAdmin, db: DbSession):
    return (await db.scalars(select(News).order_by(News.published_at.desc(), News.id.desc()))).all()


async def save_item(db, model, data, item_id=None, **extra):
    item = model(**extra) if item_id is None else await find_item(db, model, item_id)
    for field, value in data.model_dump(mode="json").items():
        setattr(item, field, value)
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return item


async def find_item(db, model, item_id):
    item = await db.get(model, item_id)
    if item is None or (model is GalleryItem and item.type != "photo"):
        raise HTTPException(404, "Запись не найдена.")
    return item


async def remove_item(db, model, item_id):
    await db.delete(await find_item(db, model, item_id))
    await db.commit()
    return Response(status_code=204)


@router.post("/news", response_model=NewsPublic, status_code=201)
async def create_news(data: NewsInput, admin: CurrentAdmin, db: DbSession):
    return await save_item(db, News, data)


@router.put("/news/{item_id}", response_model=NewsPublic)
async def update_news(item_id: int, data: NewsInput, admin: CurrentAdmin, db: DbSession):
    return await save_item(db, News, data, item_id)


@router.delete("/news/{item_id}", status_code=204)
async def delete_news(item_id: int, admin: CurrentAdmin, db: DbSession):
    return await remove_item(db, News, item_id)


@router.post("/photos", status_code=201)
async def create_photo(data: PhotoInput, admin: CurrentAdmin, db: DbSession):
    return await save_item(db, GalleryItem, data, type="photo")


@router.put("/photos/{item_id}")
async def update_photo(item_id: int, data: PhotoInput, admin: CurrentAdmin, db: DbSession):
    return await save_item(db, GalleryItem, data, item_id)


@router.delete("/photos/{item_id}", status_code=204)
async def delete_photo(item_id: int, admin: CurrentAdmin, db: DbSession):
    return await remove_item(db, GalleryItem, item_id)


@router.post("/links", status_code=201)
async def create_link(data: LinkInput, admin: CurrentAdmin, db: DbSession):
    return await save_item(db, SiteLink, data)


@router.put("/links/{item_id}")
async def update_link(item_id: int, data: LinkInput, admin: CurrentAdmin, db: DbSession):
    return await save_item(db, SiteLink, data, item_id)


@router.delete("/links/{item_id}", status_code=204)
async def delete_link(item_id: int, admin: CurrentAdmin, db: DbSession):
    return await remove_item(db, SiteLink, item_id)


@router.put("/contact-intro", status_code=204)
async def update_contact_intro(data: ContactIntro, admin: CurrentAdmin, db: DbSession):
    await set_contact_intro(db, data.text)


def image_extension(content: bytes) -> str:
    try:
        with Image.open(BytesIO(content)) as image:
            extension = IMAGE_EXTENSIONS.get(image.format)
            if not extension or image.width * image.height > 25_000_000:
                raise ValueError
            image.verify()
            return extension
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        raise HTTPException(422, "Выберите корректное изображение JPG, PNG или WebP до 25 мегапикселей.") from None


@router.post("/upload", status_code=201)
async def upload_photo(admin: CurrentAdmin, file: UploadFile = File(...)):
    content = await file.read(MAX_IMAGE_BYTES + 1)
    if len(content) > MAX_IMAGE_BYTES:
        raise HTTPException(413, "Размер фотографии не должен превышать 8 МБ.")
    extension = await run_in_threadpool(image_extension, content)
    filename = f"{uuid4().hex}.{extension}"
    async with aiofiles.open(Path(settings.UPLOAD_DIR) / filename, "xb") as target:
        await target.write(content)
    return {"url": f"/uploads/{filename}"}
