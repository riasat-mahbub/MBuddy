---
ID:             033
TYPE:           feature
NAME:           Async-only pipeline + legacy isolation
SUMMARY:        Async-only pipeline + legacy isolation
STATUS:         CLOSED
TAGS:           refactor,pipeline,async
LINKS:          fix-commit=cc21a05,fix-commit=8fc76cc,fix-commit=cc7432d,fix-commit=6926f5b,fix-commit=9e5b356,fix-commit=7d39d8e,fix-commit=075056e
---

## Description

Full refactor: move Phase 0 seed/build/test to legacy/, drop sync retry and fetcher methods, replace retry if-chain with dispatch table, fix crawl_mangaupdates rate limiter bypass, convert all scripts to async.

## Resolution

All 5 phases completed: legacy files moved to legacy/ with updated imports, sync retry/fetcher methods removed, retry if-chain replaced with _RETRY_DELAY dispatch table, crawl_mangaupdates RateLimiter bypass fixed, all scripts converted to async, AGENTS.md updated.
