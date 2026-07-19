---
ID:             001
TYPE:           feature
NAME:           Discovery: Seed data retrieval
SUMMARY:        Discovery: Seed data retrieval
STATUS:         OPEN
TAGS:           phase-0,discovery,scripts
LINKS:          
---

## Description

Create fetch_seed_data.py to retrieve 10 seed entries (Frieren, Vinland Saga, Berserk, One Piece, Solo Leveling, Monster, FMAB, AoT, Made in Abyss, Death Note) from AniList, Jikan, MangaUpdates, manami-project, and Kometa. Save raw JSON to data/discovery/{source}/{entry}.json. Handle rate limiting, pagination, and API errors.
