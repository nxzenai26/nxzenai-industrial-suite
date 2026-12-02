# Unified platform P1 release notes

Added a FastAPI single-origin gateway, server-side Google OIDC authorization-code flow, invitation registration, central sessions, explicit roles/product grants, restricted Super Admin bootstrap, auditable identity administration, signed internal principal assertions, product/action authorization and organization-bound service verification.

The standard launcher now starts six active services plus the gateway. Knowledge Assistant is preserved but disabled because its P1 analytical-quality gate remains unresolved. Training Hub is preserved but outside client scope. No business schema, historical approver identity, product database, credential record or evidence object was migrated.

Compatibility: legacy standalone authentication remains available only when `NXZENAI_GATEWAY_MODE` is not enabled, supporting existing isolated regression/integration harnesses. Gateway mode disables standalone login and requires a valid audience-bound assertion for protected endpoints. Google OAuth credentials are external configuration and are not included.
