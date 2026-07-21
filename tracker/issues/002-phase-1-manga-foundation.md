---
ID:             002
TYPE:           issue
NAME:           Phase 1: Manga Foundation
SUMMARY:        Phase 1: Manga Foundation
STATUS:         OPEN
TAGS:           phase-1,manga,core
LINKS:          
---

## Description

Build the complete manga pipeline: schema (now includes junction tables manga_tag/manga_genre/manga_demographic + shared.tag_alias/shared.demographic) + migrations, AniList ingestion (tag-first parsing), Jikan ingestion, MangaUpdates ingestion (tag-first), entity resolution, LLM enrichment (normalized into manga_tag), tag fusion pipeline, embeddings+pgvector (tag-first weighting), and API endpoints (unified /recommend endpoint). TAG-FIRST REWORD: Replace "similar" and "recommendations" endpoints with single unified /recommend endpoint using tags_only embedding as primary signal. Milestone: Manga DB queryable via REST API with tag-explainable recommendations.

## Current Status
Phase 0 (Discovery) complete. Phase 0.5 (Tag-first architecture + seed expansion + junction tables + Kitsu deepening) designed and partially implemented (schema models done, fetcher updated, seed expanded). Phase 1 enters with tag-first design already baked in.
