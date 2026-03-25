# MetaPlexus Runbook

This is the single reference file for setting up, running, seeding, and verifying the MetaPlexus app locally.

## Repo Root

All commands below assume you start from:

```bash
/Users/namanshukla/Downloads/CODING/MetaPlexus
```

## What Runs

Local MetaPlexus has 3 app processes:

1. `backend` API on `http://127.0.0.1:8000`
2. `worker` for mock jobs or real Kraken2 jobs
3. `frontend` Vite app on `http://127.0.0.1:5173`

Optional fourth dependency for real runs:

4. `docker` daemon for `staphb/kraken2:latest`

## Required Assets

Expected local assets:

```text
data/Control_S4_R1_001.fastq
data/Control_S4_R2_001.fastq
data/k2_viral_20260226/
```

Main SQLite database:

```text
data/metaplexus.db
```

## One-Time Setup

### Backend

Use the existing project virtualenv:

```bash
./myenv/bin/pip install ./backend
```

If you want a fresh backend venv instead:

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -U pip setuptools wheel
pip install .
cd ..
```

### Backend Env

Create a local backend env file if needed:

```bash
cp backend/.env.example backend/.env
```

Default backend settings:

```env
APP_ENV=development
DATA_DIR=../data
DATABASE_URL=sqlite:///../data/metaplexus.db
RUNNER_MODE=mock
KRAKEN2_DB_ROOT=../data
# Seeds the default per-job CPU runtime config shown in Upload / Import.
KRAKEN2_THREADS=8
KRAKEN2_IMAGE=staphb/kraken2:latest
KRAKEN2_PLATFORM=linux/amd64
WORKER_POLL_SECONDS=2.0
WORKER_IDLE_SLEEP_SECONDS=3.0
WORKER_HEARTBEAT_SECONDS=2.0
API_HOST=127.0.0.1
API_PORT=8000
```

### Frontend

Install frontend dependencies:

```bash
cd frontend
env PATH=/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin \
  /opt/homebrew/bin/node /opt/homebrew/lib/node_modules/npm/bin/npm-cli.js install
cd ..
```

### Database Init

Preferred first-time init:

```bash
cd backend
../myenv/bin/alembic upgrade head
cd ..
```

Note:
The backend also calls `init_db()` on startup, but `alembic upgrade head` is the cleaner first-run path.

## Daily Startup

Open 3 terminals from the repo root.

### Terminal 1: Backend API

```bash
cd backend
../myenv/bin/metaplexus-api
```

API base URL:

```text
http://127.0.0.1:8000/api/v1
```

Health check:

```bash
curl http://127.0.0.1:8000/api/v1/health
```

### Terminal 2: Worker

Mock mode:

```bash
cd backend
RUNNER_MODE=mock ../myenv/bin/metaplexus-worker
```

Real Kraken2 mode:

```bash
cd backend
env PATH=/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin RUNNER_MODE=kraken2 KRAKEN2_PLATFORM=linux/amd64 \
  ../myenv/bin/metaplexus-worker
```

### Terminal 3: Frontend

```bash
cd frontend
env PATH=/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin \
  /opt/homebrew/bin/node /opt/homebrew/lib/node_modules/npm/bin/npm-cli.js run dev -- --host 127.0.0.1
```

Frontend URL:

```text
http://127.0.0.1:5173
```

## Recommended Workflow

### Fast UI/API Workflow

Use this for normal development:

1. Start backend API.
2. Start worker with `RUNNER_MODE=mock`.
3. Start frontend.
4. Upload files in the UI or seed fixture jobs.

Runtime notes:

1. Hardware profile, CPU cores, and optional memory limits are stored per job.
2. If you do not override CPU cores in the UI, the default comes from `KRAKEN2_THREADS`.

### Real Kraken2 Workflow

Use this for end-to-end validation:

1. Make sure Docker Desktop or Docker Engine is running.
2. Start backend API.
3. Start worker with `RUNNER_MODE=kraken2`.
4. On Apple Silicon / arm64 hosts, keep `KRAKEN2_PLATFORM=linux/amd64`.
5. Submit the bundled FASTQ pair against `k2_viral_20260226`.

## Seed Commands

### Seed Lightweight Fixture Jobs

Creates complete, running, and failed example jobs for local UI/backend work without Kraken2:

```bash
./myenv/bin/python backend/scripts/seed_jobs.py --mode fixture --replace-existing
```

### Seed One Real Completed Job

Uses the bundled FASTQ pair and Kraken2 database:

```bash
env PATH=/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin \
  ./myenv/bin/python backend/scripts/seed_jobs.py --mode real --replace-existing
