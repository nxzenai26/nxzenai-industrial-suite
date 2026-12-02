# NxZenAI six-product client-demo runbook

## Safety and preparation

Use a clean extraction containing no database or credential files. Never run the preparation sequence from the live working directory and never point it at the repository's live databases. Use only synthetic files. The browser entry point is `http://localhost:8100`; do not sign in directly to internal services.

Preflight:

```bash
./test_all.sh
.venv/bin/python verify_live.py
NXZENAI_TEST_PORTAL_PORT=19300 ./tests/run_unified_live.sh
```

Inside that clean extraction, create role-separated identities in a new database outside the extraction. Four distinct passwords are prompted and never echoed:

```bash
mkdir -p /private/tmp/nxzenai-demo
.venv/bin/python prepare_client_demo.py --database /private/tmp/nxzenai-demo/platform.db
export NXZENAI_PLATFORM_DB=/private/tmp/nxzenai-demo/platform.db
./start_all.sh
```

Stop immediately if the target database already exists, a route leaves port 8100, a sample is not clearly synthetic, or ports 8105/8108 are listening.

## Demonstration sequence

1. Super Admin: sign in, show six authorized products and Team Access. Do not expose invitation URLs, passwords or cookies.
2. Operator / DocFlow: upload PO, GRN and matching invoice samples. Reviewer independently approves them. Show match evidence, retained original and export; then upload the mismatch invoice.
3. Operator / InventoryIQ: create synthetic material/opening stock and requisition. Show Operator/Viewer denial; Reviewer or Manager approves. Show audit and confirmed-on-order semantics.
4. Operator / Copilot: upload the production CSV. Show filters, KPI/OEE qualification, downtime/Pareto, corrective action, source download and export.
5. Operator / QualityVision: upload reference then candidate; Reviewer records the human decision. Show image evidence and difference mask. State that this is a heuristic.
6. Operator / Maintenance: register pump sensor `vibration`, 0–50 mm/s, and import the detector-v2 fixture. Show exactly one critical alert, recovery, Reviewer acknowledgment, assigned/closed work order and export.
7. Operator / Energy: register a cumulative kWh meter at INR 8.50/kWh and import the sample. Show 100 kWh calculated consumption, missing interval, kW demand, incident group, Reviewer action, closed efficiency action and export.
8. Explain only two connected contracts: DocFlow GRN → Inventory receipt and Copilot record → Inventory consumption. Retrying a committed request returns the prior result exactly once.

## Required disclosures

- All records are synthetic.
- QualityVision is not validated defect classification.
- Maintenance detects statistical anomalies; it does not predict failures or RUL.
- Energy costs are estimates and no savings are claimed.
- Copilot is deterministic analytics, not a conversational assistant.
- Forecasting has synthetic holdout evidence, not customer validation.
- Organizations require dedicated service/database deployments; product tables are not row-level multi-tenant.
- This candidate is not enterprise-production ready.

## Stop and cleanup

Stop the isolated suite with Ctrl+C. Remove only the disposable directory after confirming its explicit path. Never delete or replace repository databases, credential files, documents or audit evidence.
