# NxZenAI Industrial Suite — maintenance release notes

Date: 2026-11-26

## Critical delivery remediation

- Energy imports are append-only once a meter has readings. Duplicate timestamps and unsafe out-of-order/backfill rows return HTTP 409 before any row is written; missing-interval counts, cumulative deltas, derived average demand and estimated cost are calculated from the chronological append boundary.
- Industrial Copilot CSV reports now label and calculate row-specific OEE separately from aggregate OEE. Filters are applied before either calculation.
- Every suite-generated CSV uses `shared/csv_security.py` to neutralize formula-triggering text, including leading whitespace, control and format-character bypasses, while leaving numeric values numeric. Knowledge Assistant has no CSV exporter; its evidence downloads are original files, not generated spreadsheets.
- InventoryIQ verifies the normalized DocFlow receipt supplier against the material's primary supplier or an explicitly governed alternate mapping before stock posting. A reviewer/admin may record an auditable, source-fingerprint-bound exception for a specific receipt and material. Failed mismatches remain visible and retryable without stock movement.
- DocFlow resolves same-number purchase orders by normalized PO identity and normalized supplier at matching, approval and comparison time.

## Database migration implications

InventoryIQ adds two append-only governance tables on first application connection: `supplier_material_mappings` and `receipt_supplier_exceptions`. Existing SKU, movement, requisition, integration and audit rows are not rewritten. No other product schema changes are introduced. Back up the coordinated suite database set before deploying, and validate the upgrade against a copy first. Existing energy readings are unchanged; historical backfills must be loaded into a new meter or handled through a separately reviewed data migration because the API now rejects them.

## Verification for this maintenance release

- Automated tests: 37/37 (the preserved 32-test baseline plus five targeted regression tests).
- Clean-room integration: 12/12 stages, including concurrent receipt retry and restart/backup restore.
- Real Chromium: 125/125 checks across the four established browser runners; zero reported issues and zero suite-smoke console/page errors.
- Live-state integrity: 22 database/credential artifacts hashed before and after verification; all hashes were identical (values intentionally omitted).

## Delivered

- Eight independently runnable products plus a responsive launchpad on ports 8100–8108.
- Launchpad service-health status, clear application switching, synthetic-demo label and separate-authentication disclosure.
- A consistent dark-navy/light-workspace product language retained across desktop and tablet layouts.
- Reproducible fictional company scenario and deterministic maintenance, energy, SOP, image and training evidence assets.
- A guided journey that distinguishes the two real HTTP integrations from five independent contextual examples.
- Package inspection and clean-start verifier for all eight extracted services and the launchpad.
- Final API, clean-room integration, Chromium, syntax and dependency verification.

## Confirmed defects fixed in this checkpoint

- The optional demo loader contained and displayed a fixed reviewer password. It now requires a silent password and never prints it.
- The launchpad had hard-coded links without health/error state or an accurate authentication disclosure. It now reports bounded read-only health and explicit account boundaries.
- Browser acceptance did not independently cover launchpad health, all-eight authentication, suite switching, console errors and keyboard focus in one run. A disposable Chromium smoke suite now does.
- Release documentation and matrices described only the original three-product release. They now cover all eight products and the final package.

No product analytics were relabeled as AI beyond their verified implementation.

## Compatibility and scope

Existing business rows, credential files, uploaded records and prior commits were not altered by QA. The additive InventoryIQ governance-table migration described above runs only when the updated application opens a database. The release remains local-pilot software; see `RELEASE_GATE.md` for production blockers.
