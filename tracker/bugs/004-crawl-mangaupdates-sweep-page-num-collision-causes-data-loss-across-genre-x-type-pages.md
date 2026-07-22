---
ID:             004
TYPE:           bug
NAME:           crawl_mangaupdates_sweep page_num collision causes data loss across genre x type pages
SUMMARY:        crawl_mangaupdates_sweep page_num collision causes data loss across genre x type pages
STATUS:         CLOSED
TAGS:           crawl,mangaupdates,data-loss
LINKS:          fix-commit=294cf13
---

## Description

The crawl_pages UNIQUE(source, medium, page_num) constraint caused MangaUpdates sweep pages from different genre x type combinations with the same page number to overwrite each other. Fixed by introducing a monotonically increasing page_num counter tracked in crawl_state.

## Resolution

Added page_num monotonically increasing counter to crawl_mangaupdates_sweep state, replacing the per-genre-type page number in crawl_page_save calls. page_num is tracked in crawl_state for resume support.
