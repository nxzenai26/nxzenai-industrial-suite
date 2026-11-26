#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [ -f .venv/bin/activate ]; then source .venv/bin/activate; fi
if [ -z "${NXZENAI_DEMO_REVIEWER_PASSWORD:-}" ]; then
  read -r -s -p "Demo reviewer password: " NXZENAI_DEMO_REVIEWER_PASSWORD
  printf '\n'
  export NXZENAI_DEMO_REVIEWER_PASSWORD
fi
python demo_seed.py
