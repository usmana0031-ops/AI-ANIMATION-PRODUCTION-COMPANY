# Phase 1 Acceptance Record

## Latest verified CI run

Run #74 completed successfully on 2026-12-23. The workflow executed against the Phase 1 source at commit `7a456426d6ac09d81b8812e74a62a795e82e15bc`.

| Check | Result |
|---|---|
| PostgreSQL 16 service and Alembic migrations | PASS |
| Backend Pytest suite | PASS — 4 test cases covering auth, ownership, projects, episodes, assets, settings, activity, and logout |
| Frontend TypeScript production build | PASS |
| Frontend Vitest suite | PASS — 3 test cases covering unauthenticated state, successful login/dashboard load, and API auth errors |
| npm audit | PASS — 0 reported vulnerabilities |
| Clean `npm ci` using the generated lockfile | PASS |
| Backend and frontend Docker image builds | PASS |
| Docker Compose startup and health/readiness checks | PASS |
| Frontend HTTP smoke test | PASS |

## Implemented Phase 1 foundation

- User registration, login, current-user endpoint, JWT logout revocation, and authentication rate limits.
- User-owned project create, read, update, delete, search, and pagination APIs.
- Episode create, list, update, and delete APIs.
- Global and project-scoped asset listing, upload, download, and delete APIs with size limits and format/signature checks for supported types.
- Dashboard metrics, recent activity endpoint, and persisted user settings.
- React mobile-first project workspace with project search/actions, episode and asset panels, and settings screen.
- PostgreSQL schema migrations, SQLite development support, Docker Compose services, and GitHub Actions CI.

## Not yet verified or incomplete

- Manual Android Chrome QA on a physical phone.
- Production HTTPS/reverse-proxy deployment, backup/restore, and load testing.
- S3-compatible object storage adapter; current asset storage is local filesystem-backed.
- Full frontend interaction test coverage; current automated frontend suite is intentionally small.
- Global asset library and richer project/episode workflow screens.
- Complete security review including penetration testing and dependency/license policy review.
- The npm lockfile is generated in CI and `npm ci` passes against it, but the lockfile is currently retained as a workflow artifact rather than committed to the repository.

## Scope boundary

AI Director, autonomous agent team, generative character creation, 3D sculpting/modeling, rigging, animation, cinematic rendering, voice/music production, and episode video export are Phase 2+ capabilities and are not implemented in Phase 1.

A green CI run verifies the automated checks listed above. It does not by itself prove production readiness or physical-device usability.
