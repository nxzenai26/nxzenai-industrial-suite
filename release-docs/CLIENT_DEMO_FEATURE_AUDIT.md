# NxZenAI Industrial Suite — final client-demo feature audit

Audit date: 2026-12-02  
Branch: `feature/unified-platform-p1`  
Audited commit: `9843e42bd8c735afe8b7d378e43dbe0af5a8e441`  
Scope: six active products through `http://localhost:8100`  
Method: read-only source/database inspection plus state-changing tests only against disposable databases, accounts and ports.

## 1. Executive verdict

**Overall: CONDITIONAL GO for a tightly scripted, supervised, synthetic-data demonstration.**

The gateway, local authentication, central role store, six product routes, core business APIs and the two real cross-product contracts are operational. Fresh verification produced 60/60 automated tests, 12/12 clean-room integration stages, 57/57 original product Chromium checks, and 92/92 unified Chromium checks. Six direct-backend bypass probes were rejected. Knowledge Assistant and Training Hub were absent from the live and isolated standard runtime.

The current repository is not a push-button full-workflow demo. Four material gaps must be managed before a client session:

1. The unified gateway denies the dedicated InventoryIQ reviewer/manager at `/api/requisitions/{id}/decision` because the permission heuristic does not recognize `decision` as an approval route (`portal.py:36-41`). The backend maker-checker is correct, but the intended reviewer cannot reach it through port 8100.
2. The Predictive Maintenance demo CSV contains only seven observations. Detector v2 requires seven prior observations for the same UTC hour plus persistence, so the advertised anomaly demonstration produces no alert (`predictive-maintenance/app.py:11,61-115`).
3. The live central identity store has a Super Admin and a Viewer, but no Operator or Reviewer. Approval/review demonstrations therefore are not ready without pre-authorized disposable demo identities.
4. `DEMO_GUIDE.md`, `demo_seed.py`, and `release-docs/CLIENT_DEMO_DEPLOYMENT_GUIDE.md` contain pre-unification instructions. `demo_seed.py` logs directly into ports 8101–8103, while standard gateway mode intentionally retires standalone login (`shared/auth.py:38-48`). The deployment guide still requests Google OAuth although active authentication is local.

Data-integrity caveat: 22/23 protected artifacts remained byte-identical. `docflow/docflow.db` changed at the byte level while the already-running DocFlow process held the file open. Read-only row counts, record identifiers and latest business/security event timestamps remained identical to the values recorded earlier in this audit, and no new logical record was found. The audit did not overwrite or restore the database. Because attribution between SQLite housekeeping and a concurrent live-service write cannot be proven from the available hash-only baseline, this item remains explicitly unresolved.

This verdict does not imply production readiness or validated industrial AI performance.

## 2. Verification record

| Check | Actual result | Evidence |
|---|---:|---|
| Repository identity | PASS | Expected branch and exact HEAD; clean before audit |
| Automated tests | 60/60 PASS | `./test_all.sh`; 8 DocFlow, 6 Copilot, 8 Inventory, 3 Quality, 6 inactive Knowledge, 3 Maintenance, 3 Energy, 2 inactive Training, 21 platform/CSV |
| Connected workflow | 12/12 PASS | `.venv/bin/python verify_live.py`; disposable copy, backup/restore and restart |
| Original product Chromium | 57/57 PASS | `/private/tmp/nxzenai-client-demo-audit-20261202/original-products/browser-results.json` |
| Unified Chromium | 92/92 PASS | `/private/tmp/nxzenai-client-demo-audit-20261202/unified/`; zero recorded console/page errors |
| Direct backend bypass | 6/6 rejected | `tests/run_unified_live.sh` |
| Live gateway health | PASS | `/health` reported six active products and Knowledge Assistant disabled |
| Live anonymous route behavior | PASS | `/` redirected to login; six product routes returned 401; disabled routes returned 404 |
| Python syntax | PASS | `compileall` on portal/shared/six products |
| JavaScript syntax | PASS | `npm run check` |
| Dependency consistency | PASS | `pip check`: no broken requirements |
| Protected artifact hashes | PARTIAL | 22/23 byte-identical; DocFlow DB byte hash changed while live process held it, with no detected logical row/event change |
| QualityVision legacy Chromium harness | FAIL (test debt) | Expected obsolete model label `reference-pixel-comparison/1.0`; runtime is `registered-local-difference/2.0` |
| Maintenance/Energy legacy Chromium harness | FAIL before Energy | Seven-point maintenance fixture no longer creates a detector-v2 alert |

