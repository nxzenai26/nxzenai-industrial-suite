#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
SUITE_PYTHON="$PWD/.venv/bin/python"
if [ ! -x "$SUITE_PYTHON" ]; then
  echo 'Project virtual environment is missing. Run ./start_all.sh once to create it.' >&2
  exit 1
fi
for app in docflow industrial-copilot inventoryiq qualityvision knowledge-assistant predictive-maintenance energy-intelligence training-hub; do
  echo "\n=== Testing $app ==="
  (cd "$app" && "$SUITE_PYTHON" -m pytest -q tests)
done
echo "\n=== Testing suite launchpad ==="
"$SUITE_PYTHON" -m pytest -q tests/test_portal.py tests/test_csv_security.py tests/test_pilot_deployment.py
