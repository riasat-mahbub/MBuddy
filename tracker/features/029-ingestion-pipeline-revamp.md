---
ID:             029
TYPE:           feature
NAME:           Ingestion pipeline revamp
SUMMARY:        Ingestion pipeline revamp
STATUS:         CLOSED
TAGS:           ingestion,refactor
LINKS:          fix-commit=75b1fc8,fix-commit=bf78026
---

## Description

Rewrite ingestion/ into a composable library: async support, medium-split fetchers (anime/manga), new data folder structure, parser fixes (raw scores, status parsing, etc.), new orchestration scripts (dataset_seed.py, build_dataset.py), and stale artifact cleanup.

## Resolution

Rewrote ingestion pipeline: async base with context managers, medium-based IO paths, fetchers split into anime/manga classes with public methods + batch helpers, parser fixes (raw scores, status parsing, external IDs, adult logic), new dataset_seed.py + build_dataset.py orchestration scripts, moved resolve_v2 and generate_report to scripts/, updated AGENTS.md.
