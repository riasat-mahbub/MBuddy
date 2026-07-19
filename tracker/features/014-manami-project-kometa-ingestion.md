---
ID:             014
TYPE:           feature
NAME:           manami-project + Kometa ingestion
SUMMARY:        manami-project + Kometa ingestion
STATUS:         OPEN
TAGS:           ingestion,phase-2,mapping
LINKS:          
---

## Description

Download manami-project JSON (anime-offline-database). Parse sources URLs to extract provider IDs (MAL, AniDB, AniList, Kitsu, ANN, LiveChart, Simkl, Anime-Planet, AniSearch). Upsert into anime.external_id for all anime entries. For entries not in DB yet, create stub anime rows. Similarly process Kometa Anime-IDs JSON for additional mappings (AniDB→TVDb, IMDb, TMDb).
