---
ID:             019
TYPE:           feature
NAME:           Unified search API
SUMMARY:        Unified search API
STATUS:         OPEN
TAGS:           api,phase-3,search
LINKS:          
---

## Description

Cross-medium search endpoint: GET /search?q=text&type=manga|anime|all. TAG-FIRST RANKING: Embedding similarity on tags_only vectors becomes primary relevance signal (weight 0.6), BM25 on titles+synopsis secondary (weight 0.3), full_doc embedding tertiary (weight 0.1). Add GET /{medium}/{id}/recommend endpoint using tags_only embedding as default (source=tag) with optional ?source=user_rec fallback. Full-text BM25 is cold-start fallback for entries with no embedding. Filters by medium, genre, tag, demographic, score range. Pydantic response schemas with discriminated union for manga vs anime detail.
