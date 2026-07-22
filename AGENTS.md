# AGENTS.md — Unified Media Database (MBuddy)

## Project Overview
Building a canonical unified media database for intelligent cross-media recommendations (manga, anime, manhwa, games, movies, TV, novels). Current MVP: **manga + anime** with semantic search and recommendations.

**Architecture**: PostgreSQL + pgvector (semantic search) + FastAPI (API) + SQLAlchemy (ORM) + Alembic (migrations) + local LLMs (BGE-M3 embeddings) + API LLM (GPT-4o-mini for enrichment).

---

## Directory Structure
```
MBuddy/
├── api/                 # FastAPI application
│   ├── dependencies/    # DB session, auth, pagination
│   ├── models/          # Pydantic request/response schemas
│   ├── routes/          # API endpoints
│   └── schemas/         # Shared schema definitions
├── ingestion/           # Data ingestion & ETL pipeline
│   ├── database.py      # SQLite-backed raw_data + crawl_state tables
│   ├── retry.py         # RateLimiter + retry_request (async-only, dispatch table)
│   ├── parsers/         # Source-specific raw→canonical transformers
│   │   ├── parse_anilist.py / parse_kitsu.py / parse_mal.py
│   │   └── parse_mangaupdates.py / parse_manami.py
│   ├── fetchers/        # Self-contained async HTTP fetchers (no base class)
│   │   ├── fetch_anilist.py / fetch_kitsu.py / fetch_mal.py
│   │   └── fetch_mangaupdates.py / fetch_manami.py
│   └── discovery/       # Discovery crawlers (bulk paginated, async-only)
│       └── crawl_mangaupdates.py
├── legacy/              # Deprecated Phase 0 scripts (import via legacy.*)
│   ├── ingestion/
│   │   ├── dataset_seed.py    # Per-source seed functions (old sync pipeline)
│   │   ├── build_dataset.py   # Multi-source builder
│   │   ├── seed_entries.py    # SeedEntry dataclass + SEED_ENTRIES
│   │   ├── test_parsers.py    # Parser validation matrix
│   │   └── logging_config.py  # stdout logging helper
│   └── scripts/
│       ├── generate_report.py # Cross-source Plotly HTML report
│       └── build_notebook.py  # Cross-source analysis notebook builder
├── data/
│   ├── ingestion.db     # SQLite DB (raw_data, crawl_pages, crawl_state, ...)
│   └── full/            # Large static datasets (manami full dump)
├── docs/                # Generated docs
│   └── field_mapping_matrix.md
├── tracker/             # Project tracker (bugs/features/issues)
│   └── scripts/tracker.py
└── scripts/             # Utility scripts (use async-only ingestion API)
```

---

## Key Commands

```bash
# Development
make up              # Start PostgreSQL + pgvector (docker-compose)
make down            # Stop services
make migrate         # Run alembic migrations
make api             # Start FastAPI dev server (uvicorn)

# Ingestion (Python API — async-only, always use asyncio.run())
python -c "
import asyncio
from ingestion.fetchers.fetch_anilist import AniListMangaFetcher
async def go():
    f = AniListMangaFetcher()
    data = await f.fetch_by_id(105398)
    await f.close()
    print(data['data']['Media']['title']['romaji'])
asyncio.run(go())
"                                   # Fetch single entry from AniList
python -c "
import asyncio
from ingestion.discovery.crawl_mangaupdates import crawl_mangaupdates_sweep
asyncio.run(crawl_mangaupdates_sweep())
"                                   # Crawl all MangaUpdates entries
python scripts/resolve_v2.py                                     # Resolve entry cross-IDs

# Legacy (Phase 0 validation scripts, kept for reference)
python -m legacy.ingestion.test_parsers                          # Test all parsers (filesystem-based)
python legacy/scripts/generate_report.py                         # Generate cross-source report
python -c "
from legacy.ingestion.dataset_seed import seed_anilist
seed_anilist('manga')
"                                   # Legacy seed (sync, uses filesystem paths)

# Database
alembic revision --autogenerate -m "msg"   # Create migration
alembic upgrade head                       # Apply migrations
alembic downgrade -1                       # Rollback

# Tracker
python scripts/tracker.py new feature "Name" --tags tag1,tag2
python scripts/tracker.py close tracker/features/NNN-name.md --resolution "..." --links fix-commit=abc123
python scripts/tracker.py rebuild
```

