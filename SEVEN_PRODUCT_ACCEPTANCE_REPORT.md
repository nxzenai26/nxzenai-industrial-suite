# NxZenAI Industrial Suite — Seven-Product Acceptance Report

**Release tested:** `8352ac8e43934aebd139e49438bde3e7fca63758`
**Run:** `20261127T050405Z`
**Dataset:** `NxZenAI_Seven_Product_Industrial_Test_Data` (synthetic)
**Scope:** DocFlow, Industrial Copilot, InventoryIQ, QualityVision, Industrial Knowledge Assistant, Predictive Maintenance, and Energy Intelligence. Industrial Training Hub was explicitly excluded.
**Overall result:** **FAIL — 58 PASS, 3 FAIL** in the API/integration acceptance assertions; **21/21 PASS** in real Chromium checks.

## 1. Executive assessment

The seven isolated applications launched, authenticated, performed real API operations, retained data across process restarts, and rendered populated workflows in Chromium. DocFlow, Industrial Copilot, InventoryIQ, and Energy Intelligence passed the tested synthetic business scenarios and independent numerical checks. Cross-product receipt and production-consumption postings were traceable and exactly-once on retry.

The release does not pass the complete seven-product acceptance gate because three industrial-performance assertions failed:

1. QualityVision's mean-RGB reference heuristic missed all five labeled synthetic defects (0% sensitivity on the five positive candidates).
2. Knowledge Assistant refused two of six questions for which the expected SOP contained supporting evidence (66.7% supported-question recall).
3. Predictive Maintenance detected only 39 of 75 labeled events and generated 269 false alarms (12.7% precision, 52.0% recall).

These are capability-quality failures, not service availability failures. The applications accurately disclose that QualityVision is a heuristic, Knowledge Assistant is lexical/extractive, and Predictive Maintenance is statistical anomaly detection—not a trained defect model, LLM, failure predictor, or RUL model.

**Release decisions**

| Scope | Sales demo | Supervised industrial pilot | Production |
|---|---:|---:|---:|
| Complete seven-product suite | **GO**, only with synthetic/heuristic disclosures | **NO-GO** until the three P1 findings are accepted or remediated | **NO-GO** |
| DocFlow | GO | GO for a controlled, supervised evaluation | NO-GO |
| Industrial Copilot | GO | GO for a controlled, supervised evaluation | NO-GO |
| InventoryIQ | GO | GO for a controlled, supervised evaluation | NO-GO |
| QualityVision | GO as a human-review heuristic demonstration | NO-GO for automated defect screening | NO-GO |
| Knowledge Assistant | GO with visible citations/refusals | NO-GO for safety-critical operational advice; limited non-critical evaluation only | NO-GO |
| Predictive Maintenance | GO as a statistical-anomaly demonstration | NO-GO for operational alerting | NO-GO |
| Energy Intelligence | GO | GO for the tested flat-tariff/cumulative-meter scenario | NO-GO |

No conclusion in this report validates performance on customer data or establishes enterprise-production readiness.

## 2. Safety, isolation, and reproducibility

- HEAD matched the requested release before execution.
- Seven isolated processes used disposable databases and credential directories on ports `8711`–`8717`, separate from the normal `8101`–`8107` services.
- Test users and sessions existed only in the disposable environment. No administrator reset was performed.
- The source dataset remained immutable: all 74 manifest-listed files matched their declared byte counts and SHA-256 hashes after testing.
- Pre/post SHA-256 comparison of 22 existing database, credential, and authentication-backup artifacts found **zero changes**. Hashes and secret material are intentionally not included here.
- No application business logic or UI was changed. The only test additions are the acceptance adapter/runner and browser runner.
- Test-only adapted CSV files, logs, JSON evidence, and screenshots are under `seven-product-acceptance-evidence/20261127T050405Z/`. Disposable databases and credential files were created outside that evidence directory and were removed by the runner when the isolated environment stopped.

Reproduction commands from the repository root:

```bash
.venv/bin/python tests/fixtures_adapters/seven_product_acceptance.py
```

The runner creates a fresh evidence directory, starts isolated services, runs the API/integration/restart pass, and invokes real Chromium through the existing Playwright installation. It does not modify raw fixtures.

## 3. Dataset-to-API mapping

