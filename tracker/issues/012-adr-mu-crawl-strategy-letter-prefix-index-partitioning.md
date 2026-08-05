---
ID:             012
TYPE:           issue
NAME:           ADR: MU crawl strategy — letter-prefix index partitioning
SUMMARY:        ADR: MU crawl strategy — letter-prefix index partitioning
STATUS:         CLOSED
TAGS:           adr,mangaupdates,crawl
LINKS:          
---

## Description

MU API has a 10k-result cap per query. letter parameter is an alphabetical seek position, not a prefix filter. Strategy: enumerate all single-char prefixes (a-z, 0-9), subdivide pure-letter prefixes into 2-3 char combos until under 10k. Digit-containing prefixes cannot be subdivided (API ignores them). Depth capped at 3 (API rejects 4+ chars). Deduplicate by series_id.
