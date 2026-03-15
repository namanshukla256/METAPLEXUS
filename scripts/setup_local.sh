#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

echo "==> MetaPlexus local setup"

if ! command -v python3 >/dev/null 2>&1; then
  echo "Error: python3 is not installed."
  exit 1
fi

if ! command -v npm >/dev/null 2>&1; then
  echo "Error: npm is not installed."
  exit 1
fi

if ! command -v docker >/dev/null 2>&1; then
  echo "Error: docker is not installed. Install Docker Desktop and retry."
  exit 1
fi

echo "==> Creating Python virtual environment (myenv)"
if [[ ! -d myenv ]]; then
  python3 -m venv myenv
else
  echo "myenv already exists, reusing it."
fi

echo "==> Installing backend dependencies"
source myenv/bin/activate
pip install --upgrade pip
pip install -e backend

echo "==> Running database migrations"
cd backend
alembic upgrade head
cd "$ROOT_DIR"

echo "==> Installing frontend dependencies"
cd frontend
npm install
cd "$ROOT_DIR"

echo "==> Pulling Kraken2 Docker image"
docker pull staphb/kraken2:latest

if [[ ! -f backend/.env ]]; then
  echo "==> Creating backend/.env from backend/.env.example"
  cp backend/.env.example backend/.env
  echo "IMPORTANT: Edit backend/.env and add your real GROQ_API_KEY before using chat features."
else
  echo "backend/.env already exists, leaving it unchanged."
fi

echo ""
echo "Setup completed."
echo "Next: run 'bash scripts/start_local.sh'"
