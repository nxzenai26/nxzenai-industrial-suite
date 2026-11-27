# NxZenAI Industrial Suite — Analytical Quality Checkpoint Report

**Recoverable baseline:** `8352ac8e43934aebd139e49438bde3e7fca63758`
**Implementation scope:** Industrial Knowledge Assistant, Predictive Maintenance, QualityVision
**Frozen holdout run:** `analytical-quality-evidence/20261127T055000Z/holdout.json`
**Overall recommendation:** **NO-GO for completing the analytical acceptance gate** because Knowledge Assistant failed its one-time synthetic holdout. No customer-production release was created.

## Safety and scope evidence

- The repository started at the requested baseline commit, which remains recoverable by its full hash.
- Pre/post SHA-256 comparison found all 22 existing databases, credential files, and authentication backups byte-for-byte unchanged. Hash values are intentionally omitted.
- No distributed fixture or ground-truth label was edited.
- DocFlow, Industrial Copilot, InventoryIQ, Energy Intelligence, Training Hub, shared authentication, and shared integration business logic were not changed.
- All application evaluation used temporary databases and credentials.
- Database compatibility changes are additive and execute only when a changed module is next started. No live migration was run during this work.
- Development, calibration, and holdout use distinct deterministic seeds and identities. The holdout command refuses to overwrite an existing result.
- Limitation: the synthetic holdout is seed-separated but was not custodied by an independent person. It is a useful software-quality check, not independent industrial validation.

## Checkpoint 1 — Industrial Knowledge Assistant

### 1. Root cause addressed

The previous retriever used exact token overlap, an incomplete stopword list, sentence-isolated chunks, and a fixed `0.34` cutoff. Relevant trigger/action or safety evidence was split across adjacent chunks. Common words diluted scores, synonyms were not normalized, and equal-scoring evidence from unrelated documents could be cited.

### 2. Exact implementation changes

- Added Unicode/token normalization, expanded stopword control, simple plural normalization, and a governed industrial synonym map in `knowledge-assistant/app.py`.
- Replaced raw overlap with document-frequency-aware BM25-style lexical scoring.
- Added adjacent-chunk context and document-level evidence coverage.
- Restricted citations to the selected evidence document and exposed score, coverage, and matched terms for audit.
- Preserved extractive answers and conservative refusal; no embedding model or LLM was added.
- Updated retrieval version to `lexical-document-bm25/2.0`.
- Added focused tests for the two previously missed maintenance questions and unsupported-password refusal.
- API routes and existing response fields remain. Search/citation objects have additive diagnostic fields; ranking semantics changed as intended.

### 3. Development and calibration metrics

| Split | Supported source correct | Unsupported refused |
|---|---:|---:|
| Development | 3/3 | 3/3 |
| Calibration | 3/3 | 3/3 |
| Known seven-product regression | 6/6 | 2/2 |

### 4. One-time holdout

| Metric | Result |
|---|---:|
| Supported source correct | **1/3 (33.3%) — FAIL** |
| Unsupported refused | **3/3 (100%) — PASS** |

The candidate remained conservative but did not generalize to two unseen supported paraphrases. The holdout was inspected only after execution and the algorithm was not changed afterward. A new development/calibration cycle and a new holdout are required for another candidate.

### 5. Regression results

- Focused module tests: **4/4 PASS**.
- Known realistic question bank: **8/8 PASS**.
- Authentication, index/reindex, soft-delete, persistence, and unsupported refusal remained green.
- Real Chromium populated-library workflow passed in the final seven-product run.

### 6. Remaining limitations

- Synonym governance is manual and cannot cover open-ended industrial language.
- Document-level coverage can identify the right document without proving the top passage fully answers every formulation.
- No semantic retrieval, contradiction resolution, cross-revision governance, or LLM exists.
- The synthetic holdout failure prevents a synthetic acceptance claim despite the known regression passing.

### 7. Recommendation

**NO-GO** for analytical acceptance or safety-critical advisory use. Continue demo use only with citations, mandatory human verification, and explicit lexical/extractive disclosure. Approval is required before a second retrieval iteration because a new holdout must be generated and sealed.

## Checkpoint 2 — Predictive Maintenance

### 1. Root cause addressed

