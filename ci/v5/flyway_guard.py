#!/usr/bin/env python3
"""Shared guards for disposable Flyway blank-migrate in V5 CI only."""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from urllib.parse import urlparse

ALLOWED_DB = "aiditto_s01_test"
ALLOWED_HOSTS = frozenset({"localhost", "127.0.0.1", "::1", "postgres"})
ALLOWED_CI_TRUE = frozenset({"true", "1", "yes"})


@dataclass(frozen=True)
class JdbcTarget:
    host: str
    port: int
    database: str
    jdbc_url: str

    @property
    def psql_host(self) -> str:
        # libpq does not accept the JDBC service alias "postgres" the same way on all runners;
        # CI maps the service to 127.0.0.1:5432. Prefer loopback when host is postgres/localhost.
        if self.host in {"postgres", "localhost"}:
            return "127.0.0.1"
        return self.host


def parse_jdbc_url(url: str) -> JdbcTarget:
    raw = (url or "").strip()
    prefix = "jdbc:postgresql://"
    if not raw.startswith(prefix):
        raise ValueError("TEST_DB_URL must be a PostgreSQL JDBC URL")
    rest = raw[len(prefix) :]
    if "@" in rest.split("/", 1)[0]:
        raise ValueError("TEST_DB_URL must not embed credentials")
    # Reuse urllib by stripping jdbc:
    parsed = urlparse("postgresql://" + rest)
    host = (parsed.hostname or "").lower()
    if not host:
        raise ValueError("TEST_DB_URL host missing")
    if host not in ALLOWED_HOSTS:
        raise ValueError(f"host {host!r} is not an allowed test host")
    database = (parsed.path or "").lstrip("/")
    if "?" in database:
        database = database.split("?", 1)[0]
    if database != ALLOWED_DB:
        raise ValueError(f"Refusing database {database!r}; expected {ALLOWED_DB}")
    port = parsed.port or 5432
    if port <= 0 or port > 65535:
        raise ValueError(f"invalid port {port}")
    return JdbcTarget(host=host, port=port, database=database, jdbc_url=raw)


def require_ephemeral_ci_identity(env: dict[str, str] | None = None) -> dict[str, str]:
    """Refuse destructive init unless this is GitHub Actions CI (or explicit isolated override)."""
    e = env if env is not None else os.environ
    github = (e.get("GITHUB_ACTIONS") or "").lower()
    actions = (e.get("CI") or "").lower()
    explicit = (e.get("AIDITTO_ALLOW_DISPOSABLE_FLYWAY_RESET") or "").lower()
    workflow = e.get("GITHUB_WORKFLOW") or ""
    runner = e.get("RUNNER_NAME") or ""
    if github in ALLOWED_CI_TRUE and actions in ALLOWED_CI_TRUE:
        if "V5 CI" not in workflow and explicit not in ALLOWED_CI_TRUE:
            # Allow any GITHUB_ACTIONS run that also sets the explicit flag, or V5 CI by name.
            raise ValueError(
                "Refusing DROP SCHEMA: GITHUB_WORKFLOW must be 'V5 CI' "
                "or AIDITTO_ALLOW_DISPOSABLE_FLYWAY_RESET=true"
            )
        return {
            "mode": "github_actions",
            "workflow": workflow,
            "runner": runner,
            "run_id": e.get("GITHUB_RUN_ID") or "",
        }
    if explicit in ALLOWED_CI_TRUE and (e.get("AIDITTO_DISPOSABLE_DB_ACK") or "") == ALLOWED_DB:
        return {"mode": "explicit_isolated", "workflow": "local-override", "runner": "local", "run_id": ""}
    raise ValueError(
        "Refusing DROP SCHEMA CASCADE outside GitHub Actions V5 CI. "
        "Set AIDITTO_ALLOW_DISPOSABLE_FLYWAY_RESET=true and "
        f"AIDITTO_DISPOSABLE_DB_ACK={ALLOWED_DB} only for a proven disposable DB."
    )


def assert_psql_matches_jdbc(target: JdbcTarget, psql_host: str, psql_port: int, psql_db: str) -> None:
    if psql_db != target.database:
        raise ValueError(f"psql database {psql_db!r} != jdbc database {target.database!r}")
    expected_host = target.psql_host
    if psql_host not in {expected_host, target.host, "127.0.0.1", "localhost"}:
        raise ValueError(f"psql host {psql_host!r} incompatible with jdbc host {target.host!r}")
    if int(psql_port) != int(target.port):
        raise ValueError(f"psql port {psql_port} != jdbc port {target.port}")


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("usage: flyway_guard.py parse-url|require-ci <args>", file=sys.stderr)
        return 2
    cmd = argv[1]
    if cmd == "parse-url":
        target = parse_jdbc_url(argv[2] if len(argv) > 2 else os.environ.get("TEST_DB_URL", ""))
        print(f"host={target.host}")
        print(f"psql_host={target.psql_host}")
        print(f"port={target.port}")
        print(f"database={target.database}")
        return 0
    if cmd == "require-ci":
        info = require_ephemeral_ci_identity()
        for k, v in info.items():
            print(f"{k}={v}")
        return 0
    print(f"unknown command {cmd}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    try:
        raise SystemExit(main(sys.argv))
    except ValueError as exc:
        print(f"GUARD_REJECT: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
