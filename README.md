# AI Animation Production Company

Independent, mobile-first foundation for an AI-assisted animation production platform.

## Phase 1 scope

This repository is being built in verified increments. Phase 1 covers authentication, projects, episodes, asset storage, activity history, settings, Docker deployment, and automated tests. AI generation, 3D production, animation, and rendering are later phases and are not represented as implemented here.

## Status

Initial repository scaffold. Do not treat Phase 1 as complete until the documented acceptance checks have been executed successfully.

## Planned stack

- Frontend: React, TypeScript, Vite
- Backend: FastAPI, SQLAlchemy, Alembic
- Database: PostgreSQL
- Tests: Pytest and Vitest
- Deployment: Docker Compose

## Security

Never commit `.env` files, credentials, tokens, private keys, or production data. Copy `.env.example` to `.env` and set a unique secret before running locally.
