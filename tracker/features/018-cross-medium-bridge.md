---
ID:             018
TYPE:           feature
NAME:           Cross-medium bridge
SUMMARY:        Cross-medium bridge
STATUS:         OPEN
TAGS:           cross-medium,phase-3
LINKS:          
---

## Description

Create shared.media_relation table linking manga UUIDs to anime UUIDs. Primary relation: adaptation (manga → anime). TAG-FIRST EXTENSION: Add similarity_type column (adaptation/tag_computed/user_recommendation). Store tag-computed cross-medium similarity scores alongside explicit adaptation links — enables recommending "if you like the vibe of this manga, try this anime" even without an adaptation link. Data sources: AniList relations edges, Kitsu mediaRelationships endpoint (already wired in fetcher), manami-project relatedAnime URLs. Endpoints: GET /{medium}/{id}/adaptations, GET /{medium}/{id}/cross-medium-recs (tag-similar items in other medium).
