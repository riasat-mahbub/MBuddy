---
ID:             006
TYPE:           feature
NAME:           AniList manga ingestion
SUMMARY:        AniList manga ingestion
STATUS:         OPEN
TAGS:           ingestion,phase-1,anilist
LINKS:          
---

## Description

Script to ingest all manga from AniList via GraphQL Page query. Extract: titles, synopsis, status, chapters, volumes, genres, tags (with rank), staff (with role), characters (with role), externalLinks (for MAL/MU IDs), relations, recommendations. Uses idMal to populate external_id(mal). Idempotent upsert via ON CONFLICT on external_id(anilist). Resume support via cursor file.
