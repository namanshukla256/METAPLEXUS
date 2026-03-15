# Batch Upload + Enhanced Compare Analysis
**Date:** 2026-03-15

## Features Implemented

### Feature 1: Batch Upload
- [x] Backend: `POST /api/v1/jobs/batch` endpoint with `BatchCreateResponse`
- [x] Backend: `create_batch_jobs()` — file lookup map, per-sample error handling, partial success
- [x] Backend: `BatchSampleEntry` schema with validation
- [x] Frontend: `analyseBatchFiles()` in upload.js — groups N files into pairs by `_R1/_R2`
- [x] Frontend: `BatchSampleTable.jsx` — editable table with "Apply to All" bulk controls
- [x] Frontend: `UploadPage.jsx` redesigned — auto-detects batch mode when >2 files dropped
- [x] Frontend: `useBatchCreateMutation()` hook

### Feature 2: Enhanced Compare Analysis
- [x] Backend: `rank`, `min_percent`, `limit` query params on `/compare`
- [x] Backend: Shannon/Simpson diversity indices computed per job
- [x] Backend: `stacked_compositions` per-job data for D3 stacked bars
- [x] Backend: `total_taxa_count`, `database_key` in `CompareJobSummary`
- [x] Frontend: `CompareControls.jsx` — rank buttons, min% slider, taxa count slider, Y-axis toggle
- [x] Frontend: `StackedBarChart.jsx` — D3 stacked bar chart with legend, hover, per-sample stats
- [x] Frontend: `ComparePage.jsx` rewritten with controls + stacked chart + metrics + Venn
- [x] Frontend: Y-axis modes: Relative Abundance, Reads, Normalized

## Status: Complete
- Frontend: builds with 0 errors (675 modules, 347KB JS)
- Backend: all imports verified, diversity functions tested
