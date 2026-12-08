#!/usr/bin/env python3
"""Prepare resettable demo identities in a new, isolated platform database.

This utility never opens the repository's live platform database and never
prints passwords or invitation tokens. It uses the same bootstrap, invitation,
registration, password hashing and audit paths as the gateway.
"""
import argparse
import getpass
import json
import os
import secrets
from pathlib import Path

from platform_security import PRODUCTS, PlatformStore

DEMO_USERS = {
    "operator": "operator.demo@nxzenai.invalid",
    "reviewer": "reviewer.demo@nxzenai.invalid",
    "viewer": "viewer.demo@nxzenai.invalid",
}


def prepare(database: Path, passwords: dict[str, str], organization: str = "synthetic-demo") -> dict:
    database = database.expanduser().resolve()
    repository = Path(__file__).resolve().parent
    if database == repository / "platform.db" or repository in database.parents:
        raise ValueError("Demo identity database must be outside the repository")
    if database.exists():
        raise FileExistsError("Refusing to overwrite an existing identity database")
    database.parent.mkdir(parents=True, exist_ok=True)
    bootstrap = secrets.token_urlsafe(32)
    previous = os.environ.get("NXZENAI_BOOTSTRAP_TOKEN")
    os.environ["NXZENAI_BOOTSTRAP_TOKEN"] = bootstrap
    try:
        store = PlatformStore(database)
        admin = store.bootstrap_super_admin(bootstrap, passwords["super_admin"])
        with store.connect() as connection:
            connection.execute(
                "INSERT INTO organizations(id,name,status,created) VALUES(?,?,\"active\",strftime(\"%s\",\"now\"))",
                (organization, "Synthetic Demonstration Organization"),
            )
        created = [admin["email"]]
        for role, email in DEMO_USERS.items():
            token = store.invite(admin["id"], email, organization, role, list(PRODUCTS))
            store.register_invited(email, passwords[role], token)
            created.append(email)
    finally:
        if previous is None:
            os.environ.pop("NXZENAI_BOOTSTRAP_TOKEN", None)
        else:
            os.environ["NXZENAI_BOOTSTRAP_TOKEN"] = previous
    return {"database": str(database), "organization": organization, "users": created, "products": list(PRODUCTS)}


def _password(label: str) -> str:
    first = getpass.getpass(f"Set password for {label}: ")
    second = getpass.getpass(f"Confirm password for {label}: ")
    if first != second:
        raise ValueError(f"Passwords do not match for {label}")
    return first


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", required=True, type=Path, help="New database path outside the repository")
    parser.add_argument("--organization", default="synthetic-demo")
    args = parser.parse_args()
    passwords = {name: _password(name.replace("_", " ")) for name in ("super_admin", "operator", "reviewer", "viewer")}
    result = prepare(args.database, passwords, args.organization)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
