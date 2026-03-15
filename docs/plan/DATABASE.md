# MetaPlexus — Database Plan

## MVP Summary
- Use SQLite for the first local MVP.
- Keep the schema small, explicit, and optimized for a single-user workstation workflow.
- Separate raw job metadata, uploaded files, step tracking, parsed summary payloads, taxonomy rows, and artifacts.
- Defer PostgreSQL until remote deployment or multi-user support becomes necessary.

## Storage Choices
- Primary DB: SQLite file at `data/metaplexus.db`
- ORM: SQLAlchemy
- Migrations: Alembic
- File storage: local filesystem under `data/jobs/`

## Core Enums

### Job Status
- `pending`
- `queued`
- `running`
- `parsing`
- `complete`
- `failed`
- `canceled`

### Step Status
- `pending`
- `running`
- `complete`
- `failed`
- `skipped`

### Input Type
- `single_end`
- `paired_end`

### File Role
- `read_1`
- `read_2`
- `report`
- `output`
- `log`
- `derived_json`
- `other`

## Tables

### `jobs`
Purpose:
- source of truth for job lifecycle, metadata, and filesystem paths

Important columns:
- `id` UUID or text primary key
- `sample_name`
- `sample_type`
- `host_label`
- `notes`
- `database_key`
- `input_type`
- `status`
- `runner_mode`
- `original_input_dir`
- `output_dir`
- `log_dir`
- `error_message`
- `created_at`
- `queued_at`
- `started_at`
- `completed_at`
- `updated_at`

Notes:
- no `users` table in MVP
- no cloud storage URLs in MVP

### `job_files`
Purpose:
- track uploaded input files and generated files with stable metadata

Important columns:
- `id`
- `job_id`
- `role`
- `original_name`
- `stored_name`
- `stored_path`
- `extension`
- `is_gzipped`
- `size_bytes`
- `created_at`

### `job_steps`
Purpose:
- explicit pipeline progress for UI and retry/debug flow

Important columns:
- `id`
- `job_id`
- `step_name`
- `status`
- `message`
- `log_path`
- `started_at`
- `completed_at`

Step names for MVP:
- `upload`
- `queue`
- `kraken2`
- `parse`
- `publish`

### `job_results`
Purpose:
- store summary values used by dashboard cards and results header without recalculating them from the full taxonomy table on every request

Important columns:
- `id`
- `job_id`
- `total_reads`
- `classified_reads`
- `unclassified_reads`
- `classified_percent`
- `top_taxon_name`
- `top_taxon_percent`
- `dominant_group`
- `kingdom_distribution_json`
- `phylum_distribution_json`
- `top_taxa_json`
- `hierarchy_flow_json`
- `summary_notes_json`
- `created_at`
- `updated_at`

### `job_taxa`
Purpose:
- full parsed Kraken2 result table used by search/filter UI and derived chart generation

Important columns:
- `id`
- `job_id`
- `taxon_id`
- `taxon_name`
- `rank_code`
- `normalized_rank`
- `depth`
- `parent_taxon_id`
- `percent_of_reads`
- `reads_direct`
- `reads_clade`
- `display_order`
- `created_at`

Notes:
- this replaces the earlier `sequences` table design
- do not store read-level per-fragment output here

### `job_artifacts`
Purpose:
- expose downloadable outputs in a clean UI-oriented way

Important columns:
- `id`
- `job_id`
- `artifact_type`
- `label`
- `stored_path`
- `mime_type`
- `size_bytes`
- `sort_order`
- `created_at`

## Rank Normalization
Normalize Kraken2 report ranks into stable UI values:

| Kraken2 code | Normalized rank |
|---|---|
| `R` | `root` |
| `R1`, `R2`, `R3` | `root_branch` |
| `D` | `domain` |
| `K` | `kingdom` |
| `P` | `phylum` |
| `C` | `class` |
| `O` | `order` |
| `F` | `family` |
| `G` | `genus` |
| `S` | `species` |
| `S1` and other leaf extensions | `subspecies_or_leaf` |
| unknown values | `other` |

## Index Plan
- [x] Add index on `jobs.status`
- [x] Add index on `jobs.created_at DESC`
- [x] Add index on `job_steps.job_id`
- [x] Add unique index on `job_steps(job_id, step_name)`
- [x] Add unique index on `job_results.job_id`
- [x] Add index on `job_taxa.job_id`
- [x] Add index on `job_taxa.normalized_rank`
- [x] Add index on `job_taxa.reads_clade DESC`
- [x] Add index on `job_taxa.parent_taxon_id`
- [x] Add index on `job_artifacts.job_id`

## Migration Tasks
- [x] Initialize Alembic for the local database.
- [x] Create initial schema migration for all six MVP tables.
- [x] Add enum/check constraints for statuses, input types, and file roles.
- [x] Add path length and non-null constraints where needed.
- [x] Add timestamps with consistent defaults.
- [x] Add downgrade path for the initial schema.

## Seed Data Tasks
- [x] Add a tiny fixture seed for local frontend/backend development without Kraken2.
- [x] Add a documented path for seeding from a real completed run.
- [x] Keep the real-run fixture tied to:
  - `data/Control_S4_R1_001.fastq`
  - `data/Control_S4_R2_001.fastq`
  - `data/k2_viral_20260226`
- [x] Store seed scripts outside the SQLite file so the DB can be recreated safely.

Seed entry points:
- `backend/scripts/seed_jobs.py --mode fixture --replace-existing`
- `backend/scripts/seed_jobs.py --mode real --replace-existing`

## Query Use Cases

### Dashboard
- total jobs by status
- recent jobs sorted by newest first
- top taxa across recent completed jobs
- classified percent trend for completed jobs

### Samples / Jobs
- filter by `status`
- search by `sample_name`
- order by `created_at DESC`

### Results
- read summary from `job_results`
- read filterable full table from `job_taxa`
- read artifact list from `job_artifacts`

## Testing Tasks
- [ ] Validate migrations against a fresh empty database.
- [ ] Validate migrations against an existing local DB upgrade path.
- [ ] Test insert/update behavior for every job status.
- [ ] Test uniqueness of step rows per job.
- [ ] Test taxonomy row ordering and parent-child references.
- [ ] Test seed loading and database recreation flow.

## Deferred After MVP
- [ ] Postgres production schema
- [ ] multi-user ownership model
- [ ] audit logs
- [ ] saved comparisons across jobs
- [ ] read-level classification storage
