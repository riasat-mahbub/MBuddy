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

Generate embeddings for all manga entries using BGE-M3 (1024-dim). Build combined document from: title, synopsis, genres, tags, enrichment JSON. Store in manga.embedding table. Create HNSW index on vector column. Verify with similarity spot-checks against known-good pairs. Track model_version and source type in embedding table for re-indexing support.
