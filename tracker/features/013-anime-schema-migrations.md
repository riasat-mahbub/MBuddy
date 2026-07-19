---
ID:             013
TYPE:           feature
NAME:           Anime schema + migrations
SUMMARY:        Anime schema + migrations
STATUS:         OPEN
TAGS:           schema,phase-2,postgresql
LINKS:          
---

## Description

SQLAlchemy models for anime schema: anime (titles JSONB, synopsis, status, season, year, episodes, duration, rating, source, adult, image_url), alias, external_id, character (with voice_actor ref), staff (director, composer, series_composer), studio, producer, relation, review, enrichment, embedding. Neue Alembic migration in anime schema. No changes to manga schema.
