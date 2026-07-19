---
ID:             021
TYPE:           feature
NAME:           Phase 0: Kitsu fetcher + parser
SUMMARY:        Phase 0: Kitsu fetcher + parser
STATUS:         CLOSED
TAGS:           phase-0,kitsu,ingestion
LINKS:          related-issue=001, fix-commit=399ea93
---

## Description

Build Kitsu fetcher and parser for Phase 0 expanded source discovery.

### Fetcher (`ingestion/fetch_kitsu.py`)
- Token bucket rate limiter: 60 req/min
- Base URL: `https://kitsu.io/api/edge`
- Endpoints:
  - `GET /manga/{id}` — core manga metadata
  - `GET /anime/{id}` — core anime metadata
  - `GET /manga/{id}/mappings?include=item` — external ID cross-refs
  - `GET /mappings?filter[externalSite]=myanimelist%2Fmanga&filter[externalId]={mal_id}&include=item` — lookup by MAL ID
  - `GET /manga?filter[text]={title}` — title search
- Save raw JSON to `data/discovery/kitsu/{slug}_{medium}.json`

### Parser (`ingestion/parsers/parse_kitsu.py`)
- Input: JSON:API format
- Output: canonical dict matching `ingestion/parsers/__init__.py` contract
- Key mappings: `data.attributes.titles.*`, `data.attributes.synopsis`, `data.attributes.averageRating` (string percentage → int), `data.attributes.chapterCount`, `data.attributes.volumeCount`, `data.relationships.mappings` → external_ids, `data.relationships.categories` → tags
- Handle nullable fields (`chapterCount`/`volumeCount` often null for ongoing series)

### Validation
Run against all 10 seed entries. Verify all produce valid canonical dicts.

## Resolution

Built Kitsu fetcher (ingestion/fetch_kitsu.py) + parser (ingestion/parsers/parse_kitsu.py). Uses MAL ID lookup + title search fallback. Validated 20/20 seed entries.
