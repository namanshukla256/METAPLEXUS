# MetaPlexus — Infrastructure Plan

## MVP Summary
- Optimize the project for reliable local execution first.
- Make Docker a required analysis dependency because Kraken2 runs through `staphb/kraken2:latest`.
- Keep the local stack simple:
  - frontend dev server
  - backend API
  - worker process
  - SQLite database
  - Dockerized Kraken2 runner
- Move online deployment to a short future appendix instead of treating it as MVP scope.

## Local Runtime Topology

### Required Processes
- `frontend`
  - React + Vite dev server
- `backend`
  - FastAPI API
- `worker`
  - lightweight queue poller and Kraken2 runner
- `docker`
  - runs `staphb/kraken2:latest` when a real job is claimed

### Required Local Assets
- SQLite DB at `data/metaplexus.db`
- reference database at `data/k2_viral_20260226`
- existing manual QA inputs:
  - `data/Control_S4_R1_001.fastq`
  - `data/Control_S4_R2_001.fastq`

## Directory Layout

```text
data/
├── Control_S4_R1_001.fastq
├── Control_S4_R2_001.fastq
├── k2_viral_20260226/
├── metaplexus.db
└── jobs/
    └── {job_id}/
        ├── input/
        │   ├── sample_R1.fastq
        │   └── sample_R2.fastq
        ├── output/
        │   ├── report.txt
        │   ├── output.txt
        │   └── parsed/
        │       ├── summary.json
        │       ├── flow.json
        │       └── table.json
        └── logs/
            └── worker.log
```

## Prerequisites
- Python 3.12+
- Node 20+
- Docker Desktop or Docker Engine available on the host
- Extracted Kraken2 database under `data/k2_viral_20260226`

## Configuration

### Backend Environment
- `APP_ENV=local`
- `DATA_DIR=./data`
- `DATABASE_URL=sqlite:///./data/metaplexus.db`
- `RUNNER_MODE=mock` or `kraken2`
- `KRAKEN2_DB_ROOT=./data`
- `KRAKEN2_IMAGE=staphb/kraken2:latest`
- `KRAKEN2_THREADS=8`
- `POLL_INTERVAL_SECONDS=3`

### Frontend Environment
- `VITE_API_URL=http://localhost:8000/api/v1`

## Local Setup Tasks

### Dependency Setup
- [ ] Create backend virtual environment and install Python dependencies.
- [ ] Install frontend dependencies with `npm install`.
- [ ] Confirm Docker is installed and reachable from the shell.
- [ ] Pull `staphb/kraken2:latest`.
- [ ] Confirm `data/k2_viral_20260226` exists and contains the extracted DB files.

### Runtime Setup
- [ ] Initialize SQLite database and run Alembic migrations.
- [ ] Start the backend API.
- [ ] Start the worker process in mock mode for fast development.
- [ ] Start the frontend dev server.
- [ ] Switch the worker to real Kraken2 mode for end-to-end validation.

## Local Run Modes

### Mock Mode
Use for:
- frontend implementation
- API integration work
- fast regression testing

Behavior:
- worker creates deterministic fake artifacts and parsed payloads
- no Docker dependency at execution time after initial setup

Tasks:
- [ ] Document how to start mock mode.
- [ ] Provide one tiny mock fixture job for clean-room UI testing.
- [ ] Keep mock outputs stable so screenshots and tests do not drift.

### Real Kraken2 Mode
Use for:
- final MVP validation
- parser development
- artifact validation

Behavior:
- worker launches Dockerized Kraken2
- writes real `report.txt` and `output.txt`
- parses real result outputs into DB and derived JSON

Tasks:
- [ ] Document the exact worker mode toggle.
- [ ] Validate single-end and paired-end command generation.
- [ ] Validate compressed and uncompressed FASTQ support.
- [ ] Validate readable failure messages when Docker or the DB path is missing.

## Smoke Test Plan

### Quick Smoke Test
- [ ] Start API, worker in mock mode, and frontend.
- [ ] Submit a small test job through the UI.
- [ ] Confirm job progression from `pending` to `complete`.
- [ ] Confirm results page renders charts, table, and artifacts.

### Real Local Smoke Test
- [ ] Switch to `RUNNER_MODE=kraken2`.
- [ ] Submit the manual acceptance pair:
  - `data/Control_S4_R1_001.fastq`
  - `data/Control_S4_R2_001.fastq`
- [ ] Run against `data/k2_viral_20260226`.
- [ ] Confirm `report.txt` and `output.txt` are written under the job directory.
- [ ] Confirm parsed data is written to the DB and derived JSON outputs.
- [ ] Confirm the results UI renders summary metrics, taxonomy flow, and the full table.

## Optional Convenience Layer
- [ ] Add `docker compose` only if it reduces onboarding friction.
- [ ] Keep compose support optional, not required for the MVP architecture.
- [ ] Avoid reintroducing Redis, Celery, or extra local services through compose.

## Troubleshooting Coverage
- [ ] Missing Docker binary
- [ ] Docker image not pulled
- [ ] Invalid or missing Kraken2 DB path
- [ ] Unsupported FASTQ extension
- [ ] Bad paired-end upload
- [ ] Worker stopped while jobs remain queued
- [ ] Partial output written before failure

## Deferred Future Deployment Appendix
- [ ] Add a short note on how this local-first stack could later move to Vercel/Render/Supabase or another hosted stack.
- [ ] Do not let deployment concerns change MVP architecture decisions.
