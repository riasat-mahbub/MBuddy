# Ingestion Pipeline — Fetching Anime & Manga Data

Fetches raw JSON from 5 sources (AniList, Kitsu, MAL, MangaUpdates, manami)
with checkpointing, resume, and a companion Jupyter notebook for
monitoring and inspection.

---

## Setup

```bash
# Activate the project venv
source .venv/bin/activate

# Install dependencies (if not already done)
pip install -r requirements.txt
```

## Data Layout

```
data/
├── full/                       # Canonical batch-fetched output
│   ├── anime/                  # One subdir per source
│   │   ├── anilist/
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
└── logs/                       # Per-run checkpoint + structured logs
    └── 20260721T143052/
        ├── progress.json       # Live checkpoint (resume source of truth)
        ├── fetch.jsonl         # NDJSON event stream
        └── summary.json        # Per-source stats
```

## CLI — `build_dataset.py`

One command to fetch across multiple sources for a medium.

```bash
# Fetch manga from AniList + Kitsu (default: data/full/)
python -m ingestion.build_dataset --medium manga --sources anilist,kitsu

# Resume from a previous run (retries failures, skips completed)
python -m ingestion.build_dataset --medium anime --sources anilist,kitsu,mal --resume

# Async with concurrency (rate-limited via asyncio.Lock)
python -m ingestion.build_dataset --medium manga --sources anilist,kitsu --async --concurrency 2

# Full manga fetch across 4 sources (requires MAL client ID)
python -m ingestion.build_dataset --medium manga \
    --sources anilist,kitsu,mal,mangaupdates \
    --client-id YOUR_MAL_CLIENT_ID
```

| Flag | Default | Description |
|------|---------|-------------|
| `--medium` | required | `anime` or `manga` |
| `--sources` | `anilist,kitsu,mal,mangaupdates` | Comma-separated source list |
| `--client-id` | — | MAL API v2 client ID (required for `mal`) |
| `--async` | off | Use async fetchers |
| `--sweep-dir` | `data/full` | Output directory |
| `--resume` | off | Resume from last checkpoint |
| `--concurrency` | 1 | Max concurrent fetches per source (async only) |

## CLI — `dataset_seed.py`

Per-source seeding (original CLI, unchanged behavior).

```bash
python -m ingestion.dataset_seed anilist --medium manga
python -m ingestion.dataset_seed kitsu --medium anime
python -m ingestion.dataset_seed mal --medium manga --client-id KEY
python -m ingestion.dataset_seed mangaupdates
python -m ingestion.dataset_seed manami
python -m ingestion.dataset_seed all --client-id KEY
```

Add `--sweep-dir data/full` to write to the canonical output directory.

## Jupyter Notebook

```bash
source .venv/bin/activate
jupyter notebook ingestion/fetch_notebook.ipynb
```

The notebook has 9 cells:
1. **Setup** — imports and logging
2. **Configure** — pick medium, sources, concurrency, resume flag
3. **Run fetch** — sync or async execution with progress output
4. **Summary** — per-source success/failure table
5. **Failures** — list failed slugs with reasons
6. **Inspect raw JSON** — pick source + slug, view key fields
7. **Inspect parsed output** — run parser, view canonical dict
8. **Retry failures** — show failed entries for re-run
9. **Log viewer** — tail the last 30 structured log events

## How Resume Works

1. Every entry completion/failure is written to `progress.json`
2. `--resume` loads the latest progress file
3. Entries marked `completed` are skipped
4. Previously `failed` entries are **retried** (no distinction between
   transient and permanent — wrong IDs fail again and stay visible)
5. `SIGINT`/`SIGTERM` flushes progress instantly and prints the resume command

## Stopgaps

| Scenario | Protection |
|----------|-----------|
| Rate limit hit | Token-bucket per source (sliding 60s window). Async path uses `asyncio.Lock` for concurrent safety. |
| HTTP 429 | Retry with `Retry-After` header, 5 attempts |
| HTTP 504/502/503 | Retry with exponential backoff (10→20→30→40→50s), 5 attempts |
| HTTP 500 | Retry 3 times at 5s flat backoff |
| HTTP 404 | Return `None` immediately (ID is wrong) |
| Network timeout | Retry 5 times at 5→10→15→20→25s |
| Crash mid-fetch | At most 1 unsaved entry. `--resume` picks up from checkpoint. |
| Wrong MU match | `rapidfuzz.token_set_ratio` — >=90 auto, 80-89 warn, <80 skip |
| Ctrl+C/Ctrl+Z | `SIGINT`/`SIGTERM` handler flushes progress, prints resume command |

## Testing Parsers

```bash
.venv/bin/python -m ingestion.parsers.test_parsers
```

This runs all parsers against fetched data (checks `data/full/` first,
falls back to `data/discovery/`). Shows success/failure matrix and field
comparison across sources.
