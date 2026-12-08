# backend/app/api/public.py
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from app.database import get_db
from app.models import (
    News, TeamMember, Document, DonationTarget, 
    Program, FAQItem, OrganizationSetting
)
from app.schemas import NewsPublic, BootstrapResponse

router = APIRouter(prefix="/public", tags=["Public"])

@router.get("/bootstrap", response_model=BootstrapResponse)
async def get_bootstrap(db=Depends(get_db)):
    """
    Возвращает все настройки, цели пожертвований и программы одним запросом.
    Используется на главной странице и в Layout.
    """
    # Настройки
    settings_stmt = select(OrganizationSetting)
    settings_res = await db.execute(settings_stmt)
    settings_dict = {row.key: row.value for row in settings_res.scalars()}
    
    # Активные цели пожертвований
    donations_stmt = select(DonationTarget).where(DonationTarget.is_active == True).order_by(DonationTarget.sort_order)
    donations_res = await db.execute(donations_stmt)
    
    # Программы для главной страницы
    programs_stmt = select(Program).where(Program.show_on_home == True).order_by(Program.sort_order)
    programs_res = await db.execute(programs_stmt)
    
    return {
        "settings": settings_dict,
        "donation_targets": [dict(row._mapping) for row in donations_res.scalars()],
        "programs": [dict(row._mapping) for row in programs_res.scalars()]
    }

@router.get("/news", response_model=list[NewsPublic])
async def get_news(
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db=Depends(get_db)
):
    """Список опубликованных новостей с пагинацией."""
    stmt = (
        select(News)
        .where(News.is_published == True)
        .order_by(News.published_at.desc())
        .limit(limit)
        .offset(offset)
    )
    result = await db.execute(stmt)
    return result.scalars().all()

@router.get("/team")
async def get_team(db=Depends(get_db)):
    """Список активных сотрудников."""
    stmt = select(TeamMember).where(TeamMember.is_active == True).order_by(TeamMember.sort_order)
    result = await db.execute(stmt)
    return [dict(row._mapping) for row in result.scalars()]

@router.get("/documents")
async def get_documents(db=Depends(get_db)):
    """Список опубликованных документов."""
    stmt = select(Document).where(Document.is_published == True).order_by(Document.sort_order)
    result = await db.execute(stmt)
    return [dict(row._mapping) for row in result.scalars()]

@router.get("/faq")
async def get_faq(db=Depends(get_db)):
    """Список частых вопросов."""
    stmt = select(FAQItem).where(FAQItem.is_published == True).order_by(FAQItem.sort_order)
    result = await db.execute(stmt)
    return [dict(row._mapping) for row in result.scalars()]
