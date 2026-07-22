---
ID:             011
TYPE:           issue
NAME:           ADR: Legacy isolation
SUMMARY:        ADR: Legacy isolation
STATUS:         CLOSED
TAGS:           adr,architecture,legacy
LINKS:          
---

## Description

Move Phase 0 seed/build/test validation scripts (dataset_seed.py, build_dataset.py, seed_entries.py, test_parsers.py, logging_config.py, generate_report.py, build_notebook.py) to legacy/ with updated import paths. Keeps main ingestion/ clean for Phase 1 development. Legacy scripts remain runnable via legacy. prefix.
