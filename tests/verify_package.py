"""Inspect and clean-start a release archive with disposable runtime state."""
import argparse
import json
import os
import secrets
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

import httpx

PRODUCTS = [
    "docflow", "industrial-copilot", "inventoryiq", "qualityvision",
    "knowledge-assistant", "predictive-maintenance", "energy-intelligence", "training-hub",
]
FORBIDDEN_NAMES = {
    ".local_admin_credentials", ".env", "node_modules", ".venv", ".git", ".logs",
    ".auth_recovery_backups", "__pycache__", ".pytest_cache", "dist",
    "acceptance-evidence", "checkpoint-evidence", "checkpoint2-evidence", "final-evidence",
}
FORBIDDEN_SUFFIXES = {".db", ".sqlite", ".sqlite3", ".pem", ".key", ".token", ".log", ".pyc"}
REQUIRED = {
    "start_all.sh", "test_all.sh", "verify_live.py", "README.md", "RELEASE_NOTES.md",
    "RELEASE_GATE.md", "ACCEPTANCE_MATRIX.md", "FINAL_DELIVERY_REPORT.md", "DEMO_GUIDE.md",
    "MODULE_CONTRACTS.md", "package.json", "synthetic-demo/README.md",
    "synthetic-demo/quality-reference.png", "synthetic-demo/quality-inspection.png",
    "tests/run_browser_acceptance.py", "tests/run_expansion_acceptance.py",
    "tests/run_checkpoint2_acceptance.py", "tests/run_suite_smoke_acceptance.py",
    "tests/verify_package.py", *PRODUCTS,
}


def safe_extract(bundle, extract):
    members = bundle.getmembers()
    extraction_root = extract.resolve()
    for member in members:
        target = (extract / member.name).resolve()
        if os.path.commonpath((extraction_root, target)) != str(extraction_root):
            raise AssertionError(f"Unsafe archive path: {member.name}")
        if member.issym() or member.islnk():
            raise AssertionError(f"Archive links are not allowed: {member.name}")
        if not (member.isdir() or member.isfile()):
            raise AssertionError(f"Special archive entries are not allowed: {member.name}")
    bundle.extractall(extract)


def stop(processes):
    for process in processes:
        process.terminate()
    for process in processes:
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()


def wait_for(url):
    for _ in range(120):
        try:
            if httpx.get(url, timeout=1).status_code == 200:
                return
        except httpx.RequestError:
            pass
        time.sleep(0.2)
    raise RuntimeError(f"Service did not become healthy: {url}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    password = secrets.token_urlsafe(24)
    processes = []
    with tempfile.TemporaryDirectory(prefix="nxzenai-package-") as raw:
        temporary = Path(raw)
        extract = temporary / "extract"
        state = temporary / "state"
        extract.mkdir(); state.mkdir(mode=0o700)
        with tarfile.open(args.archive, "r:gz") as bundle:
            safe_extract(bundle, extract)
        roots = [item for item in extract.iterdir() if item.is_dir()]
        root = roots[0] if len(roots) == 1 else extract
        violations = []
        for item in root.rglob("*"):
            if item.name in FORBIDDEN_NAMES or item.suffix.lower() in FORBIDDEN_SUFFIXES:
                violations.append(str(item.relative_to(root)))
        if violations:
            raise AssertionError(f"Forbidden packaged artifacts: {violations}")
        missing = sorted(item for item in REQUIRED if not (root / item).exists())
        if missing:
            raise AssertionError(f"Required packaged contents are missing: {missing}")
        for launcher in ("start_all.sh", "test_all.sh", "demo_seed.sh"):
            if not os.access(root / launcher, os.X_OK):
                raise AssertionError(f"Packaged launcher is not executable: {launcher}")
        try:
            ports = list(range(8611, 8619))
            base_env = {**os.environ, "NXZENAI_ADMIN_PASSWORD": password,
                        "NXZENAI_INTEGRATION_KEY": secrets.token_urlsafe(32),
                        "NXZENAI_DOCFLOW_URL": "http://127.0.0.1:8611",
                        "NXZENAI_COPILOT_URL": "http://127.0.0.1:8612"}
            for name, port in zip(PRODUCTS, ports):
                app_state = state / name
                app_state.mkdir()
                env = {**base_env, "APP_DB": str(app_state / "application.db"),
                       "APP_CREDENTIAL_FILE": str(app_state / "admin-credentials")}
                processes.append(subprocess.Popen(
                    [sys.executable, "-m", "uvicorn", "app:app", "--host", "127.0.0.1", "--port", str(port)],
                    cwd=root / name, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
            portal_env = {**base_env, "NXZENAI_PORTAL_PORT": "8610",
                          "NXZENAI_PRODUCT_PORTS": ",".join(map(str, ports))}
            processes.append(subprocess.Popen([sys.executable, "portal.py"], cwd=root, env=portal_env,
                                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
            for port in ports:
                wait_for(f"http://127.0.0.1:{port}/api/health")
            wait_for("http://127.0.0.1:8610/health")
            for name, port in zip(PRODUCTS, ports):
                response = httpx.post(f"http://127.0.0.1:{port}/api/auth/login",
                                      json={"username": "admin", "password": password}, timeout=5)
                if response.status_code != 200:
                    raise AssertionError(f"Clean-package login failed for {name}: {response.status_code}")
            catalog = httpx.get("http://127.0.0.1:8610/api/products", timeout=10).json()
            if len(catalog["products"]) != 8 or not all(item["available"] for item in catalog["products"]):
                raise AssertionError("Launchpad did not report all eight extracted services healthy")
            print(json.dumps({"status": "PASS", "archive": str(args.archive),
                              "forbidden_artifacts": 0, "services_started": 8,
                              "authenticated_products": 8, "launchpad_health": "8/8",
                              "required_contents": "present", "executable_launchers": 3}, indent=2))
        finally:
            stop(processes)


if __name__ == "__main__":
    main()
