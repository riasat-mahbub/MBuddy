---
ID:             037
TYPE:           feature
NAME:           Resume-aware pipeline — pre-flight status + skip-finished
SUMMARY:        Resume-aware pipeline — pre-flight status + skip-finished
STATUS:         CLOSED
TAGS:           resume,notebook,ux
LINKS:          fix-commit=1277d59
---

## Description

Added Resume Status cell to the notebook that queries crawl_state/crawl_pages/raw_data for at-a-glance progress. harvest_all now checks crawl_state.finished per source and skips completed crawls with 'ALREADY COMPLETE'. Extraction cells check extractor crawl_state and skip if finished. Interrupted runs are safely resumable — just re-run cells.

## Resolution

Implemented in notebook: Resume Status cell after Init DB, harvest_all crawl_state.finished check with ALREADY COMPLETE skip, extraction cells check extractor crawl_state and skip.
