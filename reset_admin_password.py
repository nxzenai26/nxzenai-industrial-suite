"""Secure recovery for the three existing local NxZenAI administrator accounts.

Run interactively from the suite root. Passwords, hashes, salts and tokens are
never printed. The utility refuses to create an administrator or database.
"""
from __future__ import annotations

import argparse
import getpass
import hashlib
import importlib.util
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent
APPS = (
    ("DocFlow", ROOT / "docflow", ROOT / "docflow" / "docflow.db"),
    ("Industrial Copilot", ROOT / "industrial-copilot", ROOT / "industrial-copilot" / "copilot.db"),
    ("InventoryIQ", ROOT / "inventoryiq", ROOT / "inventoryiq" / "inventory.db"),
)
AUTH_TABLES = {"local_users", "local_sessions", "security_events"}


def read_password(from_stdin: bool, macos_dialog: bool) -> str:
    if macos_dialog:
        script = 'text returned of (display dialog "Set the shared NxZenAI administrator password" default answer "" with hidden answer buttons {"Cancel", "Continue"} default button "Continue" with title "NxZenAI Authentication Recovery")'
        confirm_script = 'text returned of (display dialog "Confirm the shared NxZenAI administrator password" default answer "" with hidden answer buttons {"Cancel", "Continue"} default button "Continue" with title "NxZenAI Authentication Recovery")'
        try:
            first = subprocess.run(["osascript", "-e", script], check=True, capture_output=True, text=True).stdout.rstrip("\r\n")
            second = subprocess.run(["osascript", "-e", confirm_script], check=True, capture_output=True, text=True).stdout.rstrip("\r\n")
        except subprocess.CalledProcessError as exc:
            raise SystemExit("Password reset cancelled; no changes made.") from exc
    elif from_stdin:
        first = sys.stdin.readline().rstrip("\r\n")
        second = sys.stdin.readline().rstrip("\r\n")
    else:
        first = getpass.getpass("New shared administrator password: ")
        second = getpass.getpass("Confirm administrator password: ")
    if first != second:
        raise SystemExit("Password confirmation did not match; no changes made.")
    if not 16 <= len(first) <= 256:
        raise SystemExit("Password must contain 16 to 256 characters; no changes made.")
    if any(ch in first for ch in "\r\n\0"):
        raise SystemExit("Password contains an unsupported control character; no changes made.")
    return first


def connect_existing(path: Path) -> sqlite3.Connection:
    if not path.is_file():
        raise SystemExit(f"Expected database is missing: {path}; no changes made.")
    connection = sqlite3.connect(f"file:{path}?mode=rw", uri=True, timeout=30)
    connection.row_factory = sqlite3.Row
    return connection


def business_counts(connection: sqlite3.Connection) -> dict[str, int]:
    tables = [row[0] for row in connection.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
    )]
    return {name: connection.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
            for name in tables if name not in AUTH_TABLES}


def validate_admins() -> dict[str, dict[str, int]]:
    snapshots = {}
    for label, _, database in APPS:
        with connect_existing(database) as connection:
            integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
            if integrity != "ok":
                raise SystemExit(f"{label} database integrity check failed; no changes made.")
            users = connection.execute("SELECT username,role FROM local_users ORDER BY username").fetchall()
            admins = [row for row in users if row["username"] == "admin" and row["role"] == "admin"]
            if len(admins) != 1:
                raise SystemExit(f"{label} does not contain exactly one existing admin account; no changes made.")
            snapshots[label] = business_counts(connection)
    return snapshots


def backup_databases() -> Path:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup_dir = ROOT / ".auth_recovery_backups" / stamp
    backup_dir.mkdir(parents=True, mode=0o700)
    os.chmod(backup_dir.parent, 0o700)
    os.chmod(backup_dir, 0o700)
    for label, _, database in APPS:
        target_path = backup_dir / database.name
        with connect_existing(database) as source, sqlite3.connect(target_path) as target:
            source.backup(target)
            if target.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise SystemExit(f"Backup verification failed for {label}; no authentication records changed.")
        os.chmod(target_path, 0o600)
    return backup_dir


def stage_credential_files(password: str) -> list[tuple[Path, Path]]:
    staged = []
    for _, app_dir, _ in APPS:
        destination = app_dir / ".local_admin_credentials"
        temporary = app_dir / ".local_admin_credentials.reset"
        descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        try:
            with os.fdopen(descriptor, "w") as stream:
                stream.write("Username: admin\nPassword: " + password + "\n")
                stream.flush()
                os.fsync(stream.fileno())
        except Exception:
            temporary.unlink(missing_ok=True)
            raise
        os.chmod(temporary, 0o600)
        staged.append((temporary, destination))
    return staged


