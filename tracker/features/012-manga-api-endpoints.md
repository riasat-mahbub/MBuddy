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

FastAPI endpoints for manga: GET /manga (search + filter by type, genre, tag, demographic, status, country, min_chapters), GET /manga/{id} (full detail with enrichment, external_ids, relations, characters, staff). TAG-FIRST MERGE: Replace separate /similar and /recommendations endpoints with a unified /manga/{id}/recommend endpoint. Default mode is tag-first (tags_only embedding cosine similarity with Jaccard tag-set boost). Optional ?mode=user_rec switches to user-recommendation-based results (secondary). Response includes tag-match explanations (e.g., "Recommended because: dark fantasy + psychological + seinen"). Pydantic schemas for request/response.
