---
ID:             016
TYPE:           feature
NAME:           Jikan anime ingestion
SUMMARY:        Jikan anime ingestion
STATUS:         OPEN
TAGS:           ingestion,phase-2,jikan,mal
LINKS:          
---

## Description

Same pattern as manga Jikan ingestion for anime entries. Fetch GET /v4/anime/{id}/full, recommendations, reviews. Update scores, rank, popularity. Match via external_id(mal) pre-populated from manami-project. Handle rate limiting.

## Phase 0 Context

Jikan's public API shuts down October 1, 2026. For core anime data (scores, rank, popularity, synopsis, genres, status, studios, season), use the official **MAL API v2** instead via GET /v2/anime/{id} with fields parameter.

Jikan is retained as **anime-only fallback for bonus fields** the official MAL API v2 doesn't provide:
- `streaming[]{name, url}` — legal streaming platform links
- `trailer` — YouTube trailer embed  
- `broadcast{day, time, timezone}` — exact airing schedule
- `theme_songs` — opening/ending themes with episode ranges

These are nice-to-have enrichment, not critical data. Fetch them from Jikan only if the API is still available; skip if 504s persist.
