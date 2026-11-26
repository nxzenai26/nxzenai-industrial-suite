#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [ ! -d .venv ]; then python3 -m venv .venv; fi
source .venv/bin/activate
python -m pip install -q -r docflow/requirements.txt -r industrial-copilot/requirements.txt -r inventoryiq/requirements.txt -r qualityvision/requirements.txt -r knowledge-assistant/requirements.txt -r predictive-maintenance/requirements.txt -r energy-intelligence/requirements.txt -r training-hub/requirements.txt
if [ -z "${NXZENAI_INTEGRATION_KEY:-}" ]; then
  NXZENAI_INTEGRATION_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
  export NXZENAI_INTEGRATION_KEY
fi
export NXZENAI_DOCFLOW_URL="${NXZENAI_DOCFLOW_URL:-http://127.0.0.1:8101}"
export NXZENAI_COPILOT_URL="${NXZENAI_COPILOT_URL:-http://127.0.0.1:8102}"
mkdir -p .logs
PIDS=()
stop(){ for pid in "${PIDS[@]}"; do kill "$pid" 2>/dev/null || true; done; }
trap stop EXIT INT TERM
for spec in 'docflow:8101' 'industrial-copilot:8102' 'inventoryiq:8103' 'qualityvision:8104' 'knowledge-assistant:8105' 'predictive-maintenance:8106' 'energy-intelligence:8107' 'training-hub:8108'; do
  folder=${spec%%:*}; port=${spec##*:}
  (cd "$folder" && python -m uvicorn app:app --host 127.0.0.1 --port "$port") > ".logs/${folder}.log" 2>&1 &
  PIDS+=("$!")
done
python portal.py > .logs/portal.log 2>&1 &
PIDS+=("$!")
printf '\nNxZenAI Industrial Suite (local-only)\n'
printf 'Suite launchpad     http://127.0.0.1:8100\n'
printf 'DocFlow             http://127.0.0.1:8101\n'
printf 'Industrial Copilot  http://127.0.0.1:8102\n'
printf 'InventoryIQ         http://127.0.0.1:8103\n'
printf 'QualityVision       http://127.0.0.1:8104\n'
printf 'Knowledge Assistant http://127.0.0.1:8105\n'
printf 'Predictive Maintenance http://127.0.0.1:8106\n'
printf 'Energy Intelligence http://127.0.0.1:8107\n'
printf 'Industrial Training Hub http://127.0.0.1:8108\n'
printf '\nFirst-run passwords: <app>/.local_admin_credentials\n'
printf 'Demo data setup (second terminal): ./demo_seed.sh\n'
printf 'Press Ctrl+C to stop.\n'
wait
