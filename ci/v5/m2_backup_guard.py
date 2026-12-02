#!/usr/bin/env python3
"""Isolation gate for the M2 backup proof.

A caller-supplied DATABASE_URL is not evidence that the target is this run's
disposable PostgreSQL. The proof may run only after the M0 Flyway guard accepts
TEST_DB_URL and the ephemeral CI identity. It must not terminate sessions on the
maintenance database.
"""
from __future__ import annotations

import os
import re
import sys

from flyway_guard import ALLOWED_DB, parse_jdbc_url, require_ephemeral_ci_identity

_PROOF_NAME = re.compile(r"^m2proof_(src|dst)_[a-z0-9_]{1,40}$")


def assert_isolated_target(env: dict[str, str] | None = None) -> dict[str, str]:
    e = env if env is not None else os.environ
    test_url = (e.get("TEST_DB_URL") or "").strip()
    database_url = (e.get("DATABASE_URL") or "").strip()
    if not test_url:
        raise ValueError(
            "TEST_DB_URL is unset. DATABASE_URL is not an isolation proof. CLEAR_BLOCKED"
        )
    if database_url and database_url != test_url:
        raise ValueError(
            "DATABASE_URL differs from the guarded TEST_DB_URL. CLEAR_BLOCKED"
        )
    info = require_ephemeral_ci_identity(e)
    target = parse_jdbc_url(test_url)
    if target.database != ALLOWED_DB:
        raise ValueError(f"maintenance database {target.database!r} is not the isolated CI database")
    return {
        "mode": info["mode"],
        "host": target.psql_host,
        "port": str(target.port),
        "database": target.database,
        "run_id": info.get("run_id") or "",
    }


def assert_ephemeral_name(name: str, role: str) -> None:
    if not _PROOF_NAME.fullmatch(name or ""):
        raise ValueError(f"illegal {role} database identifier {name!r}")
    if name == ALLOWED_DB or name in {"postgres", "template0", "template1"}:
        raise ValueError(f"refusing to drop non-ephemeral database {name}")


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("usage: m2_backup_guard.py check|check-name <name>", file=sys.stderr)
        return 2
    cmd = argv[1]
    if cmd == "check":
        info = assert_isolated_target()
        for key, value in info.items():
            print(f"{key}={value}")
        return 0
    if cmd == "check-name":
        if len(argv) != 4:
            print("usage: m2_backup_guard.py check-name <role> <name>", file=sys.stderr)
            return 2
        assert_ephemeral_name(argv[3], argv[2])
        print(f"name={argv[3]}")
        return 0
    print(f"unknown command {cmd}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    try:
        raise SystemExit(main(sys.argv))
    except ValueError as exc:
        print(f"GUARD_REJECT: {exc}", file=sys.stderr)
        raise SystemExit(2) from exc
