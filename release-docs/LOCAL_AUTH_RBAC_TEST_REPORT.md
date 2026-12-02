# Local authentication and RBAC verification

Verification date: 2026-11-30. All write-capable checks used disposable databases and credentials.

| Control | Result | Evidence |
|---|---|---|
| One-time reserved Super Admin bootstrap | PASS | `tests/test_portal.py`; second bootstrap rejected |
| Valid email/password login | PASS | unit/API tests, real Chromium login, clean-package HTTP login |
| Invalid password / generic response | PASS | focused API test |
| Registration without valid invitation | PASS | wrong, expired and reused tokens rejected |
| Invitation registration | PASS | email-bound, expiring, single-use token test |
| Password hashing | PASS | scrypt scheme, unique salts and verification tests |
| Login rate limiting | PASS | five-failure persistent limiter test |
| Session expiration, logout and revocation | PASS | focused API tests |
| CSRF enforcement | PASS | missing/invalid token rejected |
| Suspended account | PASS | login and existing sessions rejected |
| Viewer write rejection | PASS | gateway permission test |
| Operator maker-checker separation | PASS | product regression and 12-stage verifier |
| Cross-organization administration rejection | PASS | focused API test |
| Forged assertion rejection | PASS | tamper, audience and expiry tests |
| Direct backend bypass rejection | PASS | all six backends returned 401 in live and package checks |
| Historical OAuth session invalidation | PASS | auth-epoch migration/session test |

Executed results:

- Focused local authentication tests: 14/14 PASS.
- Complete automated suite: 55/55 PASS (DocFlow 8, Copilot 6, InventoryIQ 8, QualityVision 3, Knowledge Assistant 6, Predictive Maintenance 3, Energy 3, Training Hub 2, suite platform 16).
- Clean-room integration verifier: 12/12 stages PASS, including maker-checker, exactly-once receipt/consumption, failed-event visibility, restart persistence and backup/restore.
- Real Chromium unified gateway: 36/36 checks PASS across desktop and tablet, with local form login, six single-origin routes, administration, disabled products and no unexpected page/console errors.

This evidence supports a supervised localhost client demo. It does not establish enterprise production security or multi-tenant row isolation; this release uses organization-dedicated product data stores.
