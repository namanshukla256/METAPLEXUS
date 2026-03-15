# MetaPlexus Application Overview

This document explains what MetaPlexus does, how the application is structured, and how the main pieces work together.

## What MetaPlexus Is

MetaPlexus is a local-first metagenomics analysis application.

Its MVP focus is:

1. upload FASTQ files
2. create a local analysis job
3. run Kraken2 classification
4. parse the Kraken2 report
5. show summary metrics, charts, taxonomy flow, and a searchable result table
6. preserve the raw analysis artifacts for download

The app is intentionally built for local, single-user use first.

## Main Goal

The product separates fast UI/API work from slower analysis work.

That means:

1. the API accepts files and creates jobs quickly
2. the worker picks up jobs asynchronously
3. the frontend polls for updates while jobs are running
4. completed results are stored locally in SQLite plus per-job files on disk

## High-Level Architecture

MetaPlexus has 3 application layers:

1. `frontend`
   React + Vite single-page app
2. `backend`
   FastAPI API with SQLAlchemy + SQLite
3. `worker`
   local polling process that runs mock jobs or real Kraken2 jobs

Real Kraken2 execution also depends on:

4. `docker`
   used to run `staphb/kraken2:latest`

## Core Runtime Model

The runtime is local-first and file-backed.

Important idea:
the database stores structured metadata and parsed results, while the filesystem stores uploaded FASTQs, logs, Kraken2 outputs, and derived JSON artifacts.

## Frontend

Location:

```text
frontend/
```

Purpose:

1. provide the dashboard
2. provide upload/import flow
3. show sample/job list
4. render result summaries and taxonomy views

Main routes:

1. `/`
   dashboard
2. `/upload`
   upload/import page
3. `/jobs`
   sample/job list
4. `/jobs/:id`
   analysis results

Important frontend behavior:

1. calls the backend through `VITE_API_URL` or defaults to `http://127.0.0.1:8000/api/v1`
2. uses TanStack Query for server state
3. polls active jobs while they are `pending`, `queued`, `running`, or `parsing`

## Backend API

Location:

```text
backend/app/
```

Purpose:

1. accept uploads
2. validate FASTQ file naming and type
3. create jobs and job records
4. expose dashboard, job, and results endpoints
5. expose artifact download endpoints

Important backend modules:

1. `backend/app/api/routes.py`
   API routes
2. `backend/app/services/jobs.py`
   job creation, listing, results publishing, artifact handling
3. `backend/app/services/uploads.py`
   file extension, gzip, and pairing validation
4. `backend/app/services/parser.py`
   Kraken2 report parsing and derived payload generation
5. `backend/app/services/runner.py`
   mock runner and Dockerized Kraken2 command generation
6. `backend/app/services/worker.py`
   polling worker loop and job processing lifecycle
7. `backend/app/db/models.py`
   SQLAlchemy models

## Worker

The worker is a separate local process.

Purpose:

1. claim the next queued job
2. move the job into `running`
3. execute either:
   mock mode or real Kraken2 mode
4. parse `report.txt`
5. publish rows, summary payloads, and artifacts
6. mark the job `complete`, `failed`, or `canceled`

This keeps the API responsive and makes the UI safe to poll.

## Run Modes

### Mock Mode

Used for:

1. frontend work
2. fast local development
3. smoke testing without Docker

Behavior:

1. no real Kraken2 execution
2. deterministic fake `report.txt` and `output.txt`
3. parsed payloads still flow through the normal publish pipeline

### Kraken2 Mode

Used for:

1. real acceptance testing
2. parser validation
3. artifact validation

Behavior:

1. runs `staphb/kraken2:latest` through Docker
2. writes real `report.txt` and `output.txt`
3. parses the real report into DB rows and derived JSON

## Job Lifecycle

Job statuses:

1. `pending`
2. `queued`
3. `running`
4. `parsing`
5. `complete`
6. `failed`
7. `canceled`

Step lifecycle:

1. `upload`
2. `queue`
3. `kraken2`
4. `parse`
5. `publish`

Each step stores status and timing information so the frontend can show progress cleanly.

## Upload Rules

Supported input extensions:

1. `.fastq`
2. `.fq`
3. `.fastq.gz`
4. `.fq.gz`

