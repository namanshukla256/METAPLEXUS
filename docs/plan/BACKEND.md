# MetaPlexus — Backend Plan

## MVP Summary
- Build a local-first backend around `FastAPI + SQLite + local filesystem + separate worker process`.
- Run real Kraken2 jobs through Docker with `staphb/kraken2:latest`.
- Keep the request cycle fast: the API only validates input, stores files, creates a job, and returns immediately.
- Generate all MVP charts and tables from Kraken2 `report.txt`; keep `output.txt` as a downloadable artifact only.
- Remove cloud-first concerns from v1: no Celery, Redis, S3, MinIO, auth, or remote orchestration.

## Locked Decisions
- Runtime: local single-user app, no login.
- Analysis scope: Kraken2 only.
- Queue model: DB-backed polling worker, not in-request execution.
- Storage contract:
  - Input files: `data/jobs/{job_id}/input/`
  - Output files: `data/jobs/{job_id}/output/`
  - Logs: `data/jobs/{job_id}/logs/`
- Supported inputs: `.fastq`, `.fq`, `.fastq.gz`, `.fq.gz`
- Pairing rules:
  - `_R1` + `_R2`
  - `_1` + `_2`
- Modes:
  - `mock`: generate deterministic fake outputs for fast UI work
  - `kraken2`: run the Dockerized Kraken2 command for real

## API Surface

### Health
- `GET /api/v1/health`
  - Returns API status, DB connectivity, worker mode, and configured data paths.

### Jobs
- `GET /api/v1/jobs`
  - Returns the job list for the dashboard and samples table.
- `POST /api/v1/jobs`
  - `multipart/form-data`
  - Fields:
    - `sample_name`
    - `sample_type`
    - `host_label`
    - `notes`
    - `database_key`
    - `read_1`
    - `read_2` optional
  - Validates filenames, file types, pairing, and selected database path.
- `GET /api/v1/jobs/{id}`
  - Returns job metadata, step statuses, log summary, file metadata, and artifact list.
- `POST /api/v1/jobs/{id}/cancel`
  - Cancels pending or running jobs.
- `POST /api/v1/jobs/{id}/retry`
  - Requeues failed or canceled jobs after cleaning transient worker state.
- `GET /api/v1/jobs/{id}/artifacts`
  - Returns file metadata and download paths for `report.txt`, `output.txt`, logs, and derived JSON payloads.

### Results
- `GET /api/v1/results/{job_id}`
  - Returns summary payload for the analysis page:
    - classification overview
    - summary metrics
    - top taxa
    - phylum distribution
    - hierarchy flow data
    - artifact links
- `GET /api/v1/results/{job_id}/table`
  - Returns the full parsed result table with search, rank filter, and pagination parameters.

## Job Lifecycle
- `pending`: files accepted, not yet queued
- `queued`: ready for worker pickup
- `running`: Kraken2 process running
- `parsing`: Kraken2 completed, parser is generating normalized outputs
- `complete`: results published and available in UI
- `failed`: runner or parser failed
- `canceled`: user canceled the job

## Step Lifecycle
- `upload`
- `queue`
- `kraken2`
- `parse`
- `publish`

Each step stores:
- `status`
- `started_at`
- `completed_at`
- `message`
- `log_path` optional

## Runner Contract
- The worker polls the database for the next `queued` job.
- The worker builds the Kraken2 command from stored file paths and database config.
- The worker never depends on hardcoded sample paths from `docs/Info.md`; those are only for manual QA.
- Command rules:
  - add `--paired` only when `read_2` exists
  - add `--gzip-compressed` only when both provided files are gzipped
  - always add `--use-names`
  - always add `--threads` using the configured `KRAKEN2_THREADS` value (default `8`)
  - always write `report.txt` and `output.txt` into the job output directory
- The worker stores stdout/stderr logs under `data/jobs/{job_id}/logs/`.
- On failure, the worker updates both the job status and the current step status with a readable error message.

