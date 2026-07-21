"""initial-schema

Revision ID: ae4fa6dfb74a
Revises: 
Create Date: 2026-07-20 15:47:11.022666

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import VECTOR

revision: str = 'ae4fa6dfb74a'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute('CREATE EXTENSION IF NOT EXISTS vector')
    op.execute('CREATE SCHEMA IF NOT EXISTS shared')
    op.execute('CREATE SCHEMA IF NOT EXISTS manga')

    # --- shared schema (new tables only) ---
    op.execute("""
        CREATE TABLE IF NOT EXISTS shared.demographic (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            name VARCHAR(50) NOT NULL UNIQUE,
            description TEXT
        )
    """)
    op.execute("""
        CREATE TABLE IF NOT EXISTS shared.tag_alias (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            source_tag_id UUID NOT NULL REFERENCES shared.tag(id) ON DELETE CASCADE,
            canonical_tag_id UUID NOT NULL REFERENCES shared.tag(id) ON DELETE CASCADE,
            confidence FLOAT DEFAULT 1.0,
            UNIQUE (source_tag_id, canonical_tag_id)
        )
    """)

    # --- manga schema (new junction tables) ---
    op.execute("""
        CREATE TABLE IF NOT EXISTS manga.manga_tag (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            manga_id UUID NOT NULL REFERENCES manga.manga(id) ON DELETE CASCADE,
            tag_id UUID NOT NULL REFERENCES shared.tag(id) ON DELETE CASCADE,
            source VARCHAR(50) NOT NULL,
            rank FLOAT,
            votes INTEGER,
            UNIQUE (manga_id, tag_id, source)
        )
    """)
    op.execute("""
        CREATE TABLE IF NOT EXISTS manga.manga_genre (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            manga_id UUID NOT NULL REFERENCES manga.manga(id) ON DELETE CASCADE,
            genre_id UUID NOT NULL REFERENCES shared.genre(id) ON DELETE CASCADE,
            source VARCHAR(50) NOT NULL,
            UNIQUE (manga_id, genre_id, source)
        )
    """)
    op.execute("""
        CREATE TABLE IF NOT EXISTS manga.manga_demographic (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            manga_id UUID NOT NULL REFERENCES manga.manga(id) ON DELETE CASCADE,
            demographic_id UUID NOT NULL REFERENCES shared.demographic(id) ON DELETE CASCADE,
            source VARCHAR(50) NOT NULL,
            confidence FLOAT,
            UNIQUE (manga_id, demographic_id, source)
        )
    """)

    # --- ADD COLUMNS to existing tables (idempotent) ---
    for col_sql in [
        "ALTER TABLE manga.relation ADD COLUMN IF NOT EXISTS relation_source VARCHAR(50) DEFAULT 'source_provided'",
        "ALTER TABLE manga.relation ADD COLUMN IF NOT EXISTS quality_delta FLOAT",
        "ALTER TABLE manga.embedding ADD COLUMN IF NOT EXISTS purpose VARCHAR(50) DEFAULT 'full_doc'",
    ]:
        op.execute(col_sql)

    # --- recreate indices if missing (idempotent) ---
    op.execute("CREATE INDEX IF NOT EXISTS idx_manga_embedding_vector ON manga.embedding USING hnsw (vector vector_cosine_ops)")


def downgrade() -> None:
    op.drop_table('manga_demographic', schema='manga')
    op.drop_table('manga_genre', schema='manga')
    op.drop_table('manga_tag', schema='manga')
    op.drop_table('tag_alias', schema='shared')
    op.drop_table('demographic', schema='shared')
    op.execute('ALTER TABLE manga.relation DROP COLUMN IF EXISTS quality_delta')
    op.execute('ALTER TABLE manga.relation DROP COLUMN IF EXISTS relation_source')
    op.execute('ALTER TABLE manga.embedding DROP COLUMN IF EXISTS purpose')
