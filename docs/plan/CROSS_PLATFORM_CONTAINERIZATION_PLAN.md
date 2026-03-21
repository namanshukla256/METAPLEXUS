# Cross-Platform Runtime Plan (Windows, Linux, macOS)

## Objective

Make the full app (frontend + backend API + worker + DB + analysis tooling) start with a single command on any machine, then make releases reproducible through container images and GitHub automation.

Primary target user command:

- docker compose up -d

## Current State Assessment

The repository is already close to container-ready, but there are portability gaps:

- Startup scripts are local-machine oriented and macOS-specific (AppleScript terminal launching): [scripts/start_local.sh](scripts/start_local.sh)
- There is no top-level Docker Compose file yet.
- Backend and worker already have clean process entrypoints: [backend/pyproject.toml](backend/pyproject.toml)
- Worker executes Kraken2 and EsViritu via Docker CLI, so containerized worker needs Docker daemon access: [backend/app/services/runner.py](backend/app/services/runner.py), [backend/app/services/esviritu_runner.py](backend/app/services/esviritu_runner.py)
- Frontend already supports API URL injection via env var (good for Compose): [frontend/src/lib/api.js](frontend/src/lib/api.js)
- EsViritu Docker image exists locally but is not yet published as a reproducible multi-platform image: [docker/esviritu/Dockerfile](docker/esviritu/Dockerfile)

## Recommended Deployment Strategy

Use a hybrid container strategy:

- Containerize frontend, backend API, and worker.
- Keep analysis engines (Kraken2, EsViritu) as runtime Docker containers launched by worker (current code path).
- Mount Docker socket into worker container so worker can run nested docker commands against host daemon.
- Use named volumes for app data and bind mounts for big databases when needed.

Why this strategy now:

- Lowest code change risk because it matches existing worker implementation.
- Works on Windows/Linux/macOS with Docker Desktop or Docker Engine.
- Easy to operate for users: one compose command and one env file.

## Plan By Phase

## Phase 1: Baseline Containerization (MVP)

Goal: Single-command local run on any OS.

Deliverables:

- backend/Dockerfile for API + worker runtime image.
- frontend/Dockerfile for production static assets served by Nginx or lightweight Node static server.
- docker-compose.yml at repo root with services:
	- api
	- worker
	- frontend
- Shared volumes:
	- metaplexus_data for jobs and sqlite file
	- optional bind mount for host data databases
- Worker service mount:
	- /var/run/docker.sock:/var/run/docker.sock

Environment conventions:

- API container:
	- API_HOST=0.0.0.0
	- DATABASE_URL points to mounted volume path
	- DATA_DIR points to mounted volume path
- Frontend container:
	- VITE_API_URL points to api service URL (or reverse proxy path)
- Worker container:
	- same DATA_DIR and DATABASE_URL as API
	- RUNNER_MODE as required

Acceptance criteria:

- New machine can run app with:
	- docker compose up -d
- Frontend reachable and can submit jobs.
- Worker picks up jobs and writes outputs.

## Phase 2: Database and Asset Packaging

Goal: Remove manual setup friction for bundled DB assets.

Deliverables:

- Add one of two profile options in Compose:
	- profile small-demo: ships tiny sample assets in image/volume
	- profile full-data: mounts host data directory for large Kraken2/EsViritu DB
- Provide scripts to fetch data into expected host path:
	- scripts/setup_esviritu_db.sh already exists and can be reused with clearer target docs: [scripts/setup_esviritu_db.sh](scripts/setup_esviritu_db.sh)
- Explicit env file templates:
	- .env.compose.example for service-level values
	- backend/.env.container.example for backend internals

Acceptance criteria:

- User can choose quick demo mode or full local analysis mode.
- No manual per-OS command differences required.

## Phase 3: CI/CD and Image Publishing

Goal: Repeatable builds and easy pull on other machines.

Deliverables:

- GitHub Actions workflow:
	- build backend image
	- build frontend image
	- build/push EsViritu image from docker/esviritu
	- push to GitHub Container Registry (recommended) or Docker Hub
- Tagging strategy:
	- main -> latest
	- git tag vX.Y.Z -> vX.Y.Z
	- optional commit SHA tag
- Security checks:
	- image vulnerability scan (Trivy or Grype)
- Basic smoke test in CI:
	- docker compose up
	- health check API and frontend endpoints

Acceptance criteria:

- Fresh machine can pull versioned images and start without local build.
- Rollback by image tag is possible.

## Phase 4: Production-Style Deployment Option

Goal: Optional hosted deployment for team access.

Options:

- Option A (simple): Single VM with Docker Compose.
- Option B (scalable): Kubernetes later, not needed now.

Recommended first production path:

- VM + Compose + reverse proxy (Caddy or Nginx)
- TLS + domain
- persistent volume backups for SQLite/jobs

Note:

- If multi-user concurrency grows, migrate from SQLite to Postgres in a later phase.

## Repo Changes Checklist (Implementation Backlog)

- Add backend container build file and startup command.
- Add frontend container build file.
- Add root docker-compose.yml.
- Add docker-compose.override.yml for local development convenience.
- Add .dockerignore files for backend/frontend.
- Add .env.compose.example.
- Update [README.md](README.md) with:
	- Quickstart via Compose
	- Windows/Linux/macOS notes
	- Data mount instructions
- Keep existing scripts as fallback for non-container local dev.

## Cross-Platform Notes

- Windows + Docker Desktop:
	- Ensure project path is shared with Docker Desktop.
	- Prefer WSL2 backend for best file I/O performance.
- Linux:
	- Ensure user can access Docker daemon (docker group).
- macOS:
	- No AppleScript dependency once Compose is primary startup path.

## Risks and Mitigations

- Risk: Worker-in-container cannot access host Docker.
	- Mitigation: mount docker socket and validate with startup self-check.
- Risk: Large DB assets too big for image layers.
	- Mitigation: keep DBs mounted from host/download step, not baked in.
- Risk: Apple Silicon vs amd64 analysis image mismatch.
	- Mitigation: keep KRAKEN2_PLATFORM and ESVIRITU_PLATFORM configurable in env.

## Suggested Execution Order (1-Week Practical Sprint)

- Day 1: Backend and frontend Dockerfiles.
- Day 2: Compose stack and volume wiring.
- Day 3: Env templates + docs + first-time run verification on macOS.
- Day 4: Test on Linux and Windows (or teammate validation).
- Day 5: Add GitHub Actions image publish pipeline.

## Definition of Done

Done means all of the following are true:

- A new user on Windows/Linux/macOS can start everything with one documented command.
- No manual Python or Node installation required on host (only Docker).
- Worker processes jobs successfully using Kraken2/EsViritu containers.
- Images are published from GitHub automatically on release tags.
- README documents both quickstart and troubleshooting.
