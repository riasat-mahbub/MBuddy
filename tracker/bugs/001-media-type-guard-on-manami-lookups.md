---
ID:             001
TYPE:           bug
NAME:           Media-type guard on manami lookups
SUMMARY:        Media-type guard on manami lookups
STATUS:         OPEN
TAGS:           entity-resolution,mapping,manami
LINKS:          
---

## Description

manami is anime-only but shares MAL's integer ID namespace with manga. Querying a manga MAL ID against manami silently returns a wrong anime entry. Confirmed: 4/8 manga seed IDs (Monster=1→Cowboy Bebop, Death Note=21→One Piece, FMA=25→Sunabouzu, Vinland Saga=642→Ichigo 100% OVA) returned wrong entries. Fix: enforce media_type filtering on all cross-source lookups — verify ID is anime via AniList idMal before querying manami.
