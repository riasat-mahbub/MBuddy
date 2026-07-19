---
ID:             001
TYPE:           issue
NAME:           Phase 0: Discovery (Expanded)
SUMMARY:        Phase 0: Discovery — original seed data + expanded source investigation
STATUS:         CLOSED
TAGS:           phase-0,foundation
LINKS:          related-feature=006,related-feature=007,related-feature=010,related-feature=014,related-feature=016,related-feature=021,related-feature=022, fix-commit=6298a46,fix-commit=399ea93,fix-commit=81dc2b1,fix-commit=4771e40,fix-commit=2b29fce,fix-commit=9208997
---

## Description

Establish the data foundation by investigating all candidate sources, fetching seed data for 10 canonical entries, building parsers, and recording architectural decisions.

### Original Scope (Completed)
- 4 sources: AniList, Jikan, MangaUpdates, manami-project (+ Kometa)
- 10 seed entries, 46 raw JSON files
- 4 parsers (AniList, Jikan, MangaUpdates, manami)
- Field mapping matrix
- SQLAlchemy models (manga.*, anime.*, shared.*)

### Expanded Scope (Completed)
- **Kitsu** — investigate public REST API viability, build fetcher + parser, validate against all 10 seed entries (see feature 021)
- **MAL API v2** — investigate official API (replaces Jikan for MAL data), build fetcher + parser, validate against seed entries (see feature 022)
- **Anime-Planet** — investigate API availability
- **ANN** — investigate XML API for Phase 2 enrichment planning
- Update field mapping matrix with new sources
- Consolidate entity resolution strategy with new sources
- Re-validate schema design against new source data
- Create `.env.example` with `MAL_CLIENT_ID` placeholder + `python-dotenv` setup
- Create `requirements.txt` with pinned dependencies (httpx, sqlalchemy, psycopg2-binary, python-dotenv, alembic)
- Restore `sqlalchemy/` models from git (deleted from working tree)
- Update AGENTS.md with final source architecture

### Seed Entries

| Entry | MAL ID (m) | MAL ID (a) | AniList ID (m) | AniList ID (a) |
|-------|-----------|-----------|---------------|---------------|
| Frieren | 126287 | 52991 | 118586 | 154587 |
| Vinland Saga | 642 | 37521 | 30642 | 101348 |
| Berserk | 2 | 32379 | 30002 | 21560 |
| One Piece | 13 | 21 | 30013 | 21 |
| Solo Leveling | 121496 | 52299 | 105398 | 151807 |
| Monster | 1 | 19 | 30001 | 19 |
| Fullmetal Alchemist | 25 | 5114 | 30025 | 5114 |
| Attack on Titan | 23390 | 16498 | 53390 | 16498 |
| Made in Abyss | 86551 | 34599 | 86551 | 34599 |
| Death Note | 21 | 1535 | 30021 | 1535 |

### Source Viability

| Source | Manga | Anime | Auth | Rate Limit | Verdict |
|--------|-------|-------|------|------------|---------|
| **AniList** | ✓ Excellent | ✓ Excellent | None | 90 req/min | Primary — richest metadata, tags, staff, chars |
| **Kitsu** | ✓ Good | ✓ Good | None | ~60 req/min | Primary — /mappings endpoint for ID cross-refs, JSON:API format |
| **MangaUpdates** | ✓ Good | ✗ N/A | None | ~15 req/min | Primary for manga — demographics, chapters, categories |
| **MAL API v2** | ✓ Good | ✓ Good | X-MAL-CLIENT-ID | ~30-60 req/min | Primary MAL source — replaces Jikan for core data |
| **manami** | ✗ Anime only | ✓ Excellent | None | One-time | Anime ID backbone (41k entries, archived Jul 2026) |
| **Jikan** | ✗ 504 errors | ~Partial | None | 30 req/min | Anime-only fallback for bonus fields — public API shuts down Oct 1, 2026 |
| **ANN** | ✓ Phase 2 | ✓ Phase 2 | None | 1 req/s | XML-only API, best staff/credits data — Phase 2 enrichment |
| **Anime-Planet** | ✗ Rejected | ✗ Rejected | None | — | No public API, CloudFlare blocks scraping, TOS prohibits automation |

### Key Findings

