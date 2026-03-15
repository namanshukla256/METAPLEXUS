# MetaPlexus

MetaPlexus is a local metagenomics workflow app with:

- A FastAPI backend (`backend/`)
- A background worker for analysis jobs (`metaplexus-worker`)
- A React + Vite frontend (`frontend/`)
- Kraken2 execution through Docker (`staphb/kraken2:latest`)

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

## 3. One-Time Setup (Recommended)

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

## 4. Configure Environment Variables

Open `backend/.env` and set your API key.

Example minimum LLM config (Groq):

```env
LLM_PROVIDER=groq
GROQ_API_KEY=replace-with-your-real-key
GROQ_MODEL=llama-3.3-70b-versatile
```

A full sample file is provided at `backend/.env.example`.

## 5. Start the App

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
metaplexus-api
```

Terminal 2 (worker):

```bash
source myenv/bin/activate
cd backend
metaplexus-worker
```

Terminal 3 (frontend):

```bash
cd frontend
npm run dev
```

Open: `http://127.0.0.1:5173`

## 6. Seed Demo Data (Optional)

Fast mock fixtures (no real Kraken2 run):

```bash
./myenv/bin/python backend/scripts/seed_jobs.py --mode fixture --replace-existing
```

Real Kraken2 run using bundled FASTQ + DB (requires Docker running):

```bash
env PATH=/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin \
  ./myenv/bin/python backend/scripts/seed_jobs.py --mode real --replace-existing
```

## 7. Local QA (Optional)

Quick mock QA:

```bash
./myenv/bin/python backend/scripts/run_local_qa.py --mode mock --replace-existing
```

Real Kraken2 QA:

```bash
env PATH=/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin \
  ./myenv/bin/python backend/scripts/run_local_qa.py --mode kraken2 --replace-existing
```

## 8. Stop Everything

Use the helper:

```bash
bash scripts/stop_local.sh
```

Or stop manually with `Ctrl+C` in each terminal.

## 9. Common Issues

- Docker not running:
  - Start Docker Desktop, then retry.
- Port already in use:
  - Run `bash scripts/stop_local.sh`, then restart.
- Missing API key errors for chat:
  - Ensure `backend/.env` has a valid provider and key.
- Frontend cannot call backend:
  - Confirm backend is on `127.0.0.1:8000` and frontend is on `127.0.0.1:5173`.

## 10. Useful Commands

```bash
# Backend only
source myenv/bin/activate && cd backend && metaplexus-api

# Worker only
source myenv/bin/activate && cd backend && metaplexus-worker

# Frontend only
cd frontend && npm run dev

# Backend migrations
source myenv/bin/activate && cd backend && alembic upgrade head
```

## 11. Security Note

- Never commit real secrets.
- Keep real keys only in `backend/.env`.
- Commit only `backend/.env.example` with placeholder key values.
