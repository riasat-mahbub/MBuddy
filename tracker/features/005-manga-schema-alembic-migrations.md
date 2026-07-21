---
ID:             005
TYPE:           feature
NAME:           Manga schema + Alembic migrations
SUMMARY:        Manga schema + Alembic migrations
STATUS:         OPEN
TAGS:           schema,phase-1,postgresql
LINKS:          
---

## Description

SQLAlchemy models for manga schema: manga (titles JSONB, synopsis, status, year, demographic, country, chapters, volumes, serialization, adult, image_url), alias, external_id, character, staff, relation (with relation_source enum + quality_delta), review, enrichment, embedding (with purpose column). Junction tables: manga_tag (manga_id, tag_id, source, rank, votes), manga_genre (manga_id, genre_id, source), manga_demographic (manga_id, demographic_id, source, confidence). Shared schema: genre, tag, tag_alias (source→canonical mapping), demographic. Alembic initial migration. pgvector extension setup.