## Parser Contract
- Parse `report.txt` into normalized records with:
  - `taxon_name`
  - `taxon_id`
  - `rank_code`
  - `normalized_rank`
  - `percent_of_reads`
  - `reads_direct`
  - `reads_clade`
  - `depth`
  - `parent_taxon_id`
  - `display_order`
- Derive summary payloads from parsed rows:
  - total reads
  - classified reads
  - classified percent
  - top taxa list
  - phylum distribution
  - kingdom distribution
  - hierarchy flow chart data
  - dominant-taxa classification overview text
- Preserve raw files as artifacts so the user can inspect or download them later.

## Local Development Workflow
- API process:
  - serves routes
  - stores uploads
  - creates jobs
  - exposes results
- Worker process:
  - polls for queued jobs
  - runs mock or real Kraken2
  - parses outputs
  - registers artifacts

## Tasks

### Foundation
- [x] Bootstrap `backend/` project structure around FastAPI, SQLAlchemy, and SQLite.
- [x] Add settings management for `APP_ENV`, `DATA_DIR`, `DATABASE_URL`, `RUNNER_MODE`, and `KRAKEN2_DB_ROOT`.
- [x] Add shared path helpers for `data/jobs/{job_id}` creation.
- [x] Add consistent API error responses for validation, runtime, and artifact access failures.

### Job Submission
- [x] Implement multipart upload endpoint for `read_1` and optional `read_2`.
- [x] Validate supported FASTQ extensions for compressed and uncompressed files.
- [x] Implement filename-based auto-pair verification.
- [x] Copy uploaded files into `data/jobs/{job_id}/input/`.
- [x] Record file size, original filename, detected compression, and inferred read direction.
- [x] Store job metadata including `sample_name`, `sample_type`, `host_label`, `notes`, and `database_key`.
- [x] Create initial step rows for `upload`, `queue`, `kraken2`, `parse`, and `publish`.

### Worker + Runner
- [x] Implement a lightweight polling worker CLI.
- [x] Add DB-safe job reservation so only one worker can claim a job.
- [x] Implement mock runner mode with deterministic artifacts for frontend development.
- [x] Implement real Kraken2 runner mode using `subprocess`.
- [x] Build Docker command arguments dynamically based on input type and compression.
- [x] Capture runner logs and store them in the job log directory.
- [x] Implement cancel handling for queued jobs and best-effort cancel handling for running jobs.

### Parsing + Result Publishing
- [x] Parse Kraken2 `report.txt` into normalized taxonomy rows.
- [x] Normalize Kraken2 rank codes into stable UI-facing ranks.
- [x] Build summary metrics for results header and dashboard cards.
- [x] Build phylum and kingdom chart payloads from parsed rows.
- [x] Build hierarchy flow data for the taxonomy/composition visualization.
- [x] Register `report.txt`, `output.txt`, parser JSON caches, and logs as job artifacts.
- [x] Mark the `publish` step complete only after all derived data is stored successfully.

### API Read Endpoints
- [x] Implement job list filtering by status and search text.
- [x] Implement job detail endpoint with step timeline and artifacts.
- [x] Implement results summary endpoint for the analysis page.
- [x] Implement results table endpoint with pagination, search, and rank filtering.
- [x] Implement retry logic for failed and canceled jobs.

### Testing
- [ ] Add unit tests for file-type validation and pairing logic.
- [ ] Add unit tests for gzip detection and Docker command generation.
- [ ] Add unit tests for rank normalization and report parsing.
- [ ] Add API tests for create, list, detail, cancel, retry, and results endpoints.
- [ ] Add worker tests with a fake runner for queue polling and failure recovery.
- [x] Add a manual QA script for the real local run against:
  - `data/Control_S4_R1_001.fastq`
  - `data/Control_S4_R2_001.fastq`
  - `data/k2_viral_20260226`
  - Script: `backend/scripts/run_local_qa.py --mode kraken2`

## Deferred After MVP
- [ ] Add Bracken support.
- [ ] Add fastp QC integration.
- [ ] Add host depletion.
- [ ] Add user accounts and auth.
- [ ] Add distributed queues or remote workers.
- [ ] Add read-level browsing from Kraken2 `output.txt`.
