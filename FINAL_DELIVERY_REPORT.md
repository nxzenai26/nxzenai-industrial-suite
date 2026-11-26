# NxZenAI Industrial Suite — final delivery report

Date: 2026-11-26  
Scope: Targeted critical-delivery maintenance release
Pilot decision: **GO with controls**  
Enterprise-production decision: **NO-GO**

## Executive delivery summary

All eight independently secured applications remain operational on ports 8101–8108 behind the local launchpad on 8100. The launchpad now reports actual bounded service health, presents consistent product/navigation states and discloses separate authentication and analytic limitations. A single fictional industrial scenario, deterministic data and a guided journey cover all products without pretending that contextual examples are connected integrations.

The targeted energy, OEE export, CSV, supplier-governance and DocFlow identity defects are corrected. The two existing HTTP integrations passed source validation, supplier governance, authorization, transaction, exactly-once retry, failure visibility, audit correlation, backup/restore and restart checks. The full automated suite, four real Chromium suites and static checks passed. This evidence supports a supervised local pilot only.

## Product status

| Product | Local-pilot status | Key verified workflow | Honest boundary |
|---|---|---|---|
| DocFlow | PASS | PO/GRN/invoice evidence, matching, exceptions, separate approval | Controlled extraction/OCR; no representative supplier corpus |
| Industrial Copilot | PASS | CSV production, filters, KPI/OEE, downtime, actions, export | No live MES/SCADA or LLM RCA |
| InventoryIQ | PASS | Ledger, forecast, scenarios, requisitions, receipt/consumption reconciliation | Not autonomous purchasing/enterprise optimizer |
| QualityVision | PASS | Image baseline/comparison, evidence, maker-checker, CSV | Heuristic, not a validated defect classifier |
| Knowledge Assistant | PASS | Protected document, supported citation, refusal, history | Lexical/extractive; no LLM/semantic search |
| Predictive Maintenance | PASS | Sensor import, robust anomaly, alert, work order, CSV | No failure prediction or RUL |
| Energy Intelligence | PASS | Interval accounting, reset/missing data, cost estimate, action, CSV | No invoiced-charge or savings claim |
| Industrial Training Hub | PASS | Assignment, learner evidence, trainer assessment, progress | Local-only; no Studio SSO/sync |

## Maintenance source changes

- `shared/csv_security.py` and `tests/test_csv_security.py` — suite-wide spreadsheet formula neutralization and bypass/numeric tests.
- `energy-intelligence/app.py` and tests — transactional append boundary, duplicate/backfill rejection, exact missing-interval accounting and safe export.
- `industrial-copilot/app.py` and tests — per-record OEE helper, explicitly separate aggregate export fields and selected-filter verification.
- `inventoryiq/app.py` and tests — governed supplier mappings, auditable receipt-specific exceptions, pre-posting validation and retry test.
- `docflow/app.py` and tests — normalized supplier-specific PO resolution throughout match, approval and UI comparison.
- QualityVision, Predictive Maintenance and Training Hub exporters now use the shared CSV helper; InventoryIQ's two generated CSV routes do likewise.
- Release notes, acceptance matrix, delivery report and `test_all.sh` were updated for the maintenance evidence.
- The pre-existing dependency/launcher/portal recovery diff was retained and verified rather than discarded.

InventoryIQ creates two additive governance tables on connection. Existing business tables and rows are not rewritten. No live application database, credential file or retained upload was opened by the test environments.

## Actual verification results

