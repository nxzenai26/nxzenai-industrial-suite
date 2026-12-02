# NxZenAI Industrial Suite — unified six-product client-demo candidate

Six FastAPI products are presented through one authenticated gateway at `http://localhost:8100`. Secure local email/password authentication, invitation-bound registration, central product grants and signed internal identities are implemented. The suite starts fully offline. This remains a localhost client-demo candidate, not an enterprise-production release.

| Product | Port | Verified local-pilot scope |
|---|---:|---|
| DocFlow | 8101 | Procurement evidence, PO/GRN/invoice matching, exceptions and maker-checker |
| Industrial Copilot | 8102 | Production CSV, KPI/OEE, downtime, actions and filtered reports |
| InventoryIQ | 8103 | Materials, ledger, demand, replenishment, requisitions and integration reconciliation |
| QualityVision | 8104 | Reference-image heuristic and independent human review |
| Knowledge Assistant | 8105 | **Disabled in the standard client runtime due to its unresolved P1 quality gate; source and data are preserved** |
| Predictive Maintenance | 8106 | Statistical anomalies, alerts and maintenance work orders |
| Energy Intelligence | 8107 | kWh intervals, kW demand, estimated costs, anomalies and actions |
| Industrial Training Hub | 8108 | Preserved but outside client scope and not started by the standard launcher |

The ports shown above are internal loopback listeners. Users enter only through `http://localhost:8100` and use `/docflow/`, `/copilot/`, `/inventory/`, `/quality/`, `/maintenance/`, and `/energy/`.

## Clean installation and first login

Python 3.10+ is required. Node.js plus Playwright/Chromium is needed only for browser acceptance. `start_all.sh` creates `.venv` and installs the declared Python requirements on first use.

For first-time Super Administrator provisioning, generate a one-time token outside the repository and start the suite:

```bash
chmod +x start_all.sh test_all.sh
export NXZENAI_BOOTSTRAP_TOKEN="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
./start_all.sh
```

Open `http://localhost:8100/bootstrap`, enter the one-time token and set a strong password for the reserved `bhargav@nxzenai.com` account. Then stop the suite, unset `NXZENAI_BOOTSTRAP_TOKEN`, and restart. Bootstrap is transactionally disabled after completion. The gateway creates or safely migrates `platform.db`; OAuth-linked historical identities remain intact but cannot log in until explicitly activated through a new administrator-issued invitation.

Passwords are stored only as versioned, per-user salted scrypt hashes. See `release-docs/LOCAL_AUTH_SETUP.md` for bootstrap, invitation, registration and recovery procedures.

After sign-in, authorized administrators manage members, invitations, roles, product grants, account status, sessions and audit evidence at `http://localhost:8100/admin/team`. The discoverable alias `http://localhost:8100/team/` redirects administrators there and shows a private My Access summary to non-administrators. Organization scope does not make shared product databases multi-tenant; keep a dedicated deployment/database set per customer organization.

For browser-test dependencies on a test workstation:

```bash
npm install
npx playwright install chromium
```

Do not expose the services to the public internet. Terminate with Ctrl+C.

## Reproducible synthetic demonstration

```bash
.venv/bin/python prepare_synthetic_demo.py
./demo_seed.sh
```

`demo_seed.sh` silently asks for the demo reviewer password. It seeds only DocFlow, Copilot and InventoryIQ—the products with real HTTP integration contracts—and does not print the password. Follow `DEMO_GUIDE.md` for all eight products and the exact connected/manual handoff boundaries.

## Verification commands

```bash
./test_all.sh
.venv/bin/python verify_live.py
./tests/run_unified_live.sh
.venv/bin/python tests/run_browser_acceptance.py
.venv/bin/python tests/run_expansion_acceptance.py
.venv/bin/python tests/run_checkpoint2_acceptance.py
.venv/bin/python tests/run_suite_smoke_acceptance.py
.venv/bin/python -m compileall -q portal.py shared docflow industrial-copilot inventoryiq qualityvision knowledge-assistant predictive-maintenance energy-intelligence training-hub tests
npm run check
.venv/bin/python -m pip check
```

All harnesses use temporary databases and credentials. Current verified results are in `FINAL_DELIVERY_REPORT.md`; generated screenshots/evidence are intentionally excluded from release archives.

## Connected integration and recovery

Only two cross-product event paths exist:

1. Approved DocFlow GRN → explicitly authorized InventoryIQ receipt.
2. Copilot production record → explicitly authorized InventoryIQ consumption.

InventoryIQ validates the source fingerprint and stores an idempotency key plus correlation ID. Retrying an identical committed request returns the prior result; changed payloads conflict; failed attempts remain visible. No service reads another service’s SQLite database.

For recovery, stop the suite and back up all relevant SQLite databases as one recovery set using SQLite’s backup API. Restore into an isolated copy and run `verify_live.py` before reopening the pilot. Never repair ledgers or integration inboxes by direct SQL.

## Honest capability boundaries

- DocFlow supports controlled field-oriented evidence; representative OCR/supplier/tax accuracy is not established.
- Copilot is CSV-based and has no live MES/SCADA stream or conversational RCA model.
- InventoryIQ is planning decision support, not autonomous purchasing or a validated enterprise optimizer.
- QualityVision is a deterministic color-statistic reference comparison, not a trained defect classifier.
- Knowledge Assistant is lexical/extractive and explicitly refuses insufficient evidence; no LLM or embeddings are used.
- Predictive Maintenance is an univariate statistical baseline; no failure prediction or RUL is provided.
- Energy costs are tariff estimates, not invoiced charges; savings require measured before/after evidence.
- Training progress is local; Studio SSO and progress synchronization are unavailable.
- Central local authentication and product grants are implemented for the unified gateway. Product data stores are organization-dedicated in this candidate, not row-level multi-tenant; deploy a separate database/service set per organization. MFA, email delivery, HA, certified DR and production security validation remain absent.

Read `RELEASE_GATE.md`, `ACCEPTANCE_MATRIX.md`, and `MODULE_CONTRACTS.md` before pilot use.
