# backend/app/api/admin.py
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
import os
import aiofiles
from app.api.deps import CurrentAdmin, DbSession
from app.config import settings
from app.models import News, Admin
from app.schemas import NewsCreate, NewsUpdate

router = APIRouter(prefix="/admin", tags=["Admin"])

@router.get("/me")
async def get_me(admin: CurrentAdmin):
    """Возвращает профиль текущего администратора."""
    return {
        "full_name": admin.full_name,
        "role": admin.role,
        "cert_cn": admin.cert_cn,
        "expires_at": admin.expires_at
    }

@router.post("/news")
async def create_news(news_data: NewsCreate, admin: CurrentAdmin, db: DbSession):
    """Создание новой новости."""
    new_news = News(**news_data.dict())
    db.add(new_news)
    await db.commit()
    await db.refresh(new_news)
    return new_news

@router.put("/news/{news_id}")
async def update_news(news_id: int, news_data: NewsUpdate, admin: CurrentAdmin, db: DbSession):
    """Обновление новости."""
    from sqlalchemy import select
    stmt = select(News).where(News.id == news_id)
    result = await db.execute(stmt)
    news = result.scalar_one_or_none()
    
    if not news:
        raise HTTPException(status_code=404, detail="News not found")
        
    update_data = news_data.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(news, key, value)
        
    await db.commit()
    await db.refresh(news)
    return news

@router.post("/upload")
async def upload_file(file: UploadFile = File(...), admin: CurrentAdmin = Depends()):
    """
    Загрузка файлов (изображений или PDF).
    Сохраняет файл в папку uploads и возвращает путь.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")
        
    # Простая защита от path traversal
    safe_filename = os.path.basename(file.filename)
    file_path = os.path.join(settings.UPLOAD_DIR, safe_filename)
    
    try:
        async with aiofiles.open(file_path, 'wb') as out_file:
            content = await file.read()
            await out_file.write(content)
            
        return {
            "url": f"/uploads/{safe_filename}",
            "size": len(content),
            "filename": safe_filename
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error saving file: {str(e)}")
