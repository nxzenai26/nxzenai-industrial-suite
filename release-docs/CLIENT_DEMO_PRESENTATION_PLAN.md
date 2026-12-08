# NxZenAI Industrial Suite — 30-Minute Client Demo Presentation Plan

## Demo status and scope

- Release commit: `ee09b56197f08c89c31b022fe1c5782a1f26d150`
- Branch: `feature/unified-platform-p1`
- Decision: **GO for a supervised, isolated, synthetic six-product demonstration**
- Browser entry point: `http://localhost:8100`
- Active products: DocFlow, Industrial Copilot, InventoryIQ, QualityVision, Predictive Maintenance and Energy Intelligence
- Inactive products: Industrial Knowledge Assistant and Industrial Training Hub
- This plan reuses the verified fixtures and release evidence. It does not authorize use of live databases or customer data.

The release evidence reports 63/63 automated tests, 12/12 clean-room stages, 57/57 original Chromium checks, 92/92 unified visual checks, 32/32 stateful unified checks, 17/17 QualityVision checks and 23/23 populated Maintenance/Energy checks passing. The final 134-feature matrix contains 121 PASS, 9 PARTIAL, 4 NOT TESTED and 0 FAIL. These results support a supervised synthetic demo, not enterprise-production readiness.

## Required setup before the meeting

1. Use a clean extraction of the verified release. Do not run the demo against the repository's live databases, credentials, uploads or audit history.
2. Confirm the machine already has the project virtual environment and Chromium dependencies. A first-time dependency installation is not guaranteed to work offline.
3. Create a fresh identity database outside the extraction. The target must not already exist:

   ```bash
   mkdir -p /private/tmp/nxzenai-demo
   .venv/bin/python prepare_client_demo.py --database /private/tmp/nxzenai-demo/platform.db
   export NXZENAI_PLATFORM_DB=/private/tmp/nxzenai-demo/platform.db
   ./start_all.sh
   ```

   The preparation command securely prompts for four distinct passwords and does not echo them. It creates isolated Super Admin, Operator, Reviewer and Viewer identities through the existing bootstrap/invitation flows. There are no default passwords.
4. Open separate browser profiles or private windows for the four roles. Sign in before the audience joins, but leave the Super Admin session on the login page so the login can be demonstrated without exposing a password.
5. Confirm the six product cards are healthy at port 8100, navigation stays on that origin, and ports 8105 and 8108 are not part of the standard runtime.
6. Stage the following repository fixtures in the file chooser:

   - DocFlow: `docflow/samples/purchase_order.txt`, `goods_receipt.txt`, `invoice_good.txt`, `invoice_mismatch.txt`
   - Copilot: `industrial-copilot/samples/production.csv`
   - QualityVision: `synthetic-demo/quality-reference.png`, `quality-inspection.png`
   - Maintenance: `synthetic-demo/predictive-maintenance-readings.csv`
   - Energy: `synthetic-demo/energy-readings.csv`
7. Use a dedicated downloads directory and clear only disposable files from it before the presentation. Never display invitation URLs, passwords, cookies, signing keys or internal service credentials.

## Role script

| Role | Used for | Security point to demonstrate |
|---|---|---|
| Super Admin | Login, unified dashboard and Team Access | Central product grants and audit visibility do not bypass maker-checker controls |
| Operator | Uploads, imports, record creation and operational actions | Can create and submit but cannot approve their own controlled records |
| Reviewer | DocFlow approvals, Quality review, Maintenance alert review and Inventory decision | Independent review is attributable and audited |
| Viewer | Read-only access check | A write attempt is rejected server-side; hiding a button is not the security control |

Keep role changes to separate prepared windows. Do not share one account or type credentials while screen sharing.

## 30-minute presentation sequence

