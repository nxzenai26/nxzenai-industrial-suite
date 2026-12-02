# Unified Platform P1 report

## Executive result

The six-product local integration is implemented and verified behind one origin. Central sessions, invitations, roles, grants, CSRF controls, signed service identities, direct-backend rejection, one-time verified Super Admin bootstrap, Knowledge Assistant isolation and responsive dashboard routing are operational in disposable tests. A real Google callback was not possible without customer OAuth credentials. Row-level multi-tenant business isolation is not present; this candidate enforces one organization per dedicated service/database set.

## Architecture and changes

`portal.py` is now the identity gateway and reverse proxy. `platform_security.py` owns the platform SQLite schema, permission registry, sessions, invitations, bootstrap and Google OIDC validation. `shared/gateway_identity.py` signs and validates 60-second HMAC assertions. Six product security middlewares accept these only in gateway mode while preserving all existing role and maker-checker logic. `start_all.sh` starts only ports 8100, 8101–8104, 8106 and 8107.

Changed source: `portal.py`, `platform_security.py`, `shared/gateway_identity.py`, `shared/auth.py`, the DocFlow/Copilot/InventoryIQ security adapters, `start_all.sh`, README, portal tests and unified live-browser harnesses. Added the six requested release documents.

## Checkpoints

- Checkpoint 1: PASS for local protocol/RBAC controls; live Google provider is BLOCKED BY CONFIGURATION. Invitation binding, duplicate prevention, session revocation, CSRF, Viewer negative cases, organization-admin scope and one-time Super Admin provisioning have automated evidence.
- Checkpoint 2: PASS for single-origin six-product routing, refresh, assets/APIs, central session, direct API rejection and module isolation. Upload/export business behavior remains covered by unchanged product tests and the 12-stage verifier. Knowledge Assistant and Training Hub are not launched.
- Checkpoint 3: PASS for unified dashboard, role-aware six-card navigation, admin evidence screen, desktop/tablet routing and accessibility basics. This is targeted unification, not a complete redesign of six legacy UIs.

## Verification and preservation

The pre-change baseline was 44/44. The changed suite passes 55/55 tests, the clean-room workflow passes 12/12, and real Chromium passes 34/34 gateway and administration checks with no unexpected console/page errors. All six health endpoints passed in disposable processes and unauthenticated direct protected APIs returned 401. The protected-artifact SHA-256 manifest is compared again at release time; no live database or credential was used by tests.

## Limitations and decision

Live Google login, consent-screen behavior and provider key rotation are NOT TESTED until credentials are configured. The admin UI exposes safe overview/invitation API evidence but does not yet offer every lifecycle action as a polished form. Product business rows have no tenant column; use dedicated organization deployments. WebSockets were not found in the six products and therefore were not exercised. No enterprise HA, MFA policy enforcement, SIEM integration, external penetration test or certified disaster recovery is claimed.

**CONDITIONAL PASS — LOCAL INTEGRATION COMPLETE, EXTERNAL CONFIGURATION PENDING**

Commit, archive and checksum are filled into the final execution report after verification and packaging.
