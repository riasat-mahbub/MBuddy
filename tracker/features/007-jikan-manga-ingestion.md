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
