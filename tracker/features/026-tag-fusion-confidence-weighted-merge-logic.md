---
ID:             026
TYPE:           feature
NAME:           Tag fusion / confidence-weighted merge logic
SUMMARY:        Tag fusion / confidence-weighted merge logic
STATUS:         OPEN
TAGS:           ingestion,tag-first,phase-0.5
LINKS:          
---

## Description

Implement tag fusion: merge tags from AniList (rank 0-100 as confidence), MangaUpdates (votes normalized to 0-100), and LLM enrichment (score*100) into unified manga.manga_tag junction table. Strategy: AniList rank treated as direct confidence; MU votes percentile-normalized per source; GPT themes score*100. For conflicting presence/absence across sources, use presence as weak positive. Output: weighted tag vector per entry for similarity computation.
