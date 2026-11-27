# Final gap-closure matrix

Candidate date: 2026-11-27. Baseline: `8352ac8e43934aebd139e49438bde3e7fca63758`.

| Issue | Status | Evidence |
|---|---|---|
| DF-01 supplier/PO/GRN governance | VERIFIED EXISTING BEHAVIOR | DocFlow tests 8/8; 12-stage verifier; wrong supplier rejected before stock |
| DF-02 matching/exception evidence | VERIFIED EXISTING BEHAVIOR | Browser/API acceptance and document detail relationships |
| DF-03 invoice safeguards | VERIFIED EXISTING BEHAVIOR | Normalized duplicates, cumulative partial limits, maker-checker tests |
| IC-01 long-period chart readability | UNRESOLVED P2 | Functional but dense; pagination/zoom remains customer-UX work |
| IC-02 scoped export | VERIFIED EXISTING BEHAVIOR | Filtered row count and row OEE oracle passed |
| IC-03 analytics/provenance | VERIFIED EXISTING BEHAVIOR | 248-row synthetic numerical oracle passed |
| IC-04 corrective actions | VERIFIED EXISTING BEHAVIOR | Create/close/history/restart passed |
| INV-01 undefined stock crash | VERIFIED EXISTING BEHAVIOR | No crash in populated Chromium; response contract supplies balances |
| INV-02 cross-SKU reference | VERIFIED EXISTING BEHAVIOR | Uniqueness is per SKU; integrations use fingerprinted per-line references |
| INV-03/04 forecast/scenario clarity | VERIFIED EXISTING BEHAVIOR | Baseline, scenario and replenishment evidence are separated |
| INV-05 overlapping requisitions | FIXED AND VERIFIED | Separate drafts retained; response now carries overlap warning and IDs |
| INV-06 undefined awaiting-PO text | VERIFIED EXISTING BEHAVIOR | API always returns `approved_requisition_qty`; browser populated view passed |
| INV-INT-01/02 integrations | VERIFIED EXISTING BEHAVIOR | 12/12 verifier and 61/61 acceptance; exactly-once retries |
| QV-01 uncertainty/local evidence | FIXED AND VERIFIED | Registered localized heuristic, evidence mask, 20/20 synthetic split checks |
| QV-02 review error | FIXED AND VERIFIED | Human-readable validation handler; maker-checker review tests |
| QV-03 reviewer independence | VERIFIED EXISTING BEHAVIOR | Separate reviewer/RBAC test |
| QV-04/05 evidence usability | FIXED AND VERIFIED | Registration/changed-area/mask evidence shown; human review mandatory |
| KA-01 through KA-05 named retrieval | FIXED AND VERIFIED on named tests | Four operational questions pass with correct source and required clauses |
| KA-06 generalization | UNRESOLVED P1 | Frozen fresh holdout supported retrieval 1/3; unsupported refusal 3/3 |
| PM-01 sensor contract | FIXED AND VERIFIED | Canonical names plus unique aliases; alias import test |
| PM-02 range configuration | FIXED AND VERIFIED | Configured bounds are persisted, returned and enforced |
| PM-03 workflow | FIXED AND VERIFIED for synthetic scope | Acceptance covered import, alert, work order, persistence/export |
| PM-04 claims | VERIFIED EXISTING BEHAVIOR | API discloses anomaly-only; no failure/RUL claim |
| EI-01/02/04 UI selection/chart refinements | UNRESOLVED P2 | Backend is correct; focused tablet/large-series UX was not rerun |
| EI-03 numeric presentation | VERIFIED EXISTING BEHAVIOR | UI formats totals/cost to fixed precision |
| EI-05 incident grouping | FIXED AND VERIFIED | Contiguous alert rows receive incident ID and size; source events preserved |
| EI-06 traceability | FIXED AND VERIFIED | Alert API exposes meter, timestamp, observed value, demand, evidence and status |
| EI-07 action association | FIXED AND VERIFIED | Cross-meter alert/action association rejected |
| EI-08/09 persistence/export | VERIFIED EXISTING BEHAVIOR | Tests and realistic acceptance pass |

Overall classification: **LEVEL 1 — DEMO READY**. Knowledge Assistant's P1 holdout failure blocks a seven-product Level 2 claim.
