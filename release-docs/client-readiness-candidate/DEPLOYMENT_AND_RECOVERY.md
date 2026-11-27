# Deployment and recovery

## Local candidate

```bash
cd /path/to/NxZenAI_Industrial_Suite
./start_all.sh
./test_all.sh
.venv/bin/python verify_live.py
```

The launcher creates/uses the project `.venv`, checks dependencies, rejects port collisions, binds only `127.0.0.1`, starts ports 8100–8108, and waits for health. Port 8108 is retained for compatibility but is outside this mission.

## Backup/recovery

Stop writes, use SQLite's online backup API or `.backup` for every product database, copy credential files and retained evidence with restrictive permissions, generate a SHA-256 manifest, and run `PRAGMA integrity_check` on each copy. Restore only into an isolated environment first; verify authentication, record counts, audit history, source evidence and integration inbox/movement reconciliation before cutover.

This mission created a private 0700 backup outside the repository and verified all eight database copies. Source protected-artifact hashes remained unchanged after tests.
