# NxZenAI client-demo gap-closure report

Date: 2026-12-03

Branch: `feature/unified-platform-p1`

Baseline: `9843e42bd8c735afe8b7d378e43dbe0af5a8e441`

## Decision

**GO for a supervised, isolated, synthetic six-product demonstration.** This is not an enterprise-production decision.

The two P1 blockers are closed. InventoryIQ now maps `/api/requisitions/{id}/decision` to the explicit `inventory.requisitions.approve` permission. Reviewer and Manager approvals passed through the gateway; Operator, Viewer, self-approval and cross-organization attempts were rejected. InventoryIQ's backend transaction, maker-checker and audit behavior were unchanged.

The Predictive Maintenance sample now contains 28 normal same-hour seasonal observations, three persistent critical observations and recovery. Detector `seasonal-persistent-z/2.0` produced exactly one alert. No threshold or detector code changed.

## Changes

- `portal.py`: explicit Inventory requisition-decision permission and same-origin validation derived from the actual gateway host (needed for isolated non-8100 test ports).
- `prepare_client_demo.py`: new-database-only, interactive, role-separated demo identity preparation through existing bootstrap/invitation/registration flows.
- `synthetic-demo/predictive-maintenance-readings.csv` and `predictive-maintenance-expected.json`: versioned synthetic detector-v2 evidence.
- `tests/test_portal.py` and `predictive-maintenance/tests/test_app.py`: permission, identity initializer, fixture/event and recovery tests.
- `tests/live_client_demo_stateful.mjs` and `tests/run_unified_live.sh`: real single-origin stateful acceptance with isolated identities/databases.
- `tests/live_expansion_acceptance.mjs`: current behavior/evidence assertions instead of the obsolete QualityVision model label.
- `tests/run_checkpoint2_acceptance.py` and `live_checkpoint2_acceptance.mjs`: detector-v2 fixture, recovery and current export evidence.
- Active guides and retired seed entry points: removed OAuth, direct-login and eight-active-product instructions.

No application database schema or business-data migration is required.

## Verification evidence

| Gate | Result |
|---|---:|
| Automated suite | 63/63 PASS |
| Clean-room connected workflow | 12/12 PASS |
| Original DocFlow/Copilot/Inventory Chromium | 57/57 PASS |
| Unified visual/responsive Chromium | 92/92 PASS; zero recorded console/page errors |
| New stateful unified Chromium | 32/32 PASS |
| Refreshed QualityVision legacy Chromium | 17/17 PASS |
| Populated Maintenance/Energy legacy Chromium | 23/23 PASS |
| Direct-backend bypass | 6/6 rejected in unified runner |
| Python/JavaScript/shell syntax | PASS |
| Dependency consistency | `pip check` PASS |
| Clean-room restart/backup restoration | PASS in stage 12 |

Evidence locations include `acceptance-evidence/20261202T232831Z`, `checkpoint-evidence/20261202T171049Z`, `checkpoint2-evidence/20261202T171101Z`, and the final unified isolated root printed by the runner (`/var/folders/z4/ktst2qr11n934r4gl_ftb0dr0000gn/T/tmp.5K0N7bTSDj`).

## Data integrity

Before stabilization, 23 protected databases/credential artifacts were hashed and 15 SQLite-consistent backups were created under `/private/tmp/nxzenai-stabilization-20261202.RuX0Jc`. All backups passed `PRAGMA integrity_check`. The first post-verification comparison was 23/23 byte-identical. At the final release check, 22/23 remained byte-identical: the already-running live gateway recorded one successful login for the existing Super Admin, adding one server-side session and one `login.succeeded` audit event to `platform.db`. User count, grants, organizations, invitations and every product database remained unchanged. The event was preserved, not removed. The final online backup passed integrity checks. The DocFlow consistent backup was identical before/after (`740a44733198e30e718ad9d646c17bcb4cfe3f22b5ab707631c4857696d9165f`).

The earlier audit's historical DocFlow raw-file transition from `fb8f…` to `8d07…` cannot be retrospectively attributed from a hash-only baseline. It occurred before this stabilization snapshot while the live process held the database. Logical counts and timestamps showed no business/audit delta. No restore, checkpoint, test seed or product-data write was performed against live data during stabilization; the final identity-store delta is the attributable live login described above.

## Closure matrix summary

The final matrix retains all 134 original rows: **121 PASS, 9 PARTIAL, 4 NOT TESTED, 0 FAIL**. Remaining PARTIAL/NOT TESTED items are honest scope or environment limits, not broken required demo workflows: manual invitation delivery, limited admin-audit browser depth, dedicated-deployment tenant boundary, first-install dependency availability, scanned OCR, live databases deliberately not seeded, customer forecast validation, conversational Copilot absence, and validated defect classification absence.

## Product decisions

- DocFlow: GO using disposable sample uploads; scanned OCR remains NOT TESTED.
- Industrial Copilot: GO for deterministic analytics; no conversational AI claim.
- InventoryIQ: GO; central Reviewer/Manager approval and denial cases verified.
- QualityVision: GO with heuristic/human-review disclosure; no defect-classifier claim.
- Predictive Maintenance: GO with detector-v2 fixture; no failure/RUL claim.
- Energy Intelligence: GO for estimated-cost/anomaly workflow; no savings claim.

Knowledge Assistant and Training Hub remain inactive in the standard runtime.
