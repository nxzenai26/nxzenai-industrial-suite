# Final release acceptance matrix

Date: 2026-11-26. PASS means the behavior was executed against a disposable database and, where stated, a real Chromium session. Code presence alone is not PASS.

## Maintenance remediation matrix

| Criterion | Status | Evidence / limitation |
|---|---|---|
| Energy duplicate timestamps | PASS | Existing and within-upload duplicates return 409 without partial writes |
| Energy unsafe cumulative backfill | PASS | Out-of-order row rejected with explicit 409; meter detail and summaries unchanged |
| Energy reset/missing/total/demand/cost | PASS | Independent test expectations: 100 kWh, INR 850, 25 kW peak, one missing interval; reset delta excluded |
| Copilot row-level OEE | PASS | Two source rows exported 81.0% and 40.0%; separately named aggregate value was consistent across filtered rows |
| CSV formula neutralization | PASS | Shared tests cover `= + - @`, whitespace, CR/LF, BOM, NUL bypasses and numeric preservation; all generated CSV routes use the helper |
| Inventory governed receipt supplier | PASS | Mismatch failed before stock; approved fingerprint/material exception permitted one posting; retry returned prior result |
| DocFlow ambiguous PO number | PASS | Same PO number for two suppliers resolved to the normalized supplier-specific PO in match and comparison |
| Concurrency/retry/persistence | PASS | 12/12 clean-room stages: concurrent GRN import exactly once, retry replay, backup/restore and restart persistence |
| Live data and credentials preserved | PASS | 22 artifacts compared before/after; hashes identical and withheld |

## Product matrix

| Product | Backend | UI workflow | Auth/permissions | Calculations | Persistence | Errors/invalid input | Auditability | Export/report | Browser | Responsive |
|---|---|---|---|---|---|---|---|---|---|---|
| DocFlow | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| Industrial Copilot | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| InventoryIQ | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| QualityVision | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| Knowledge Assistant | PASS | PASS | PASS | PASS | PASS | PASS | PASS | NOT TESTED | PASS | PASS |
| Predictive Maintenance | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| Energy Intelligence | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| Industrial Training Hub | PASS | PASS | PASS | PASS | PASS | PASS | PASS | NOT TESTED | PASS | PASS |

Knowledge evidence download/query history and Training dataset download/progress views work, but no aggregate CSV/PDF management-report export exists; export/reporting is therefore not converted into PASS.

## Suite matrix

| Criterion | Status | Evidence / limitation |
|---|---|---|
| Installation and clean startup | PASS | Release archive extracted; eight services plus launchpad started with disposable state |
| All-eight authentication | PASS | Clean-package verifier and Chromium smoke authenticated each independent admin |
| Unified launch/navigation | PASS | Live health 8/8, eight links, suite-home links, desktop/tablet launchpad |
| Cross-product integrity | PASS | 12/12 verifier: GRN eligibility/fingerprint and production consumption |
| Security regression | PASS | Server RBAC, maker-checker and negative API/browser cases passed; not a penetration test |
| Idempotency and retries | PASS | Concurrent receipt posted once; receipt/consumption retries returned prior result |
| Failed integration visibility | PASS | Failed insufficient-stock attempt remained traceable and did not alter stock |
| Backup and restoration | PASS | SQLite backup API restore preserved stock, source evidence, action and inbox IDs |
| Restart persistence | PASS | Restored/restarted suite retained 83 BRG-10, closed action and integration records |
| Dependency consistency | PASS | `pip check` reported no broken installed requirements |
| Python/JavaScript syntax | PASS | `compileall`, four `node --check` scripts passed |
| Live browser acceptance | PASS | 125/125 checks rerun across four suites; actual disposable backend services and Chromium |
| Desktop/tablet layout | PASS | 16 product screenshots plus two launchpad screenshots; no blocking overflow reported |
| Basic keyboard/accessibility | PASS | Visible names/labels, focus entry and application switching verified; not WCAG certification |
| Browser console | PASS | Suite-wide authenticated smoke recorded zero console/page errors |
| Documentation | PASS | README, demo, contracts, release notes/gate/matrix and delivery report included |
| Reproducible demonstration | PASS | Fictional identifiers/data, deterministic image generator and guided handoffs included |
| Package exclusions/integrity | PASS | Forbidden-artifact/required-content scan, unsafe-path/link rejection and SHA-256 checksum |
| Full WCAG/screen-reader/physical device | NOT TESTED | Requires specialist/manual certification |
| Penetration/load/soak testing | NOT TESTED | No independent security or performance campaign performed |
| Enterprise production readiness | FAIL | Material blockers in `RELEASE_GATE.md` remain |

## Capability boundaries

- QualityVision PASS covers the deterministic reference heuristic and human review, not validated defect classification.
- Knowledge PASS covers lexical retrieval/extractive evidence, not LLM or semantic search.
- Predictive Maintenance PASS covers statistical anomaly detection, not failure prediction or RUL.
- Energy PASS covers estimated cost and evidence-backed observations, not billed charges or verified savings.
- Training PASS covers local progress/review, not Studio SSO or synchronization.