The two failed legacy harnesses are not interpreted as proof that the corresponding backend algorithms are broken. Their current unit/API tests pass; however, they cannot be cited as current end-to-end browser evidence.

## 3. Platform audit

### Feature state summary

| Area | Present | Runtime | Browser | Backend authorization | Result |
|---|---|---|---|---|---|
| Single-origin dashboard and six routes | Yes | Enabled | Yes | Yes | PASS |
| Local login and protected cookies | Yes | Enabled | Yes | Yes | PASS |
| Logout/session expiry/revocation | Yes | Enabled | Logout not browser-tested | Yes | PASS |
| Bootstrap | Yes | Enabled only before completion | Page only | Yes | PASS |
| Invitations and registration | Yes | Enabled | Invite UI; registration page | Yes | PASS |
| Team Access/My Access | Yes | Enabled | Admin UI yes; My Access API/page test | Yes | PASS |
| Roles and product grants | Yes | Enabled | Role cards only | Yes | PASS |
| Organization admin scope | Yes | Enabled | Not browser-tested | Yes | PASS for identity administration |
| Product-data tenant isolation | Dedicated deployment only | Restricted | No | No row-level model | PARTIAL |
| Administrative audit | Yes | Enabled | Audit tab not exercised | Yes | PARTIAL |
| Gateway upload/download | Yes | Enabled | Not statefully exercised | Partial | NOT VERIFIED |
| Direct backend bypass | Yes | Enabled | N/A | Yes | PASS |
| Responsive branded shell | Yes | Enabled | Yes | N/A | PASS |
| Knowledge Assistant | Preserved | Disabled | 404 verified | Yes | PASS |
| Training Hub | Preserved | Disabled | 404 verified | Yes | PASS |

Authentication uses per-user salted scrypt records (`platform_security.py:16,30-41`), generic invalid-credential responses, rate limiting, server-side sessions, account status, CSRF and short-lived signed internal assertions. Product services reject standalone login in gateway mode (`shared/auth.py:38-48`). Cookies are `HttpOnly` for the session and use `SameSite`; Secure is enabled for production/explicit secure configuration (`portal.py:32-43`).

Organization isolation must not be oversold. Platform user administration is organization-scoped, but product tables do not carry organization identifiers. `NXZENAI_SERVICE_ORG` enforces a dedicated deployment boundary; different customer organizations require separate database/service sets.

## 4. Six-product scorecard

| Product | Core backend | Browser evidence | Demo data | Demo verdict |
|---|---|---|---|---|
| DocFlow | PASS | Populated direct-browser workflow PASS; unified empty shell PASS | Samples exist; live records lack original blobs | **CONDITIONAL GO** |
| Industrial Copilot | PASS | Populated browser workflow PASS | Two live batches, 254 rows | **GO** |
| InventoryIQ | PASS except gateway reviewer route | Populated browser workflow PASS outside central reviewer decision | Seven SKUs/343 demand rows | **CONDITIONAL GO; NO-GO for reviewer approval through port 8100** |
| QualityVision | PASS heuristic backend | Unified empty shell PASS; current populated browser harness stale | Images exist; live inspections have no reviews | **CONDITIONAL GO** |
| Predictive Maintenance | PASS backend detector/work orders | Unified empty shell PASS; populated browser fixture FAIL | Existing demo fixture cannot trigger detector v2; live DB empty of readings | **NO-GO for anomaly/work-order journey** |
| Energy Intelligence | PASS | Unified empty shell PASS; populated legacy browser not reached | Rich live synthetic dataset; exact regression totals present | **CONDITIONAL GO** |

