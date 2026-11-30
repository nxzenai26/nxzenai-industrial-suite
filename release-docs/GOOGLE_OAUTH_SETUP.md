# Google OAuth setup

Status in this candidate: implementation and mocked protocol controls are verified; a real Google callback is **BLOCKED BY CONFIGURATION** because no client credentials were present during release testing.

1. Select or create a Google Cloud project. Configure the OAuth consent screen for the intended test users; personal Gmail accounts are valid only when explicitly invited in NxZenAI.
2. Create an OAuth 2.0 Web application client. Add exactly `http://localhost:8100/auth/callback` as an authorized redirect URI. Do not add a wildcard redirect.
3. Supply `GOOGLE_OAUTH_CLIENT_ID`, `GOOGLE_OAUTH_CLIENT_SECRET`, and optionally `GOOGLE_OAUTH_REDIRECT_URI` (default shown above) through the process environment or an external secret manager. Never place them in Git, JavaScript, URLs, or `.env` files included in an archive.
4. Generate a one-time bootstrap secret outside the repository: `python3 -c 'import secrets; print(secrets.token_urlsafe(32))'`. Export it as `NXZENAI_BOOTSTRAP_TOKEN` without logging it.
5. Start `./start_all.sh`, open `http://localhost:8100/auth/google?flow=bootstrap`, and authenticate as the verified Google identity `bhargav@nxzenai.com`. Enter the one-time secret in the server-rendered bootstrap form.
6. Stop the suite, unset `NXZENAI_BOOTSTRAP_TOKEN`, restart, and verify `/api/auth/me`. A second bootstrap is rejected by the database transaction.
7. Create email-bound invitations in `/admin/`. Registration consumes an unexpired invitation exactly once and binds both verified email and stable Google `sub`.

The authorization-code flow uses state, nonce and S256 PKCE. The server exchanges the code and verifies the RS256 signature against Google JWKS plus issuer, audience, expiry, nonce and `email_verified`. Access/ID tokens are never placed in localStorage. Local HTTP cookies omit `Secure` only for localhost development; set `NXZENAI_ENV=production` only behind HTTPS, where Secure cookies are mandatory.

Troubleshooting: a redirect mismatch means the Google URI and `GOOGLE_OAUTH_REDIRECT_URI` differ; “not invited” means the verified email has no active matching invitation; “state expired” requires restarting the sign-in flow. Never work around these failures by editing a user row or accepting a browser-supplied email.
