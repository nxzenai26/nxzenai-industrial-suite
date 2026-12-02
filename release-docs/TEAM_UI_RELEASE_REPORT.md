# Team Access and unified UI release report

## Scope

This maintenance candidate adds centralized Team Access and a shared six-product workspace presentation without changing product business calculations, ledgers, approval rules or integrations.

## Source changes

- `portal.py`: canonical Team Access routes and UI, scoped admin APIs, invitation revocation, browser-safe errors, shared responsive product utility bar and enhanced portal design tokens.
- `platform_security.py`: additive invitation revocation field/indexes, revoked-token enforcement and attributable invitation audit actors.
- `tests/test_portal.py`: Team Access, organization scope, peer-admin protection and active-session grant revocation tests.
- `tests/live_unified_gateway.mjs`: real Team Access workflow, six product navigation, responsive screenshots, shared navigation and overflow checks.
- `tests/run_unified_live.sh`: collision-safe isolated port block.
- Documentation and package manifest updates.

## Verification summary

- Complete automated suite: 59/59 PASS.
- Focused platform authentication/RBAC suite: 18/18 PASS (plus two shared CSV-neutralization tests in the 20-test suite-launchpad group).
- Clean-room integration workflow: 12/12 PASS.
- Unified six-product Chromium: 66/66 PASS across desktop/tablet, including the live invitation/revocation workflow, refresh persistence, suite navigation and overflow checks.
- Original DocFlow/Copilot/Inventory browser workflows: 57/57 PASS.
- Direct backend bypass: 6/6 rejected.
- Python/JavaScript syntax and dependency checks: PASS.

No generated credential, invitation token, database or browser evidence is committed or packaged. Final screenshots are stored at `/Users/mbhargav/Downloads/NxZenAI_Team_UI_Evidence_20261202`.

The protected checksum comparison is 22/23 byte-identical. `platform.db` received one append-only `login.failed` audit event and one non-blocking rate-limit row when the first browser attempt encountered a pre-existing process on port 8100. The process was not killed. Comparison against the verified pre-run backup proves organizations, users, product grants, invitations and sessions have zero row differences; all product databases and credential files remain byte-identical. The audit evidence was preserved rather than erased. Subsequent browser runs use an isolated configurable port block.

## Known limitations

- Product databases are organization-dedicated, not row-level multi-tenant.
- Invitation delivery is manual and out of band; no email verification service is configured.
- MFA, enterprise IdP federation, production TLS termination and external penetration testing are absent.
- Product-local navigation remains tailored to each workflow beneath the common suite utility bar.
- Knowledge Assistant and Training Hub remain preserved but inactive.

The definitive commit, archive and checksum are recorded in the final delivery response because a Git commit cannot embed its own object ID.