---

## Data Sources & Access

| Source | Type | Auth | Rate Limit | Notes |
|--------|------|------|------------|-------|
| **AniList** | GraphQL | None | 90 req/min | Primary metadata; rich tags, staff, chars |
| **Kitsu** | REST (JSON:API) | None | ~60 req/min | Primary — `/mappings` endpoint for ID cross-refs |
| **MangaUpdates** | REST | None | ~15 req/min | Manga demographics, chapters, categories |
| **MAL API v2** | REST | X-MAL-CLIENT-ID | ~30-60 req/min | Primary MAL source — replaces Jikan for core data |
| **manami-project** | Static JSON | None | One-time | **Anime only.** 41k entries (archived Jul 2026) |
| **Jikan** | REST | None | 30 req/min | **Shutting down Oct 1, 2026.** Anime-only fallback for bonus fields (streaming, trailer, broadcast, themes). Manga endpoint 504s. |
| **ANN** | XML | None | 1 req/s | Phase 2 enrichment — staff/credits, Bayesian scores |
| **Kometa** | Static JSON | None | One-time | AniDB→TVDb/IMDb/TMDb cross-refs |

**Key URLs:**
- AniList: `https://graphql.anilist.co`
- Kitsu: `https://kitsu.io/api/edge`
- MangaUpdates: `https://api.mangaupdates.com/v1`
- MAL API v2: `https://api.myanimelist.net/v2`
- Jikan v4: `https://api.jikan.moe/v4`
- manami releases: `https://github.com/manami-project/anime-offline-database/releases`
- ANN: `https://cdn.animenewsnetwork.com/encyclopedia/api.xml`

---

## Phase 0 Discoveries (Critical)

### AniList ID Corrections
Many seed entries had wrong AniList IDs. Corrected via MAL fallback search:
| Entry | Wrong ID | Correct ID | Method |
|-------|----------|------------|--------|
| Frieren anime | 52991 | **154587** | MAL 52991 → AniList |
| Solo Leveling manga | 105231 | **105398** | Title search |
| Attack on Titan manga | 30090 | **53390** | MAL 23390 → AniList |
| FMA manga | 30001 | **30025** | MAL 25 → AniList |
| Berserk 2016 anime | 101922 | **21560** | Title search |
| Death Note manga | 30004 | **30021** | MAL 21 → AniList |
| Vinland Saga manga | 85142 | **30642** | MAL 642 → AniList |
| Made in Abyss manga | 86284 | **86551** | Title search |
| Monster manga | 30001 | **30001** | Correct (coincidentally Monster) |

**Rule**: Never trust MAL IDs as AniList IDs. Always verify via `idMal` field or MAL→AniList search.

### Source Reliability
| Source | Manga | Anime | Notes |
|--------|-------|-------|-------|
| AniList | ✓ Excellent | ✓ Excellent | Primary source; `idMal` field gives MAL ID |
| Kitsu | ✓ Good | ✓ Good | Primary source; `/mappings` for ID cross-refs |
| MangaUpdates | ✓ Good | ✗ N/A | Best for demographics, chapter counts |
| MAL API v2 | ✓ Good | ✓ Good | Primary MAL source; replaces Jikan |
| manami | ✗ Anime only | ✓ Excellent | 41k entries; archived Jul 2026 |
| Jikan | ✗ 504 errors | ~Partial | Anime-only fallback; shuts down Oct 1, 2026 |

