# Team Access and centralized RBAC test report

Verification target: `feature/unified-platform-p1` Team Access candidate, 2026-12-02.

## Implemented workflow

`/admin/team` is the canonical administration page. `/team/` redirects authenticated Super Administrators and Organization Administrators to it; other authenticated users receive a private My Access view, and unauthenticated browsers are sent to sign-in. `/admin/` remains compatible and redirects to the canonical page.

The page uses the existing `PlatformStore`, role registry, product grants, sessions and audit table. It does not introduce product-local role stores. It provides scoped members, secure invitation creation and revocation, role/permission disclosure, product access editing, account suspension, session revocation, organizations and read-only audit history.

## Security results

| Requirement | Result | Evidence |
|---|---|---|
| Super Admin Team Access | PASS | API and real Chromium |
| Organization Admin scope | PASS | focused cross-organization tests |
| Viewer/Operator cannot administer | PASS | 403 API/UI checks and role requirements |
| Invitation expiry/single use/revocation | PASS | focused tests plus Chromium issue/revoke workflow |
| Product grant and immediate revocation | PASS | active-session test; session grants reloaded per request |
| Session revocation | PASS | focused test and existing session suite |
| Maker-checker unchanged | PASS | product regressions and 12-stage integration verifier |
| Browser-safe `/team/` behavior | PASS | no Unknown module response; redirect/My Access behavior tested |
| Human-readable browser errors | PASS | gateway HTML exception handling; APIs retain structured JSON |
| Cross-organization rejection | PASS | invite, user management and invitation revocation tests |
| Peer-admin protection | PASS | Organization Admin cannot edit or revoke a peer administrator |
| Audit evidence | PASS | invitation, revocation, access and session events displayed read-only |

Invitation tokens appear only in the authorized creation response. The database stores their SHA-256 hashes; overview/audit APIs do not return tokens or token hashes. No email delivery service is configured, so the one-time link must be delivered out of band through an authenticated channel.

Organization scope is an administration boundary, not proof of safe shared-database tenancy. Each customer organization still requires its own product service/database deployment under `NXZENAI_SERVICE_ORG`.

Final executed counts and archive verification are recorded in `TEAM_UI_RELEASE_REPORT.md`.
