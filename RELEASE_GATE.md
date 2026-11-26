# Release Gate — NxZenAI Industrial Suite

## Verdict

**GO for a supervised local pilot with synthetic/non-confidential data.**  
**NO-GO for enterprise or public production deployment.**

## Passed evidence

- 17/17 regression tests and 12/12 clean-room workflow stages.
- RBAC and maker-checker enforcement for document and requisition approvals.
- Original document and production-source fingerprints retained.
- Exactly-once receipt and consumption posting under committed retries.
- Concurrent duplicate receipt import produced one stock posting.
- Failed imports remain visible with source and correlation identifiers.
- SQLite backup API restoration into a new disposable suite preserved documents, stock, actions and integration history.
- Real Chromium/Playwright acceptance completed 54/54 checks across desktop and tablet layouts.
- Static Python/JavaScript validation and secret-free archive inspection.

## Required pilot controls

- Bind services to localhost or an approved isolated network only.
- Use non-confidential data and separate named users.
- Keep integration keys and generated credentials outside source control and logs.
- Back up all three databases as one recovery set before upgrades.
- Reconcile every failed integration through the application; never edit ledgers or inbox records directly.
- Assign an operator to monitor stock balances and maker-checker decisions during the pilot.

## Open release blockers for enterprise deployment

- No centralized SSO, MFA, tenant isolation, managed secret rotation or mTLS.
- No distributed transaction across the separate SQLite services.
- No durable asynchronous transport/backoff for source outages before inbox creation.
- No penetration test, dependency/SBOM assessment, production load benchmark or operational monitoring stack.
- No representative OCR accuracy study or validated MES/ERP adapters.
- Full WCAG conformance, screen-reader coverage and touch-device interaction testing have not been executed.
- No certified retention, disaster-recovery RPO/RTO, deployment rollback or customer SLA evidence.
