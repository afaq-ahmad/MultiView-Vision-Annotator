#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ ! -x .venv/bin/python ]]; then python3 -m venv .venv; fi
.venv/bin/python -m pip install --only-binary=:all: -r requirements.txt
if [[ "${1:-}" == "--rebuild-frontend" || ! -f frontend/dist/index.html ]]; then
  (cd frontend && npm ci --ignore-scripts --no-audit --no-fund && npm run build)
fi
.venv/bin/python scripts/pitchstudio_desktop.py --self-test
echo 'Ready. Run ./scripts/start.sh and open http://127.0.0.1:8765'
echo 'Manual annotation only; upstream model execution and automatic updates are disabled.'
