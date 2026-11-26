#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [ ! -d .venv ]; then python3 -m venv .venv; fi
SUITE_PYTHON="$PWD/.venv/bin/python"
"$SUITE_PYTHON" -m pip install -q -r docflow/requirements.txt -r industrial-copilot/requirements.txt -r inventoryiq/requirements.txt -r qualityvision/requirements.txt -r knowledge-assistant/requirements.txt -r predictive-maintenance/requirements.txt -r energy-intelligence/requirements.txt -r training-hub/requirements.txt
"$SUITE_PYTHON" -m pip check
for port in 8100 8101 8102 8103 8104 8105 8106 8107 8108; do
  if "$SUITE_PYTHON" -c 'import socket,sys; sock=socket.socket(); sock.settimeout(.25); result=sock.connect_ex(("127.0.0.1",int(sys.argv[1]))); sock.close(); raise SystemExit(0 if result==0 else 1)' "$port"; then
    echo "Port $port is already in use. Stop the existing suite or resolve the collision before starting." >&2
    exit 1
  fi
done
if [ -z "${NXZENAI_INTEGRATION_KEY:-}" ]; then
  NXZENAI_INTEGRATION_KEY="$("$SUITE_PYTHON" -c 'import secrets; print(secrets.token_urlsafe(32))')"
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
  (cd "$folder" && "$SUITE_PYTHON" -m uvicorn app:app --host 127.0.0.1 --port "$port") > ".logs/${folder}.log" 2>&1 &
  PIDS+=("$!")
done
"$SUITE_PYTHON" portal.py > .logs/portal.log 2>&1 &
PIDS+=("$!")
for url in 'http://127.0.0.1:8100/' 'http://127.0.0.1:8101/api/health' 'http://127.0.0.1:8102/api/health' 'http://127.0.0.1:8103/api/health' 'http://127.0.0.1:8104/api/health' 'http://127.0.0.1:8105/api/health' 'http://127.0.0.1:8106/api/health' 'http://127.0.0.1:8107/api/health' 'http://127.0.0.1:8108/api/health'; do
  if ! "$SUITE_PYTHON" -c 'import sys,time,urllib.request
url=sys.argv[1]
for _ in range(100):
 try:
  with urllib.request.urlopen(url,timeout=.5) as response:
   if response.status==200:raise SystemExit(0)
 except OSError:pass
 time.sleep(.2)
raise SystemExit(1)' "$url"; then
    echo "Startup readiness check failed: $url. Review .logs/ for the service error." >&2
    exit 1
  fi
done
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
