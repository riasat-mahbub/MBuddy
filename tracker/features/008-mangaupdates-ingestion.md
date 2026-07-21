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

For each manga entry (type=manga/manhwa/manhua), search MangaUpdates API POST /v1/series/search by title. Fuzzy match author+title to get MU series_id. Fetch GET /v1/series/{id} for: status, year, demographic, authors, genres, categories (with vote counts), latest_chapter, licensed, description. TAG-FIRST: Populate categories (voted tags) into manga.manga_tag junction table with source='mangaupdates' and votes preserved (normalized to 0-100 for confidence). Populate demographic into manga.manga_demographic. Only user recommendations (recommendations[]) are ingested (skip category_recommendations — algorithmic noise). Populate external_id(provider='mangaupdates').
