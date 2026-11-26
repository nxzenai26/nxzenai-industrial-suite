#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
SUITE_PYTHON="$(cd .. && pwd)/.venv/bin/python"
if [ ! -x "$SUITE_PYTHON" ]; then
  echo 'Project environment is missing. Run ../start_all.sh from the suite root.'
  exit 1
fi
"$SUITE_PYTHON" -m uvicorn app:app --host 127.0.0.1 --port "${PORT:-8103}"
