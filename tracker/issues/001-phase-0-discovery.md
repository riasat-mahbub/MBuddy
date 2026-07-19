---
ID:             001
TYPE:           issue
NAME:           Phase 0: Discovery
SUMMARY:        Phase 0: Discovery
STATUS:         CLOSED
TAGS:           phase-0,foundation
LINKS:          fix-commit=8e2edaf
---

## Description

Fetch 10 seed entries from all sources (AniList, Jikan, MangaUpdates, manami-project, Kometa). Write parsing scripts that convert raw JSON to canonical dicts. Build field mapping matrix comparing all sources side-by-side. Derive and validate canonical SQLAlchemy models for manga.* and anime.* schemas from real data. Milestone: validated schema ready for Phase 1 implementation.

## Resolution

Phase 0 complete. Seed data collected from all 4 sources (30 AniList, 5 Jikan, 10 MangaUpdates, 41k manami). 4 parsers written and tested. Field mapping matrix documents all source discrepancies. SQLAlchemy models derived from real data. Key discoveries: AniList is primary source, Jikan unreliable for manga, status enums need canonicalization, score normalization needed.
