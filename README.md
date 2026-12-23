# AI Animation Production Company

An independent, mobile-first foundation for an AI-assisted animation production platform. This repository is separate from NOVA-3D and NOVA-AI-MOBILE.

## Phase 1 scope

Current foundation work covers user authentication, project management, episode records, asset upload foundation, PostgreSQL persistence, Docker deployment and automated checks. AI agents, image/video generation, 3D editing, rigging, animation, audio production and rendering are later phases and are not claimed as implemented.

## Run locally with Docker

1. Copy `.env.example` to `.env`.
2. Set a unique random `SECRET_KEY` (at least 32 characters) and set a strong `POSTGRES_PASSWORD`. Keep `.env` private.
3. Ensure `DATABASE_URL` password matches `POSTGRES_PASSWORD`, e.g. `postgresql+psycopg://anim:YOUR_PASSWORD@db:5432/animation`.
4. Run `docker compose up --build`.
5. Open `http://localhost:5173`; API docs are at `http://localhost:8000/docs`.

PostgreSQL data and uploaded assets use named Docker volumes. Frontend requests to `/api` are reverse-proxied to the backend.

## Android phone access

On a phone on the same Wi-Fi, open `http://HOST_LAN_IP:5173`, replacing `HOST_LAN_IP` with the computer/server LAN address. The host firewall must allow the port. `localhost` on a phone refers to the phone itself. This is not a public production deployment.

## Local backend

```sh
cd backend
python -m venv .venv
# Activate the virtual environment, then:
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

For SQLite development, the application creates tables on startup when `APP_ENV` is not `production`. Production uses Alembic migrations.

## Frontend

```sh
cd frontend
npm install
npm run build
npm test
```

## Security and operational notes

- Never commit `.env`, credentials, tokens, private keys, or user production assets.
- Production requires a strong `SECRET_KEY`, HTTPS, restricted CORS, database backups, monitored storage, and a reverse proxy.
- Do not expose PostgreSQL publicly.
- Current asset upload is a foundation, not a complete media-ingestion security pipeline. Only GLB currently receives a basic signature check.
- Configure `MAX_UPLOAD_BYTES` and `STORAGE_ROOT` through environment variables.
- Current storage is local filesystem; S3-compatible storage is future work.

## Verification status

The latest fully completed CI run (#60) passed PostgreSQL migrations/backend tests, frontend build/tests, npm audit (0 reported vulnerabilities), clean npm ci from the generated lockfile, Docker image builds, Compose startup, and HTTP smoke checks. See [Phase 1 acceptance record](docs/PHASE1_ACCEPTANCE.md) for the exact scope and remaining unverified items. Manual Android browser QA and production deployment validation remain separate acceptance checks.
