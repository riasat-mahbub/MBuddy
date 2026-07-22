---
ID:             010
TYPE:           issue
NAME:           ADR: Retry dispatch table
SUMMARY:        ADR: Retry dispatch table
STATUS:         CLOSED
TAGS:           adr,architecture,retry
LINKS:          
---

## Description

Replace the if-chain in retry_request with a _RETRY_DELAY dispatch table mapping status codes (429, 500, 502, 503, 504) to named delay functions (_delay_429, _delay_5xx). Follows Open/Closed principle — new status codes just add a dict entry without modifying the loop structure.
