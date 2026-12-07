# Customer Validation Requirements for a Paid Pilot

These gates must be agreed before customer data is loaded. Passing synthetic software tests does not satisfy customer validation.

## Shared deployment gate

- Assign one immutable lowercase organization slug and one dedicated state root per customer.
- Approve data classification, retention, deletion, backup location and named user access.
- Provide a mode-0600 secrets file containing independently generated gateway and integration keys; establish rotation and custody owners.
- Terminate verified TLS before port 8100, enable secure cookies, keep product ports loopback-only and record a direct-bypass negative test.
- Complete a coordinated backup/restore rehearsal into a new target. Record recovery time and data-loss interval; customer must approve RPO/RTO.
- Complete customer security review. MFA/enterprise IdP, mTLS, external penetration testing, HA and production monitoring are not supplied by this release.

## DocFlow

Inputs: sealed representative PO, GRN and invoice corpus; expected critical fields; tax/freight/discount rules; supplier identities; digital/scanned classification.

Acceptance: at least 95% exact match across agreed critical fields; 100% supplier/PO/total mismatches routed to human review; zero automatic approvals; every original downloadable with matching SHA-256. OCR must be separately measured after Tesseract is installed and pinned. Until then, scanned OCR is PENDING.

Run the read-only harness from the DocFlow directory:

```bash
../.venv/bin/python evaluate_extraction.py /secure/validation/manifest.jsonl
```

## Industrial Copilot

Inputs: production/MES field mapping, timezone/shift definitions, planned time, runtime, ideal cycle assumptions, defect semantics and representative exports.

Acceptance: customer signs off KPI formulas and field mapping; row-level OEE is present only for complete valid records; filtered exports reconcile exactly to selected source records; InventoryIQ consumption factors are approved per material/product combination.

## InventoryIQ

Inputs: approved SKU/supplier master, confirmed PO feed, lead times, safety stock policy, MOQ, opening stock reconciliation and untouched chronological demand history.

Acceptance: 100% supplier/SKU mapping coverage for pilot receipts; zero mismatched supplier postings; identical integration retries create no additional movement; confirmed-on-order equals the source PO balance; opening and closing stock reconcile. Forecast model and naive baseline must be evaluated on untouched customer history using an error metric and improvement threshold agreed before evaluation. Forecast quality remains PENDING until this is complete.

## QualityVision

Inputs: versioned camera/capture profile, controlled lighting/fixture SOP, labeled normal and defect images, defect taxonomy, independent train/calibration/holdout split and qualified reviewers.

Acceptance: 100% out-of-profile captures rejected; all candidate results require human disposition; original and mask hashes remain retrievable; sensitivity and false-positive limits are agreed before a one-time untouched holdout. No automatic reject/release authority is permitted. Real defect performance remains PENDING.

Run the evaluator from the QualityVision directory:

```bash
../.venv/bin/python evaluate_comparison.py /secure/validation/quality-manifest.json
```

## Predictive Maintenance

Inputs: sensor dictionary/units/ranges, operating mode and load definitions, sampling policy, maintenance/event labels, asset-week exposure, data-gap rules and CMMS mapping.

Acceptance: zero duplicate stored readings on identical retry; 100% invalid unit/timestamp/range cases rejected; every alert traceable to readings, detector version and work order; event precision, recall and false alerts per asset-week meet thresholds agreed before the sealed evaluation. No failure-date or RUL claim is permitted. Customer event performance remains PENDING.

```bash
../.venv/bin/python evaluate_events.py /secure/validation/maintenance-events.json
```

## Energy Intelligence

Inputs: meter register, cumulative/interval semantics, timezone, interval cadence, certified tariff schedule, demand-charge rules, taxes/adjustments, production context, reset history, customer bills and labeled incidents.

Acceptance: kWh totals, peak interval demand and every billing component reconcile within the customer-agreed tolerance; duplicate/backfill/reset cases cause no partial mutation; every interval retains source provenance; incident precision and false-alert rate meet thresholds fixed before evaluation. Costs remain estimates until bill reconciliation; savings require measured before/after evidence and remain PENDING.

```bash
../.venv/bin/python evaluate_reconciliation.py /secure/validation/energy-export.csv --expected-kwh EXPECTED --expected-cost EXPECTED
```

## Approval boundary

The paid pilot may begin only after the shared deployment gate and the selected product's inputs/acceptance thresholds are signed off. Unselected products remain disabled for that customer. A pilot PASS does not imply enterprise production approval.
