#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
PY="$PWD/.venv/bin/python"
QA_ROOT="$(mktemp -d)"
export NXZENAI_GATEWAY_MODE=1
export NXZENAI_GATEWAY_SIGNING_KEY='disposable-live-gateway-signing-key-0123456789'
export NXZENAI_SERVICE_ORG='nxzenai'
export NXZENAI_PLATFORM_DB="$QA_ROOT/platform.db"
export NXZENAI_TEST_EVIDENCE="$QA_ROOT/screenshots"
PIDS=()
stop(){ for pid in "${PIDS[@]}"; do kill "$pid" 2>/dev/null || true; done; }
trap stop EXIT INT TERM

read -r NXZENAI_TEST_SESSION NXZENAI_TEST_CSRF < <("$PY" -c 'import time
from platform_security import PlatformStore,PRODUCTS
s=PlatformStore();now=int(time.time())
with s.connect() as c:
 c.execute("INSERT INTO organizations VALUES(?,?,?,?)",("nxzenai","NxZenAI QA","active",now))
 uid=c.execute("INSERT INTO users(external_sub,email,organization_id,role,created) VALUES(?,?,?,?,?)",("qa-google-sub","qa@example.invalid","nxzenai","super_admin",now)).lastrowid
 for p in PRODUCTS:c.execute("INSERT INTO product_grants VALUES(?,?)",(uid,p))
print(*s.create_session(uid))')
export NXZENAI_TEST_SESSION NXZENAI_TEST_CSRF

start_service(){
 local folder="$1" port="$2" audience="$3"
 (cd "$folder" && APP_DB="$QA_ROOT/$folder.db" APP_CREDENTIAL_FILE="$QA_ROOT/$folder.credentials" NXZENAI_SERVICE_AUDIENCE="$audience" "$PY" -m uvicorn app:app --host 127.0.0.1 --port "$port") >"$QA_ROOT/$folder.log" 2>&1 &
 PIDS+=("$!")
}
start_service docflow 8101 docflow
start_service industrial-copilot 8102 industrial-copilot
start_service inventoryiq 8103 inventoryiq
start_service qualityvision 8104 qualityvision
start_service predictive-maintenance 8106 predictive-maintenance
start_service energy-intelligence 8107 energy-intelligence
GOOGLE_OAUTH_CLIENT_ID='' GOOGLE_OAUTH_CLIENT_SECRET='' "$PY" -m uvicorn portal:app --host 127.0.0.1 --port 8100 >"$QA_ROOT/portal.log" 2>&1 &
PIDS+=("$!")

for url in http://127.0.0.1:8100/health http://127.0.0.1:8101/api/health http://127.0.0.1:8102/api/health http://127.0.0.1:8103/api/health http://127.0.0.1:8104/api/health http://127.0.0.1:8106/api/health http://127.0.0.1:8107/api/health; do
 "$PY" -c 'import sys,time,urllib.request
u=sys.argv[1]
for _ in range(100):
 try:
  if urllib.request.urlopen(u,timeout=.3).status==200:raise SystemExit(0)
 except OSError:time.sleep(.1)
raise SystemExit(1)' "$url"
done

for port in 8101 8102 8103 8104 8106 8107; do
 code="$(curl -sS -o /dev/null -w '%{http_code}' "http://127.0.0.1:$port/api/auth/me")"
 test "$code" = 401
done
"$PY" -c 'import socket
for port in (8105,8108):
 s=socket.socket();s.settimeout(.2);assert s.connect_ex(("127.0.0.1",port))!=0;s.close()'
node tests/live_unified_gateway.mjs
printf 'ISOLATED_ROOT=%s\n' "$QA_ROOT"
