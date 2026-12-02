#!/usr/bin/env python3
"""Negative tests for disposable Flyway guards. No live database required."""
from __future__ import annotations

import importlib.util
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("flyway_guard", ROOT / "flyway_guard.py")
guard = importlib.util.module_from_spec(spec)
assert spec.loader is not None
sys.modules[spec.name] = guard
spec.loader.exec_module(guard)


class FlywayGuardNegatives(unittest.TestCase):
    def test_rejects_non_postgres_jdbc(self):
        with self.assertRaises(ValueError):
            guard.parse_jdbc_url("jdbc:mysql://127.0.0.1:3306/aiditto_s01_test")

    def test_rejects_embedded_credentials(self):
        with self.assertRaises(ValueError):
            guard.parse_jdbc_url("jdbc:postgresql://user:pass@127.0.0.1:5432/aiditto_s01_test")

    def test_rejects_wrong_database_name(self):
        with self.assertRaises(ValueError):
            guard.parse_jdbc_url("jdbc:postgresql://127.0.0.1:5432/aiditto")

    def test_rejects_non_local_host(self):
        with self.assertRaises(ValueError):
            guard.parse_jdbc_url("jdbc:postgresql://db.internal:5432/aiditto_s01_test")

    def test_accepts_guarded_url(self):
        target = guard.parse_jdbc_url(
            "jdbc:postgresql://127.0.0.1:5432/aiditto_s01_test?stringtype=unspecified"
        )
        self.assertEqual(target.database, "aiditto_s01_test")
        self.assertEqual(target.port, 5432)
        self.assertEqual(target.psql_host, "127.0.0.1")

    def test_rejects_outside_ci_without_override(self):
        env = {"GITHUB_ACTIONS": "", "CI": "", "AIDITTO_ALLOW_DISPOSABLE_FLYWAY_RESET": ""}
        with self.assertRaises(ValueError):
            guard.require_ephemeral_ci_identity(env)

    def test_rejects_github_actions_wrong_workflow_without_flag(self):
        env = {
            "GITHUB_ACTIONS": "true",
            "CI": "true",
            "GITHUB_WORKFLOW": "V4 CI",
            "AIDITTO_ALLOW_DISPOSABLE_FLYWAY_RESET": "",
        }
        with self.assertRaises(ValueError):
            guard.require_ephemeral_ci_identity(env)

    def test_accepts_v5_ci_workflow(self):
        env = {
            "GITHUB_ACTIONS": "true",
            "CI": "true",
            "GITHUB_WORKFLOW": "V5 CI",
            "GITHUB_RUN_ID": "123",
            "RUNNER_NAME": "GitHub Actions 1",
        }
        info = guard.require_ephemeral_ci_identity(env)
        self.assertEqual(info["mode"], "github_actions")
        self.assertEqual(info["run_id"], "123")

    def test_accepts_explicit_disposable_ack(self):
        env = {
            "GITHUB_ACTIONS": "",
            "CI": "",
            "AIDITTO_ALLOW_DISPOSABLE_FLYWAY_RESET": "true",
            "AIDITTO_DISPOSABLE_DB_ACK": "aiditto_s01_test",
        }
        info = guard.require_ephemeral_ci_identity(env)
        self.assertEqual(info["mode"], "explicit_isolated")

    def test_rejects_explicit_override_without_db_ack(self):
        env = {
            "AIDITTO_ALLOW_DISPOSABLE_FLYWAY_RESET": "true",
            "AIDITTO_DISPOSABLE_DB_ACK": "aiditto",
        }
        with self.assertRaises(ValueError):
            guard.require_ephemeral_ci_identity(env)

    def test_rejects_psql_db_mismatch(self):
        target = guard.parse_jdbc_url("jdbc:postgresql://127.0.0.1:5432/aiditto_s01_test")
        with self.assertRaises(ValueError):
            guard.assert_psql_matches_jdbc(target, "127.0.0.1", 5432, "aiditto")

    def test_rejects_psql_port_mismatch(self):
        target = guard.parse_jdbc_url("jdbc:postgresql://127.0.0.1:5432/aiditto_s01_test")
        with self.assertRaises(ValueError):
            guard.assert_psql_matches_jdbc(target, "127.0.0.1", 5433, "aiditto_s01_test")

    def test_shell_refuses_without_env(self):
        """Smoke: invoking the shell script without CI identity fails before DROP."""
        import os
        import subprocess

        script = ROOT / "flyway_blank_migrate_validate.sh"
        env = os.environ.copy()
        for key in list(env):
            if key.startswith("GITHUB_") or key in {
                "CI",
                "AIDITTO_ALLOW_DISPOSABLE_FLYWAY_RESET",
                "AIDITTO_DISPOSABLE_DB_ACK",
            }:
                env.pop(key, None)
        env["TEST_DB_URL"] = "jdbc:postgresql://127.0.0.1:5432/aiditto_s01_test"
        env["TEST_DB_USER"] = "aiditto_ci"
        env["TEST_DB_PASSWORD"] = "not-used-should-fail-earlier"
        with tempfile.TemporaryDirectory() as tmp:
            env["CI_META_DIR"] = tmp
            proc = subprocess.run(
                ["bash", str(script)],
                cwd=str(ROOT.parent.parent),
                env=env,
                capture_output=True,
                text=True,
                timeout=30,
            )
        self.assertNotEqual(proc.returncode, 0)
        combined = (proc.stdout or "") + (proc.stderr or "")
        self.assertIn("GUARD_REJECT", combined)
        self.assertIn("Refusing DROP SCHEMA CASCADE", combined)
        self.assertNotIn("FLYWAY_BLANK_MIGRATE_VALIDATE_OK", combined)
        self.assertNotIn("flyway_migrate_exit=", combined)


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(FlywayGuardNegatives)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
