---
ID:             028
TYPE:           feature
NAME:           Enrichment→tag normalization pipeline
SUMMARY:        Enrichment→tag normalization pipeline
STATUS:         OPEN
TAGS:           enrichment,tag-first,phase-0.5,llm
LINKS:          
---

## Description

Currently LLM enrichment themes (tone, pace, content_ratings, emotional_trajectory) sit as opaque JSONB in MangaEnrichment.data. Normalize them into manga.manga_tag junction table with source='gpt-4o-mini' and rank=score*100. This makes LLM themes first-class queryable signals alongside source tags. The enrichment JSON's themes[].name maps to shared.tag.name, and content_ratings map to tags like 'violence_high' with rank=score*100. Also populate shared.tag with any new tags discovered.
