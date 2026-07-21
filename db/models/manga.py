import uuid
from datetime import datetime
from sqlalchemy import (
    Column, String, Text, Integer, Boolean, Float, Date, DateTime,
    ForeignKey, Enum as SAEnum, JSON, UniqueConstraint, func,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB, ARRAY
from pgvector.sqlalchemy import VECTOR
from sqlalchemy.orm import relationship

from . import Base


class Manga(Base):
    __tablename__ = "manga"
    __table_args__ = {"schema": "manga"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    titles = Column(JSONB, nullable=False, comment='{"en": ..., "ja": ..., "romaji": ...}')
    synopsis = Column(Text)
    status = Column(String(50), comment="Canonical: finished/releasing/hiatus/cancelled/upcoming")
    year = Column(Integer)
    country = Column(String(5), default="JP", comment="JP/KR/CN")
    demographic = Column(String(50), comment="shonen/seinen/shoujo/josei/kids")
    chapters = Column(Integer)
    volumes = Column(Integer)
    serialization = Column(String(200), comment="Magazine or platform name")
    adult = Column(Boolean, default=False)
    image_url = Column(String(500))

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    aliases = relationship("MangaAlias", back_populates="manga", cascade="all, delete-orphan")
    external_ids = relationship("MangaExternalId", back_populates="manga", cascade="all, delete-orphan")
    enrichment = relationship("MangaEnrichment", back_populates="manga", uselist=False, cascade="all, delete-orphan")
    tags = relationship("MangaTag", back_populates="manga", cascade="all, delete-orphan")
    genres = relationship("MangaGenre", back_populates="manga", cascade="all, delete-orphan")
    demographics = relationship("MangaDemographic", back_populates="manga", cascade="all, delete-orphan")


class MangaTag(Base):
    __tablename__ = "manga_tag"
    __table_args__ = (
        UniqueConstraint("manga_id", "tag_id", "source", name="uq_manga_tag_source"),
        {"schema": "manga"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    manga_id = Column(UUID(as_uuid=True), ForeignKey("manga.manga.id", ondelete="CASCADE"), nullable=False)
    tag_id = Column(UUID(as_uuid=True), ForeignKey("shared.tag.id", ondelete="CASCADE"), nullable=False)
    source = Column(String(50), nullable=False, comment="anilist/mangaupdates/gpt-4o-mini")
    rank = Column(Float, comment="AniList 0-100 or GPT score*100")
    votes = Column(Integer, comment="MU community vote count")

    manga = relationship("Manga", back_populates="tags")


class MangaGenre(Base):
    __tablename__ = "manga_genre"
    __table_args__ = (
        UniqueConstraint("manga_id", "genre_id", "source", name="uq_manga_genre_source"),
        {"schema": "manga"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    manga_id = Column(UUID(as_uuid=True), ForeignKey("manga.manga.id", ondelete="CASCADE"), nullable=False)
    genre_id = Column(UUID(as_uuid=True), ForeignKey("shared.genre.id", ondelete="CASCADE"), nullable=False)
    source = Column(String(50), nullable=False)

    manga = relationship("Manga", back_populates="genres")


class MangaDemographic(Base):
    __tablename__ = "manga_demographic"
    __table_args__ = (
        UniqueConstraint("manga_id", "demographic_id", "source", name="uq_manga_demo_source"),
        {"schema": "manga"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    manga_id = Column(UUID(as_uuid=True), ForeignKey("manga.manga.id", ondelete="CASCADE"), nullable=False)
    demographic_id = Column(UUID(as_uuid=True), ForeignKey("shared.demographic.id", ondelete="CASCADE"), nullable=False)
    source = Column(String(50), nullable=False)
    confidence = Column(Float, comment="AniList tag rank as confidence")

    manga = relationship("Manga", back_populates="demographics")


class MangaAlias(Base):
    __tablename__ = "alias"
    __table_args__ = {"schema": "manga"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    manga_id = Column(UUID(as_uuid=True), ForeignKey("manga.manga.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(500), nullable=False)
    language = Column(String(10))
    alias_type = Column(String(50), comment="main/synonym/short/official")
    source = Column(String(50), comment="Which provider gave us this")

    manga = relationship("Manga", back_populates="aliases")


class MangaExternalId(Base):
    __tablename__ = "external_id"
    __table_args__ = (
        UniqueConstraint("provider", "provider_id", name="uq_manga_external_id"),
        {"schema": "manga"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    manga_id = Column(UUID(as_uuid=True), ForeignKey("manga.manga.id", ondelete="CASCADE"), nullable=False)
    provider = Column(String(50), nullable=False, comment="anilist/mal/mangaupdates/anidb/kitsu")
    provider_id = Column(String(100), nullable=False)
    confidence = Column(Float, default=1.0)

    manga = relationship("Manga", back_populates="external_ids")


class MangaCharacter(Base):
    __tablename__ = "character"
    __table_args__ = {"schema": "manga"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    manga_id = Column(UUID(as_uuid=True), ForeignKey("manga.manga.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(200), nullable=False)
    role = Column(String(50), comment="protagonist/supporting/antagonist")
    description = Column(Text)
    image_url = Column(String(500))
    source_id = Column(String(100), comment="Original ID from provider")


class MangaStaff(Base):
    __tablename__ = "staff"
    __table_args__ = {"schema": "manga"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    manga_id = Column(UUID(as_uuid=True), ForeignKey("manga.manga.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(200), nullable=False)
    role = Column(String(100), comment="author/artist/story")
    image_url = Column(String(500))
    source_id = Column(String(100))


class MangaRelation(Base):
    __tablename__ = "relation"
    __table_args__ = {"schema": "manga"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_manga_id = Column(UUID(as_uuid=True), ForeignKey("manga.manga.id", ondelete="CASCADE"), nullable=False)
    target_manga_id = Column(UUID(as_uuid=True), ForeignKey("manga.manga.id", ondelete="CASCADE"), nullable=False)
    relation_type = Column(String(50), nullable=False, comment="sequel/prequel/spin_off/side_story/alternative/adaptation")
    relation_source = Column(String(50), default="source_provided", comment="source_provided/tag_computed/user_recommendation")
    quality_delta = Column(Float, comment="Score difference between related works for adaptation quality signal")


class MangaReview(Base):
    __tablename__ = "review"
    __table_args__ = {"schema": "manga"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    manga_id = Column(UUID(as_uuid=True), ForeignKey("manga.manga.id", ondelete="CASCADE"), nullable=False)
    source = Column(String(50))
    source_id = Column(String(100))
    author = Column(String(200))
    rating = Column(Float)
    content = Column(Text)
    helpful_count = Column(Integer)
    date = Column(Date)


class MangaEnrichment(Base):
    __tablename__ = "enrichment"
    __table_args__ = {"schema": "manga"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    manga_id = Column(UUID(as_uuid=True), ForeignKey("manga.manga.id", ondelete="CASCADE"), unique=True, nullable=False)
    data = Column(JSONB, nullable=False, comment="LLM-generated: pace, tone, themes, content_ratings, etc.")
    model_version = Column(String(50))

    manga = relationship("Manga", back_populates="enrichment")


class MangaEmbedding(Base):
    __tablename__ = "embedding"
    __table_args__ = {"schema": "manga"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    manga_id = Column(UUID(as_uuid=True), ForeignKey("manga.manga.id", ondelete="CASCADE"), nullable=False)
    model = Column(String(50), nullable=False, comment="bge-m3/bge-large-en-v1.5")
    source = Column(String(50), nullable=False, comment="synopsis/enrichment/combined")
    purpose = Column(String(50), default="full_doc", comment="full_doc/tags_only/enrichment_only")
    vector = Column(VECTOR(1024), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
