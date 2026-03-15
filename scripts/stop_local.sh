#!/usr/bin/env bash
set -euo pipefail

echo "==> Stopping MetaPlexus local services"

# Stop backend API if running on default port.
if lsof -ti:8000 >/dev/null 2>&1; then
  lsof -ti:8000 | xargs kill -9
  echo "Stopped process on port 8000"
fi

# Stop frontend if running on default Vite port.
if lsof -ti:5173 >/dev/null 2>&1; then
  lsof -ti:5173 | xargs kill -9
  echo "Stopped process on port 5173"
fi

# Stop worker process by command name.
if pgrep -f metaplexus-worker >/dev/null 2>&1; then
  pkill -f metaplexus-worker
  echo "Stopped metaplexus-worker"
fi

echo "Done."
