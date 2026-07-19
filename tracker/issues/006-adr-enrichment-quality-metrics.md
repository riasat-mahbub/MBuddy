---
ID:             006
TYPE:           issue
NAME:           ADR: Enrichment quality metrics
SUMMARY:        ADR: Enrichment quality metrics
STATUS:         OPEN
TAGS:           adr,enrichment,quality
LINKS:          
---

## Description

Decision needed: How do we measure LLM enrichment quality before the full pipeline runs? Options: (1) Spot-check 1% of output manually, (2) Build a benchmark set of 50 hand-labeled entries, (3) Use consistency checks (similar works get similar enrichment), (4) Compare to existing tag-like data from AniList/MAL. Need to settle on approach before running enrichment on all 30k+ entries.
