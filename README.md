# NxZenAI Industrial Suite — Connected Local Evaluation Build

**Eight functioning local-pilot applications in one project folder:** DocFlow, Industrial Copilot, InventoryIQ, QualityVision, Industrial Knowledge Assistant, Predictive Maintenance, Energy Intelligence, and Industrial Training Hub. This is Checkpoint 2 of the eight-product expansion.

## Quick start (macOS / Ubuntu)

Requires Python 3.10+, free ports 8100–8103, and internet access for the first dependency install. Run from the extracted `NxZenAI_Industrial_Suite` folder:

```bash
chmod +x start_all.sh demo_seed.sh test_all.sh
./start_all.sh
```

Open **http://127.0.0.1:8100** for the launchpad. Products use ports 8101–8108 in the order listed above. Each app has its own login; generated admin credentials are saved locally in `<app>/.local_admin_credentials`, with file permissions 600. Do not commit these files. These are **local-only services**, not a single-sign-on hosted system.

In a second terminal:

```bash
./demo_seed.sh
```

This loads synthetic procurement records, production metrics and material SKUs. It also creates an example reviewer user for DocFlow and InventoryIQ. The script prints the demo reviewer password; remove or change demo accounts before any other usage. No real customer documents are required.

## End-to-end business journey

1. **DocFlow:** Upload PO, upload GRN, approve the receipt, upload invoice, review lines and match status. An invoice creator cannot approve their own invoice. Mismatched or overbilled invoices are blocked; partial invoices can match within cumulative approved receipt limits. Different reviewer credentials are needed.
2. **InventoryIQ:** Open Integrations, preview approved DocFlow goods receipts, and explicitly import them as stock movements. Duplicate imported receipts are rejected. Stock movements require an operator/admin account.
3. **Industrial Copilot:** Upload a production CSV, examine KPI/OEE and downtime analysis, and track corrective actions. Production is analyzed from uploaded source data rather than a real MES integration.
4. **InventoryIQ:** Open Integrations to preview production quantities and enter an explicit consumption factor. Review stock changes. In Forecast & Scenario, upload `sample-industrial-data/sku_demand_history.csv` or your own CSV with columns `sku,day,qty`. Compare forecasts and simulate supplier delays. The SKU must exist in the material master.
5. **InventoryIQ:** Create a replenishment request and use a different reviewer to approve it. An approved request does not create a purchase order or magically change stock; it can be exported for procurement processing.

## Verification

```bash
./test_all.sh
.venv/bin/python verify_live.py
```

- Automated regression/API suite: **27 tests** across all eight products passed in the Checkpoint 2 build environment.
- Clean-room live server acceptance: **12/12 stages passed**, including authenticated workflows, maker-checker, concurrent exactly-once GRN import, production consumption retry, failed-import reconciliation, SQLite backup/restore and restart persistence.
- JavaScript syntax checks passed.
- Real Chromium acceptance passed **54/54** checks for the original products, **16/16** for Checkpoint 1 modules and **22/22** for Checkpoint 2 modules, all against disposable databases and credentials. No security penetration audit, load test or enterprise deployment signoff has been completed.

## Failed-integration recovery

1. Open InventoryIQ → Integrations → Integration reconciliation history.
2. Locate the `failed` entry and record its source ID, correlation ID and error without changing the source fingerprint.
3. Correct the underlying mapping, stock availability or source-service outage. Never edit inventory ledger or inbox rows directly.
4. Retry the same authorized request with identical parameters. A committed request returns its previous result; changed parameters are rejected as a conflict.
5. Confirm one committed inbox record, expected movement IDs and the exact stock balance. Escalate unresolved entries before any manual reversal.
6. For disaster recovery, stop all services, back up each SQLite database with the SQLite backup API, restore all three as one recovery set, then run `verify_live.py` against disposable copies before reopening access.

## Major boundaries / honest product scope

- **DocFlow:** Supported field-oriented digital PDF/TXT invoices; bounded OCR fallback when system Tesseract is installed; line-based controlled extraction and checks, including cumulative partial invoices. No proven broad supplier template/GST/tax coverage or live ERP connector.
- **Industrial Copilot:** Source-backed KPIs, OEE when input data is sufficient, trends, downtime and corrective actions. CSV-based, no live SCADA/MES stream, no conversational LLM RCA.
- **InventoryIQ:** SKU ledger, demand CSV import/export, chronological baseline forecasting, risk and scenarios, requisitions, maker-checker, local cross-app integration. Not an independently validated enterprise optimizer or an autonomous purchasing system.
- **Platform:** Separate local SQLite databases and login identities, not centralized enterprise SSO or customer-grade tenant isolation. Disposable-copy backup/restore is verified, but no certified deployment, external security review or production load benchmark exists.
- **QualityVision:** Deterministic reference-image color-statistic comparison plus independent human review. It is not a trained or validated industrial defect classifier; lighting and alignment can dominate its score.
- **Knowledge Assistant:** Protected PDF/TXT ingestion, lexical passage retrieval and extractive cited answers. It has no embedding provider or LLM and explicitly refuses questions without adequate indexed evidence.
- **Predictive Maintenance:** Time-ordered robust statistical anomaly detection and maintenance workflow. It does not predict failures or remaining useful life.
- **Energy Intelligence:** kWh interval accounting, kW demand, reset/missing-data controls, tariff estimates and efficiency actions. Estimated costs are not utility invoices and savings are never inferred.
- **Industrial Training Hub:** Seven local industrial pathways, evidence submission and trainer assessment. Studio SSO and completion synchronization are not implemented.

**Do not publish this build on the public internet or ingest confidential factory information.** Review `RELEASE_GATE.md` before any customer pilot. This version is suitable for a supervised local evaluation with synthetic data.