| Command | Result |
|---|---|
| `./test_all.sh` | PASS — 37/37 (preserved 32 plus 5 remediation tests) |
| `.venv/bin/python verify_live.py` | PASS — 12/12 clean-room stages |
| `tests/run_browser_acceptance.py` | PASS — 57/57, 0 issues |
| `tests/run_expansion_acceptance.py` | PASS — 16/16, 0 issues |
| `tests/run_checkpoint2_acceptance.py` | PASS — 22/22, 0 issues |
| `tests/run_suite_smoke_acceptance.py` | PASS — 30/30, 0 console/page errors |
| Python `compileall` and four Node `--check` scripts | PASS |
| `.venv/bin/python -m pip check` | PASS — no broken requirements |
| `tests/verify_package.py <archive>` | PASS — zero forbidden artifacts, all required contents, 3 executable launchers, 8 starts/logins, launchpad 8/8 |

Browser total: **125/125** real Chromium checks against real disposable backend services. The first 57-check run includes three extra focus checks beyond the preserved 54-check baseline.

## End-to-end and security evidence

- PO and GRN required independent review; invoice matching retained ordered/received/previously invoiced quantities.
- Maker self-approval and unauthorized reviewer stock movement were rejected with 403.
- Approved GRN moved BRG-10 from 80 to 130 once; concurrent and later retry returned the committed movement IDs.
- Production consumption was independently calculated as 470 × 0.1 = 47; stock moved from 130 to 83 once and retry did not change it.
- Approved requisition quantity 25 remained excluded from confirmed on-order, which stayed 0.
- Insufficient-stock consumption remained a failed reconciliation record and did not alter stock.
- Source fingerprints, correlation IDs and audit events linked committed receipt and consumption.
- Backup/restore plus restart retained stock 83, original evidence, closed corrective action and inbox IDs.
- All eight products authenticated in a separate-account Chromium run; suite switching and keyboard focus worked; no suite-smoke console/page errors occurred.

This is regression evidence, not an independent penetration test.

## Screenshot evidence (generated, excluded from archive)

- Original products: `acceptance-evidence/20261126T151917Z/`
- QualityVision and Knowledge: `checkpoint-evidence/20261126T151954Z/`
- Maintenance, Energy and Training: `checkpoint2-evidence/20261126T152019Z/`
- Eight-product launchpad/smoke: `final-evidence/20261126T152306Z/`

Evidence directories are intentionally excluded from the distributable because browser captures can become sensitive in real deployments.

## Data preservation

All QA used temporary copies, databases and credential paths. Twenty-two live database/credential artifacts were hashed at the beginning and after API/browser verification; the path-and-hash sets were identical. Hash values are intentionally omitted from this report.

No live database, credential or retained upload is tracked by Git or included in the archive.

## Clean package

The final archive is generated from the final Git tree with a single top-level directory. Automated inspection rejects databases, credentials, tokens, backups, keys, virtual environments, caches, node modules, Git metadata and logs. Adversarial checks confirmed that the compatible extractor rejects traversal, absolute paths, symbolic links and hard links before extraction. A clean extraction contains all required products/scripts/docs/assets, starts and authenticates all eight services using external disposable state, and reports launchpad health 8/8. The archive path and SHA-256 are supplied in `dist/` and in the final handoff response.

## Remaining defects and limitations

- Knowledge Assistant and Training Hub have evidence/resource downloads but no aggregate management-report export.
- The launchpad health endpoint is a local availability check, not production observability or readiness probing.
- Separate local identities create administration overhead; no SSO, MFA or centralized revocation exists.
- SQLite and synchronous HTTP are single-host pilot choices; no HA or durable asynchronous integration transport exists.
- Browser checks cover Chromium desktop/tablet viewports, not Safari/Firefox, screen readers or physical touch devices.
- Dependency consistency passed, but no external vulnerability/SBOM attestation or penetration test was performed.
- Analytics/model limitations are those stated in `RELEASE_GATE.md`; no production validation dataset was introduced.

## Release decisions

**GO for a supervised local pilot** when bound to localhost/isolated network, using synthetic/non-confidential data, separate named users, coordinated backups and human reconciliation.

**NO-GO for enterprise production** until the security, architecture, validation, operations, accessibility and recovery blockers in `RELEASE_GATE.md` are independently resolved and verified.
