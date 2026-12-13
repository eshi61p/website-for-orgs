import json
from datetime import datetime
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from app.models import GalleryItem, News, OrganizationSetting

DEFAULT_CONTACT_INTRO = "Свяжитесь с нами удобным способом или воспользуйтесь полезными ссылками."
SEED_KEY = "_site_editor_seed_v1"


def settings_insert(db):
    return pg_insert(OrganizationSetting) if db.bind.dialect.name == "postgresql" else sqlite_insert(OrganizationSetting)


async def seed_content(db):
    marker = settings_insert(db).values(key=SEED_KEY, value="1").on_conflict_do_nothing()
    result = await db.execute(marker)
    if result.rowcount:
        data = json.loads(Path(__file__).with_name("demo_content.json").read_text(encoding="utf-8"))
        if await db.scalar(select(News.id).limit(1)) is None:
            db.add_all(News(
                title=item["title"], category=item["category"], summary=item["summary"],
                content=item["text"], published_at=datetime.fromisoformat(item["published_at"]),
            ) for item in data["news"])
        if await db.scalar(select(GalleryItem.id).limit(1)) is None:
            db.add_all(GalleryItem(**{key: value for key, value in item.items() if key != "id"}) for item in data["gallery"])
    await db.commit()


async def get_contact_intro(db):
    setting = await db.get(OrganizationSetting, "contact_intro")
    return setting.value if setting and setting.value else DEFAULT_CONTACT_INTRO


async def set_contact_intro(db, text):
    stmt = settings_insert(db).values(key="contact_intro", value=text)
    await db.execute(stmt.on_conflict_do_update(index_elements=["key"], set_={"value": text, "updated_at": datetime.utcnow()}))
    await db.commit()
