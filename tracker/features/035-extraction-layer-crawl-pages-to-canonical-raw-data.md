---
ID:             035
TYPE:           feature
NAME:           Extraction layer — crawl_pages to canonical raw_data
SUMMARY:        Extraction layer — crawl_pages to canonical raw_data
STATUS:         CLOSED
TAGS:           extraction,pipeline,notebook,anilist,kitsu,mangaupdates,mal
LINKS:          fix-commit=294cf13
---

## Description

Build ingestion/extractors/ with three modules that bridge the gap between discovery crawls and individual canonical entries. extract_anilist unpacks Page.media[] from crawl_pages and runs parse_anilist() per entry. extract_kitsu resolves JSON:API included resources per media item for parse_kitsu(). collect_ids extracts MangaUpdates series_id from search stubs. Notebook gains extraction cells and batch fetch cells (Kitsu full_fetch enrichment, MU full records, MAL API v2 from collected IDs).

## Resolution

Built ingestion/extractors/ with extract_anilist.py, extract_kitsu.py, collect_ids.py. Notebook restructured with extraction section (3 cells) and batch fetch section (Kitsu enrich, MU full, MAL fetch — 3 cells). crawl_mangaupdates_sweep page_num collision bug fixed. Stale notebooks/data/ removed, DB_PATH fixed to PROJECT_ROOT.
