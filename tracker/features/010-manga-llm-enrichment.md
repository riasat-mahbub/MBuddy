---
ID:             010
TYPE:           feature
NAME:           Manga LLM enrichment
SUMMARY:        Manga LLM enrichment
STATUS:         OPEN
TAGS:           enrichment,phase-1,llm
LINKS:          
---

## Description

For each manga entry with synopsis, build prompt: title + synopsis + genres + tags. Call GPT-4o-mini with response_format='json_object'. Extract structured JSON: pace, tone, ending_type, focus, themes (with scores), content_ratings (violence, gore, sexual, psychological), emotional_trajectory, narrative_style. Validate against Pydantic schema. Upsert into enrichment table. TAG-FIRST NORMALIZATION: Also normalize enrichment themes[] and content_ratings into manga.manga_tag junction table with source='gpt-4o-mini' and rank=score*100. This makes LLM-generated themes first-class queryable signals alongside AniList/MU tags. Batch 50 entries per API call. Run on 32 seed entries first as quality gate (per escalated ADR 006). Spot-check 1% for quality.
