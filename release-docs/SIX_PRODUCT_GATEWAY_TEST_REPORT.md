# Six-product gateway test report

Test date: 2026-11-30. All write-capable checks used disposable databases, credential files and processes.

| Evidence | Result |
|---|---|
| New identity/gateway unit and API tests | PASS — 14/14 in focused run |
| Complete automated suite | PASS — all groups; launchpad group 16/16 (including shared CSV tests); 55 total tests |
| Existing clean-room integration | PASS — 12/12 stages, including maker-checker, exactly-once receipt/consumption, restart and backup/restore |
| Real Chromium single-origin run | PASS — 34/34 desktop/tablet routing and administration checks, zero unexpected page/console errors |
| Six product root pages through port 8100 | PASS |
| Direct backend `/api/auth/me` without assertion | PASS — 401 for all six |
| Knowledge Assistant / Training Hub standard routes and ports | PASS — gateway 404 and ports not started |
| Live Google provider callback | NOT TESTED — OAuth client credentials absent |
| Multi-organization row-level business isolation | NOT IMPLEMENTED — organization-dedicated deployment boundary documented |

The browser evidence was created under a disposable macOS temporary directory and was not packaged because it contained an ephemeral authenticated session context. The committed harness is `tests/live_unified_gateway.mjs`; `tests/run_unified_live.sh` reproduces it.
