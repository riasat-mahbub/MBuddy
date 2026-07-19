---
ID:             008
TYPE:           feature
NAME:           MangaUpdates ingestion
SUMMARY:        MangaUpdates ingestion
STATUS:         OPEN
TAGS:           ingestion,phase-1,mangaupdates
LINKS:          
---

## Description

For each manga entry (type=manga/manhwa/manhua), search MangaUpdates API POST /v1/series/search by title. Fuzzy match author+title to get MU series_id. Fetch GET /v1/series/{id} for: status, year, demographic, authors, genres, categories (with vote counts), latest_chapter, licensed, description. Populate external_id(provider='mangaupdates').