### Schema Decisions from Field Mapping
- **Status**: Canonical enum `finished/releasing/hiatus/cancelled/upcoming` + mapping table
- **Scores**: Store raw (0-100 for AniList, 0-10 for Jikan/MU) + normalized 0-100
- **Tags**: AniList has `rank` 0-100; MU has `votes`; store source-attributed
- **Staff names**: "Surname Given" (MU) vs "Given Surname" (AniList) — normalize on ingest
- **External IDs**: Single `external_id` table per schema with `(provider, provider_id)` PK

---

## Schema Design (Per-Medium Schemas)
```
manga.*           # manga.manga, manga.alias, manga.external_id, manga.enrichment...
anime.*           # anime.anime, anime.alias, anime.external_id, anime.enrichment...
shared.*          # shared.genre, shared.tag (referenced by both)
```
**Why separate schemas**: Different columns per medium (episodes vs chapters), cleaner queries, independent migrations, clear ownership.

**Cross-medium bridge**: `shared.media_relation (source_schema, source_id, target_schema, target_id, relation_type)` — primary relation: `adaptation` (manga→anime).

---

## Ingestion Pipeline Patterns

### Retry Utilities (`ingestion/retry.py`)
- `RateLimiter` class: per-source `rate_per_minute`, async-only (`wait()`) with asyncio.Lock
- `retry_request()`: async function wrapping httpx.AsyncClient with 5-attempt backoff
- Dispatch table `_RETRY_DELAY` maps status codes (429, 500, 502, 503, 504) to named delay functions (`_delay_429`, `_delay_5xx`)
- All constants named: `RATE_WINDOW`, `MAX_RETRIES`, `BACKOFF_429_DEFAULT`, `BACKOFF_5XX_BASE`, `BACKOFF_500`, `BACKOFF_REQUEST_ERROR_BASE`

### Fetcher Pattern (self-contained, async-only, no base class)
Each fetcher owns its own `httpx.AsyncClient` + composes `RateLimiter` from `retry.py`:
- **All methods are async** — no sync variants, no `async_mode` param
- Pure data methods (`fetch_by_id`, `search_by_mal_id`, `full_fetch`, etc.) — no DB coupling
- AniList/Kitsu: `crawl_all()` for paginated discovery (writes to `crawl_pages` + `crawl_state` via `database.py`)
- Explicit `close()` (async) — no context manager protocol
- `ManamiFetcher`: static JSON dump, no network calls beyond initial `download()`
- No `data_dir` or `db_path` params — DB calls are handled by callers

### Parser Contract (`ingestion/parsers/*.py`)
Each parser: `raw_dict → canonical_dict` with these keys:
```python
{
    "source": "anilist|mangaupdates|manami|kitsu|mal",
    "source_id": str,
    "media_type": "anime|manga",
    "titles": {"en": ..., "ja": ..., "romaji": ..., "synonyms": [...]},
    "synopsis": str,
    "status": str,  # raw enum value
    "genres": [str],
    "tags": [{"name": str, "rank": float|None, "votes": int|None}],
    "external_ids": {"anilist": ..., "mal": ..., "mangaupdates": ...},
    "staff": [{"name": str, "role": str, "image_url": str}],
    "characters": [{"name": str, "role": str, "description": str}],
    # type-specific:
    "chapters": int, "volumes": int,          # manga
    "episodes": int, "duration": int,         # anime
}
```

### Entity Resolution Strategy
1. Exact `external_id` match across providers (confidence 1.0)
2. AniList `idMal` → MAL cross-ref (confidence 0.95)
3. Kitsu `/mappings` cross-ref (MAL↔Kitsu↔AniDB) (confidence 0.95)
4. Exact normalized title match (confidence 0.9)
5. Fuzzy title `token_set_ratio ≥ 90` (confidence 0.8)
6. BGE-M3 title+synopsis cosine ≥ 0.92 (confidence 0.7)
7. Below 0.7 → manual review queue

