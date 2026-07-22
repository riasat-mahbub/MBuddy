---
ID:             002
TYPE:           bug
NAME:           Discovery pipeline: syntax errors and naming typos in crawl/probe scripts
SUMMARY:        Discovery pipeline: syntax errors and naming typos in crawl/probe scripts
STATUS:         CLOSED
TAGS:           discovery,bug,typo
LINKS:          
---

## Description

1. probe_mangaupdates.py line 81: extra closing brace '})' → ')'. 2. crawl_anilist.py line 129: PAGE_SIZE_REAL is undefined, should be PAGE_SIZE_EFFECTIVE. 3. crawl_kitsu.py: function named 'krawl_kitsu_manga' (typo), should be 'crawl_kitsu_manga'. Log message says 'Kitsuki' (typo). Unused constant PAGE_LIMIT_EFFECTIVE.

## Resolution

Fixed: probe line 81 brace, crawl_anilist PAGE_SIZE_REAL→PAGE_SIZE_EFFECTIVE, crawl_kitsu function rename krawl→crawl, Kitsuki→Kitsu typo.
