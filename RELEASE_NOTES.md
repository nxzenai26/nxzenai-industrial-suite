# NxZenAI Industrial Suite — Final Local Pilot Release

## Verified additions

- Unified navy navigation and light workspace treatment across the three applications, with desktop/tablet breakpoints and visible keyboard focus.
- Accessible modal confirmations replace browser prompts for DocFlow decisions, inventory movements and requisition decisions.
- Frontend controls reflect the authenticated role; backend authorization remains authoritative.
- DocFlow evidence view links the retained original and displays its SHA-256 fingerprint.
- Copilot exposes explicit batch/line/shift selection, filter-aware exports, source provenance and persistent action history.
- InventoryIQ exposes movement actors, replenishment inputs, approved-requisition exclusions and committed/failed integration reconciliation records.
- Concurrent receipt imports, committed retries, failed retries and exact stock balances are verified in disposable databases.
- All three databases were backed up with SQLite's backup API and restored into a second disposable suite before persistence checks.

## Verification

- Regression: 17/17 tests passed.
- Clean-room workflow: 12/12 stages passed.
- Static Python and JavaScript checks: passed.
- Database backup/restore and application restart: passed.
- Live browser workflow: not tested because Playwright/Selenium was unavailable. The executable script is `tests/live_browser_acceptance.mjs`.

## Scope

This is a supervised local industrial pilot using isolated or synthetic data. It is not approved for public exposure, confidential production data, enterprise deployment, or autonomous purchasing/payment.
