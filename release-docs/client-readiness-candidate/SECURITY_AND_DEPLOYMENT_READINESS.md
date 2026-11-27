# Security and deployment readiness

## Verified local controls

- Server-side session authentication and per-route RBAC.
- Maker-checker separation for procurement, requisitions and inspection review.
- Localhost-only launch defaults, origin controls, upload type/size validation and neutralized CSV exports.
- Integration shared credential, source fingerprints, correlation IDs, durable inbox state and exactly-once replay.
- Append-only stock movements, audited reversals and transaction boundaries.
- Credentials and databases excluded by Git and package rules.

## Level 2/3 blockers

- No organization/tenant data model or row-level site isolation.
- No enterprise IdP/SSO, MFA, centralized lifecycle/provisioning or privileged-access workflow.
- Shared inter-service secret is not a production workload identity or mTLS design.
- SQLite/local processes have no HA, clustered concurrency, managed key store or online migration system.
- No verified SIEM integration, metrics/alerts, capacity/load/soak, penetration test, SBOM/signing policy, vulnerability SLA or disaster-recovery exercise on target infrastructure.
- Knowledge retrieval failed the fresh supported-question holdout; it cannot be used as safety advice.

Decision: suitable for an isolated synthetic demonstration only. Do not expose publicly or load confidential customer data.
