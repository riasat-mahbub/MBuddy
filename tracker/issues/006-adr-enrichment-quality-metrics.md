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

**ESCALATED — Tag-first architecture makes enrichment quality critical.** Previously a secondary concern, enrichment quality now directly determines recommendation quality. Enrichment themes (pace, tone, content_ratings, emotional_trajectory) feed into the manga.manga_tag junction table as first-class similarity signals alongside source tags.

Options: (1) Spot-check 1% of output manually, (2) Build a benchmark set of 50 hand-labeled entries, (3) Use consistency checks (similar works get similar enrichment), (4) Compare to existing tag-like data from AniList/MAL. **Adopt Option 2+3+4 combined**: Build a 50-entry hand-labeled benchmark BEFORE full pipeline runs. Validate enrichment consistency against known tag-similar pairs (e.g., Monster = Death Note for psychological thriller tags). Compare GPT output scores against AniList tag ranks for overlapping concepts. Run enrichment on the 32 seed entries first as a quality gate before expanding to the full corpus.
