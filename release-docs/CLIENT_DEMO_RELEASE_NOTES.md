# Client-demo stabilization release notes

## Resolved

- Corrected InventoryIQ gateway authorization for requisition decisions without relaxing other POST routes.
- Verified Reviewer and Manager decisions plus Operator, Viewer, self-approval and cross-organization denials.
- Added a detector-v2-compatible Maintenance fixture with normal baseline, persistent anomaly and recovery.
- Added isolated, interactive preparation for Super Admin, Operator, Reviewer and Viewer identities.
- Refreshed QualityVision browser assertions for current evidence behavior.
- Added stateful single-origin upload/download, evidence-integrity, action, export, CSRF and origin acceptance.
- Verified populated Energy charts, anomaly incident, action persistence and export.
- Retired unsafe direct-service demo seeding and removed active OAuth/eight-product guidance.

## Unchanged capability boundaries

No product calculation, anomaly threshold, maker-checker transaction, password architecture or branding was changed. Knowledge Assistant and Training Hub remain preserved but inactive. QualityVision remains a deterministic comparison heuristic; Maintenance remains statistical anomaly detection; Energy costs remain estimates.

## Compatibility

No database migration is required. Existing live product data, identities, credentials and audit records remain unchanged. `prepare_client_demo.py` deliberately refuses database paths inside the repository and refuses existing files.

## Verification

63/63 automated, 12/12 clean-room stages, 57/57 original Chromium, 92/92 unified visual Chromium, 32/32 stateful unified Chromium, 17/17 refreshed QualityVision, and 23/23 populated Maintenance/Energy checks passed. See `CLIENT_DEMO_GAP_CLOSURE_REPORT.md` and `CLIENT_DEMO_FINAL_FEATURE_MATRIX.csv`.

## Release classification

GO for a supervised local synthetic-data client demonstration. Not approved for enterprise production.
