---
ID:             020
TYPE:           feature
NAME:           Simple WebUI
SUMMARY:        Simple WebUI
STATUS:         OPEN
TAGS:           webui,phase-4,frontend
LINKS:          
---

## Description

Server-rendered Jinja2 templates + Tailwind CSS (CDN for MVP). Pages: / (search bar + category browse), /manga/{id} (detail with enrichment badges, merged recommendations via /recommend endpoint with tag-match explanations), /anime/{id} (anime detail), /search?q= (results grid with filters sidebar). TAG-FIRST UI: Display top-5 matching tags for each recommendation result (e.g., "Because you like: dark fantasy + psychological + seinen"). Show tag-match badges colored by confidence. Single /recommend endpoint feeds both 'Similar' and 'Recommended' tabs. HTMX for interactive bits if needed. No frontend build toolchain.
