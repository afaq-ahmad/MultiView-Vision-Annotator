#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ ! -x .venv/bin/python || ! -f frontend/dist/index.html ]]; then
  echo 'Run ./scripts/setup.sh first.' >&2
  exit 1
fi
mkdir -p .pitchstudio
exec .venv/bin/python scripts/pitchstudio_desktop.py --no-browser
