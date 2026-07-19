---
ID:             009
TYPE:           feature
NAME:           Manga entity resolution
SUMMARY:        Manga entity resolution
STATUS:         OPEN
TAGS:           entity-resolution,phase-1
LINKS:          
---

## Description

Match entries across AniList, MAL, and MangaUpdates. Priority: 1) external_id match across providers (perfect), 2) AniList idMal → auto-populated MAL external_id, 3) exact title after normalization (lowercase, strip punctuation, romaji normalization), 4) rapidfuzz token_set_ratio >= 90, 5) BGE-M3 title+synopsis embedding cosine >= 0.92. Merge duplicates to canonical UUID. Generate manual_review.csv for confidence < 0.70.
