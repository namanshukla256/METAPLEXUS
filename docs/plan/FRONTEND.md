# MetaPlexus — Frontend Plan

## MVP Summary
- Build a React + Vite SPA that keeps the scientific tone and layout cues from `metaplexus.html`.
- Shift the information architecture closer to the reference screenshots:
  - sample-centric jobs view
  - clear upload/import flow
  - analysis summary banner
  - composition and taxonomy visualizations
  - full result table
- Keep the UI small and polished for the first local release.

## MVP Routes
- `/`
  - Dashboard
- `/upload`
  - Upload / Import
- `/jobs`
  - Samples / Jobs
- `/jobs/:id`
  - Analysis Results

## Design Direction
- Preserve the scientific look from `metaplexus.html`:
  - IBM Plex typography
  - muted research-tool palette
  - strong table readability
  - compact controls
- Bring the product closer to the new references:
  - sample-first listing, not abstract pipeline management
  - results page with summary language at the top
  - composition visuals and flow diagram ahead of raw tables
- Avoid adding extra routes for features that can be absorbed into the first results screen.

## Shared UI Rules
- Sidebar remains the primary navigation.
- Top bar stays thin and utility-focused.
- Tables must remain legible on laptop widths.
- Jobs and results screens should poll safely while a run is in progress.
- Empty states should still look like part of the product, not placeholders.

## Screen Plan

### Dashboard
Purpose:
- quick health check of the local workspace

Content:
- total jobs
- queued/running/completed cards
- recent job table
- top taxa across recent completed jobs
- small phylum or kingdom chart

Tasks:
- [x] Build dashboard route and layout shell.
- [x] Add summary cards from backend aggregate endpoints.
- [x] Add recent jobs table with row click-through.
- [x] Add compact chart for recent completed runs.
- [x] Add clear empty state for a brand-new workspace.

### Upload / Import
Purpose:
- submit new local FASTQ analyses

Content:
- drag-and-drop upload zone
- file list with size and detected pair status
- metadata form
- selected database label
- concise accepted-format note

Tasks:
- [x] Build drag-and-drop upload area with manual file picker fallback.
- [x] Show file pills/cards with filename, size, and role.
- [x] Auto-detect `R1/R2` or `1/2` pairing and show validation feedback.
- [x] Support `.fastq`, `.fq`, `.fastq.gz`, `.fq.gz`.
- [x] Build metadata form for `sample_name`, `sample_type`, `host_label`, `notes`, and `database_key`.
- [x] Disable submit until validation passes.
- [x] Show submit progress and post-submit navigation to the jobs view.

### Samples / Jobs
Purpose:
- operational home screen for submitted analyses

Content:
- searchable sample/job list
- status filter chips
- row actions
- visible processing state transitions
- quick access to results or artifacts

Tasks:
- [x] Build sample-centric table view inspired by the references.
- [x] Add status badges for `pending`, `queued`, `running`, `parsing`, `complete`, `failed`, and `canceled`.
- [x] Add search input and status filters.
- [x] Add row actions for view, retry, and cancel where valid.
- [x] Poll jobs while runs are active.
- [x] Add empty, loading, and failure states with consistent styling.

### Analysis Results
Purpose:
- combine the best parts of the prototype, One Codex references, and Kraken2 outputs into one high-value page

Content:
- sample header with status and artifact actions
- summary banner
- metrics row
- classification overview
- composition chart
- taxonomy flow chart
- filterable result table
- downloadable artifacts

Tasks:
- [x] Build header with sample name, status, and artifact download buttons.
- [x] Render summary banner using parsed result text and headline metrics.
- [x] Render metric cards for total reads, classified reads, classified percent, and top taxon.
- [x] Render phylum or kingdom composition chart.
- [x] Render taxonomy flow chart from hierarchy payload.
- [x] Build full result table with search and rank filter.
- [x] Add artifact list for `report.txt`, `output.txt`, and logs.
- [x] Add not-ready state while a job is still running or parsing.

## Component Plan
- [x] `Layout` with sidebar + top bar
- [x] `StatusBadge`
- [x] `MetricCard`
- [x] `UploadDropzone`
- [x] `FileChip` or `FileCard`
- [x] `JobsTable`
- [x] `ArtifactList`
- [x] `CompositionDonut`
- [x] `TaxonomyFlowChart`
- [x] `ResultTable`
- [x] `EmptyState`
- [x] `LoadingState`

## State + Data Fetching
- Server data:
  - use TanStack Query for jobs, dashboard, and results
- Local UI state:
  - form inputs
  - filters
  - rank selectors
  - polling state

Tasks:
- [x] Add shared API client with `VITE_API_URL`.
- [x] Add query hooks for health, dashboard, jobs, job detail, and results.
- [x] Add mutation hooks for upload, cancel, and retry.
- [x] Add conditional polling for active jobs only.

## UX Tasks
- [x] Keep typography and spacing close to the prototype rather than default component-library styling.
- [x] Ensure the upload flow is understandable even when local runs take time.
- [x] Keep the jobs page useful during long-running analyses.
- [x] Make results readable on a typical laptop without requiring full-screen mode.
- [x] Make charts degrade gracefully when the parsed result set is sparse.

## Explicit Deferrals
- [ ] Separate `Sequence Browser` route
- [ ] Separate `Taxonomy Browser` route
- [ ] `Compare Samples` route
- [ ] Authentication screens
- [ ] Public sharing links

## Testing Tasks
- [x] Upload validation tests for file extensions and pair detection.
- [x] UI tests for disabled submit and validation messaging.
- [x] Jobs screen tests for search, status filters, and active polling.
- [x] Results screen tests for loading, running, complete, and failed states.
- [x] Table tests for search and rank filtering.
- [x] Responsive checks for upload, jobs, and results pages.
