import uuid
from sqlalchemy import Column, String, Text, Float, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from . import Base


class Genre(Base):
    __tablename__ = "genre"
    __table_args__ = {"schema": "shared"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), unique=True, nullable=False)
    description = Column(Text)


class Tag(Base):
    __tablename__ = "tag"
    __table_args__ = {"schema": "shared"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), unique=True, nullable=False)
    description = Column(Text)


class TagAlias(Base):
    __tablename__ = "tag_alias"
    __table_args__ = (
        UniqueConstraint("source_tag_id", "canonical_tag_id", name="uq_tag_alias"),
        {"schema": "shared"},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_tag_id = Column(UUID(as_uuid=True), ForeignKey("shared.tag.id", ondelete="CASCADE"), nullable=False)
    canonical_tag_id = Column(UUID(as_uuid=True), ForeignKey("shared.tag.id", ondelete="CASCADE"), nullable=False)
    confidence = Column(Float, default=1.0, comment="How confident we are these are equivalent")

    source_tag = relationship("Tag", foreign_keys=[source_tag_id])
    canonical_tag = relationship("Tag", foreign_keys=[canonical_tag_id])


class Demographic(Base):
    __tablename__ = "demographic"
    __table_args__ = {"schema": "shared"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(50), unique=True, nullable=False, comment="shonen/seinen/shoujo/josei/kids")
    description = Column(Text)
