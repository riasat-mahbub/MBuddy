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

Script to ingest all manga from AniList via GraphQL Page query. TAG-FIRST DEPRIORITIZATION: User recommendations are optional/validation-only. PRIMARY FOCUS: Parse tags[].rank (0-100 scored tags — richest tag signal available) into manga.manga_tag junction table with source='anilist' and rank preserved. Extract: titles, synopsis, status, chapters, volumes, genres, tags (with rank), staff, characters, externalLinks. User recommendations can still be ingested as validation data to compare tag-based recs against user recs. Uses idMal for external_id(mal). Idempotent upsert via ON CONFLICT on external_id(anilist). Resume support via cursor file.
