# Local authentication release notes

## Changed

- Replaced active Google OAuth sign-in and registration with offline local email/password authentication.
- Added one-time reserved Super Administrator bootstrap for `bhargav@nxzenai.com`.
- Added administrator-issued, hashed, expiring and single-use invitation registration.
- Added versioned per-user salted scrypt password storage, persistent login throttling, suspension enforcement and authentication epochs.
- Retained server-side sessions, CSRF, centralized permission grants, organization scope, maker-checker rules and signed internal identity assertions.
- Retired former OAuth endpoints with HTTP 410 and removed OAuth configuration from startup.
- Updated browser, package and security tests to exercise the local login flow.

## Compatibility and data handling

The schema migration is additive. Existing identity subjects, OAuth metadata, users, organizations, grants, audits and business databases remain intact. Historical OAuth users are not silently converted; an explicit new invitation is required to set a password. Existing pre-migration sessions are invalid because their authentication epoch does not match.

Knowledge Assistant and Training Hub remain preserved but disabled in standard startup and client navigation. The six active product workflows and APIs were not changed.

## Known limits

This is a localhost client-demo candidate. It does not include MFA, email delivery, self-service password recovery, centralized secrets management, HA/DR certification, production TLS termination, external penetration testing or row-level multi-tenancy across shared product databases.
