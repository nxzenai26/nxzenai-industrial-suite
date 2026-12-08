import json
import os
import sqlite3

import pytest

from shared.pilot_deployment import backup, database_paths, load_secrets, organization_state, restore


def test_organization_isolation_and_coordinated_backup_restore(tmp_path):
    root = tmp_path / "state"
    first = organization_state(root, "customer-a", create=True)
    second = organization_state(root, "customer-b", create=True)
    assert first != second and first.stat().st_mode & 0o077 == 0
    paths = database_paths(root, "customer-a")
    for name in ("platform", "docflow", "inventoryiq"):
        with sqlite3.connect(paths[name]) as database:
            database.execute("CREATE TABLE evidence(id INTEGER PRIMARY KEY, value TEXT)")
            database.execute("INSERT INTO evidence(value) VALUES(?)", (name,))
    destination = tmp_path / "backup"
    backup(root, "customer-a", destination)
    restored = restore(destination, tmp_path / "restored")
    restored_paths = database_paths(tmp_path / "restored", "customer-a")
    assert restored.name == "customer-a"
    for name in ("platform", "docflow", "inventoryiq"):
        with sqlite3.connect(restored_paths[name]) as database:
            assert database.execute("SELECT value FROM evidence").fetchone()[0] == name
    with pytest.raises(FileExistsError):
        restore(destination, tmp_path / "restored")


def test_secrets_permissions_and_length(tmp_path):
    path = tmp_path / "secrets.json"
    path.write_text(json.dumps({"gateway_signing_key": "g" * 48, "integration_key": "i" * 48}))
    os.chmod(path, 0o600)
    assert load_secrets(path)["integration_key"] == "i" * 48
    os.chmod(path, 0o644)
    with pytest.raises(ValueError):
        load_secrets(path)
