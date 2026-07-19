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

SQLAlchemy models for manga schema: manga (titles JSONB, synopsis, status, year, demographic, country, chapters, volumes, serialization, adult, image_url), alias, external_id, character, staff, relation, review, enrichment, embedding. Shared schema: genre, tag. Alembic initial migration. pgvector extension setup.
