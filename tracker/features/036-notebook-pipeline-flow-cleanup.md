---
ID:             036
TYPE:           feature
NAME:           Notebook pipeline flow cleanup
SUMMARY:        Notebook pipeline flow cleanup
STATUS:         CLOSED
TAGS:           notebook,ux,refactor
LINKS:          fix-commit=9fd60c5
---

## Description

Streamline the fetch_notebook pipeline: remove redundant individual crawl cells (only Harvest All Sources kept), merge DISCOVERY_SOURCES into single SOURCES variable, add pipeline dashboard cell, fix inspection cells for new slug format, remove double-parse inspect cell, add guards against out-of-order execution, clear stale outputs.

## Resolution

Removed 3 redundant crawl cells, merged DISCOVERY_SOURCES into SOURCES, added pipeline dashboard, fixed inspect slug format, removed double-parse cell, added NameError guard for mu_series_ids, hardcoded 'manga' for MU, added Kitsu enrich skip guard, cleared all stale outputs.
