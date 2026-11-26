#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
SUITE_PYTHON="$(cd .. && pwd)/.venv/bin/python"
"$SUITE_PYTHON" -m pytest -q tests
