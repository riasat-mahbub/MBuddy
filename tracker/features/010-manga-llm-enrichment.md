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

For each manga entry with synopsis, build prompt: title + synopsis + genres + tags. Call GPT-4o-mini with response_format='json_object'. Extract structured JSON: pace, tone, ending_type, focus, themes (with scores), content_ratings (violence, gore, sexual, psychological), emotional_trajectory, narrative_style. Validate against Pydantic schema. Upsert into enrichment table. Batch 50 entries per API call. Spot-check 1% for quality.
