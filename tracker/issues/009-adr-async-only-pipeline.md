---
ID:             009
TYPE:           issue
NAME:           ADR: Async-only pipeline
SUMMARY:        ADR: Async-only pipeline
STATUS:         CLOSED
TAGS:           adr,architecture
LINKS:          
---

## Description

Decision to make the entire ingestion pipeline async-only. Removed sync retry_request, wait_if_needed, all sync fetcher methods, and async_mode constructor param. All httpx clients are now AsyncClient. Simplifies the codebase — one code path for all I/O operations. Enables concurrent requests in Phase 1 using asyncio.gather.
