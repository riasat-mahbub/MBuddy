---
ID:             012
TYPE:           feature
NAME:           Manga API endpoints
SUMMARY:        Manga API endpoints
STATUS:         OPEN
TAGS:           api,phase-1,fastapi
LINKS:          
---

## Description

FastAPI endpoints for manga: GET /manga (search + filter by type, genre, tag, demographic, status, country, min_chapters), GET /manga/{id} (full detail with enrichment, external_ids, relations, characters, staff), GET /manga/{id}/similar (pgvector cosine similarity with optional type filter), GET /manga/{id}/recommendations (from media_relation). Pydantic schemas for request/response.
