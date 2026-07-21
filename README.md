# MBuddy — Unified Media Database

Canonical unified media database for cross-media recommendations (manga, anime, manhwa, games, movies, TV, novels). Current MVP: **manga + anime** with semantic search and recommendations.

**Stack**: PostgreSQL + pgvector + FastAPI + SQLAlchemy + local LLMs (BGE-M3) + GPT-4o-mini

---

## Setup

```bash
# Activate the project venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Register Jupyter kernel (so the notebook uses the venv's Python)
python -m ipykernel install --user --name mbuddy --display-name "MBuddy (venv)"
```

> Once the kernel is registered, open any notebook and select **Kernel → Change Kernel → MBuddy (venv)**.

## Ingestion Pipeline

Fetches raw JSON from 5 sources (AniList, Kitsu, MAL API v2, MangaUpdates, manami-project) with checkpointing, resume, and a companion Jupyter notebook.

### Data Layout

```
data/
├── full/                       # Canonical batch-fetched output
│   ├── anime/                  # One subdir per source
│   │   ├── anilist/            #   {slug}.json per entry
│   │   ├── kitsu/
│   │   ├── mal/
│   │   └── manami/
│   │       └── anime-offline-database.json
│   └── manga/
│       ├── anilist/
│       ├── kitsu/
│       ├── mal/
│       └── mangaupdates/
├── discovery/                  # Discovery samples (unchanged)
└── logs/                       # Per-run artifacts
    └── 20260721T143052/
        ├── progress.json       # Live checkpoint (resume source of truth)
        ├── fetch.jsonl         # NDJSON structured event stream
        └── summary.json        # Per-source stats
```

### CLI — `build_dataset.py`

```bash
# Fetch manga from AniList + Kitsu (output: data/full/)
python -m ingestion.build_dataset --medium manga --sources anilist,kitsu

# Resume a run (skips completed, retries failures)
python -m ingestion.build_dataset --medium anime --sources anilist,kitsu --resume

# Async with semaphore concurrency
python -m ingestion.build_dataset --medium manga --sources anilist,kitsu --async --concurrency 2

# All 4 sources for manga
python -m ingestion.build_dataset --medium manga \
    --sources anilist,kitsu,mal,mangaupdates \
    --client-id YOUR_MAL_CLIENT_ID
```

| Flag | Default | Description |
|------|---------|-------------|
| `--medium` | required | `anime` or `manga` |
| `--sources` | `anilist,kitsu,mal,mangaupdates` | Comma-separated |
| `--client-id` | — | MAL API v2 client ID |
| `--async` | off | Use async fetchers |
| `--sweep-dir` | `data/full` | Output directory |
| `--resume` | off | Resume from checkpoint |
| `--concurrency` | 1 | Max concurrent fetches (async only) |

### CLI — `dataset_seed.py`

```bash
python -m ingestion.dataset_seed anilist --medium manga
python -m ingestion.dataset_seed kitsu --medium anime
python -m ingestion.dataset_seed mal --medium anime --client-id KEY
python -m ingestion.dataset_seed mangaupdates
python -m ingestion.dataset_seed manami
python -m ingestion.dataset_seed all --client-id KEY
```

### Jupyter Notebook

```bash
source .venv/bin/activate
jupyter notebook notebooks/fetch_notebook.ipynb
```

9 cells covering: configure sources → run fetch (sync/async) → view summary → inspect failures → browse raw JSON → browse parsed canonical dict → retry failures → tail structured log.

### Resume Mechanics

- `progress.json` written after **every entry** — at most 1 entry of progress lost on crash
- `--resume` skips `completed` entries, retries all `failed` entries
- `SIGINT`/`SIGTERM` flushes immediately, prints resume command
- File existence on disk (`{slug}.json`) is the ultimate truth — progress.json is advisory

### Stopgaps

| Scenario | Protection |
|----------|-----------|
| Rate limited | Token-bucket per source (60s window). Async uses `asyncio.Lock` for concurrent safety. |
| HTTP 429 | Retry with `Retry-After`, 5 attempts |
| HTTP 504/502/503 | Exponential backoff 10→20→30→40→50s, 5 attempts |
| HTTP 500 | 3 retries at 5s flat |
| HTTP 404 | Return `None` immediately |
| Network timeout | 5 retries at 5→10→15→20→25s |
| Wrong MangaUpdates match | `rapidfuzz.token_set_ratio`: >=90 auto, 80-89 warn, <80 skip |
| Crash mid-fetch | Checkpoint after every entry |
| Ctrl+C | Graceful shutdown flushes progress, prints resume command |

### Testing Parsers

```bash
.venv/bin/python -m ingestion.parsers.test_parsers
```

Checks `data/full/` first, falls back to `data/discovery/`. Shows success/failure matrix and field comparison.

---

## Architecture

```
seed_entries.py ──► FetchOrchestrator ──► 5 SourceFetchers ──► data/full/
                         │                              │
                    ProgressTracker              5 Parsers (raw → canonical)
                    StructuredLogger                   │
                    SIGINT handler                canonical dicts
```

**Sources**: AniList (GraphQL, 90 rpm), Kitsu (REST, 60 rpm), MAL API v2 (REST, 45 rpm), MangaUpdates (REST, 15 rpm), manami-project (static JSON, 41k entries)

**Parsers**: Each source has a parser in `ingestion/parsers/` that transforms raw JSON into a unified canonical dict with 16 keys (titles, synopsis, status, genres, tags, staff, characters, relations, external_ids, scores, etc.)

---

## Database

```bash
make up              # Start PostgreSQL + pgvector (docker-compose)
make down            # Stop services
make migrate         # Run Alembic migrations
make api             # Start FastAPI dev server (uvicorn)
alembic revision --autogenerate -m "msg"   # Create migration
alembic upgrade head                       # Apply
```

### Schema

Per-medium (separate PostgreSQL schemas):
- `manga.*` — manga, alias, external_id, character, staff, relation, review, enrichment, embedding, plus junction tables (tag, genre, demographic)
- `anime.*` — same pattern (Phase 2)
- `shared.*` — genre, tag, tag_alias, demographic (cross-medium)

---

## Project Tracker

Track bugs, features, and issues in `tracker/`:

```bash
python scripts/tracker.py new bug "Description"
python scripts/tracker.py new feature "Name" --tags tag1,tag2
python scripts/tracker.py close tracker/bugs/001-slug.md --resolution "..."
```

Current phase: **Phase 0.5** (moved to Phase 1 — Manga Foundation next).
