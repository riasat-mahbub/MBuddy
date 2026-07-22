---
ID:             034
TYPE:           feature
NAME:           Progress bars + concurrent harvest for all sources
SUMMARY:        Progress bars + concurrent harvest for all sources
STATUS:         CLOSED
TAGS:           progress-bar,concurrency,ui
LINKS:          fix-commit=0f1a32a
---

## Description

Add tqdm progress bars to all crawl and seed notebook cells. Add harvest_all() function that launches AniList, Kitsu, and MangaUpdates crawls concurrently as async tasks, each with its own rate limiter and progress bar, printing a throughput summary.

## Resolution

Added optional progress param to AniList crawl_all, Kitsu crawl_all, and crawl_mangaupdates_sweep. Updated all notebook cells with tqdm bars. Added harvest_all() cell that runs all 3 crawls concurrently with stacked progress bars and throughput summary.
