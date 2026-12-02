# Client-demo deployment guide

This candidate is localhost-only. Configure Google OAuth using `GOOGLE_OAUTH_SETUP.md`, then run `./start_all.sh`. Open only `http://localhost:8100`; do not distribute internal product ports or bind them beyond loopback.

Required environment: `GOOGLE_OAUTH_CLIENT_ID`, `GOOGLE_OAUTH_CLIENT_SECRET`; one-time `NXZENAI_BOOTSTRAP_TOKEN`; optional externally managed `NXZENAI_GATEWAY_SIGNING_KEY` (the launcher generates an ephemeral key when absent); and `NXZENAI_SERVICE_ORG` (defaults to `nxzenai`). A stable external signing secret is recommended when sessions must survive a coordinated restart.

Routes: `/`, `/login`, `/register`, `/docflow/`, `/copilot/`, `/inventory/`, `/quality/`, `/maintenance/`, `/energy/`, `/admin/`. Knowledge Assistant and Training Hub are deliberately absent.

Rollback: stop the candidate, check out the known baseline `38e83359262fc57b9ca880539429d0b8290c17b4`, and use its launcher. Do not copy `platform.db` into a product directory and do not modify product databases during rollback. Existing product databases, local credentials, evidence and audit history were not migrated.

Before a demo run `./test_all.sh`, `.venv/bin/python verify_live.py`, and `./tests/run_unified_live.sh`. Do not claim live Google PASS until an actual callback succeeds. Do not present synthetic metrics as customer production data.
