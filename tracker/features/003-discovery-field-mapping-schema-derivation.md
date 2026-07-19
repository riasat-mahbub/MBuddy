---
ID:             003
TYPE:           feature
NAME:           Discovery: Field mapping + schema derivation
SUMMARY:        Discovery: Field mapping + schema derivation
STATUS:         CLOSED
TAGS:           phase-0,discovery,schema
LINKS:          fix-commit=8e2edaf
---

## Description

Build field mapping matrix comparing all 5 sources side-by-side (title formats, status enums, staff roles, tag/genre systems, date formats, nullable patterns). Identify every enum discrepancy. Propose and validate canonical SQLAlchemy models for manga.* and anime.* schemas based on real data.

## Resolution

Discovered: AniList richest data source (genres, tags with rank, staff, characters). Status enums differ across providers. Jikan scores 0-10 normalize to 0-100. MangaUpdates status is descriptive text. Staff role strings differ. All 20 AniList entries verified correct after fixing incorrect IDs.
