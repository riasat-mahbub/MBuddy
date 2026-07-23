---
ID:             038
TYPE:           feature
NAME:           AniList pagination ceiling bypass + MU force recrawl
SUMMARY:        Bypass AniList 5000-entry Page ceiling with monthly date-based pagination; add force parameter to MangaUpdates sweep
STATUS:         CLOSED
TAGS:           anilist,mangaupdates,pagination,discovery,phase-0.5
LINKS:          fix-commit=97822ef,fix-commit=2b23a9b,notebook-commit=1db22b9
---

## Description

### AniList 5000-entry pagination ceiling

AniList's GraphQL `Page` query has a hard 5000-record limit. At
`perPage=50`, page 101 returns HTTP 400. The `id_greater` filter does
not exist in AniList's schema (confirmed from official docs — only
`id`, `id_not`, `id_in`, `id_not_in` are available for the ID field).

**Solution**: Monthly date-based slicing via `startDate_greater` /
`startDate_lesser` (FuzzyDateInt: YYYYMMDD). Each month has ~800
entries max — well under the 5000 ceiling. The crawler iterates
1900-01 through 2030-12, paginating within each month.

State format: `{year, month, page, finished}` — auto-migrates from
old page-based state.

### MangaUpdates force recrawl

Added `force` parameter to `crawl_mangaupdates_sweep()`. When a
sweep finishes, `crawl_state` is marked `finished: true`. Previously
the only way to re-run was manually clearing the DB row. Now passing
`force=True` resets the finished state and starts a fresh sweep.

### Kitsu pagination

Confirmed Kitsu has no offset ceiling (tested past 38000+ in notebook
output). No code changes needed — documented in notebook.

## Resolution

Three commits:
- `97822ef` — AniList monthly date-based pagination
- `2b23a9b` — MangaUpdates force parameter
- `1db22b9` — Notebook updates (FORCE_RECRAWL toggle, docs)