| Product | Fixture mapping | Transformation/assumption | Unsupported or unused fixture fields |
|---|---|---|---|
| DocFlow | PO, GRN, and invoice TXT documents uploaded directly | Text fixtures already match the extraction grammar | Manifest expectations are test oracles, not upload fields |
| Industrial Copilot | Production CSV is API-native | No value changes | Expected aggregates remain external oracles |
| InventoryIQ | Material master plus stock/demand CSVs | Material create calls use shared master fields; demand CSV is API-native | Dataset scenario labels/oracles are not persisted |
| QualityVision | PNG files uploaded directly | Reference image created first; candidates point to it | `expected_results.csv` labels remain evaluation-only |
| Knowledge Assistant | Five TXT SOPs indexed directly; one PDF used for lifecycle testing | No content transformation | Expected source/rubric remains evaluation-only |
| Predictive Maintenance | CSV split by equipment | `equipment_id` and `event_label_for_evaluation` are removed from upload copies; timestamp/sensor/value/unit are preserved | Event label is deliberately withheld from the detector and used only as ground truth |
| Energy Intelligence | CSV split by meter | Timestamp receives explicit `+05:30`; `cumulative_kwh` maps to API `value`; oracle/event fields are removed | Reset/missing/oracle columns are evaluation-only |

The adapters document schema differences without altering fixture values. Adapter copies and the generated mapping summary are retained in the evidence directory.

## 4. Acceptance matrix

| Product / criterion | Result | Evidence |
|---|---|---|
| DocFlow extraction and matching | PASS | PO ₹22,000; partial GRN 80 `BRG-10` / 60 `BOLT-2`; matched invoice ₹17,000 |
| DocFlow duplicate/discrepancy handling | PASS | Exact and normalized-identity duplicates returned 409; price, quantity, and supplier exceptions surfaced |
| DocFlow maker-checker, evidence, audit | PASS | Maker approval returned 403; reviewer approvals succeeded; source and history retrieved |
| Industrial Copilot import and KPIs | PASS | 248 rows; planned 55,180; actual 50,369; downtime 6,778 min |
| Industrial Copilot filters and OEE export | PASS | Line 2 / Shift A produced 62 rows; all 62 row OEE values matched independent calculations; aggregate OEE remained separate |
| Industrial Copilot invalid input/action history | PASS | Non-finite, runtime-inconsistent, and duplicate-shift files rejected; action lifecycle persisted |
| InventoryIQ master, ledger, demand, planning | PASS | 7 materials, 490 demand rows, 7 forecast-ready materials |
| InventoryIQ permissions and purchasing semantics | PASS | Duplicate movement and unauthorized integration rejected; approved PR quantity 25 left confirmed on-order at 0 |
| InventoryIQ integrations/idempotency | PASS | Receipt and production consumption applied exactly once and replayed prior results |
| QualityVision upload/evidence/review controls | PASS | Signature validation, SHA evidence, duplicate/malformed rejection, maker-checker review and audit passed |
| QualityVision expected detection behavior | **FAIL** | 5 false negatives, 0 false positives among 7 candidates |
| Knowledge Assistant index/search lifecycle | PASS | 5 SOPs indexed; PDF upload/reindex/soft-delete and authorization passed |
| Knowledge Assistant expected evidence rubric | **FAIL** | 6/8 rubric matches; 2 supported maintenance questions incorrectly refused |
| Predictive Maintenance ingestion/workflow | PASS | 4,320 readings; atomic non-finite rejection; acknowledgement/work-order/closure persisted |
| Predictive Maintenance anomaly ground truth | **FAIL** | TP 39, FP 269, FN 36 against 75 labeled events |
| Energy cumulative/interval calculations | PASS | 6,044 rows; independently calculated consumption, demand, reset, gaps, and costs matched |
| Energy duplicate/backfill atomicity | PASS | Duplicate/mixed uploads and unsafe backfill returned 409 with unchanged row counts/totals |
| Real browser workflows | PASS | 21/21 checks; seven valid logins/populated flows plus seven deliberate rejected logins |
| Restart persistence | PASS | All seven isolated services retained tested records after restart |

### Cases not tested

