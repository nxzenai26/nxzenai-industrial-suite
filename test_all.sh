#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [ -f .venv/bin/activate ]; then source .venv/bin/activate; fi
for app in docflow industrial-copilot inventoryiq qualityvision knowledge-assistant predictive-maintenance energy-intelligence training-hub; do
  echo "\n=== Testing $app ==="
  (cd "$app" && python -m pytest -q tests)
done
echo "\n=== Testing suite launchpad ==="
python -m pytest -q tests/test_portal.py