Supported paired naming patterns:

1. `_R1` + `_R2`
2. `_1` + `_2`

Important rules:

1. `read_1` must look like R1
2. `read_2` must look like R2
3. paired files must describe the same sample
4. paired files must both be gzipped or both be uncompressed

## Database

Primary DB:

```text
data/metaplexus.db
```

Technology:

1. SQLite
2. SQLAlchemy ORM
3. Alembic migrations

Main tables:

1. `jobs`
   job metadata and lifecycle state
2. `job_files`
   uploaded files and generated file metadata
3. `job_steps`
   pipeline progress state
4. `job_results`
   summary payloads for dashboard and result header
5. `job_taxa`
   parsed taxonomy rows used by the filterable result table
6. `job_artifacts`
   downloadable outputs and derived JSON files

## File Storage

Main storage root:

```text
data/jobs/{job_id}/
```

Per-job layout:

```text
data/jobs/{job_id}/input/
data/jobs/{job_id}/output/
data/jobs/{job_id}/logs/
```

What gets stored:

1. input FASTQ files
2. Kraken2 `report.txt`
3. Kraken2 `output.txt`
4. runner log
5. derived JSON payloads like:
   summary metrics, top taxa, distributions, hierarchy flow, results table

## Results Model

The results page is built from parsed Kraken2 output, especially `report.txt`.

Main result pieces:

1. classification overview text
2. total/classified/unclassified reads
3. top taxon
4. phylum distribution
5. kingdom distribution
6. taxonomy hierarchy flow
7. full searchable/filterable result table
8. artifact downloads

Important design decision:
`output.txt` is preserved as a downloadable artifact, but the main UI is driven by parsed report data.

## API Surface

Main endpoints:

1. `GET /api/v1/health`
2. `GET /api/v1/dashboard`
3. `GET /api/v1/databases`
4. `GET /api/v1/jobs`
5. `POST /api/v1/jobs`
6. `GET /api/v1/jobs/{id}`
7. `POST /api/v1/jobs/{id}/cancel`
8. `POST /api/v1/jobs/{id}/retry`
9. `GET /api/v1/jobs/{id}/artifacts`
10. `GET /api/v1/results/{job_id}`
11. `GET /api/v1/results/{job_id}/table`

## Typical User Flow

Normal app flow:

1. user opens upload page
2. user selects FASTQ files and metadata
3. backend validates and stores files
4. backend creates a queued job
5. worker claims the job
6. worker runs mock or real Kraken2
7. worker parses the report
8. worker stores results, taxonomy rows, and artifacts
9. frontend polls and refreshes once results are ready
10. user opens result page and downloads artifacts if needed

## Why The Architecture Looks Like This

The MVP intentionally avoids:

1. auth
2. remote queues
3. object storage
4. distributed workers
5. cloud orchestration

That keeps the first version simple and reliable for local usage.

In other words:

1. SQLite is enough for one local user
2. local files are enough for job inputs and outputs
3. a polling worker is enough for async execution
4. Docker is enough for the real Kraken2 runtime

## What Is Already Implemented

Implemented MVP areas:

1. backend API for jobs, artifacts, and results
2. SQLite schema and models
3. Alembic migration
4. mock runner
5. Dockerized Kraken2 runner
6. Kraken2 report parser
7. dashboard, upload, jobs, and results UI
8. artifact downloads
9. local fixture seed and QA scripts

## Current Limitations

Not in MVP:

1. Bracken
2. fastp QC
3. host depletion
4. auth
5. multi-user workflows
6. distributed workers
7. read-level browsing UI

Real Kraken2 runs also require a working Docker daemon on the host.

## Most Important Reference Docs

If you need to operate the app:

1. `docs/RUNBOOK.md`

If you need plan/status context:

1. `docs/plan/BACKEND.md`
2. `docs/plan/FRONTEND.md`
3. `docs/plan/DATABASE.md`
4. `docs/plan/Summary 2026-03-14 13-09 IST.md`

## In One Sentence

MetaPlexus is a local-first Kraken2 analysis app where the API creates jobs quickly, a worker processes them asynchronously, SQLite stores structured results, local files preserve artifacts, and the React frontend turns everything into a usable results workflow.