| Time | Product / role | Demonstration | Expected output and presenter message |
|---:|---|---|---|
| 00:00–02:30 | Platform / Super Admin | Sign in through `/login`, open the unified dashboard, show the six authorized product cards and Team Access. Briefly show the current organization, role and product grants. | One local login provides access through port 8100. Navigation is role-aware. State that customer organizations require dedicated service/database deployments because product tables are not fully row-level multi-tenant. Do not edit users during the demo. |
| 02:30–07:30 | DocFlow / Operator then Reviewer | Upload `PO-1001`, `GRN-3001` and matching `INV-2001`. Show extracted identity, source fingerprint, retained original, match evidence and independent approval. Download the retained original or export. Then upload `INV-2002`. | The valid chain identifies **Sri City Components Ltd**, two lines of 50 units and total **INR 12,500**. The mismatch invoice preserves the same total but changes unit prices to 120/130 versus PO prices 100/150, producing price exceptions rather than a false clean match. Reviewer action and audit history remain separate from the maker. Use TXT fixtures; scanned OCR is not verified for this demo. |
| 07:30–11:30 | InventoryIQ / Operator, Viewer, Reviewer | Show stock overview and append-only ledger. Create a disposable requisition or use the freshly created synthetic record. Attempt the controlled decision as Operator or Viewer, then approve it as Reviewer. Show status, audit evidence and confirmed-on-order semantics. | Operator/Viewer write or approval attempts are rejected; Reviewer approval succeeds through `/inventory/`. Approval does not count as received stock. Explain that approved GRNs can post Inventory receipts exactly once and retries return the prior committed result. Do not imply shared-database tenant isolation. |
| 11:30–15:30 | Industrial Copilot / Operator | Import `production.csv`. Filter by line and shift; show planned versus actual output, quality/defect rate, qualified OEE, downtime/Pareto, source evidence and export. Open or create a corrective action only if the disposable flow is already staged. | Six synthetic production rows populate Lines 1–2 and shifts A–B. OEE is calculated only where the row has valid planned time, runtime and cycle inputs; row export remains separate from aggregate OEE. “Industrial Copilot” here is deterministic operational analytics, not a conversational AI assistant. |
| 15:30–18:00 | Cross-product controls / Operator | Explain the two implemented integration contracts: approved DocFlow GRN to Inventory receipt, and Copilot production record to Inventory consumption. Show integration/audit history if already staged; do not improvise a new posting if timing or source state is uncertain. | Each source fingerprint/correlation is traceable. A committed retry is idempotent and changes stock exactly once. Other product relationships are contextual or manual; no synchronization is fabricated. |
| 18:00–21:00 | QualityVision / Operator then Reviewer | Upload the synthetic reference and candidate images. Show localized comparison evidence/difference mask, registration-confidence information and inspection history. Reviewer records the independent decision. | The system retains image evidence and supports human review. State explicitly: this is deterministic reference-image comparison, **not** a trained or industrially validated defect classifier. Do not quote real-world accuracy. |
| 21:00–25:00 | Predictive Maintenance / Operator then Reviewer | Register synthetic equipment `PUMP-01` with sensor `vibration`, unit `mm/s`, valid range 0–50. Import the detector-v2 fixture. Show its trend, anomaly evidence, alert, Reviewer acknowledgement, assigned work order and export. | The fixture contains 28 normal seasonal observations, three persistent abnormal observations and recovery. Detector `seasonal-persistent-z/2.0` produces exactly **one critical alert** for 2026-11-19 02:30–04:30 UTC, with recovery beginning 05:30 UTC. This is statistical anomaly detection only—no failure date or remaining-useful-life claim. |
| 25:00–28:30 | Energy Intelligence / Operator then Reviewer | Register a cumulative kWh meter with tariff **INR 8.50/kWh**. Import `energy-readings.csv`. Show consumption chart, missing interval, derived demand, grouped anomaly/incident, Reviewer acknowledgement, efficiency action and export. | The seven cumulative readings produce **100 kWh** consumption and estimated cost **INR 850**, with one missing interval represented by the 13:00–15:00 gap. The UI distinguishes kWh from kW and excludes unsafe negative deltas/reset effects. Costs are estimates; no measured saving is claimed. |
| 28:30–30:00 | Platform / Super Admin | Return to the dashboard and summarize traceability, role separation, evidence retention and exactly-once integration. Invite questions within the demonstrated scope. | All records shown are synthetic. The candidate is suitable for a supervised local pilot demonstration only. It is not approved as enterprise production software or as validated industrial AI. |

## Presenter guardrails and fallback

- Keep every browser route under `http://localhost:8100`; never expose internal service ports.
- If an expected record already exists, do not retry a state-changing action against valuable data. Switch to the clean prepared environment or show retained evidence.
- Stop or skip a workflow if the wrong role can approve, a route leaves port 8100, Maintenance produces no intended alert, an upload is not clearly synthetic, or an unexpected browser/console error appears.
- Do not enable or demonstrate Knowledge Assistant or Training Hub.
- Use durable evidence as fallback, not as a substitute for a live claim: `acceptance-evidence/20261202T232831Z`, `checkpoint-evidence/20261202T171049Z` and `checkpoint2-evidence/20261202T171101Z`.
- If time slips, preserve DocFlow maker-checker, Inventory authorization and the capability disclosures. Shorten dashboard/chart exploration before skipping security boundaries.

## Known limitations to disclose

- Synthetic evidence demonstrates software behavior but does not validate performance on customer documents, images, sensors, equipment or tariffs.
- DocFlow scanned-image OCR remains NOT TESTED in the final feature matrix; the planned flow uses verified text fixtures.
- Inventory forecasting has synthetic holdout evidence only and is not customer-validated.
- QualityVision is a comparison heuristic with human review, not a validated defect classifier.
- Predictive Maintenance detects statistical anomalies and does not predict failures or RUL.
- Energy costs are tariff-based estimates; no invoiced charge or energy saving is asserted.
- Copilot supplies deterministic analytics, not an LLM or conversational assistant.
- Invitation delivery is an administrator-controlled out-of-band process when email delivery is not configured.
- Full customer-grade row-level multitenancy, enterprise monitoring, disaster recovery and production operational validation remain outside this demo approval.

## Missing prerequisites at plan creation

The source fixtures, preparation utility and launch script are present at the verified commit. The following are intentionally environment-specific and must be completed by the demo owner before the meeting:

- A clean extracted demo workspace and a new disposable platform database have not been created by this planning task.
- The four role passwords have not been set; they must be entered interactively and retained securely by the presenter.
- Service health, role sessions, Chromium availability and ports 8105/8108 must be checked on the actual presentation machine shortly before the meeting.
- Any customer-specific document, OCR, forecast, image or equipment claim requires separate validation and is not a prerequisite that this synthetic demo satisfies.

## Shutdown

Stop the isolated suite with Ctrl+C. Remove only the explicitly identified disposable demo directory after confirming its path. Never delete or replace repository databases, credential files, documents or audit evidence.