def reset_existing_admins(password: str, snapshots: dict[str, dict[str, int]]) -> None:
    staged = stage_credential_files(password)
    connections = []
    try:
        for _, _, database in APPS:
            connection = connect_existing(database)
            connection.execute("BEGIN IMMEDIATE")
            connections.append(connection)
        for (label, _, _), connection in zip(APPS, connections):
            row = connection.execute(
                "SELECT role FROM local_users WHERE username='admin'"
            ).fetchone()
            if not row or row["role"] != "admin":
                raise RuntimeError(f"{label} administrator changed during recovery")
            salt = os.urandom(16).hex()
            digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1).hex()
            changed = connection.execute(
                "UPDATE local_users SET salt=?,password_hash=? WHERE username='admin' AND role='admin'",
                (salt, digest),
            )
            if changed.rowcount != 1:
                raise RuntimeError(f"{label} administrator update was not unique")
            connection.execute("DELETE FROM local_sessions WHERE username='admin'")
            connection.execute(
                "INSERT INTO security_events(actor,event) VALUES('admin','administrator password reset')"
            )
            if business_counts(connection) != snapshots[label]:
                raise RuntimeError(f"{label} business table counts changed during recovery")
        for connection in connections:
            connection.commit()
        for temporary, destination in staged:
            os.replace(temporary, destination)
            os.chmod(destination, 0o600)
    except Exception:
        for connection in connections:
            try:
                connection.rollback()
            except sqlite3.Error:
                pass
        for temporary, _ in staged:
            temporary.unlink(missing_ok=True)
        raise
    finally:
        for connection in connections:
            connection.close()


def verify_isolated_logins(password: str, snapshots: dict[str, dict[str, int]]) -> None:
    saved_db = os.environ.get("APP_DB")
    saved_credential = os.environ.get("APP_CREDENTIAL_FILE")
    original_path = list(sys.path)
    try:
        with tempfile.TemporaryDirectory(prefix="nxzenai-auth-verify-") as temporary:
            temporary_root = Path(temporary)
            for index, (label, app_dir, database) in enumerate(APPS):
                test_database = temporary_root / database.name
                with connect_existing(database) as source, sqlite3.connect(test_database) as target:
                    source.backup(target)
                os.environ["APP_DB"] = str(test_database)
                os.environ["APP_CREDENTIAL_FILE"] = str(temporary_root / f"credential-{index}")
                sys.path.insert(0, str(app_dir))
                spec = importlib.util.spec_from_file_location(f"auth_recovery_app_{index}", app_dir / "app.py")
                module = importlib.util.module_from_spec(spec)
                assert spec and spec.loader
                spec.loader.exec_module(module)
                with TestClient(module.app) as client:
                    response = client.post("/api/auth/login", json={"username": "admin", "password": password})
                    if response.status_code != 200 or response.json().get("role") != "admin":
                        raise RuntimeError(f"Isolated HTTP login verification failed for {label}")
                with sqlite3.connect(test_database) as connection:
                    connection.row_factory = sqlite3.Row
                    if business_counts(connection) != snapshots[label]:
                        raise RuntimeError(f"Business records changed in isolated verification for {label}")
                sys.path.remove(str(app_dir))
    finally:
        sys.path[:] = original_path
        if saved_db is None:
            os.environ.pop("APP_DB", None)
        else:
            os.environ["APP_DB"] = saved_db
        if saved_credential is None:
            os.environ.pop("APP_CREDENTIAL_FILE", None)
        else:
            os.environ["APP_CREDENTIAL_FILE"] = saved_credential


def main() -> None:
    parser = argparse.ArgumentParser(description="Reset all existing NxZenAI local admin passwords securely")
    parser.add_argument("--password-stdin", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--macos-dialog", action="store_true", help="read and confirm the password in hidden macOS dialogs")
    args = parser.parse_args()
    snapshots = validate_admins()
    password = read_password(args.password_stdin, args.macos_dialog)
    backup_dir = backup_databases()
    reset_existing_admins(password, snapshots)
    verify_isolated_logins(password, snapshots)
    print("Authentication recovery completed and three isolated admin HTTP logins passed.")
    print(f"Verified database backups: {backup_dir}")
    print("Restart the running suite so in-memory login throttling state is cleared.")


if __name__ == "__main__":
    main()