---

## Enrichment & Embeddings

| Model | Use Case | Dim | Deployment |
|-------|----------|-----|------------|
| **BGE-M3** | General similarity (title+synopsis+tags+enrichment) | 1024 | Local (GPU for batch, CPU for serving) |
| **BGE-large-en-v1.5** | Long docs (reviews, long synopses) | 1024 | Local |
| **GPT-4o-mini** | LLM enrichment (tone, pace, themes, content ratings) | — | API ($0.15/M tokens) |

**Enrichment JSON schema**:
```json
{
  "pace": "very_slow|slow|moderate|fast|very_fast",
  "tone": ["melancholic", "hopeful", "dark", "whimsical"],
  "ending_type": "happy|bittersweet|tragic|open|ambiguous|cliffhanger",
  "focus": ["character", "plot", "worldbuilding", "action", "philosophy", "romance"],
  "themes": [{"name": "identity", "score": 0.92}],
  "content_ratings": {"violence": 0.6, "gore": 0.3, "sexual": 0.1, "psychological": 0.8},
  "emotional_trajectory": ["hopeful_start", "dark_middle", "bittersweet_end"],
  "narrative_style": ["nonlinear", "multi_pov", "unreliable_narrator"]
}
```

---

## Tracker Conventions

| Folder | OPEN Means | CLOSED Means |
|--------|------------|--------------|
| `features/` | Not implemented / in progress | Shipped (add resolution + commit) |
| `issues/` | Unresolved concern / open ADR | Resolved / decided (ADR) |
| `bugs/` | Unfixed defect | Fixed (add resolution + commit) |

**Current Phase**: Phase 0 (Expanded Discovery) — **COMPLETED**. Pipeline refactored to async-only, legacy files moved to `legacy/`. Ready for Phase 1 (Manga Foundation).

### Current Structure
- 5 fetchers (async-only, no sync variants): AniList, Kitsu, MAL API v2, MangaUpdates, manami
- 5 parsers with medium-specific logic: AniList, Kitsu, MAL, MangaUpdates, manami
- All pipeline code is async-only — use `asyncio.run()` for calling
- Discovery crawlers: `crawl_all()` on AniList/Kitsu fetchers + `crawl_mangaupdates_sweep()` module-level function
- Raw data stored in SQLite `raw_data` table (no filesystem IO)
- Phase 0 seed/build/test validation moved to `legacy/ingestion/`
- Phase 0 report scripts moved to `legacy/scripts/`
- Field mapping matrix v2 with all sources
- Entity resolution strategy validated with Kitsu `/mappings` + MAL API v2 `id` cross-refs

### Refactoring Decisions (Jul 2026)
- **Async-only pipeline**: Removed sync variants (`retry_request`, `wait_if_needed`, sync fetcher methods). All I/O is async. Simplifies code, allows concurrent requests in Phase 1.
- **Dispatch table retry**: Replaced if-chain with `_RETRY_DELAY` dict mapping status codes to delay functions. Open/Closed principle — new status codes just add a dict entry.
- **Legacy isolation**: Phase 0 seed/build/test validation moved to `legacy/` with updated import paths. Main `ingestion/` is clean for Phase 1.

---

## Key Files to Reference

| File | Purpose |
|------|---------|
| `docs/field_mapping_matrix.md` | Source→canonical field mapping |
| `legacy/ingestion/seed_entries.py` | 40 seed entries with cross-referenced IDs |
| `legacy/ingestion/test_parsers.py` | Runs all parsers, prints comparison matrix |
| `db/models/manga.py` | Manga schema (source of truth) |
| `tracker/issues/006-adr-enrichment-quality-metrics.md` | Open ADR: how to measure enrichment quality |
| `tracker/issues/007-adr-mangaupdates-fuzzy-matching-threshold.md` | Open ADR: MU match thresholds |
