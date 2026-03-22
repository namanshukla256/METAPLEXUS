# App Setup

This guide is for setting up MetaPlexus on a new machine, especially a fresh Linux environment.

## What This App Runs

The application stack has 3 main services:

- `api`: FastAPI backend
- `worker`: background job runner
- `frontend`: React app served by nginx

It also relies on 2 analysis images:

- `staphb/kraken2:latest`
- `s2a-bio/esviritu:latest`

## Important Deployment Notes

- `api` and `frontend` are built locally by Docker Compose.
- `worker` reuses the backend image.
- `staphb/kraken2:latest` is pulled from Docker Hub.
- `s2a-bio/esviritu:latest` is expected to exist locally and should be built from [`docker/esviritu/Dockerfile`](/e:/METAPLEXUS/docker/esviritu/Dockerfile).
- The worker requires Docker socket access through `/var/run/docker.sock`.
- Real Kraken2 runs require a Kraken2 database directory under `data/<database_key>/`.
- Real EsViritu runs require the EsViritu database at `data/esviritu_DB/v3.2.4/`.

## Files That Matter

- Compose stack: [`docker-compose.yml`](/e:/METAPLEXUS/docker-compose.yml)
- Compose env template: [`.env.compose.example`](/e:/METAPLEXUS/.env.compose.example)
- Backend image: [`backend/Dockerfile`](/e:/METAPLEXUS/backend/Dockerfile)
- Frontend image: [`frontend/Dockerfile`](/e:/METAPLEXUS/frontend/Dockerfile)
- EsViritu image: [`docker/esviritu/Dockerfile`](/e:/METAPLEXUS/docker/esviritu/Dockerfile)
- EsViritu DB setup helper: [`scripts/setup_esviritu_db.sh`](/e:/METAPLEXUS/scripts/setup_esviritu_db.sh)
- Backend env example: [`backend/.env.example`](/e:/METAPLEXUS/backend/.env.example)

## Linux Prerequisites

Install:

- Git
- Docker Engine
- Docker Compose plugin

Confirm Docker works:

```bash
docker --version
docker compose version
docker ps
```

## 1. Clone the Repository

```bash
git clone <your-repo-url> METAPLEXUS
cd METAPLEXUS
```

## 2. Create the Root Env File

Copy the compose template:

```bash
cp .env.compose.example .env
```

## 3. Adjust the Root `.env`

At minimum review these values:

```env
RUNNER_MODE=mock
KRAKEN2_IMAGE=staphb/kraken2:latest
ESVIRITU_IMAGE=s2a-bio/esviritu:latest
VITE_API_URL=http://localhost:8000/api/v1
JWT_SECRET_KEY=replace-this-with-a-strong-secret
```

Recommended:

- Start with `RUNNER_MODE=mock` for first boot.
- Change `JWT_SECRET_KEY` before any shared use.
- Leave `ESVIRITU_PLATFORM` empty on normal native Linux.
- On x86_64 Linux, you usually do not need `KRAKEN2_PLATFORM=linux/amd64`.

## 4. Build the EsViritu Image

If you want EsViritu support, build the local image first:

```bash
docker build -t s2a-bio/esviritu:latest docker/esviritu/
```

Without this, EsViritu jobs will not run unless you publish and pull that image from your own registry.

## 5. Pull the Kraken2 Image

```bash
docker pull staphb/kraken2:latest
```

## 6. Prepare the Data Directory

The compose stack mounts the repo `data/` directory into the containers at `/app/data`.

Expected important contents:

- SQLite DB will live at `data/s2a-bio.db`
- Kraken2 DB should be under `data/<database_key>/`
- EsViritu DB should be under `data/esviritu_DB/v3.2.4/`

Example from this repo:

- `data/k2_viral_20260226/`
- `data/esviritu_DB/v3.2.4/`

## 7. Install the EsViritu Database

Run:

```bash
bash scripts/setup_esviritu_db.sh
```

That installs the EsViritu DB to:

```text
data/esviritu_DB/v3.2.4
```

## 8. Add a Kraken2 Database

Kraken2 requires a database directory matching the selected `database_key`.

For example, if users submit jobs with:

```text
database_key = k2_viral_20260226
```

then this folder must exist:

```text
data/k2_viral_20260226/
```

If the folder is missing, Kraken2 jobs will fail because the worker resolves the DB from `KRAKEN2_DB_ROOT` plus the submitted `database_key`.

## 9. Start the Stack

```bash
docker compose up --build -d
```

This starts:

- backend on port `8000`
- frontend on port `5173`
- worker in the background

## 10. Check That Everything Is Up

```bash
docker compose ps
docker compose logs api --tail=100
docker compose logs worker --tail=100
docker compose logs frontend --tail=100
```

Open:

- Frontend: `http://localhost:5173`
- Backend health: `http://localhost:8000/api/v1/health`

## 11. Real Analysis Requirements

For real runs:

- `RUNNER_MODE=kraken2` in root `.env`
- Kraken2 DB present in `data/<database_key>/`
- Docker socket mounted and accessible
- `staphb/kraken2:latest` available locally

For EsViritu runs:

- `s2a-bio/esviritu:latest` built locally
- EsViritu DB present at `data/esviritu_DB/v3.2.4/`

## 12. Remote Access Notes

The current defaults are localhost-oriented.

Two things matter if you will open the app from another machine:

1. `VITE_API_URL`

This is baked into the frontend image at build time. If the Linux host is accessed remotely, change it before `docker compose up --build`:

```env
VITE_API_URL=http://<linux-host-ip>:8000/api/v1
```

2. `CORS_ORIGINS`

In the current compose file this is hardcoded to localhost values. If the frontend will be served to other hosts, update [`docker-compose.yml`](/e:/METAPLEXUS/docker-compose.yml) to include your real browser origin.

Current value:

```text
["http://127.0.0.1:5173","http://localhost:5173"]
```

If you expect remote browser access, it is worth making this env-driven.

## 13. Common Problems

- `worker` cannot run analysis containers:
  The Docker socket mount is missing or Docker permissions are not available.

- Kraken2 job says database not found:
  The submitted `database_key` does not match a folder under `data/`.

- EsViritu job fails immediately:
  `s2a-bio/esviritu:latest` was not built locally or `data/esviritu_DB/v3.2.4/` is missing.

- Frontend loads but API calls fail remotely:
  `VITE_API_URL` still points to `localhost`, or CORS is still restricted to localhost origins.

- First startup works but real analysis does not:
  The app is in `mock` mode, or databases are not prepared yet.

## 14. Recommended First Boot Sequence

Use this order on a new Linux machine:

1. Install Docker and clone the repo.
2. Copy `.env.compose.example` to `.env`.
3. Set `RUNNER_MODE=mock`.
4. Build `s2a-bio/esviritu:latest` if EsViritu will be used.
5. Pull `staphb/kraken2:latest`.
6. Run `docker compose up --build -d`.
7. Verify frontend and backend health.
8. Add Kraken2 and EsViritu databases.
9. Switch to `RUNNER_MODE=kraken2` when ready for real jobs.

## 15. Useful Commands

```bash
docker compose up --build -d
docker compose down
docker compose ps
docker compose logs api --tail=100
docker compose logs worker --tail=100
docker compose logs frontend --tail=100
docker build -t s2a-bio/esviritu:latest docker/esviritu/
docker pull staphb/kraken2:latest
bash scripts/setup_esviritu_db.sh
```
