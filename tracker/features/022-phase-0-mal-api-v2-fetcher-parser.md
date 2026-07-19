---
ID:             022
TYPE:           feature
NAME:           Phase 0: MAL API v2 fetcher + parser
SUMMARY:        Phase 0: MAL API v2 fetcher + parser
STATUS:         CLOSED
TAGS:           phase-0,mal,ingestion
LINKS:          related-issue=001, fix-commit=6298a46
---

## Description

Build MAL API v2 fetcher and parser for Phase 0 expanded source discovery.

### Fetcher (`ingestion/fetch_mal.py`)
- Auth: `X-MAL-CLIENT-ID` header from `os.getenv('MAL_CLIENT_ID')` (loaded from `.env`)
- Base URL: `https://api.myanimelist.net/v2`
- Endpoints:
  - `GET /manga/{id}?fields=id,title,main_picture,alternative_titles,start_date,end_date,synopsis,mean,rank,popularity,num_list_users,num_scoring_users,nsfw,media_type,status,genres,num_volumes,num_chapters,authors{first_name,last_name},pictures,background,related_anime,related_manga,recommendations,serialization{name}`
  - `GET /anime/{id}?fields=id,title,main_picture,alternative_titles,start_date,end_date,synopsis,mean,rank,popularity,num_list_users,num_scoring_users,nsfw,media_type,status,genres,num_episodes,start_season,broadcast,source,average_episode_duration,rating,pictures,background,related_anime,related_manga,recommendations,studios,statistics`
- Rate limit: ~30-60 req/min
- Save raw JSON to `data/discovery/mal/{slug}_{medium}.json`

### Parser (`ingestion/parsers/parse_mal.py`)
- Input: MAL API v2 JSON format
- Output: canonical dict matching `ingestion/parsers/__init__.py` contract
- Key mappings: `id` → source_id and external_ids.mal, `title` → titles.romaji, `alternative_titles.en` → titles.en, `alternative_titles.ja` → titles.ja, `mean` → score (0-10 normalize ×10), `authors[]{first_name,last_name}` → staff (concatenate), `num_list_users`/`num_scoring_users` → popularity proxy
- Note: Jikan provides `streaming`, `trailer`, `broadcast`, `theme_songs` which MAL API v2 does not — those remain Jikan-only (see feature 016)

### Validation
Run against all 10 seed entries. Requires `MAL_CLIENT_ID` in `.env`.

## Resolution

Built MAL API v2 fetcher (ingestion/fetch_mal.py) + parser (ingestion/parsers/parse_mal.py). Uses X-MAL-CLIENT-ID header from .env. Validated 20/20 seed entries.
