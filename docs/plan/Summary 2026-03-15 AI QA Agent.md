# AI Q&A Agent — Implementation Plan
**Date:** 2026-03-15

## Overview
Add a conversational AI agent to MetaPlexus that lets users ask natural language questions about their Kraken2 analysis reports. Built with LangChain + LangGraph, supports 3 LLM providers (Groq, Ollama, OpenRouter), integrated into the existing FastAPI backend and React frontend.

---

## Tasks

### Phase 1: Backend Agent Core
> New module: `backend/app/agent/`

- [x] Create `agent/__init__.py`
- [x] Create `agent/llm.py` — LLM provider factory
  - [x] `create_llm(settings)` returns `ChatGroq` (default), `ChatOllama`, or `ChatOpenAI`
  - [x] Provider selected via `LLM_PROVIDER` env var (groq/ollama/openrouter)
- [x] Create `agent/tools.py` — LangChain tool definitions
  - [x] `get_job_summary(job_id)` — queries Job + JobResult, returns formatted metrics
  - [x] `query_taxa(job_id, rank?, min_percent?, limit)` — queries JobTaxon with filters
  - [x] `list_available_jobs(status?)` — lists jobs with IDs + sample names
  - [x] `compare_jobs(job_ids)` — side-by-side comparison of multiple jobs
- [x] Create `agent/prompts.py` — system prompt (bioinformatics expert, no hallucination)
- [x] Create `agent/agent.py` — agent construction using `langgraph.prebuilt.create_react_agent`
- [x] Create `agent/session.py` — in-memory chat session management
  - [x] `SessionStore` with dict-based sessions + 60-min TTL eviction

### Phase 2: API Endpoints
- [x] Create `schemas/chat.py` — Pydantic models
  - [x] `ChatRequest(message, session_id?, job_id?)`
  - [x] `ChatMessageSchema(role, content, timestamp?)`
  - [x] `ChatResponse(session_id, message, sources?)`
- [x] Create `api/chat_routes.py`
  - [x] `POST /api/v1/chat` — synchronous chat endpoint
  - [x] `POST /api/v1/chat/stream` — SSE streaming endpoint
  - [x] `DELETE /api/v1/chat/sessions/{session_id}` — clear session
- [x] Wire into `main.py`
  - [x] Import and include chat router
  - [x] Initialize agent in lifespan, store on `app.state`

### Phase 3: Configuration & Dependencies
- [x] Update `pyproject.toml` — add langchain, langchain-groq, langchain-ollama, langchain-openai, sse-starlette
- [x] Update `config.py` — add LLM settings (provider, API keys, model, temperature, max iterations)
- [x] Update `.env.example` — add LLM configuration examples
- [x] Install deps: `pip install -e .`

### Phase 4: Frontend Chat UI
- [x] Create `lib/chatApi.js` — API client for chat endpoints
  - [x] `sendChatMessage()` — POST to /chat
  - [x] `streamChatMessage()` — SSE streaming via fetch + ReadableStream
  - [x] `deleteChatSession()` — DELETE session
- [x] Create `hooks/useChat.js` — state management hook
  - [x] Messages array, sessionId, isStreaming flag
  - [x] sendMessage/clearHistory functions
- [x] Create `components/ChatPanel.jsx` — combined component
  - [x] Slide-out drawer mode (global) + inline mode (job results page)
  - [x] Message list (scrollable), input bar, header with controls
  - [x] Accepts optional `jobId` prop for context
  - [x] ChatMessage + ChatInput as internal components
- [x] Integrate into `JobResultsPage.jsx` — "Ask AI about this sample" button with inline chat
- [x] Integrate into `Layout.jsx` — global "Ask AI" toggle in topbar
- [x] Add chat styles to `styles.css` using existing design system variables

### Phase 5: Polish & Testing
- [x] Error handling: LLM connection failures, timeout, empty results
- [x] Loading states: "Thinking..." indicator with bouncing dots
- [ ] Manual end-to-end testing with sample questions

---

## LLM Provider Setup

### Option 1: Groq (default — free, no credit card)
1. Sign up at console.groq.com
2. Get API key
3. Set in `backend/.env`:
   ```
   LLM_PROVIDER=groq
   GROQ_API_KEY=your-key-here
   ```

### Option 2: Ollama (local, offline)
1. `brew install ollama && ollama pull llama3.2:3b`
2. `ollama serve`
3. Set in `backend/.env`:
   ```
   LLM_PROVIDER=ollama
   OLLAMA_MODEL=llama3.2:3b
   ```

### Option 3: OpenRouter (free, 28+ models)
1. Sign up at openrouter.ai
2. Get API key
3. Set in `backend/.env`:
   ```
   LLM_PROVIDER=openrouter
   OPENROUTER_API_KEY=your-key-here
   ```

## Key Decisions
- **Groq as default provider** — free, fast, no credit card, Llama 3.3 70B with tool-calling
- **3 swappable providers** via `LLM_PROVIDER` env var
- **LangGraph `create_react_agent`** — modern agent pattern, replaces deprecated `AgentExecutor`
- **Tools return formatted strings** (not raw JSON) to keep LLM context small
- **In-memory sessions** — no DB migration needed for MVP
- **SSE streaming** for responsive UX
- **No new DB tables** — agent reads existing Job, JobResult, JobTaxon tables only
