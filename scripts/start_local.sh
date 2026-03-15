#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if [[ ! -d myenv ]]; then
  echo "Error: myenv not found. Run: bash scripts/setup_local.sh"
  exit 1
fi

if [[ ! -f backend/.env ]]; then
  echo "Warning: backend/.env not found. Creating it from example."
  cp backend/.env.example backend/.env
  echo "Please update backend/.env with your API key if you need chat features."
fi

echo "==> Starting backend API (port 8000)"
osascript -e "tell application \"Terminal\" to do script \"cd '$ROOT_DIR' && source myenv/bin/activate && cd backend && metaplexus-api\""

echo "==> Starting worker"
osascript -e "tell application \"Terminal\" to do script \"cd '$ROOT_DIR' && source myenv/bin/activate && cd backend && metaplexus-worker\""

echo "==> Starting frontend (port 5173)"
osascript -e "tell application \"Terminal\" to do script \"cd '$ROOT_DIR/frontend' && npm run dev\""

echo ""
echo "Services launching in Terminal windows."
echo "Frontend: http://127.0.0.1:5173"
echo "Backend:  http://127.0.0.1:8000"
