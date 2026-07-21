---
ID:             011
TYPE:           feature
NAME:           Manga embeddings + pgvector
SUMMARY:        Manga embeddings + pgvector
STATUS:         OPEN
TAGS:           embeddings,phase-1,pgvector
LINKS:          
---

## Description

Generate embeddings for all manga entries using BGE-M3 (1024-dim). TAG-FIRST REBALANCE: Embedding document composition should weight tags=40%, enrichment=30%, synopsis=20%, title=10% (previously tags were a minor ingredient). Create separate embedding vectors per purpose: full_doc (combined), tags_only (tag names + ranks + enrichment themes), enrichment_only (tone, pace, content_ratings). The tags_only embedding is the primary recommendation similarity signal. Store in manga.embedding table with `purpose` column (full_doc/tags_only/enrichment_only). Create HNSW index on vector column. Verify with tag-overlap benchmarks. Track model_version and purpose for re-indexing.
