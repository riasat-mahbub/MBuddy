---
ID:             027
TYPE:           feature
NAME:           Kitsu mediaRelationships → cross-medium bridge
SUMMARY:        Kitsu mediaRelationships → cross-medium bridge
STATUS:         OPEN
TAGS:           kitsu,entity-resolution,cross-medium,phase-0.5
LINKS:          
---

## Description

Parse Kitsu mediaRelationships endpoint (already wired in fetcher) to populate shared.media_relation table. Provides adaptation links (manga→anime), sequels, prequels, spin-offs. Kitsu's mediaRelationships are THE canonical source for adaptation links — complementary to AniList's relations field. Parse role field (adaptation_of/sequel/prequel/side_story) and map to canonical relation_type. Store Kitsu ID in external_ids for downstream resolution.