| Case | Result | Reason |
|---|---|---|
| InventoryIQ approved supplier-exception override | NOT TESTED | The wrong-supplier GRN was correctly blocked upstream by DocFlow, so no approved mismatched source existed for an InventoryIQ exception-override path |
| Forecast accuracy against a future/out-of-sample oracle | NOT TESTED | The package supports forecast readiness and reorder scenarios but provides no independent future-demand acceptance threshold |
| OCR of scanned procurement/SOP documents | NOT TESTED | Selected baseline fixtures were machine-readable TXT/PDF; OCR performance data was not supplied |
| Tablet/mobile and assistive-technology accessibility | NOT TESTED | The 60-minute pass used desktop Chromium; no screen-reader or tablet matrix was requested as a mandatory artifact |
| Browser-driven business mutations and business-rule rejections | NOT TESTED | Chromium verified valid/rejected authentication and populated read/navigation flows; mutating approvals, imports, reviews, work orders, and actions were exercised through real APIs, not falsely counted as browser tests |
| Load, soak, failover, penetration testing, and disaster recovery | NOT TESTED | Out of scope for the disposable functional acceptance pass |
| Customer-site accuracy/generalization | NOT TESTED | All data are synthetic and cannot validate industrial field performance |
| Demand charges, power factor, tax, TOU tariffs, or verified savings | NOT TESTED | Energy fixture and API scenario use a flat per-kWh estimate only |
| Failure prediction or Remaining Useful Life | NOT TESTED / NOT IMPLEMENTED | Predictive Maintenance implements rolling statistical anomaly detection only and the dataset has no failure/RUL labels |

## 5. Expected versus actual numerical results

### Industrial Copilot

| Measure | Independent expected | API/export actual | Result |
|---|---:|---:|---|
| Planned production | 55,180 | 55,180 | PASS |
| Actual production | 50,369 | 50,369 | PASS |
| Attainment | 91.2813% | 91.28% | PASS (display rounding) |
| Defect rate | 1.9655% | 1.97% | PASS (display rounding) |
| Availability | 94.31% | 94.31% | PASS |
| Performance | 44.87% | 44.87% | PASS |
| Quality | 98.03% | 98.03% | PASS |
| Aggregate OEE | 41.48% | 41.48% | PASS |
| Line 2 / Shift A rows | 62 | 62 | PASS |
| Filtered planned / actual | 12,710 / 11,448 | 12,710 / 11,448 | PASS |
| Filtered downtime | 1,830 min | 1,830 min | PASS |
| Per-row OEE | 62 independently computed values | 62 exact matches | PASS |

### InventoryIQ and cross-product stock

| Step | Expected `BRG-10` balance | Actual | Result |
|---|---:|---:|---|
| Opening ledger | 80.0 | 80.0 | PASS |
| Approved GRN receipt | 160.0 | 160.0 | PASS |
| Receipt retry | 160.0 | 160.0; replay returned | PASS |
| Production consumption (`186 × 0.1`) | 141.4 | 141.4 | PASS |
| Consumption retry | 141.4 | 141.4; replay returned | PASS |

Approved requisition quantity was 25 and confirmed on-order remained 0, as required.

### Energy Intelligence

| Meter | Rows | Expected/actual consumption | Expected/actual peak interval-average demand | Expected/actual flat-tariff estimate | Missing intervals |
|---|---:|---:|---:|---:|---:|
| `MTR-CNC-01` | 2,016 | 9,477.5402 kWh | 27.3564 kW | ₹80,559.0917 | 0 |
| `MTR-PRESS-02` | 2,016 | 12,293.3125 kWh | 55.4764 kW | ₹104,493.15625 | 0 |
| `MTR-UTIL-03` | 2,012 | 5,116.8113 kWh | 15.2856 kW | ₹43,492.89605 | 4 |
| **Total** | **6,044** | **26,887.6640 kWh** | — | **₹228,545.1440** | **4** |

The independent oracle and application both use deltas between successive cumulative registers. The first fixture observation has no preceding register and therefore contributes no consumption. A synthetic reset produced 30.0 kWh after excluding the negative reset delta. Peak kW is interval-average demand, not instantaneous demand. Costs are estimates, not invoiced charges or verified savings.

### QualityVision evaluation