### DocFlow

Verified: TXT upload, digital PDF parsing, normalized identity/duplicate handling, supplier-aware PO resolution, approved-PO/GRN requirements, cumulative receipt/invoice protection, maker-checker, concurrent review protection, original hashing/download, review history, relationships, CSV export and approved-GRN contract (`docflow/app.py:21-40,53-77,85-129,135-178,188-233,235-274,276-309`).

Limitations:

- Scanned OCR depends on Tesseract and was not exercised.
- Existing live data contains seven documents and four reviews but zero rows in `document_originals` and zero document links. Use a disposable sample workflow rather than presenting those records as complete evidence chains.
- A central reviewer identity must be provisioned before demonstrating maker-checker through the gateway.

### Industrial Copilot

Verified: bounded CSV validation, duplicate interval protection, source preservation for new batches, KPI totals, planned/actual, defect rate, downtime/Pareto, line/shift filters, per-row and aggregate OEE separation, trends, corrective actions/history, filtered export and production contract (`industrial-copilot/app.py:35-128,130-200,202-229`).

Limitations:

- This is deterministic operational analytics, not a conversational copilot or AI root-cause model.
- OEE is shown only when every selected record has valid planned time, runtime and ideal cycle inputs.
- Live batch 1 predates source-blob preservation (`batch_sources` is empty); demonstrate source download with a newly imported disposable batch.

### InventoryIQ

Verified: materials, computed on-hand balance, append-only ledger and reversals, demand import/export, holdout-scored forecasting, scenarios, replenishment, draft requisitions, overlap warnings, approved-requisition/on-order separation, supplier governance, DocFlow receipts, Copilot consumption, idempotency, failed-event history, audit and exports (`inventoryiq/app.py:51-116,118-293,316-434`).

Critical demo restriction: a central `reviewer` or `manager` has `inventory.requisitions.approve`, but gateway `_can_proxy` treats `/decision` as an ordinary create/manage path and denies it. An operator gets through the gateway heuristic but is correctly denied by the InventoryIQ backend. Do not demonstrate dedicated Reviewer approval through port 8100 until corrected and retested.

Forecasting uses a chronological holdout and compares models against a naive baseline; this supports a synthetic planning demo but is not customer-validated forecasting performance.

### QualityVision

Verified backend behavior: signature-valid PNG/JPEG input, dimensions/size limits, SHA-256 evidence, duplicate prevention, product/dimension-compatible references, local registration, illumination-normalized localized differences, bounding boxes/masks, mandatory independent review, audit and CSV export (`qualityvision/app.py:15,38-78,90-164`).

Capability boundary: this is a deterministic reference-image heuristic. It has no trained defect classes, calibrated confidence or real-world accuracy claim. The live database has three inspections but no completed reviews. The current legacy browser harness is stale at a model-version assertion, so the full populated v2 browser journey is NOT VERIFIED in this audit.

### Predictive Maintenance

Verified backend behavior: equipment/sensor configuration, aliases, bounds/units/timezones, ordered persistence, seasonal robust z-score baseline, persistence gating, incident merging, alert acknowledgement, work-order lifecycle/history, audit and CSV export (`predictive-maintenance/app.py:11-171`).

Capability boundary: it detects statistical anomalies only; health explicitly reports `failure_prediction: false` and `rul: false` (`app.py:42-43`).

Demo blocker: `synthetic-demo/predictive-maintenance-readings.csv` and the checkpoint browser fixture contain seven consecutive ten-minute/hourly observations. Detector v2 requires at least seven prior observations at the same UTC hour and three anomalous readings in a five-reading window. The fixture therefore produces no alert. The live database similarly has one equipment record but zero readings, alerts or work orders.

