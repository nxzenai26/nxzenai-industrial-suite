# Client-demo deployment guide

This candidate is localhost-only and uses central local email/password authentication. Run `./start_all.sh`, then open only `http://localhost:8100`. Do not distribute internal service ports or bind them beyond loopback.

First-time provisioning requires a one-time `NXZENAI_BOOTSTRAP_TOKEN`. Optional deployment configuration includes an externally managed `NXZENAI_GATEWAY_SIGNING_KEY` and `NXZENAI_SERVICE_ORG` (defaults to `nxzenai`). A stable external signing secret is recommended for coordinated restarts. No OAuth variables or per-application user credentials are required.

Routes: `/`, `/login`, `/register`, `/docflow/`, `/copilot/`, `/inventory/`, `/quality/`, `/maintenance/`, `/energy/`, `/admin/team`. Knowledge Assistant and Training Hub are deliberately absent.

Rollback: stop the candidate, check out the verified UI baseline `9843e42bd8c735afe8b7d378e43dbe0af5a8e441`, and use its launcher. Do not copy `platform.db` into a product directory and do not modify product databases during rollback. Existing product databases, local credentials, evidence and audit history were not migrated.

Before a demo run `./test_all.sh`, `.venv/bin/python verify_live.py`, and `./tests/run_unified_live.sh`. Prepare disposable role-separated identities with `prepare_client_demo.py` and follow `CLIENT_DEMO_RUNBOOK.md`. Do not present synthetic metrics as customer production data.
