"""B01 regression. One run covers the frozen V1 smoke and the V2 checks."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from questionnaire.run_b01 import execute  # noqa: E402


class B01Tests(unittest.TestCase):
    def test_v1_and_v2_baseline(self) -> None:
        result = execute()
        self.assertEqual(result["failures"], [])
        self.assertTrue(result["ok"])
        summary = result["validation"]["summary"]
        self.assertEqual(summary["usersWithErrors"], 0)
        self.assertEqual(summary["invalidPassed"], summary["invalidCases"])
        self.assertEqual(summary["eligibilityPassed"], summary["eligibilityCases"])
        self.assertEqual(summary["swapMismatches"], 0)
        self.assertEqual(result["regression"]["v1"]["passed"], 56)
        self.assertEqual(result["regression"]["v1"]["failed"], 0)
        self.assertTrue(result["regression"]["v1"]["matchesStoredResults"])
        self.assertGreaterEqual(summary["invalidCases"], 30)
        self.assertGreaterEqual(summary["eligibilityCases"], 30)


if __name__ == "__main__":
    unittest.main()
