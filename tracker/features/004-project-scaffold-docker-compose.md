---
ID:             004
TYPE:           feature
NAME:           Project scaffold + Docker Compose
SUMMARY:        Project scaffold + Docker Compose
STATUS:         OPEN
TAGS:           infrastructure,phase-1
LINKS:          
---

## Description

Set up repo layout (api/, ingestion/, alembic/, data/). Create docker-compose.yml with postgres+pgvector service. Create Dockerfile for Python 3.12 API image. Pin dependencies in requirements.txt (fastapi, sqlalchemy, alembic, httpx, pgvector, pydantic, uvicorn, psycopg2-binary). Add Makefile with common commands (up, down, migrate, seed).
