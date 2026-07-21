---
ID:             030
TYPE:           feature
NAME:           Fetch pipeline: checkpointing, resume, notebook, stopgaps
SUMMARY:        Fetch pipeline: checkpointing, resume, notebook, stopgaps
STATUS:         OPEN
TAGS:           checkpointing,resume,logging,notebook,mangaupdates
LINKS:          
---

## Description

Add checkpoint/resume (ProgressTracker), structured JSONL logging (StructuredLogger), FetchOrchestrator wrapping 5 fetchers with graceful shutdown and AniList MAL fallback, MangaUpdates fuzzy title matching (rapidfuzz token_set_ratio >=90 auto-accept), HTTP retry expansion (502/503/500), asyncio rate-limit lock for concurrent safety, Jupyter companion notebook for monitoring/inspection. Sweep dir: data/full/{medium}/{source}/ (canonical batch-fetched data). Manami moved to data/full/anime/manami/.
