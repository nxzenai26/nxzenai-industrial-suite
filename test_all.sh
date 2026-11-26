#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [ -f .venv/bin/activate ]; then source .venv/bin/activate; fi
for app in docflow industrial-copilot inventoryiq qualityvision knowledge-assistant; do
  echo "\n=== Testing $app ==="
  (cd "$app" && python -m pytest -q tests)
done
