#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
printf '%s\n' 'demo_seed.sh is retired for the unified six-product runtime.' >&2
printf '%s\n' 'Use prepare_client_demo.py with an isolated database and release-docs/CLIENT_DEMO_RUNBOOK.md.' >&2
exit 2
