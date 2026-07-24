---
ID:             006
TYPE:           bug
NAME:           RateLimiter burst defect causes API 429s
SUMMARY:        RateLimiter burst defect causes API 429s
STATUS:         CLOSED
TAGS:           rate-limiting,burst,anilist
LINKS:          fix-commit=<pending>
---

## Description

RateLimiter allows rate_per_minute requests to fire at wire speed before any throttling, causing AniList to return 429 Too Many Requests. The fix: enforce inter-request spacing (60/rate gap) from the very first request, not just after the window fills.

## Resolution

Enforced inter-request spacing (min_gap = 60/rate) from the very first request, preventing burst behavior that caused AniList 429s.
