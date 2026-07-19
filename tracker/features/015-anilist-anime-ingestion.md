---
ID:             015
TYPE:           feature
NAME:           AniList anime ingestion
SUMMARY:        AniList anime ingestion
STATUS:         OPEN
TAGS:           ingestion,phase-2,anilist
LINKS:          
---

## Description

Same pattern as manga ingestion but for anime entries. GraphQL query for type: ANIME. Extract: titles, synopsis, status, season, year, episodes, duration, rating, source, genres, tags, studios, producers, staff (director, composer), characters (with voice actors), externalLinks, relations, recommendations. Match via external_id(anilist) pre-populated from manami-project.
