import re
from datetime import datetime
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, HttpUrl, StringConstraints, field_validator

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=180)]
Body = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=12000)]


class Login(BaseModel):
    password: Annotated[str, StringConstraints(min_length=1, max_length=1024)]


class NewsInput(BaseModel):
    title: Title
    category: Title
    summary: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
    content: Body
    is_published: bool = True


class NewsPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    category: str
    summary: str
    content: str | None
    published_at: datetime
    is_published: bool


class PhotoInput(BaseModel):
    title: Title
    date: Title
    alt: Title
    description: Body
    image: str

    @field_validator("image")
    @classmethod
    def validate_image(cls, image: str) -> str:
        if not re.fullmatch(r"/(?:images|uploads)/[a-zA-Z0-9_-]+\.(?:jpg|jpeg|png|webp)", image):
            raise ValueError("Выберите фотографию из списка или загрузите файл.")
        return image


class LinkInput(BaseModel):
    title: Title
    url: HttpUrl

    @field_validator("url", mode="after")
    @classmethod
    def validate_url(cls, url: HttpUrl) -> HttpUrl:
        if url.username or url.password:
            raise ValueError("Укажите ссылку без логина и пароля.")
        return url


class ContactIntro(BaseModel):
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class BootstrapResponse(BaseModel):
    settings: dict
    donation_targets: list[Any]
    programs: list[Any]
