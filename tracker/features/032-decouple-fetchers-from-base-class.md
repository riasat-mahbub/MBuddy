---
ID:             032
TYPE:           feature
NAME:           Decouple fetchers from base class
SUMMARY:        Decouple fetchers from base class
STATUS:         CLOSED
TAGS:           refactor,fetchers,retry
LINKS:          fix-commit=56c60b4,fix-commit=b8b2ebc,fix-commit=d9b03e1,fix-commit=7dc25a6,fix-commit=58417f4,fix-commit=8e552a4
---

## Description

Remove SourceFetcher base class (base.py). Create shared retry.py with RateLimiter + retry_request functions. Each fetcher becomes self-contained with its own httpx client, composing RateLimiter. AniList/Kitsu add crawl_all() methods. Dataset seed functions use database.py directly (no data_dir param). Delete base.py, crawl_anilist.py, crawl_kitsu.py.

## Resolution

All 10 steps completed: retry.py created, all 5 fetchers rewritten as self-contained, base.py/crawl_anilist/crawl_kitsu deleted, crawl_mangaupdates updated to use retry.py, dataset_seed/build_dataset updated to use database.py directly (no data_dir), notebook updated, AGENTS.md updated.
