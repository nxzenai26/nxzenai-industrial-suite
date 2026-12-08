# NxZenAI Industrial Suite — Pilot Readiness Upgrade Report

Date: 2026-12-07

Branch: `feature/unified-platform-p1`

Baseline: `ee09b56197f08c89c31b022fe1c5782a1f26d150`

## Release decision

**CONDITIONAL GO for narrowly scoped, organization-dedicated paid pilots.** The release is not approved for shared-database multi-tenancy, unsupervised industrial decisions, public deployment, or enterprise production. Customer-specific accuracy and analytical performance remain PENDING until the sealed validation requirements in `CUSTOMER_VALIDATION_REQUIREMENTS.md` are completed.

## Delivered

### Shared security and deployment

- Added organization-dedicated state layout for six separate product databases plus the platform identity database. No shared-database tenant model was introduced.
- Added mode-0700 state directories, mode-0600 JSON secrets validation, mandatory 32-byte gateway/integration keys in pilot mode, safe configuration validation and organization-bound startup.
- Added coordinated online SQLite backup with SHA-256 manifest, integrity checks and new-target-only restore. Restore refuses existing organization state and removes an incomplete target on failure.
- Existing signed gateway assertions, centralized RBAC, CSRF, maker-checker and direct-backend rejection remain authoritative.
- TLS approach: keep all services on loopback; terminate TLS at a customer-managed reverse proxy on the same controlled host; proxy only to `127.0.0.1:8100`; set `NXZENAI_ENV=production` or `NXZENAI_SECURE_COOKIE=1`; manage certificates outside the repository; add HSTS at the proxy after certificate verification. TLS certificates and production proxy operation remain customer/deployment responsibilities.

Pilot startup configuration:

```bash
chmod 600 /secure/path/nxzenai-secrets.json
export NXZENAI_PILOT_STATE_ROOT=/absolute/secure/state
export NXZENAI_SERVICE_ORG=customer-slug
export NXZENAI_SECRETS_FILE=/secure/path/nxzenai-secrets.json
export NXZENAI_ENV=production   # only behind verified HTTPS termination
./start_all.sh
```

Backup and new-target restore:

```bash
.venv/bin/python -m shared.pilot_deployment backup --state-root /absolute/secure/state --organization customer-slug --destination /absolute/backup/customer-slug-YYYYMMDD
.venv/bin/python -m shared.pilot_deployment restore --backup /absolute/backup/customer-slug-YYYYMMDD --target-root /absolute/restore-test
```

### Product upgrades

- **DocFlow:** configurable JSON extraction patterns; structured tax, freight, discount and miscellaneous-charge reconciliation; extraction method/confidence provenance; Tesseract TSV confidence gate; retained original/hash behavior unchanged; read-only critical-field benchmark harness. OCR execution is PENDING because Tesseract is not installed in the verification environment.
- **Industrial Copilot:** no business-code change. Authentication, KPI, source provenance, export and InventoryIQ integration compatibility tests remained green.
- **InventoryIQ:** governed material/supplier master import; idempotent confirmed-PO lines; confirmed-on-order calculation; optional strict PO requirement; PO/GRN quantity and supplier reconciliation; chronological forecast-versus-naive evaluation export. Approved requisitions remain excluded from confirmed stock/on-order.
- **QualityVision:** versioned capture profiles; brightness/contrast validation; configurable difference/alignment thresholds; retained originals/masks and mandatory human review; reviewed-inspection QMS v1 export contract; labeled holdout evaluator. No classifier claim was added.
- **Predictive Maintenance:** optional operating-mode/load context; context-aware seasonal baseline while preserving detector-v2 legacy behavior; exact-file idempotent ingestion; CMMS work-order v1 export contract; event precision/recall/false-alert evaluator. No failure prediction or RUL claim was added.
- **Energy Intelligence:** configurable time-of-use schedules, demand charge, tax and fixed adjustment; source-file provenance and optional operating mode; configurable anomaly multiplier; billing estimate separated from invoiced charges; meter-adapter v1 contract and independent reconciliation harness. No savings claim was added.

## Verification evidence

| Gate | Result |
|---|---:|
| Complete automated suite | **71/71 PASS** |
| Shared organization/backup focused tests | **2/2 PASS** |
| DocFlow focused suite | **9/9 PASS** |
| Industrial Copilot compatibility | **6/6 PASS** |
| InventoryIQ focused suite | **9/9 PASS** |
| QualityVision focused suite | **4/4 PASS** |
| Predictive Maintenance focused suite | **5/5 PASS** |
| Energy Intelligence focused suite | **4/4 PASS** |
| Gateway/platform suite within full run | **26/26 PASS** |
| Clean-room connected workflow | **12/12 PASS** |
| Unified Chromium visual/responsive | **92/92 PASS**, zero reported errors |
| Stateful single-origin Chromium | **32/32 PASS** |
| Dependency consistency | `pip check` PASS |
| Python and shell syntax | PASS |
| Protected data comparison | **23/23 byte-identical** |

The first two sandboxed clean-room attempts could not bind localhost sockets (`operation not permitted`). They performed no business stages. The same verifier passed 12/12 when permitted to bind its disposable loopback ports; this was an execution-environment restriction, not an application failure.

## Data preservation and migrations

All tests used temporary databases and credentials. Pre/post SHA-256 comparison confirmed every existing product database, platform database, local credential file and retained recovery backup was unchanged (23/23). Schema additions are backward-compatible `CREATE TABLE`/`ALTER TABLE` operations performed only when an upgraded service opens its configured database. A coordinated backup is mandatory before upgrading a customer pilot.

## Security limitations

- Dedicated database/service sets are required per customer organization; business tables are not row-level multi-tenant.
- TLS termination, certificate lifecycle, MFA/enterprise IdP, centralized secret rotation, external penetration testing, SBOM attestation, HA, production monitoring/on-call and certified RPO/RTO remain outside this release.
- Integration contracts use a configured shared secret over loopback/private deployment boundaries; mTLS and customer-system adapters remain future work.
- SQLite remains single-host storage. Do not place databases on unsupported shared network filesystems.

## Product decisions

| Product | Decision | Approved paid-pilot scope |
|---|---|---|
| DocFlow | CONDITIONAL GO | Agreed digital templates and human-reviewed procurement reconciliation; scanned OCR only after the customer OCR gate passes |
| Industrial Copilot | GO within shared deployment conditions | Deterministic KPI/OEE/downtime analysis, provenance, actions and export |
| InventoryIQ | CONDITIONAL GO | Governed ledger, confirmed PO/GRN receipts and advisory replenishment; forecasting remains customer-validation pending |
| QualityVision | CONDITIONAL GO | Controlled reference comparison with mandatory human disposition; no automated defect-classifier authority |
| Predictive Maintenance | CONDITIONAL GO | Advisory contextual anomaly monitoring with human maintenance decisions; no failure/RUL prediction |
| Energy Intelligence | CONDITIONAL GO | Meter reconciliation and estimated tariff analysis; no invoice settlement or savings guarantee |

Knowledge Assistant and Training Hub remain inactive in the standard runtime.

## Changed source surface

`shared/pilot_deployment.py`, `start_all.sh`, `test_all.sh`, `portal.py`, five modified product backends and tests (DocFlow, InventoryIQ, QualityVision, Predictive Maintenance, Energy Intelligence), four read-only evaluation utilities, and focused platform deployment tests. Industrial Copilot source was not changed.
