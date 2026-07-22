---
ID:             003
TYPE:           bug
NAME:           crawl_mangaupdates helpers bypass RateLimiter
SUMMARY:        crawl_mangaupdates helpers bypass RateLimiter
STATUS:         CLOSED
TAGS:           rate-limiting,crawl
LINKS:          fix-commit=9e5b356
---

## Description

_fetch_genres and _fetch_total helper functions in crawl_mangaupdates made direct httpx calls without RateLimiter.wait(), potentially violating MangaUpdates 15 req/min limit. Fixed by passing rate_limiter parameter to both helpers.

## Resolution

Added rate_limiter parameter to _fetch_genres and _fetch_total, call await rate_limiter.wait() before each request.
