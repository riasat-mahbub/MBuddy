---
ID:             005
TYPE:           bug
NAME:           tqdm bool() TypeError crashes crawl_all when progress bar lacks iterable/total
SUMMARY:        tqdm bool() TypeError crashes crawl_all when progress bar lacks iterable/total
STATUS:         CLOSED
TAGS:           tqdm,progress-bar,ingestion
LINKS:          fix-commit=b053d2e, fix-commit=0593fb5
---

## Description

tqdm.notebook progress bars created with just desc + unit (no iterable, no total) raise TypeError when bool() is called on them. All crawl_all, extract, and MU sweep methods used if progress: truthiness checks which trigger __bool__() → TypeError. Fixed by replacing all 10 occurrences with if progress is not None:.

## Resolution

Replaced all if progress: truthiness checks with if progress is not None: across 5 files (10 occurrences). This avoids tqdm.__bool__() which raises TypeError when iterable == total == None.

Two-layer fix: (1) all if progress: → if progress is not None: across 10 sites in ingestion/ fetchers/extractors (commit b053d2e); (2) all tqdm bars in notebook now have total=0 at creation so bool() is safe regardless of stale import caches (commit 0593fb5).
