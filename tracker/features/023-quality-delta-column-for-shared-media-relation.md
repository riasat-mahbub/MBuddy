---
ID:             023
TYPE:           feature
NAME:           quality_delta column for shared.media_relation
SUMMARY:        quality_delta column for shared.media_relation
STATUS:         OPEN
TAGS:           cross-medium,entity-resolution,schema,phase-3
LINKS:          
---

## Description

Add a quality_delta column to shared.media_relation to store cross-medium score divergence (e.g., Berserk manga 92 vs anime 55 = -37). TAG-FIRST EXTENSION: quality_delta also applies to tag-computed cross-medium pairs, not just explicit adaptation links. The rec engine must rank tag-similar cross-medium recommendations by quality_delta to avoid recommending low-quality anime with similar tags to high-quality manga. Auto-populated from AniList/MAL score deltas during cross-medium entity resolution or tag similarity computation.
