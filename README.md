# NxZenAI Industrial Suite — final local-pilot release

Eight independently secured FastAPI applications share one local launchpad and a consistent industrial workspace design. This release is approved only for a supervised, localhost/isolated-network pilot with synthetic or non-confidential data. It is **not enterprise-production-ready**.

| Product | Port | Verified local-pilot scope |
|---|---:|---|
| DocFlow | 8101 | Procurement evidence, PO/GRN/invoice matching, exceptions and maker-checker |
| Industrial Copilot | 8102 | Production CSV, KPI/OEE, downtime, actions and filtered reports |
| InventoryIQ | 8103 | Materials, ledger, demand, replenishment, requisitions and integration reconciliation |
| QualityVision | 8104 | Reference-image heuristic and independent human review |
| Knowledge Assistant | 8105 | Lexical retrieval, extractive answers and direct source evidence |
| Predictive Maintenance | 8106 | Statistical anomalies, alerts and maintenance work orders |
| Energy Intelligence | 8107 | kWh intervals, kW demand, estimated costs, anomalies and actions |
| Industrial Training Hub | 8108 | Local pathways, submissions, trainer review and competency |

Launchpad: `http://127.0.0.1:8100`.

## Clean installation and first login

Python 3.10+ is required. Node.js plus Playwright/Chromium is needed only for browser acceptance. `start_all.sh` creates `.venv` and installs the declared Python requirements on first use.

```bash
chmod +x start_all.sh test_all.sh demo_seed.sh
read -r -s -p "Initial administrator password: " NXZENAI_ADMIN_PASSWORD; printf '\n'
export NXZENAI_ADMIN_PASSWORD
./start_all.sh
```

The password environment variable is used only when a product creates its first local admin. Each product maintains a separate account, session and SQLite database; this is not centralized SSO. If the variable is omitted, each app generates a password in `<product>/.local_admin_credentials` with mode 600. Never commit those files. Existing accounts are not overwritten.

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
- Platform accounts are separate; MFA, SSO, tenant isolation, HA, certified DR and production security validation are absent.

Read `RELEASE_GATE.md`, `ACCEPTANCE_MATRIX.md`, and `MODULE_CONTRACTS.md` before pilot use.
