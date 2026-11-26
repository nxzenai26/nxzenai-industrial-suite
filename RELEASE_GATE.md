# Release gate — NxZenAI Industrial Suite

## Decisions

**Supervised local pilot: GO**, with the controls below.
**Enterprise/public production: NO-GO.**

## Evidence supporting local pilot

- 37/37 automated API/launchpad tests passed; the preserved 32-test baseline plus five remediation regressions remain green.
- 12/12 clean-room business/integration stages passed, including backup/restore and restart persistence.
- 125/125 live Chromium checks passed across four suites with desktop/tablet screenshots and zero reported issues; the suite-wide smoke run recorded zero console/page errors.
- Maker-checker, negative authorization, invalid input, source fingerprint, idempotent retry, concurrent receipt import and failed-integration visibility were exercised.
- Clean extraction starts and authenticates all eight products using disposable state; archive exclusions are inspected automatically.
- Python/JavaScript syntax and installed Python dependency consistency passed.

## Mandatory pilot controls

- Bind to localhost or an approved isolated network and use synthetic/non-confidential data.
- Use separate named accounts and preserve maker-checker separation; do not share admin credentials.
- Store integration keys and credentials outside source control and logs.
- Back up product databases as one coordinated recovery set before upgrades.
- Reconcile every failed integration in InventoryIQ; never edit ledger/inbox rows directly.
- Keep qualified humans authoritative for procurement, quality, maintenance, energy and competency decisions.

## Enterprise release blockers

- No centralized SSO/MFA, tenant isolation, managed secrets rotation, TLS termination or mTLS service identity.
- SQLite/single-host deployment has no HA, managed migration discipline, distributed transaction or durable event transport/backoff.
- No independent penetration test, threat-model signoff, SBOM/vulnerability attestation, load/soak benchmark or production observability/on-call evidence.
- No certified backup RPO/RTO, multi-site disaster recovery, deployment rollback exercise, retention/legal-hold policy or customer SLA.
- No representative OCR accuracy study, validated supplier/tax corpus, certified MES/ERP/QMS/CMMS/EMS adapters or production data-quality program.
- No validated computer-vision defect model, failure/RUL model, measured energy-savings study or external Studio integration.
- Full WCAG conformance, screen-reader testing and physical touch-device certification remain unverified.

These blockers remain outside this targeted maintenance release and require separately planned engineering and independent validation.