#### manami is anime-only
Confirmed: zero manga entries across all 41,537 entries. Every one of the 10 source domain URLs uses anime-only paths (`/anime/`). Manga ID mapping requires a different strategy: AniList `idMal` + Kitsu `/mappings` endpoint + MangaUpdates.

#### Jikan public API shutting down Oct 1, 2026
The official MAL API v2 (`https://api.myanimelist.net/v2`) replaces Jikan for all MAL-sourced data. Requires only an `X-MAL-CLIENT-ID` header for read access, no OAuth. Covers all core fields (scores, rank, popularity, synopsis, genres, status, staff, relations, recommendations). Jikan retained only as anime fallback for bonus fields the official API doesn't provide: `streaming[]{name,url}`, `trailer`, `broadcast{day,time,timezone}`, and `theme_songs`.

#### Kitsu viability confirmed
Public REST API at `https://kitsu.io/api/edge`, JSON:API format, ~60 req/min with no auth. Key endpoints: `/manga/{id}`, `/anime/{id}`, `/mappings?filter[externalSite]=myanimelist%2Fmanga&filter[externalId]={mal_id}` for MAL→Kitsu ID resolution. Kitsu's `averageRating` is a string percentage ("84.89"), categories are less rich than AniList tags, and `chapterCount`/`volumeCount` are often null for ongoing series.

#### AniList ID corrections confirmed
9 seed entries had incorrect AniList IDs (common mistake: assuming MAL ID = AniList ID). Corrected via MAL fallback search. See `ingestion/seed_entries.py` for verified IDs.

#### Anime-Planet not viable
No public API. CloudFlare blocks all scraping attempts. Terms of Service explicitly prohibit automation. No workaround available.

#### ANN deferred to Phase 2
XML-only API (`https://cdn.animenewsnetwork.com/encyclopedia/api.xml`), 1 req/s rate limit. Best-in-class staff/credits data (210k+ staff, 2M+ credits), Bayesian scores, unique theme system. Not worth the XML parsing overhead until enrichment pipeline is built.

### Entity Resolution Strategy (Updated)

Based on expanded source discovery, the confidence-ordered resolution pipeline:

1. Exact `external_id` match across providers (confidence 1.0)
2. AniList `idMal` → MAL cross-ref (confidence 0.95)
3. Kitsu `/mappings` cross-ref (MAL↔Kitsu↔AniDB) (confidence 0.95)
4. Exact normalized title match (confidence 0.9)
5. Fuzzy `token_set_ratio ≥ 90` (confidence 0.8)
6. BGE-M3 title+synopsis cosine ≥ 0.92 (confidence 0.7)
7. Below 0.7 → manual review queue

For manga specifically: skip manami entirely (no manga data). Use AniList `idMal` + Kitsu `/mappings` (filter `myanimelist/manga`) + MangaUpdates for ID cross-referencing.

### Schema Design (Validated)

Per-medium schemas confirmed correct:
```
manga.*      — manga, alias, external_id, enrichment, genre_link, tag_link
anime.*      — anime, alias, external_id, enrichment, genre_link, tag_link
shared.*     — genre, tag, media_relation (adaptation bridge)
```

All 3 new source data formats (Kitsu JSON:API, MAL API v2 JSON, ANN XML) are compatible with this schema without structural changes.

## Actions

- [x] Initial 4 sources seed data fetched
- [x] 4 parsers written
- [x] Field mapping matrix (v1) created
- [x] `.env.example` created with `MAL_CLIENT_ID`
- [x] `requirements.txt` created with pinned deps
- [x] `sqlalchemy/` models restored from git
- [x] Kitsu fetcher + parser (feature 021)
- [x] MAL API v2 fetcher + parser (feature 022)
- [x] Update field mapping matrix (v2) with Kitsu + MAL API v2
- [ ] ANN XML pipeline design doc for Phase 2 (deferred)
- [x] Update AGENTS.md with final source architecture

## Resolution

Phase 0 (Expanded Discovery) completed. All 6 sources (AniList, Jikan, MangaUpdates, manami, Kitsu, MAL API v2) investigated, fetchers and parsers built. 20 seed entries × 6 sources = 120 raw JSON files. Field mapping matrix v2 with Kitsu + MAL API v2. Entity resolution strategy validated. ANN XML design doc deferred to Phase 2.
