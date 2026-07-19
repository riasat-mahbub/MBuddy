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

## Phase 0 Context

**manami is anime-only.** Confirmed: zero manga entries among all 41,537 entries. All 10 source domains use anime-only URL paths. This is the anime ID backbone only.

10 source URLs extracted per entry: myanimelist.net/anime, anilist.co/anime, anidb.net/anime, kitsu.app/anime, anisearch.com/anime, livechart.me/anime, simkl.com/anime, animenewsnetwork.com/encyclopedia/anime.php, anime-planet.com/anime, animecountdown.com. Pattern coverage is 100%.

Manga ID mapping uses a separate approach: AniList `idMal` + Kitsu `/mappings` endpoint (`filter[externalSite]=myanimelist%2Fmanga`) + MangaUpdates.
