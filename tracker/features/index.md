# features/ index

| ID | Name | Status | Tags |
|----|------|--------|------|
| 001 | [Discovery: Seed data retrieval](001-discovery-seed-data-retrieval.md) | CLOSED | phase-0,discovery,scripts |
| 002 | [Discovery: Parsing scripts](002-discovery-parsing-scripts.md) | CLOSED | phase-0,discovery,scripts |
| 003 | [Discovery: Field mapping + schema derivation](003-discovery-field-mapping-schema-derivation.md) | CLOSED | phase-0,discovery,schema |
| 004 | [Project scaffold + Docker Compose](004-project-scaffold-docker-compose.md) | OPEN | infrastructure,phase-1 |
| 005 | [Manga schema + Alembic migrations](005-manga-schema-alembic-migrations.md) | OPEN | schema,phase-1,postgresql |
| 006 | [AniList manga ingestion](006-anilist-manga-ingestion.md) | OPEN | ingestion,phase-1,anilist |
| 007 | [Jikan manga ingestion](007-jikan-manga-ingestion.md) | OPEN | ingestion,phase-1,jikan,mal |
| 008 | [MangaUpdates ingestion](008-mangaupdates-ingestion.md) | OPEN | ingestion,phase-1,mangaupdates |
| 009 | [Manga entity resolution](009-manga-entity-resolution.md) | OPEN | entity-resolution,phase-1 |
| 010 | [Manga LLM enrichment](010-manga-llm-enrichment.md) | OPEN | enrichment,phase-1,llm |
| 011 | [Manga embeddings + pgvector](011-manga-embeddings-pgvector.md) | OPEN | embeddings,phase-1,pgvector |
| 012 | [Manga API endpoints](012-manga-api-endpoints.md) | OPEN | api,phase-1,fastapi |
| 013 | [Anime schema + migrations](013-anime-schema-migrations.md) | OPEN | schema,phase-2,postgresql |
| 014 | [manami-project + Kometa ingestion](014-manami-project-kometa-ingestion.md) | OPEN | ingestion,phase-2,mapping |
| 015 | [AniList anime ingestion](015-anilist-anime-ingestion.md) | OPEN | ingestion,phase-2,anilist |
| 016 | [Jikan anime ingestion](016-jikan-anime-ingestion.md) | OPEN | ingestion,phase-2,jikan,mal |
| 017 | [Anime entity resolution + enrichment + embeddings](017-anime-entity-resolution-enrichment-embeddings.md) | OPEN | entity-resolution,enrichment,embeddings,phase-2 |
| 018 | [Cross-medium bridge](018-cross-medium-bridge.md) | OPEN | cross-medium,phase-3 |
| 019 | [Unified search API](019-unified-search-api.md) | OPEN | api,phase-3,search |
| 020 | [Simple WebUI](020-simple-webui.md) | OPEN | webui,phase-4,frontend |
| 021 | [Phase 0: Kitsu fetcher + parser](021-phase-0-kitsu-fetcher-parser.md) | CLOSED | phase-0,kitsu,ingestion |
| 022 | [Phase 0: MAL API v2 fetcher + parser](022-phase-0-mal-api-v2-fetcher-parser.md) | CLOSED | phase-0,mal,ingestion |
| 023 | [quality_delta column for shared.media_relation](023-quality-delta-column-for-shared-media-relation.md) | OPEN | cross-medium,entity-resolution,schema,phase-3 |
| 024 | [Demographic junction table](024-demographic-junction-table.md) | OPEN | schema,manga,phase-1 |
| 025 | [Tag ontology / synonym mapping (shared.tag_alias)](025-tag-ontology-synonym-mapping-shared-tag-alias.md) | OPEN | schema,tag-first,phase-0.5 |
| 026 | [Tag fusion / confidence-weighted merge logic](026-tag-fusion-confidence-weighted-merge-logic.md) | OPEN | ingestion,tag-first,phase-0.5 |
| 027 | [Kitsu mediaRelationships → cross-medium bridge](027-kitsu-mediarelationships-cross-medium-bridge.md) | OPEN | kitsu,entity-resolution,cross-medium,phase-0.5 |
| 028 | [Enrichment→tag normalization pipeline](028-enrichment-tag-normalization-pipeline.md) | OPEN | enrichment,tag-first,phase-0.5,llm |
| 029 | [Ingestion pipeline revamp](029-ingestion-pipeline-revamp.md) | CLOSED | ingestion,refactor |
| 030 | [Fetch pipeline: checkpointing, resume, notebook, stopgaps](030-fetch-pipeline-checkpointing-resume-notebook-stopgaps.md) | OPEN | checkpointing,resume,logging,notebook,mangaupdates |
| 031 | [Manga discovery pipeline](031-manga-discovery-pipeline.md) | OPEN | discovery,manga,phase-1,anilist,kitsu,mangaupdates |
| 032 | [Decouple fetchers from base class](032-decouple-fetchers-from-base-class.md) | CLOSED | refactor,fetchers,retry |
| 033 | [Async-only pipeline + legacy isolation](033-async-only-pipeline-legacy-isolation.md) | CLOSED | refactor,pipeline,async |
| 034 | [Progress bars + concurrent harvest for all sources](034-progress-bars-concurrent-harvest-for-all-sources.md) | CLOSED | progress-bar,concurrency,ui |
| 035 | [Extraction layer — crawl_pages to canonical raw_data](035-extraction-layer-crawl-pages-to-canonical-raw-data.md) | CLOSED | extraction,pipeline,notebook,anilist,kitsu,mangaupdates,mal |
| 036 | [Notebook pipeline flow cleanup](036-notebook-pipeline-flow-cleanup.md) | CLOSED | notebook,ux,refactor |
| 037 | [Resume-aware pipeline — pre-flight status + skip-finished](037-resume-aware-pipeline-pre-flight-status-skip-finished.md) | CLOSED | resume,notebook,ux |

| 038 | [AniList pagination ceiling bypass + MU force recrawl](038-anilist-pagination-ceiling-bypass.md) | CLOSED | anilist,mangaupdates,pagination,discovery,phase-0.5 |

**OPEN:** 25  **CLOSED:** 13  **Total:** 38
