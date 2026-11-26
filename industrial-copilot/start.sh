#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
if ! python3 -c 'import fastapi,uvicorn,pandas' >/dev/null 2>&1; then
  echo 'Install dependencies: python3 -m pip install -r requirements.txt'
  exit 1
fi
python3 -m uvicorn app:app --host 127.0.0.1 --port "${PORT:-8102}"
