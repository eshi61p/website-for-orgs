from sqlalchemy import Column, Integer, String, Boolean, Text, DateTime, JSON, BigInteger
from sqlalchemy.orm import declarative_base
from datetime import datetime

Base = declarative_base()

class News(Base):
    __tablename__ = "news"
    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String)
    category = Column(String)
    summary = Column(Text)
    content = Column(Text)
    published_at = Column(DateTime, default=datetime.utcnow)
    is_published = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class TeamMember(Base):
    __tablename__ = "team_members"
    id = Column(Integer, primary_key=True, autoincrement=True)
    full_name = Column(String)
    role = Column(String)
    initials = Column(String(4))
    avatar_url = Column(String, nullable=True)
    placeholder_color = Column(String)
    sort_order = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)

class Document(Base):
    __tablename__ = "documents"
    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String)
    note = Column(String)
    file_url = Column(String)
    file_size_bytes = Column(BigInteger)
    sort_order = Column(Integer, default=0)
    is_published = Column(Boolean, default=True)

class DonationTarget(Base):
    __tablename__ = "donation_targets"
    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String)
    description = Column(Text)
    payment_url = Column(String)
    icon_key = Column(String)
    sort_order = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)

class Program(Base):
    __tablename__ = "programs"
    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String)
    short_description = Column(Text)
    full_description = Column(Text)
    icon_key = Column(String)
    items = Column(JSON)
    is_featured = Column(Boolean, default=False)
    show_on_home = Column(Boolean, default=True)
    sort_order = Column(Integer, default=0)

class FAQItem(Base):
    __tablename__ = "faq_items"
    id = Column(Integer, primary_key=True, autoincrement=True)
    question = Column(String)
    answer = Column(Text)
    sort_order = Column(Integer, default=0)
    is_published = Column(Boolean, default=True)

class OrganizationSetting(Base):
    __tablename__ = "organization_settings"
    key = Column(String, primary_key=True)
    value = Column(Text)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class GalleryItem(Base):
    __tablename__ = "gallery_items"
    id = Column(Integer, primary_key=True, autoincrement=True)
    type = Column(String, nullable=False)
    title = Column(String, nullable=False)
    date = Column(String, nullable=False)
    image = Column(String, nullable=False)
    alt = Column(String, nullable=False)
    description = Column(Text, nullable=False)


class SiteLink(Base):
    __tablename__ = "site_links"
    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String, nullable=False)
    url = Column(Text, nullable=False)


class AdminSession(Base):
    __tablename__ = "admin_sessions"
    token_hash = Column(String(64), primary_key=True)
    expires_at = Column(BigInteger, nullable=False)
