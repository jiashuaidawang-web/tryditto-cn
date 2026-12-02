#!/usr/bin/env python3
"""Negative tests for the M2 backup isolation gate. No database connection."""
from __future__ import annotations

import importlib.util
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location("m2_backup_guard", ROOT / "m2_backup_guard.py")
guard = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(guard)

CI = {
    "GITHUB_ACTIONS": "true",
    "CI": "true",
    "GITHUB_WORKFLOW": "V5 CI",
    "GITHUB_RUN_ID": "46934084730",
    "TEST_DB_URL": "jdbc:postgresql://127.0.0.1:5432/aiditto_s01_test",
}


class M2BackupGuardNegatives(unittest.TestCase):
    def test_database_url_alone_is_not_proof(self):
        env = {"DATABASE_URL": "jdbc:postgresql://127.0.0.1:5432/aiditto_s01_test"}
        with self.assertRaises(ValueError):
            guard.assert_isolated_target(env)

    def test_mismatched_database_url_is_blocked(self):
        env = dict(CI)
        env["DATABASE_URL"] = "jdbc:postgresql://127.0.0.1:5432/postgres"
        with self.assertRaises(ValueError):
            guard.assert_isolated_target(env)

    def test_remote_host_is_blocked(self):
        env = dict(CI)
        env["TEST_DB_URL"] = "jdbc:postgresql://db.internal:5432/aiditto_s01_test"
        with self.assertRaises(ValueError):
            guard.assert_isolated_target(env)

    def test_production_name_is_blocked_even_on_loopback(self):
        env = dict(CI)
        env["TEST_DB_URL"] = "jdbc:postgresql://127.0.0.1:5432/production"
        with self.assertRaises(ValueError):
            guard.assert_isolated_target(env)

    def test_outside_ci_without_ack_is_blocked(self):
        env = {"TEST_DB_URL": CI["TEST_DB_URL"]}
        with self.assertRaises(ValueError):
            guard.assert_isolated_target(env)

    def test_guarded_ci_target_is_accepted(self):
        info = guard.assert_isolated_target(dict(CI))
        self.assertEqual(info["database"], "aiditto_s01_test")
        self.assertEqual(info["host"], "127.0.0.1")

    def test_only_this_run_proof_names_can_be_dropped(self):
        guard.assert_ephemeral_name("m2proof_src_469_1", "source")
        guard.assert_ephemeral_name("m2proof_dst_469_1", "restore")
        for illegal in ("aiditto_s01_test", "postgres", "production", "m2proof_src_", "M2PROOF_SRC_1", "m2proof_other_1"):
            with self.assertRaises(ValueError):
                guard.assert_ephemeral_name(illegal, "source")


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(M2BackupGuardNegatives)
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    print(f"m2-backup-guard-negatives tests={result.testsRun} failures={len(result.failures)} errors={len(result.errors)}")
    raise SystemExit(0 if result.wasSuccessful() else 1)
