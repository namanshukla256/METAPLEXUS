# MetaPlexus — Quick Command Reference

## Prerequisites

```bash
# Activate Python virtual environment (run from project root)
source myenv/bin/activate
```

---

## Backend (FastAPI — port 8000)

```bash
# Install / update dependencies
cd backend && pip install -e .

# Start the API server
cd backend && metaplexus-api

# Start the background worker (processes Kraken2 jobs)
cd backend && metaplexus-worker

# Start API with auto-reload (development)
cd backend && uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

## Frontend (React + Vite — port 5173)

```bash
# Install dependencies
cd frontend && npm install

# Start dev server
cd frontend && npm run dev

# Build for production
cd frontend && npm run build

# Preview production build (port 4173)
cd frontend && npm run preview
```

## Start Everything (3 terminals)

```bash
# Terminal 1 — Backend API
source myenv/bin/activate && cd backend && metaplexus-api

# Terminal 2 — Background Worker
source myenv/bin/activate && cd backend && metaplexus-worker

# Terminal 3 — Frontend
cd frontend && npm run dev
```

Then open http://localhost:5173

---

## Kill Running Servers

```bash
# Kill backend (port 8000)
lsof -ti:8000 | xargs kill -9

# Kill frontend (port 5173)
lsof -ti:5173 | xargs kill -9

# Kill worker
pkill -f metaplexus-worker

# Kill all MetaPlexus processes
lsof -ti:8000 | xargs kill -9 2>/dev/null; lsof -ti:5173 | xargs kill -9 2>/dev/null; pkill -f metaplexus-worker 2>/dev/null
```

---

## AI Chat Agent

The AI Q&A agent requires an LLM provider. Configure in `backend/.env`:

### Groq (default — free, no credit card)
```env
LLM_PROVIDER=groq
GROQ_API_KEY=your-key-here
GROQ_MODEL=llama-3.3-70b-versatile
```
Get a key at https://console.groq.com

### Ollama (local, offline)
```bash
# Install & pull model
brew install ollama
ollama pull llama3.2:3b
ollama serve   # must be running
```
```env
LLM_PROVIDER=ollama
OLLAMA_MODEL=llama3.2:3b
```

### OpenRouter (free, 28+ models)
```env
LLM_PROVIDER=openrouter
OPENROUTER_API_KEY=your-key-here
OPENROUTER_MODEL=meta-llama/llama-3.3-70b
```
Get a key at https://openrouter.ai

---

## Useful API Endpoints

```bash
# Health check
curl http://127.0.0.1:8000/api/v1/health | python -m json.tool

# List jobs
curl http://127.0.0.1:8000/api/v1/jobs | python -m json.tool

# Chat with AI agent
curl -X POST http://127.0.0.1:8000/api/v1/chat \
  -H 'Content-Type: application/json' \
  -d '{"message": "What jobs are available?"}'

# Dashboard summary
curl http://127.0.0.1:8000/api/v1/dashboard | python -m json.tool
```

---

## Database

```bash
# SQLite database location
# data/metaplexus.db

# Run Alembic migrations
cd backend && alembic upgrade head

# Open DB directly
sqlite3 data/metaplexus.db
```