The previous version formed a baseline after five samples, compared against an unconditioned trailing 30-reading window, and created one alert per anomalous reading. It ignored daily operating seasonality, persistence, hysteresis/incident grouping, and alert burden.

### 2. Exact implementation changes

- Added a minimum seven-period same-UTC-hour seasonal baseline with up to 28 historical periods.
- Retained robust median/MAD scoring with standard-deviation fallback and configured warning/critical thresholds.
- Added 3-of-5 persistence before opening an incident.
- Added six-hour incident merging, occurrence counts, event start/end, last reading, detector version, evidence, and update time.
- Changed detector identity to `seasonal-persistent-z/2.0`.
- Added additive alert-table columns without rewriting existing readings, alerts, work orders, or history.
- Added sensor identity to alert responses for traceability.
- Preserved invalid-input atomicity, acknowledgement, work-order authorization/history, exports, and explicit `failure_prediction: false`, `rul: false` disclosures.
- `alerts_created` now counts new incidents rather than every anomalous reading; this is a documented semantic change.

### 3. Development and calibration metrics

| Split | Event recall | False incidents | False incidents / asset-week | Detection latency |
|---|---:|---:|---:|---:|
| Development | 2/2 (100%) | 2 | 0.156 | 2 h each |
| Calibration | 2/2 (100%) | 0 | 0 | 2 h each |
| Known 45-day regression | 3/3 (100%) | 1 | 0.052 | 2 h each |

Known-regression pointwise diagnostics improved from TP 39 / FP 269 / FN 36 to TP 72 / FP 29 / FN 3. Event metrics, not pointwise equality, are the release criterion.

### 4. One-time holdout

| Metric | Result |
|---|---:|
| Event recall | **2/2 (100%) — PASS** |
| False incidents | **0 — PASS** |
| False incidents / asset-week | **0 — PASS** |
| Detection latency | **2 h for each event — PASS** |

### 5. Regression results

- Focused module tests: **2/2 PASS**.
- Known realistic event-window acceptance: PASS.
- Invalid non-finite import remained atomic.
- Alert acknowledgement, authorization, work-order creation/closure, audit history, export, and restart persistence passed.
- Real Chromium equipment/alert workflow passed.

### 6. Remaining limitations

- The module has no operating state, load, recipe, maintenance-window, or sensor-quality context.
- Only two holdout incidents and three known regression incidents were evaluated.
- Same-hour seasonality is appropriate for the supplied hourly synthetic signals but is not universally valid.
- It remains anomaly-incident detection, not failure prediction, diagnosis, automatic replacement advice, or RUL.
- Real historian data and maintenance outcomes are required before advisory industrial use.

### 7. Recommendation

**GO for synthetic demonstration and further shadow evaluation; NO-GO for validated industrial alerting or automated maintenance decisions.**

## Checkpoint 3 — QualityVision

### 1. Root cause addressed

The prior method reduced each image to three global mean RGB values, discarding location, shape, edge, and defect extent. Threshold changes could not distinguish small localized defects from global lighting changes.

### 2. Exact implementation changes

- Replaced mean-RGB comparison with `registered-local-difference/2.0`.
- Added bounded translation registration on illumination-centered grayscale samples.
- Added per-channel illumination normalization and localized pixel residuals.
- Added changed-area measurement, bounding-box evidence, registration offset/error, and mandatory-human-review disclosure.
- Added an authenticated PGM difference-mask endpoint: `/api/inspections/{id}/evidence.pgm`.
- Added an additive `evidence_json` column; existing inspection content, reviews, status, and audit rows are preserved.
- Preserved upload validation, duplicate protection, maker-checker review, exports, persistence, and original-image evidence.
- Updated the existing evidence screen to display localized evidence and state that this is a heuristic. No trained detector or model-confidence claim was introduced.
- The `score` field remains for compatibility but now means `100 - changed area percent`, not global color similarity. Result classification uses registered changed area and registration validity.

### 3. Development and calibration metrics

| Split | Defect recall | Normal specificity | FP | FN |
|---|---:|---:|---:|---:|
| Development | 10/10 (100%) | 10/10 (100%) | 0 | 0 |
| Calibration | 10/10 (100%) | 10/10 (100%) | 0 | 0 |
| Known realistic regression | 5/5 (100%) | 2/2 (100%) | 0 | 0 |

The known regression correctly flagged the minor/deep scratches, stain, dent, and gouge while accepting the clean and lighting variants.

