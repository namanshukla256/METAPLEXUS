# S2A-bio

S2A-bio (Sequence to Analysis for Biology) is a local metagenomics and viromics workflow app with:

- A FastAPI backend (`backend/`)
- A background worker for analysis jobs (`s2a-bio-worker`)
- A React + Vite frontend (`frontend/`)
- Kraken2 for taxonomic classification via Docker (`staphb/kraken2:latest`)
- EsViritu for viral detection and quantification via Docker (`s2a-bio/esviritu:latest`)
- Support for short-read (Illumina paired/single-end) and long-read (ONT/PacBio) FASTQ input
- Dark/light mode UI with per-job tool selection

This guide is written for first-time users so you can run everything on your machine step by step.

## 1. Prerequisites

Install these first:

- Git
- Python 3.12+
- Node.js 18+ and npm
- Docker Desktop (must be running)

macOS quick install (Homebrew):

```bash
brew install git python@3.12 node
brew install --cask docker
```

After installing Docker Desktop, open it once and wait until Docker is running.

## 2. Clone the Repository

```bash
git clone https://github.com/namanshukla-ak/METAPLEXUS.git
cd METAPLEXUS
```

## 3. Quickstart on Any OS (Docker Compose)

This is the simplest way to run the full app on Windows, Linux, or macOS.

1. Copy the Compose env template:

```bash
cp .env.compose.example .env
```

2. Edit `.env` and set values as needed (especially `GROQ_API_KEY` if you need chat features).

3. Start everything:

```bash
docker compose up --build -d
```

4. Open the app:

- Frontend: `http://127.0.0.1:5173`
- Backend API: `http://127.0.0.1:8000`

5. Stop everything:

```bash
docker compose down
```

Notes:

- The worker container uses the host Docker daemon via `/var/run/docker.sock` to run Kraken2 and EsViritu containers.
- If you only want a no-analysis demo flow, keep `RUNNER_MODE=mock` in `.env`.
- For Apple Silicon with amd64 Kraken2 image, use `KRAKEN2_PLATFORM=linux/amd64` in `.env`.

## 4. One-Time Setup (Non-Docker, Optional)

Run the setup script from the project root:

```bash
bash scripts/setup_local.sh
```

This script will:

- Create `myenv` Python virtual environment (if missing)
- Install backend dependencies
- Install frontend dependencies
- Run database migrations (`alembic upgrade head`)
- Pull Docker image `staphb/kraken2:latest`
- Create `backend/.env` from `backend/.env.example` (if missing)

### EsViritu Setup (Optional)

To enable the EsViritu viral detection tool:

1. Build the native Docker image (required for Apple Silicon):

```bash
docker build -t s2a-bio/esviritu:latest docker/esviritu/
```

2. Download the EsViritu database (~400 MB):

```bash
bash scripts/setup_esviritu_db.sh
```

3. Verify `backend/.env` has:

```env
ESVIRITU_DB_PATH=../data/esviritu_DB/v3.2.4
ESVIRITU_IMAGE=s2a-bio/esviritu:latest
```

## 5. Configure Environment Variables

Open `backend/.env` and set your API key.

Example minimum LLM config (Groq):

```env
LLM_PROVIDER=groq
GROQ_API_KEY=replace-with-your-real-key
GROQ_MODEL=llama-3.3-70b-versatile
```

A full sample file is provided at `backend/.env.example`.

## 6. Start the App

### Option A: Automated startup script (recommended)

```bash
bash scripts/start_local.sh
```

This opens 3 services in separate tabs/windows (if your terminal supports it):

- Backend API: `http://127.0.0.1:8000`
- Worker: background analysis processor
- Frontend: `http://127.0.0.1:5173`

### Option B: Manual startup (3 terminals)

Terminal 1 (backend API):

```bash
source myenv/bin/activate
cd backend
s2a-bio-api
```

Terminal 2 (worker):

```bash
source myenv/bin/activate
cd backend
s2a-bio-worker
```

Terminal 3 (frontend):

```bash
cd frontend
npm run dev
```

Open: `http://127.0.0.1:5173`

## 7. Using the App

### Upload and Analyze

1. Go to **Upload / Import**
2. Drop FASTQ files (`.fastq`, `.fq`, `.fastq.gz`, `.fq.gz`)
3. Select analysis tools: **Kraken2**, **EsViritu**, or both
4. Select read type: **Short Read** (Illumina) or **Long Read** (ONT/PacBio)
5. Fill in sample metadata and submit

### View Results

- **Kraken2**: Taxonomic classification with composition charts and full result table
- **EsViritu**: Viral detection with RPKMF, coverage, and identity metrics
- When both tools are selected, results appear in separate tabs

### Compare Samples

Select 2-5 completed jobs for side-by-side comparison with stacked bar charts and diversity indices.

## 8. Seed Demo Data (Optional)

Fast mock fixtures (no real Kraken2 run):

```bash
./myenv/bin/python backend/scripts/seed_jobs.py --mode fixture --replace-existing
```

Real Kraken2 run using bundled FASTQ + DB (requires Docker running):

```bash
env PATH=/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin \
  ./myenv/bin/python backend/scripts/seed_jobs.py --mode real --replace-existing
```

## 9. Local QA (Optional)

Quick mock QA:

```bash
./myenv/bin/python backend/scripts/run_local_qa.py --mode mock --replace-existing
```

Real Kraken2 QA:

```bash
env PATH=/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin \
  ./myenv/bin/python backend/scripts/run_local_qa.py --mode kraken2 --replace-existing
```

## 10. Stop Everything

Use the helper:

```bash
bash scripts/stop_local.sh
```

Or stop manually with `Ctrl+C` in each terminal.

## 11. Common Issues

- **Docker not running**: Start Docker Desktop, then retry.
- **Port already in use**: Run `bash scripts/stop_local.sh`, then restart.
- **Missing API key errors for chat**: Ensure `backend/.env` has a valid provider and key.
- **Frontend cannot call backend**: Confirm backend is on `127.0.0.1:8000` and frontend is on `127.0.0.1:5173`.
- **EsViritu segfault on Apple Silicon**: Make sure you built the native image with `docker build -t s2a-bio/esviritu:latest docker/esviritu/` and that `ESVIRITU_PLATFORM` is NOT set in `.env`.

## 12. Useful Commands

```bash
# Backend only
source myenv/bin/activate && cd backend && s2a-bio-api

# Worker only
source myenv/bin/activate && cd backend && s2a-bio-worker

# Frontend only
cd frontend && npm run dev

# Backend migrations
source myenv/bin/activate && cd backend && alembic upgrade head

# Build EsViritu Docker image (native arm64)
docker build -t s2a-bio/esviritu:latest docker/esviritu/
```

## 13. Security Note

- Never commit real secrets.
- Keep real keys only in `backend/.env`.
- Commit only `backend/.env.example` with placeholder key values.
