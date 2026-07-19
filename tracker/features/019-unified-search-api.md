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

Cross-medium search endpoint: GET /search?q=text&type=manga|anime|all. Full-text search across titles + synopsis + enrichment fields. Combined embedding similarity search across both manga and anime vectors. Filters by medium, genre, tag, demographic, score range. Pydantic response schemas with discriminated union for manga vs anime detail.
