# NxZenAI local authentication setup

This release uses local email/password authentication at `http://localhost:8100`. Google OAuth is retired from the active runtime. Do not expose this localhost deployment to an untrusted network.

## First Super Administrator bootstrap

The reserved bootstrap identity is `bhargav@nxzenai.com`. The email address alone never grants privileges. Generate a one-time token outside the repository, start the suite, and complete bootstrap at `/bootstrap`:

```bash
cd /path/to/NxZenAI_Industrial_Suite
export NXZENAI_BOOTSTRAP_TOKEN="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
./start_all.sh
```

Use a password of 14–256 characters containing upper case, lower case and a digit. After successful bootstrap, stop the suite, clear the shell variable, and restart:

```bash
unset NXZENAI_BOOTSTRAP_TOKEN
./start_all.sh
```

Bootstrap is transactionally disabled after the local Super Administrator is provisioned. There is no default password. Never put the token or password in Git, command history, logs, screenshots or support tickets.

## Invitations and registration

An authenticated Super Administrator or Organization Administrator creates an invitation in `/admin/`. Copy the one-time registration URL exactly once and deliver it to the intended user over an authenticated out-of-band channel. The server stores only the token hash. The token is email-bound, expires, and becomes unusable after registration.

The recipient opens `/register?invite=...`, confirms the invited email, and sets a password. Entering an email without a valid invitation grants no access. Reused, expired, revoked or wrong-email invitations are rejected.

Historical OAuth identities and audit records are preserved but cannot authenticate. An administrator must explicitly invite the same email to activate local authentication. Activation preserves the existing subject, organization, grants and history and revokes prior sessions.

## Runtime security

- Passwords use versioned, random-salt `hashlib.scrypt` hashes (`N=32768`, `r=8`, `p=1`); plaintext passwords are never stored.
- Authentication sessions are server-side, expiring, revocable and bound to an authentication epoch.
- Cookies are `HttpOnly` and `SameSite=Lax`; production HTTPS deployments must set `NXZENAI_COOKIE_SECURE=1`.
- Authenticated state changes require the CSRF header issued by the gateway.
- Five failed logins in five minutes block further attempts for five minutes; errors remain generic.
- Product services accept only short-lived signed gateway assertions with issuer, audience, organization and expiry checks.

Password recovery is intentionally administrative in this localhost candidate; there is no email delivery or self-service reset. Use a controlled activation/invitation procedure and preserve audit evidence. MFA, production email delivery, HA and external penetration testing are not included.

## Launch and verification

```bash
./start_all.sh
./test_all.sh
.venv/bin/python verify_live.py
./tests/run_unified_live.sh
```

Users browse only `http://localhost:8100`. Knowledge Assistant and Training Hub remain excluded from the standard six-product runtime.
