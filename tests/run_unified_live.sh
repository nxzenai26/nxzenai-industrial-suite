#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
PY="$PWD/.venv/bin/python"
QA_ROOT="$(mktemp -d)"
PORTAL_PORT="${NXZENAI_TEST_PORTAL_PORT:-18100}"
export NXZENAI_TEST_PORTAL_PORT="$PORTAL_PORT"
DOCFLOW_PORT=$((PORTAL_PORT+1)); COPILOT_PORT=$((PORTAL_PORT+2)); INVENTORY_PORT=$((PORTAL_PORT+3)); QUALITY_PORT=$((PORTAL_PORT+4)); MAINTENANCE_PORT=$((PORTAL_PORT+6)); ENERGY_PORT=$((PORTAL_PORT+7))
export NXZENAI_GATEWAY_MODE=1
export NXZENAI_GATEWAY_SIGNING_KEY='disposable-live-gateway-signing-key-0123456789'
export NXZENAI_SERVICE_ORG='nxzenai'
export NXZENAI_PLATFORM_DB="$QA_ROOT/platform.db"
export NXZENAI_TEST_EVIDENCE="$QA_ROOT/screenshots"
export NXZENAI_BOOTSTRAP_TOKEN='disposable-bootstrap-token-0123456789'
export NXZENAI_TEST_EMAIL='bhargav@nxzenai.com'
export NXZENAI_TEST_PASSWORD='Disposable-Local-Pass-2026'
export NXZENAI_TEST_BASE="http://127.0.0.1:$PORTAL_PORT"
export NXZENAI_DOCFLOW_INTERNAL_URL="http://127.0.0.1:$DOCFLOW_PORT"
export NXZENAI_COPILOT_INTERNAL_URL="http://127.0.0.1:$COPILOT_PORT"
export NXZENAI_INVENTORY_INTERNAL_URL="http://127.0.0.1:$INVENTORY_PORT"
export NXZENAI_QUALITY_INTERNAL_URL="http://127.0.0.1:$QUALITY_PORT"
export NXZENAI_MAINTENANCE_INTERNAL_URL="http://127.0.0.1:$MAINTENANCE_PORT"
export NXZENAI_ENERGY_INTERNAL_URL="http://127.0.0.1:$ENERGY_PORT"
PIDS=()
stop(){ for pid in "${PIDS[@]}"; do kill "$pid" 2>/dev/null || true; done; }
trap stop EXIT INT TERM

"$PY" -c 'import os
from platform_security import PlatformStore
PlatformStore().bootstrap_super_admin(os.environ["NXZENAI_BOOTSTRAP_TOKEN"],os.environ["NXZENAI_TEST_PASSWORD"])'

start_service(){
 local folder="$1" port="$2" audience="$3"
 (cd "$folder" && APP_DB="$QA_ROOT/$folder.db" APP_CREDENTIAL_FILE="$QA_ROOT/$folder.credentials" NXZENAI_SERVICE_AUDIENCE="$audience" "$PY" -m uvicorn app:app --host 127.0.0.1 --port "$port") >"$QA_ROOT/$folder.log" 2>&1 &
 PIDS+=("$!")
}
start_service docflow "$DOCFLOW_PORT" docflow
start_service industrial-copilot "$COPILOT_PORT" industrial-copilot
start_service inventoryiq "$INVENTORY_PORT" inventoryiq
start_service qualityvision "$QUALITY_PORT" qualityvision
start_service predictive-maintenance "$MAINTENANCE_PORT" predictive-maintenance
start_service energy-intelligence "$ENERGY_PORT" energy-intelligence
"$PY" -m uvicorn portal:app --host 127.0.0.1 --port "$PORTAL_PORT" >"$QA_ROOT/portal.log" 2>&1 &
PIDS+=("$!")

for url in "http://127.0.0.1:$PORTAL_PORT/health" "http://127.0.0.1:$DOCFLOW_PORT/api/health" "http://127.0.0.1:$COPILOT_PORT/api/health" "http://127.0.0.1:$INVENTORY_PORT/api/health" "http://127.0.0.1:$QUALITY_PORT/api/health" "http://127.0.0.1:$MAINTENANCE_PORT/api/health" "http://127.0.0.1:$ENERGY_PORT/api/health"; do
 "$PY" -c 'import sys,time,urllib.request
u=sys.argv[1]
for _ in range(100):
 try:
  if urllib.request.urlopen(u,timeout=.3).status==200:raise SystemExit(0)
 except OSError:time.sleep(.1)
raise SystemExit(1)' "$url"
done

for port in "$DOCFLOW_PORT" "$COPILOT_PORT" "$INVENTORY_PORT" "$QUALITY_PORT" "$MAINTENANCE_PORT" "$ENERGY_PORT"; do
 code="$(curl -sS -o /dev/null -w '%{http_code}' "http://127.0.0.1:$port/api/auth/me")"
 test "$code" = 401
done
"$PY" -c 'import os,socket
base=int(os.environ["NXZENAI_TEST_PORTAL_PORT"])
for port in (base+5,base+8):
 s=socket.socket();s.settimeout(.2);assert s.connect_ex(("127.0.0.1",port))!=0;s.close()'
node tests/live_unified_gateway.mjs
printf 'ISOLATED_ROOT=%s\n' "$QA_ROOT"
