# Local authentication implementation report

## Outcome

Secure local authentication replaces Google OAuth in the active six-product unified gateway. The gateway starts fully offline and provides one login at `http://localhost:8100`; all six products continue to use centralized permissions and signed, short-lived internal identity assertions. Knowledge Assistant and Training Hub remain out of the standard runtime.

## Implementation

- `platform_security.py`: additive local-auth schema migration, scrypt password handling, invitation activation, one-time bootstrap, persistent login throttling, account suspension, session authentication epochs and audit events.
- `portal.py`: branded local login, invitation registration and bootstrap flows; OAuth endpoints retired with HTTP 410; existing gateway, administration, CSRF and proxy authorization retained.
- `start_all.sh` and `README.md`: offline startup and bootstrap instructions; no OAuth environment requirement.
- `tests/test_portal.py`: local authentication, invitations, rate limiting, sessions, CSRF, RBAC, organization scope and assertion security.
- `tests/run_unified_live.sh` and `tests/live_unified_gateway.mjs`: disposable local bootstrap and real Chromium form login.
- `tests/verify_package.py`: clean extraction, local bootstrap/login, six service startup and direct-backend rejection.

No password, password hash, invitation token, live database or credential file is included in source control or the release archive.

## Verification summary

| Gate | Result |
|---|---|
| Focused local-auth suite | PASS — 14/14 |
| Complete automated suite | PASS — 55/55 |
| Clean-room integrations | PASS — 12/12 |
| Real Chromium single-origin checks | PASS — 36/36 |
| Dependency check | PASS — no broken requirements |
| Protected live artifacts | PASS — 23/23 SHA-256 entries unchanged |
| Clean-package startup/authentication | PASS — six active services, six gateway routes, local bootstrap/login, six direct-bypass rejections, zero forbidden artifacts |

The verified SQLite backup was created before authentication changes at `/private/tmp/nxzen-platform-before-local-auth.db`; `PRAGMA integrity_check` returned `ok`. This temporary safety artifact is not packaged or committed.

## Security design and limitations

The Python standard-library scrypt implementation is a maintained memory-hard alternative to Argon2id and avoids a new runtime dependency. The deployment remains localhost-only. MFA, email delivery, self-service recovery, production TLS termination, centralized secret rotation, external penetration testing and production multi-tenant isolation remain required before enterprise deployment.

## Release record

Branch: `feature/unified-platform-p1`

The definitive source commit, archive path and independently verified SHA-256 are recorded in the final delivery response because a commit cannot embed its own Git object ID. The package verifier safely extracts the archive, rejects links and unsafe paths, checks required contents and forbidden artifacts, starts disposable services, performs local bootstrap/login, traverses all six gateway routes, and verifies direct-backend rejection.

The current six-product Chromium gateway gate passed 36/36 checks and the original product browser gate passed 57/57. Three historical expansion harnesses are not release passes: the QualityVision expansion fixture timed out waiting for a legacy algorithm-version string, the Checkpoint 2 fixture did not display its expected maintenance anomaly, and the eight-service smoke harness expects Knowledge Assistant and Training Hub to run, contrary to the approved six-product runtime. These outcomes were not hidden or converted to passes; neither failed assertion concerns the new local authentication path.
