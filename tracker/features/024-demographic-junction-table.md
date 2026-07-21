---
ID:             024
TYPE:           feature
NAME:           Demographic junction table
SUMMARY:        Demographic junction table
STATUS:         OPEN
TAGS:           schema,manga,phase-1
LINKS:          
---

## Description

Create shared.demographic + manga.manga_demographic junction table mirroring shared.tag / manga.manga_tag pattern. Current flat demographic column can't model dual-demographic entries (e.g., MangaUpdates tags Vinland Saga as both Shounen AND Seinen). AniList stores demographic in tags[] with rank; MangaUpdates in genres[]; MAL in genres[] with specific IDs (27=Shounen, 41=Seinen, 25=Shoujo, 42=Josei). Junction table allows source-attributed confidence scores.
