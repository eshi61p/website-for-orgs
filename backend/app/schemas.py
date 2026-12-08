from pydantic import BaseModel
from typing import List, Any
from datetime import datetime

class NewsPublic(BaseModel):
    id: int
    title: str
    category: str
    summary: str
    published_at: datetime
    class Config: from_attributes = True

class BootstrapResponse(BaseModel):
    settings: dict
    donation_targets: List[Any]
    programs: List[Any]