```

This requires Docker daemon access.

## QA Commands

### Mock Smoke Test

Runs a complete mock workflow and verifies published results:

```bash
./myenv/bin/python backend/scripts/run_local_qa.py --mode mock --replace-existing
```

### Real Kraken2 Acceptance Test

Runs the real local Kraken2 workflow against the bundled data assets:

```bash
env PATH=/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin \
  ./myenv/bin/python backend/scripts/run_local_qa.py --mode kraken2 --replace-existing
```

If this fails with a Docker daemon error, start Docker first and rerun it.
If this fails with an arm64 manifest error, use `KRAKEN2_PLATFORM=linux/amd64`.

## Frontend Commands

Run dev server:

```bash
cd frontend
env PATH=/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin \
  /opt/homebrew/bin/node /opt/homebrew/lib/node_modules/npm/bin/npm-cli.js run dev -- --host 127.0.0.1
```

Production build:

```bash
cd frontend
env PATH=/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin \
  /opt/homebrew/bin/node /opt/homebrew/lib/node_modules/npm/bin/npm-cli.js run build
```

Frontend tests:

```bash
cd frontend
env PATH=/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin \
  /opt/homebrew/bin/node /opt/homebrew/lib/node_modules/npm/bin/npm-cli.js run test
```

Frontend API override if needed:

```bash
cd frontend
VITE_API_URL=http://127.0.0.1:8000/api/v1 \
env PATH=/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin \
  /opt/homebrew/bin/node /opt/homebrew/lib/node_modules/npm/bin/npm-cli.js run dev -- --host 127.0.0.1
```

## Backend Commands

Run API:

```bash
cd backend
../myenv/bin/metaplexus-api
```

Run worker:

```bash
cd backend
RUNNER_MODE=mock ../myenv/bin/metaplexus-worker
```

Apply migrations:

```bash
cd backend
../myenv/bin/alembic upgrade head
```

## Useful Checks

List jobs:

```bash
curl http://127.0.0.1:8000/api/v1/jobs
```

View health:

```bash
curl http://127.0.0.1:8000/api/v1/health
```

Check Docker:

```bash
/usr/local/bin/docker --version
/usr/local/bin/docker info
```

Check that the Kraken2 DB exists:

```bash
ls data/k2_viral_20260226
```

## Common Paths

Job data goes under:

```text
data/jobs/{job_id}/
```

Per-job layout:

```text
data/jobs/{job_id}/input/
data/jobs/{job_id}/output/
data/jobs/{job_id}/logs/
```

## Common Problems

### Docker not running

Symptom:

```text
Cannot connect to the Docker daemon
```

Fix:
Start Docker Desktop or Docker Engine, then rerun the worker or QA command.

### Frontend cannot reach backend

Check:

1. Backend is running on `127.0.0.1:8000`
2. Frontend is pointing to `http://127.0.0.1:8000/api/v1`

### Jobs stay queued

Check:

1. Worker process is running
2. Worker mode matches what you expect: `mock` or `kraken2`

### Real jobs fail immediately

Check:

1. Docker daemon is running
2. `data/k2_viral_20260226` exists
3. FASTQ files exist in `data/`

## Quickest Start

If you just want the app running fast with fake jobs:

1. Start API:

```bash
cd backend && ../myenv/bin/metaplexus-api
```

2. Start mock worker:

```bash
cd backend && RUNNER_MODE=mock ../myenv/bin/metaplexus-worker
```

3. Start frontend:

```bash
cd frontend && env PATH=/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin /opt/homebrew/bin/node /opt/homebrew/lib/node_modules/npm/bin/npm-cli.js run dev -- --host 127.0.0.1
```

4. Seed fixture jobs:

```bash
./myenv/bin/python backend/scripts/seed_jobs.py --mode fixture --replace-existing
```