### 4. One-time holdout

| Metric | Result |
|---|---:|
| Defect recall | **10/10 (100%) — PASS** |
| Normal specificity | **10/10 (100%) — PASS** |
| False positives / false negatives | **0 / 0 — PASS** |

### 5. Regression results

- Focused module tests: **3/3 PASS**.
- Original-image SHA evidence, duplicate/malformed input handling, maker-checker review, export, persistence, and audit passed.
- Evidence-mask API test passed.
- Real Chromium inspection/evidence workflow passed with no unexpected console or page errors.

### 6. Remaining limitations

- The implementation is a classical registered-difference heuristic, not a trained defect classifier.
- Synthetic images are aligned and substantially simpler than real cameras, surfaces, contamination, reflections, pose variation, and product revisions.
- Only translational registration is implemented; rotation, scale, perspective, ROI/fiducial governance, and deliberately unregistrable holdout cases remain unvalidated.
- It identifies changed regions but does not reliably type defects or authorize product disposition.
- Human inspection remains mandatory.

### 7. Recommendation

**GO for synthetic demonstration and controlled human-review comparison; NO-GO for automated defect disposition, advisory industrial accuracy claims, or production quality control.**

## Combined verification

### Automated tests

`./test_all.sh` completed successfully:

| Area | Result |
|---|---:|
| DocFlow | 8/8 PASS |
| Industrial Copilot | 6/6 PASS |
| InventoryIQ | 7/7 PASS |
| QualityVision | 3/3 PASS |
| Knowledge Assistant | 4/4 PASS |
| Predictive Maintenance | 2/2 PASS |
| Energy Intelligence | 2/2 PASS |
| Training Hub | 2/2 PASS |
| Suite launchpad/shared checks | 5/5 PASS |
| **Existing suite total** | **39/39 PASS** |
| Development/calibration split tests | **2/2 PASS** |

Warnings were limited to existing PyMuPDF/Starlette deprecation notices; no test failed.

### Known realistic regression and browser verification

- Final seven-product API/integration assertions: **61/61 PASS**.
- Real Chromium checks against isolated services: **21/21 PASS**.
- Screenshots: 7.
- Unexpected console errors: 0.
- Page errors: 0.
- Unexpected HTTP errors: 0.
- Deliberate rejected-login 401 console entries: 7, classified as expected.
- Evidence: `seven-product-acceptance-evidence/20261127T054423Z/`.

### Data preservation

- Existing protected artifacts checked: 22.
- Changed protected artifacts: 0.
- Live data, credentials, retained uploads, sessions, audit history, and prior acceptance evidence were not modified.

## Files changed or added

Application scope:

- `knowledge-assistant/app.py`
- `knowledge-assistant/tests/test_app.py`
- `predictive-maintenance/app.py`
- `predictive-maintenance/tests/test_app.py`
- `qualityvision/app.py`
- `qualityvision/static/index.html`
- `qualityvision/tests/test_app.py`

Evaluation and documentation:

- `tests/analytical_quality/README.md`
- `tests/analytical_quality/evaluate_splits.py`
- `tests/analytical_quality/test_splits.py`
- `tests/fixtures_adapters/seven_product_acceptance.py`
- `tests/fixtures_adapters/seven_product_browser.mjs`
- `analytical-quality-evidence/20261127T055000Z/`
- `ANALYTICAL_QUALITY_CHECKPOINT_REPORT.md`

## Final decision

| Decision | Result |
|---|---|
| Knowledge Assistant synthetic analytical acceptance | **NO-GO** — holdout supported recall failed |
| Predictive Maintenance synthetic analytical acceptance | **GO**, limited to anomaly-incident demonstration |
| QualityVision synthetic analytical acceptance | **GO**, limited to a human-review heuristic |
| Combined analytical acceptance gate | **NO-GO** |
| Supervised local demo using honest disclosures | **GO** |
| Advisory industrial evaluation | **NO-GO until capability-specific approval and real-site shadow data** |
| Validated industrial AI | **NO-GO** |
| Enterprise/customer production release | **NO-GO; not generated** |

The next Knowledge Assistant iteration requires explicit approval, new development/calibration questions, and a new sealed holdout. Reusing or tuning against the disclosed holdout would invalidate the evaluation.