### Energy Intelligence

Verified backend behavior: cumulative/interval meters, strict kWh versus kW validation, timezone-aware timestamps, duplicate/backfill rejection with rollback, reset handling, missing intervals, consumption/demand/cost, daily/weekly/monthly summaries, intensity, anomaly incidents, alert review, action binding/closure, audit and CSV export (`energy-intelligence/app.py:25-159`).

The existing live synthetic records reproduce the reference totals without hardcoding: **14,171.40 kWh** and **INR 120,456.90**, across two meters and 343 readings. Costs are tariff estimates, not invoiced charges, and no savings claim is supported. The populated browser workflow was not completed because the legacy multi-module harness failed earlier in Maintenance; API/numerical coverage remains green.

## 5. Demo-data readiness

| Product | Current state | Required preparation |
|---|---|---|
| DocFlow | Samples supplied; live records incomplete for original evidence | Use disposable databases; upload PO → GRN → invoice; pre-provision separate operator/reviewer |
| Copilot | Sample CSV plus 254 live records | Select the 248-row batch; confirm source blob or import a disposable batch |
| InventoryIQ | Seven SKUs, 343 demand records and movements | Avoid requisition approval until gateway route is fixed; stock/forecast/scenario demo is usable |
| QualityVision | Reference/candidate images supplied; three live pending inspections | Use disposable v2 workflow and separate reviewer; update browser acceptance expectation first |
| Maintenance | Fixture present but analytically incompatible; live workflow empty | Create a v2-compatible, time-ordered development fixture with seasonal history and persistent anomaly |
| Energy | Two meters, 343 readings, alerts/action history and exact reference totals | Prefer read-only populated walkthrough; use disposable state for new action/review |

The suite can operate without application network services once dependencies are installed. A clean first run is not guaranteed offline because `start_all.sh` invokes `pip install`; prebuild and verify the environment before the meeting.

## 6. UI/UX audit

PASS:

- Official supplied logo, unified header/sidebar, identity/organization, role-aware Team Access, product switching, consistent controls and visible synthetic/pilot disclaimers.
- Desktop at 1440×960 and tablet at 768×1024 were visually inspected for all platform surfaces and six products.
- The 92-check suite also tested 1280×800 and 390×844 page overflow. No page-level overflow or unexpected browser errors was reported.
- Login, registration, bootstrap, dashboard, Team Access and six product pages rendered human-readable empty states.

Limitations:

- Data-heavy Team Access/product tables require internal horizontal scrolling on tablet; the page itself does not overflow.
- Unified screenshots show empty disposable product state. Populated unified screenshots were not produced for Quality, Maintenance or Energy.
- Browser history behavior and keyboard completion of every state-changing workflow were not explicitly tested.
- Gateway-proxied upload/download was not statefully exercised; direct product workflows were.

Evidence: `/private/tmp/nxzenai-client-demo-audit-20261202/unified/` and `/private/tmp/nxzenai-client-demo-audit-20261202/original-products/`.

## 7. Security and access conclusions

PASS:

- Unauthenticated gateway APIs reject access.
- Six direct product authentication bypass attempts were rejected.
- Viewer write, operator review, self-approval, tampered assertions, wrong audience/organization, expired sessions, expired/reused invitation, cross-organization administration and suspended login have automated negative coverage.
- Critical maker-checker checks remain enforced in product backends.

Restrictions:

- The unified product database layer is not row-level multi-tenant.
- The route-to-permission mapping is heuristic rather than an explicit endpoint registry, causing the InventoryIQ reviewer defect and making future routes prone to authorization drift.
- Localhost, HTTP, no MFA, no email delivery, no HA, no external monitoring, and no production penetration assessment remain outside this demo candidate.
- Do not expose internal ports or use live databases for a client demonstration.

## 8. Data-integrity evidence

