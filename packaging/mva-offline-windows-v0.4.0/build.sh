#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
ROOT="$PWD"
BUILD="$ROOT/.pitchstudio-build/windows"
PACK="$ROOT/packaging/mva-offline-windows-v0.4.0"
PY="${PY:-$ROOT/.venv/bin/python}"
CC="${CC:-x86_64-w64-mingw32-gcc}"
WINDRES="${WINDRES:-x86_64-w64-mingw32-windres}"
MAKENSIS="${MAKENSIS:-makensis}"
mkdir -p "$BUILD/wheels"
if [[ "${MVA_OFFLINE_CACHE:-0}" != 1 ]]; then
"$PY" -m pip download --only-binary=:all: --platform win_amd64 --python-version 3.13 --implementation cp --abi cp313 -d "$BUILD/wheels" -r "$PACK/requirements-runtime.txt"
fi
if [[ ! -f "$BUILD/python-3.13.17-embed-amd64.zip" ]];then
 curl -fsSL https://www.python.org/ftp/python/3.13.17/python-3.13.17-embed-amd64.zip -o "$BUILD/python-3.13.17-embed-amd64.zip"
fi
"$PY" "$PACK/prepare.py"
cd "$BUILD"
"$WINDRES" --preprocessor="$CC" --preprocessor-arg=-E --preprocessor-arg=-xc --preprocessor-arg=-DRC_INVOKED launcher.rc launcher-res.o
"$CC" -municode -mwindows -O2 -s -static-libgcc launcher.c launcher-res.o -o payload/MultiViewVisionAnnotator.exe -lshell32 -lole32
"$PY" - <<'PY'
import json,hashlib
from pathlib import Path
p=Path('payload/build-manifest.json')
d=json.loads(p.read_text());d['files']['MultiViewVisionAnnotator.exe']=hashlib.sha256(Path('payload/MultiViewVisionAnnotator.exe').read_bytes()).hexdigest()
p.write_text(json.dumps(d,indent=2))
PY
"$MAKENSIS" -V3 installer.nsi
sha256sum output/*.exe
