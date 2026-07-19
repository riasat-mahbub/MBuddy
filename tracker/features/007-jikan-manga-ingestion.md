---
ID:             007
TYPE:           feature
NAME:           Jikan manga ingestion
SUMMARY:        Jikan manga ingestion
STATUS:         OPEN
TAGS:           ingestion,phase-1,jikan,mal
LINKS:          
---

## Description

Iterate over external_id(provider='mal') for manga entries. Fetch GET /v4/manga/{id}/full for scores, rank, popularity, members, favorites, relations. Fetch /v4/manga/{id}/recommendations → upsert media_relation. Fetch /v4/manga/{id}/reviews → upsert review. Handle 429 rate limiting with Retry-After backoff.

## Phase 0 Context

Jikan's manga endpoint has persistent 504 errors (upstream MAL scraping failure, not client-side rate limiting). The public API shuts down October 1, 2026. Instead of using Jikan for manga, use the official **MAL API v2** (`https://api.myanimelist.net/v2`) which provides all same core fields (scores, rank, popularity, chapters, volumes, authors, serialization) without 504s. Jikan's manga-specific unique data (relations via `/recommendations`) can be fetched directly from MAL API v2's `related_manga` field.

Implementation decision: Skip Jikan manga entirely. Use MAL API v2 instead. The MAL client ID goes in `.env` as `MAL_CLIENT_ID`.