Before executing tests, SHA-256 hashes were recorded for 23 databases, credential files and retained recovery databases. The final comparison found:

- 22 artifacts: exact SHA-256 match.
- `docflow/docflow.db`: mismatch. Baseline `fb8f4a6ddf3fe840e2bc5567f41277b593cebab3cfda20054c91428edf71960e`; final `8d07736a1e87afb343f1ce7ab08a34bb53d20883f3f45ecf74308ead41b2cc0d`.
- The DocFlow process on port 8101 held multiple handles to this file when the mismatch was investigated.
- Logical counts stayed at 7 documents, 13 document lines, 7 actors, 7 fingerprints, 7 source-evidence rows, 4 reviews, 25 security events, 3 local users and 2 local sessions. The newest document/security timestamps remained 2026-11-27; no audit-run business event was found.

The audit made no restoration attempt because doing so would be destructive and could overwrite a legitimate concurrent change. Future audit runs should either stop the live suite or use SQLite online backups as the immutable comparison source.

## 9. Severity-ranked gaps

### P1 — resolve before demonstrating the affected workflow

1. **InventoryIQ reviewer blocked at gateway:** `portal.py:36-41`; `/api/requisitions/{id}/decision` is denied for Reviewer/Manager despite explicit approve permission.
2. **Predictive Maintenance fixture invalid for detector v2:** repository demo data cannot create the promised anomaly/alert/work order.
3. **No complete centralized demo-role set:** current `platform.db` has one Super Admin and one Viewer, with no Operator/Reviewer for maker-checker demonstrations.
4. **Standard demo instructions are incompatible with unified local authentication:** `DEMO_GUIDE.md`, `demo_seed.py`, and `CLIENT_DEMO_DEPLOYMENT_GUIDE.md` describe direct service login, eight-product scope or Google OAuth.
5. **Protected hash comparison is not fully clean:** DocFlow's database changed while the live service held it; no logical record delta was detected, but byte-level preservation is not proven.

### P2 — address before an unscripted client session

1. Refresh the QualityVision and Checkpoint 2 Chromium harnesses for current model/detector versions and fresh fixtures.
2. Add a stateful single-origin browser workflow for uploads, downloads and every active product.
3. Build one disposable, resettable six-product demo initializer using central invitations/roles without direct backend login.
4. Do not use the current live DocFlow records as an evidence-preservation demonstration; original blobs are absent.
5. Validate scanned OCR/Tesseract on the actual demo machine if OCR will be shown.

### P3 — presentation quality

1. Rehearse tablet table scrolling and avoid opening narrow tables on the first view.
2. Add an operator-facing note that first-run package installation may require pre-cached dependencies/network.
3. Capture current populated v2 screenshots for QualityVision, Maintenance and Energy after their demo fixtures are repaired.

## 10. Recommended client-demo scope

Safe to show now:

- Unified login/dashboard/navigation/Team Access read-only overview.
- Industrial Copilot populated KPI, filters, downtime, trends and export.
- InventoryIQ stock, demand, forecasting, scenarios and integration history, excluding requisition decision through a Reviewer.
- Energy populated consumption, demand, tariff estimate, anomaly and audit evidence as a read-only walkthrough.
- DocFlow sample upload/matching in a disposable environment if separate central maker/reviewer identities are prepared first.
- QualityVision only with an explicit heuristic/human-review disclosure and a manually preverified disposable v2 workflow.

Do not show:

- Predictive Maintenance anomaly/work-order journey using the current seven-row sample.
- InventoryIQ dedicated Reviewer approval through port 8100.
- Knowledge Assistant or Training Hub.
- Any claim of trained defect detection, predicted failures/RUL, conversational manufacturing AI, validated customer forecasting, verified energy savings, shared-database tenant isolation or enterprise production readiness.

The row-level disposition for all discovered client-facing capabilities is in `release-docs/CLIENT_DEMO_FEATURE_MATRIX.csv`.
