#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [ ! -d .venv ]; then python3 -m venv .venv; fi
SUITE_PYTHON="$PWD/.venv/bin/python"
"$SUITE_PYTHON" -m pip install -q -r docflow/requirements.txt -r industrial-copilot/requirements.txt -r inventoryiq/requirements.txt -r qualityvision/requirements.txt -r predictive-maintenance/requirements.txt -r energy-intelligence/requirements.txt
"$SUITE_PYTHON" -m pip check
for port in 8100 8101 8102 8103 8104 8106 8107; do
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
if [ -z "${NXZENAI_GATEWAY_SIGNING_KEY:-}" ]; then
  NXZENAI_GATEWAY_SIGNING_KEY="$("$SUITE_PYTHON" -c 'import secrets; print(secrets.token_urlsafe(48))')"
  export NXZENAI_GATEWAY_SIGNING_KEY
fi
export NXZENAI_GATEWAY_MODE=1
export NXZENAI_SERVICE_ORG="${NXZENAI_SERVICE_ORG:-nxzenai}"
mkdir -p .logs
PIDS=()
stop(){ for pid in "${PIDS[@]}"; do kill "$pid" 2>/dev/null || true; done; }
trap stop EXIT INT TERM
for spec in 'docflow:8101:docflow' 'industrial-copilot:8102:industrial-copilot' 'inventoryiq:8103:inventoryiq' 'qualityvision:8104:qualityvision' 'predictive-maintenance:8106:predictive-maintenance' 'energy-intelligence:8107:energy-intelligence'; do
  folder=${spec%%:*}; remainder=${spec#*:}; port=${remainder%%:*}; audience=${spec##*:}
  (cd "$folder" && NXZENAI_SERVICE_AUDIENCE="$audience" "$SUITE_PYTHON" -m uvicorn app:app --host 127.0.0.1 --port "$port") > ".logs/${folder}.log" 2>&1 &
  PIDS+=("$!")
done
"$SUITE_PYTHON" -m uvicorn portal:app --host 127.0.0.1 --port 8100 > .logs/portal.log 2>&1 &
PIDS+=("$!")
for url in 'http://127.0.0.1:8100/health' 'http://127.0.0.1:8101/api/health' 'http://127.0.0.1:8102/api/health' 'http://127.0.0.1:8103/api/health' 'http://127.0.0.1:8104/api/health' 'http://127.0.0.1:8106/api/health' 'http://127.0.0.1:8107/api/health'; do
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
printf '\nNxZenAI Unified Industrial Suite (local-only)\n'
printf 'Single client entry point http://localhost:8100\n'
printf 'Six product services are internal; Knowledge Assistant and Training Hub are disabled.\n'
if [ -z "${GOOGLE_OAUTH_CLIENT_ID:-}" ] || [ -z "${GOOGLE_OAUTH_CLIENT_SECRET:-}" ]; then
  printf 'Google OAuth is not configured. See release-docs/GOOGLE_OAUTH_SETUP.md\n'
fi
printf 'Press Ctrl+C to stop.\n'
wait
