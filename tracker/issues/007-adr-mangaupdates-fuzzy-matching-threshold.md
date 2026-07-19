---
ID:             007
TYPE:           issue
NAME:           ADR: MangaUpdates fuzzy matching threshold
SUMMARY:        ADR: MangaUpdates fuzzy matching threshold
STATUS:         OPEN
TAGS:           adr,entity-resolution,mangaupdates
LINKS:          
---

## Description

Decision needed: What confidence threshold automatically accepts a MangaUpdates→AniList/MAL match? What goes to manual review? Proposed: token_set_ratio >= 90 auto-accept, 80-89 manual review, < 80 skip. But author name overlap and publication year could boost confidence. Need to test against seed entries to calibrate.
