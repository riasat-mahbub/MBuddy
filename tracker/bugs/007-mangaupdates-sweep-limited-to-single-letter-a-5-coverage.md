---
ID:             007
TYPE:           bug
NAME:           MangaUpdates sweep limited to single letter a — <5% coverage
SUMMARY:        MangaUpdates sweep limited to single letter a — <5% coverage
STATUS:         CLOSED
TAGS:           mangaupdates,discovery,incomplete
LINKS:          fix-commit=<pending>, fix-commit=HEAD
---

## Description

crawl_mangaupdates_sweep uses SEARCH_LETTER=a single prefix, only capturing titles matching 'a'. MU requires a search term; need to iterate all 36 alphanumeric prefixes (a-z,0-9). Also state corruption: only 1 genre x 1 type processed before marking finished. Result: only 2,225 entries instead of ~50k+.

## Resolution

Added outer loop over 36 alphanumeric prefixes (a-z, 0-9) instead of single letter 'a'. Added state migration for old corrupt state that had finished=true after only 1 genre x 1 type.

Final fix: recursive letter-prefix enumeration with 3-char depth cap, pure-letter subdivision only (digits can't be subdivided), corrupt state auto-detection on resume.
