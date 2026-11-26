#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
SUITE_PYTHON="$(cd .. && pwd)/.venv/bin/python"
if [ ! -x "$SUITE_PYTHON" ] || ! "$SUITE_PYTHON" -c 'import fastapi,uvicorn,pandas,fitz' >/dev/null 2>&1; then
  echo 'Project environment is missing dependencies. Run ../start_all.sh from the suite root.'
  exit 1
fi
"$SUITE_PYTHON" -m uvicorn app:app --host 127.0.0.1 --port "${PORT:-8101}"
