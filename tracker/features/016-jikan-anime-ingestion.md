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
