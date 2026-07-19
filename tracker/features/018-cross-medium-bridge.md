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

Create shared.media_relation table linking manga UUIDs to anime UUIDs. Primary relation: adaptation (manga → anime). Data sources: AniList relations edges where type='MANGA' source is adapted to anime; manami-project relatedAnime URLs for cross-medium links. Endpoints: GET /manga/{id}/adaptations, GET /anime/{id}/source.