| Candidate | Expected | Actual result / score | Classification |
|---|---|---|---|
| `QV-002_clean_same_batch.png` | Normal | within reference / 100.00 | True negative |
| `QV-003_minor_scratch.png` | Scratch | within reference / 99.95 | False negative |
| `QV-004_deep_scratch.png` | Scratch | within reference / 99.39 | False negative |
| `QV-005_stain.png` | Stain | within reference / 99.47 | False negative |
| `QV-006_dent.png` | Dent | within reference / 99.76 | False negative |
| `QV-007_wrong_lighting.png` | Normal lighting variation | within reference / 92.02 | True negative |
| `QV-008_critical_gouge.png` | Gouge | within reference / 99.58 | False negative |

Sensitivity was 0/5 (0%); specificity was 2/2 (100%); candidate accuracy was 2/7 (28.6%). This is consistent with the source implementation, which reduces each image to mean RGB and applies an 85-point similarity threshold (`qualityvision/app.py:26-37`, `qualityvision/app.py:67-68`). It is not a validated defect detector.

### Knowledge Assistant evaluation

- Expected-source/citation rubric: **6/8 (75%)**.
- Supported-question recall: **4/6 (66.7%)**.
- Unsupported-question refusal: **2/2 (100%)**.
- Incorrect refusals: repeated press-pressure alarm response and lockout/tagout bypass question, both expected from `SOP-MNT-022`.

The behavior follows token-overlap ranking and a fixed support threshold (`knowledge-assistant/app.py:24`, `knowledge-assistant/app.py:110-129`). Answers are extracted passages with citations; no semantic embedding model or LLM is present.

### Predictive Maintenance evaluation

| Equipment | Labeled events | Detected positives | TP | FP | FN |
|---|---:|---:|---:|---:|---:|
| `PRESS-202` | 54 | 127 | 30 | 97 | 24 |
| `COMP-07` | 21 | 142 | 9 | 133 | 12 |
| `CNC-101` | 0 | 39 | 0 | 39 | 0 |
| **Total** | **75** | **308** | **39** | **269** | **36** |

Overall precision was 12.66%, recall 52.0%, and F1 20.35%. The implementation uses a 30-observation rolling median/MAD (with standard-deviation fallback) and fixed z thresholds (`predictive-maintenance/app.py:51-59`); ingestion is chronological and transactional (`predictive-maintenance/app.py:60-90`). It detects statistical deviations only and does not predict failures or RUL.

## 6. Cross-product integration

| Scenario | Result | Evidence |
|---|---|---|
| Approved DocFlow GRN → InventoryIQ | PASS | Approved source, governed supplier/material mapping, source fingerprint and correlation recorded |
| Receipt retry | PASS | Returned prior committed result; stock did not change a second time |
| Copilot production → InventoryIQ consumption | PASS | Selected real production row; 18.6 units consumed and source recorded |
| Consumption retry | PASS | Returned prior committed result; stock did not change a second time |
| Wrong supplier | PASS upstream | DocFlow approval rejected with 409 before stock posting |
| Restart traceability | PASS | Integration records and balances remained after all isolated services restarted |

## 7. Browser evidence and UX observations

Chromium ran against the real isolated backends, not mocked data. Each product received one deliberate invalid login (401), one successful isolated login, and one populated main-workflow navigation check. Result: **21/21 executed browser checks passed**, with zero unexpected console errors, page errors, or HTTP errors. The seven expected 401 resource errors came only from the deliberate rejected-login cases and are recorded separately. Business-rule mutations were validated at the API layer and are not represented as browser-level passes; browser-driven approval/import/review mutations are explicitly NOT TESTED.

Screenshots:

- `seven-product-acceptance-evidence/20261127T050405Z/docflow-populated-desktop.png`
- `seven-product-acceptance-evidence/20261127T050405Z/industrial-copilot-populated-desktop.png`
- `seven-product-acceptance-evidence/20261127T050405Z/inventoryiq-populated-desktop.png`
- `seven-product-acceptance-evidence/20261127T050405Z/qualityvision-populated-desktop.png`
- `seven-product-acceptance-evidence/20261127T050405Z/knowledge-assistant-populated-desktop.png`
- `seven-product-acceptance-evidence/20261127T050405Z/predictive-maintenance-populated-desktop.png`
- `seven-product-acceptance-evidence/20261127T050405Z/energy-intelligence-populated-desktop.png`

Confirmed UX observations:

