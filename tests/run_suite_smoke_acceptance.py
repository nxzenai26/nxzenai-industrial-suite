"""Run unified launchpad and eight-product Chromium smoke acceptance in isolation."""
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
PRODUCTS = ["docflow", "industrial-copilot", "inventoryiq", "qualityvision", "knowledge-assistant",
            "predictive-maintenance", "energy-intelligence", "training-hub"]
PORTS = {name: port for name, port in zip(PRODUCTS, range(8711, 8719))}


def stop(processes):
    for process in processes:
        process.terminate()
    for process in processes:
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()


def main():
    evidence = ROOT / "final-evidence" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    evidence.mkdir(parents=True, mode=0o700)
    processes = []
    with tempfile.TemporaryDirectory(prefix="nxzenai-final-browser-") as raw:
        temp = Path(raw)
        suite = temp / "suite"
        state = temp / "state"; state.mkdir(mode=0o700)
        shutil.copytree(ROOT, suite, ignore=shutil.ignore_patterns(
            "*.db", "*.sqlite*", ".local_admin_credentials", ".venv", "node_modules", "__pycache__",
            ".pytest_cache", ".logs", ".git", "dist", "*-evidence", "*.pyc"))
        password = secrets.token_urlsafe(24)
        base = {**os.environ, "NXZENAI_ADMIN_PASSWORD": password,
                "NXZENAI_INTEGRATION_KEY": secrets.token_urlsafe(32),
                "NXZENAI_DOCFLOW_URL": "http://127.0.0.1:8711",
                "NXZENAI_COPILOT_URL": "http://127.0.0.1:8712"}
        try:
            for name, port in PORTS.items():
                app_state = state / name; app_state.mkdir()
                env = {**base, "APP_DB": str(app_state / "application.db"),
                       "APP_CREDENTIAL_FILE": str(app_state / "credentials")}
                processes.append(subprocess.Popen(
                    [sys.executable, "-m", "uvicorn", "app:app", "--host", "127.0.0.1", "--port", str(port)],
                    cwd=suite / name, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
            portal_env = {**base, "NXZENAI_PORTAL_PORT": "8710",
                          "NXZENAI_PRODUCT_PORTS": ",".join(str(port) for port in PORTS.values())}
            processes.append(subprocess.Popen([sys.executable, "portal.py"], cwd=suite, env=portal_env,
                                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
            for port in [8710, *PORTS.values()]:
                path = "/health" if port == 8710 else "/api/health"
                for _ in range(120):
                    try:
                        if httpx.get(f"http://127.0.0.1:{port}{path}", timeout=1).status_code == 200:
                            break
                    except httpx.RequestError:
                        pass
                    time.sleep(0.2)
                else:
                    raise RuntimeError(f"Port {port} did not start")
            config = temp / "config.json"
            config.write_text(json.dumps({"evidence": str(evidence), "ports": PORTS,
                                          "portal": 8710, "password": password}))
            os.chmod(config, 0o600)
            run = subprocess.run(["node", str(ROOT / "tests/live_suite_smoke.mjs")], cwd=ROOT,
                                 env={**os.environ, "NXZENAI_SUITE_SMOKE_CONFIG": str(config)})
            if run.returncode:
                raise SystemExit(run.returncode)
            print(json.dumps({"status": "PASS", "evidence": str(evidence)}, indent=2))
        finally:
            stop(processes)


if __name__ == "__main__":
    main()
