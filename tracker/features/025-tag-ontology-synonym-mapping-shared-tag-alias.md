---
ID:             025
TYPE:           feature
NAME:           Tag ontology / synonym mapping (shared.tag_alias)
SUMMARY:        Tag ontology / synonym mapping (shared.tag_alias)
STATUS:         OPEN
TAGS:           schema,tag-first,phase-0.5
LINKS:          
---

## Description

Create shared.tag_alias table to collapse equivalent tags across sources (AniList 'Psychological' = MangaUpdates 'Psychological' = MAL genre id 41). Without this, cross-source tag overlap computation is noisy. Each alias maps a source tag to a canonical tag with a confidence score. Must handle: AniList tags (named, ranked), MU categories (named, voted), MAL genre IDs (fixed set), and LLM enrichment themes.