- QualityVision visibly showed all automated candidate results as `within_reference`, while human review states could differ. That evidence is useful but the automatic result is not operationally adequate.
- Predictive Maintenance and Energy Intelligence render every returned alert/action as an unpaginated DOM list. Their full-page screenshots were 50,624 and 161,227 pixels tall respectively. This is a **P2 data-density/scalability defect** for realistically populated dashboards.
- Copilot's filtered 62-row table was readable but produced a 7,462-pixel full page; server-side/table pagination would improve plant-manager usability.
- InventoryIQ integration history is loaded when the Integration tab is activated (`inventoryiq/static/app.js:34-38`). The API records were verified; screenshot timing did not provide sufficient evidence to pass visual reconciliation-row rendering independently, so that narrow visual assertion remains NOT TESTED.

## 8. Defects

### P0

None observed in the isolated acceptance scope.

### P1

**P1-QV-01 — Synthetic defects missed by reference heuristic**
Reproduce: upload `QV-001_reference_normal.png` as the reference, then upload QV-003 through QV-006 and QV-008 as candidates.
Expected: labels in `expected_results.csv` are detected for this fixture acceptance exercise.
Actual: all five returned `within_reference`.
Relevant source: `qualityvision/app.py:26-37`, `qualityvision/app.py:67-68`.

**P1-KA-01 — Supported safety/maintenance questions incorrectly refused**
Reproduce: index the five SOP TXT files and ask the two maintenance questions listed in section 5.
Expected: cite `SOP-MNT-022`.
Actual: `Insufficient evidence`; no citation.
Relevant source: `knowledge-assistant/app.py:24`, `knowledge-assistant/app.py:110-129`.

**P1-PM-01 — High false-alarm rate and material event misses**
Reproduce: register the three equipment records, import the adapted sensor CSVs, and compare per-timestamp non-normal severity with the fixture event labels.
Expected for fixture oracle: 75 labeled events.
Actual: TP 39, FP 269, FN 36.
Relevant source: `predictive-maintenance/app.py:51-59`, `predictive-maintenance/app.py:83-90`.

### P2

**P2-UX-01 — Unbounded alert rendering on populated PM/Energy dashboards**
Reproduce: load all supplied sensor/energy fixtures, log in, and inspect dashboard document height/DOM.
Actual: full pages grow to tens or hundreds of thousands of pixels because all alert cards are rendered at once.
Relevant source: `predictive-maintenance/static/app.js:1`, `energy-intelligence/static/app.js:1`.

**P2-UX-02 — Inventory integration reconciliation row not independently evidenced in screenshot**
The integration API and persisted records passed, but the captured visual did not establish populated reconciliation rows. Re-test with an explicit wait/assertion after activating the Integration tab before treating the UI row as passed. Relevant source: `inventoryiq/static/app.js:34-38`.

No P3 findings were promoted from this time-boxed pass.

## 9. Evidence inventory

- Machine-readable acceptance results: `seven-product-acceptance-evidence/20261127T050405Z/acceptance-results.json`
- Browser results: `seven-product-acceptance-evidence/20261127T050405Z/browser-results.json`
- Isolated service logs: `seven-product-acceptance-evidence/20261127T050405Z/*.log`
- Adapted fixture copies: `seven-product-acceptance-evidence/20261127T050405Z/adapters/`
- Screenshots: `seven-product-acceptance-evidence/20261127T050405Z/*-populated-desktop.png`
- Test runner: `tests/fixtures_adapters/seven_product_acceptance.py`
- Chromium runner: `tests/fixtures_adapters/seven_product_browser.mjs`

## 10. Required approval before remediation

1. Approve a QualityVision capability decision: retain the mean-color heuristic strictly as a visual comparison aid, or authorize a properly validated vision method and representative labeled validation set.
2. Approve retrieval changes and a safety-answer evaluation rubric for Knowledge Assistant; any change must preserve source citations and conservative refusal behavior.
3. Approve Predictive Maintenance threshold/baseline calibration criteria, acceptable false-alarm/recall targets, and a labeled validation protocol before tuning.
4. Approve pagination/virtualization work for PM, Energy, and dense Copilot views, plus a focused browser assertion for InventoryIQ integration reconciliation rows.
5. Decide whether the supervised pilot gate may exclude the three failed analytical capabilities or must wait for their remediation and repeat validation.

No remediation was performed as part of this acceptance pass.
