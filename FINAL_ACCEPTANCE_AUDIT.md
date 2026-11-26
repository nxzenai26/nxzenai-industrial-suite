# NxZenAI Industrial Suite — Final Acceptance Audit

Date: 2026-11-25  
Decision: **GO for a supervised, isolated local pilot using synthetic or non-confidential data.**  
Production decision: **NO-GO. This audit does not establish enterprise production readiness.**

## Test environment and preservation

The acceptance harness copied the application source into a temporary directory, excluded every SQLite database and credential file, generated temporary secrets, and started disposable services on ports 8311–8313. Browser data was therefore synthetic and isolated from the running services on ports 8101–8103.

The live database SHA-256 values were unchanged before and after acceptance:

- DocFlow: `2c842e58a571a8d6a0f952001e6a8c7110340a89f57edebe3ae3a4bf66dde5be`
- Industrial Copilot: `5f19bb41d35f5e3ccdabad478e19af9d9cd6e0dd490f20e81c2441ae329dcf51`
- InventoryIQ: `a327d00b3cf5e7919cae22cd05e1e265a8286de1f3e35fe159e84c500d4a3a3a`

No live business record or credential was changed. No secret, hash, session token or password was written to the evidence report.

## Acceptance matrix

| Product / capability | Status | Verified evidence |
|---|---|---|
| DocFlow synthetic PO/GRN/invoice upload | PASS | Browser uploaded the three labeled sample documents |
| DocFlow separate-user approvals | PASS | Admin maker received 403; reviewer approved PO, GRN and valid invoice |
| DocFlow matching and exception handling | PASS | Valid invoice matched; mismatched/cumulative invoice approval was disabled and reviewer rejected it |
| DocFlow original evidence and audit history | PASS | SHA-256 metadata and original download verified; decisions persisted |
| DocFlow PDF/OCR path | NOT TESTED | Browser acceptance used deterministic TXT fixtures; OCR accuracy needs a representative corpus |
| Copilot production import and filters | PASS | CSV uploaded in Chromium; Line 1 / Shift A returned 970 actual, 1,000 planned and 37 downtime minutes |
| Copilot OEE, downtime and KPI display | PASS | Valid OEE and downtime Pareto returned; 97% attainment and 37 minutes rendered |
| Copilot report export | PASS | Filtered CSV contained exactly two records plus header and included OEE evidence |
| Copilot corrective actions/history | PASS | Action created, closed, history viewed and persisted through API reread |
| InventoryIQ synthetic workspace/materials | PASS | Explicitly labeled synthetic seed created seven materials; BRG-10 began at 80 |
| InventoryIQ stock ledger/integration | PASS | Approved GRN increased BRG-10 80→130; production consumption reduced it 130→83 |
| InventoryIQ demand forecast/scenario | PASS | Forecast evidence rendered and a 1.5× demand / 7-day delay scenario produced a suggestion |
| InventoryIQ requisition approval | PASS | Maker self-approval returned 403; independent reviewer approved |
| InventoryIQ replenishment state | PASS | Approved requisition quantity 25 remained excluded from confirmed on-order, which stayed 0 |
| Cross-product exact-once retries | PASS | Receipt and consumption retries returned idempotent replay and stock remained 83 |
| Cross-product reconciliation history | PASS | Committed DocFlow and Copilot entries were visible with source and correlation identities |
| Desktop visual acceptance | PASS | 1440×1000 screenshots captured for all products; no overlap or page-level overflow detected |
| Tablet visual acceptance | PASS | 768×1024 screenshots captured for all products; responsive layouts and internal table scrolling verified |
| Basic accessible names | PASS | Every visible input, select, textarea, button and link had a programmatic name |
| Full WCAG/screen-reader/touch audit | NOT TESTED | Requires axe/manual assistive-technology and physical-device testing |

## Commands and results

```text
.venv/bin/python tests/run_browser_acceptance.py
PASS — 54 checks, 0 issues

./test_all.sh
PASS — DocFlow 6, Copilot 5, InventoryIQ 6; total 17/17

.venv/bin/python verify_live.py
PASS — 12/12 workflow stages
```

The 12-stage check independently verified source fingerprints, maker-checker controls, invoice relationships, report provenance, exact-once receipt and consumption effects, replenishment evidence, authorization, reconciliation history, restart persistence, concurrent receipt import, and backup restoration.

## Confirmed defects fixed in this acceptance cycle

1. Copilot failed to create/update its batch selector after the first production upload. The selector now initializes after both upload and sample load.
2. InventoryIQ receipt preview referenced the wrong source field, causing an empty document identifier and a 422 import failure. It now posts `source_record_id`.
3. DocFlow upload, Copilot file/action fields and InventoryIQ usage-factor controls lacked complete programmatic names. Labels/ARIA names were added.
4. DocFlow tablet tables fragmented monetary and identifier values. Tablet tables now use contained horizontal scrolling and protected numeric columns.
5. Inventory integration source/correlation identifiers overflowed reconciliation cells. Long identifiers now wrap inside the table.
6. Sample-load controls were ambiguous. Copilot and InventoryIQ now explicitly label their data as synthetic.

No general redesign was introduced.

## UX comparison and open observations

The screenshots were compared with the repository's agreed operational-workspace layout: navy product navigation, visible workflow stages, KPI hierarchy, evidence panels, status pills, guarded decisions, and local-evaluation labeling. No separate pixel-reference design file exists in the repository, so this is a structural and visual review rather than pixel-diff certification.

Confirmed fixed issues are listed above. Remaining non-blocking pilot observations:

- Expected 403 responses from negative maker-checker tests appear as browser resource errors; the UI also presents the correct human-readable error.
- Long DocFlow evidence is intentionally held in a scrollable panel; users must scroll within it to inspect all extracted text.
- Status values such as `not_applicable` and long reconciliation identifiers remain technically clear but could receive friendlier display labels in a later UX pass.
- Upload/import operations provide result notices but not a consistent spinner or `aria-busy` state. This is acceptable for the local fixture latency, but should be addressed before remote integrations.

No broken links, overlapping text, unnamed visible controls or page-level horizontal overflow were found in the final Chromium run.

## Evidence index

- Machine-readable browser result: `acceptance-evidence/20261125T142412Z/browser-results.json`
- DocFlow: `docflow-desktop.png`, `docflow-tablet.png`
- Industrial Copilot: `industrial-copilot-desktop.png`, `industrial-copilot-tablet.png`
- InventoryIQ: `inventoryiq-desktop.png`, `inventoryiq-tablet.png`

## Pilot gate and controls

**GO** for a supervised local pilot, provided it remains bound to localhost or an approved isolated network, uses synthetic/non-confidential data, uses named users, takes all three database backups as one recovery set, and has an operator reconcile failed integrations and stock balances.

**NO-GO** for public or enterprise production. Open blockers include centralized SSO/MFA, tenant isolation, managed secrets and rotation, TLS/mTLS, durable asynchronous integration/backoff, distributed consistency strategy, database migration away from single-host SQLite where scale requires it, penetration and dependency/SBOM review, load/soak testing, observability/alerting, representative OCR validation, certified backup/restore RPO/RTO, deployment rollback, full accessibility certification, and production incident/runbook/SLA evidence.
