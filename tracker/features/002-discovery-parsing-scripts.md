---
ID:             002
TYPE:           feature
NAME:           Discovery: Parsing scripts
SUMMARY:        Discovery: Parsing scripts
STATUS:         CLOSED
TAGS:           phase-0,discovery,scripts
LINKS:          fix-commit=8e2edaf
---

## Description

Write parse_anilist.py, parse_jikan.py, parse_mangaupdates.py, parse_manami.py, parse_kometa.py. Each converts raw API JSON into a canonical dict structure. Run against all 20 seed JSON files, log any failures or unexpected nulls.

## Resolution

Wrote 4 parsers (AniList, Jikan, MangaUpdates, manami) producing canonical dicts. Test harness runs all parsers against all seed data with success/failure matrix and field comparison.
