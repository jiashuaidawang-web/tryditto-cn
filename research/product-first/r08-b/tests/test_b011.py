"""B01.1 regression: malformed input, freeze pins, trust boundary, withheld semantics, purpose."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from questionnaire.b011_checks import run_b011_checks, run_tamper_checks  # noqa: E402
from questionnaire.freeze import MANIFEST_REL, verify_frozen  # noqa: E402
from questionnaire.intent import load_matrix  # noqa: E402
from questionnaire.paths import CONFIGS, OPTIONS, ROOT as REPO  # noqa: E402
from questionnaire.profile import ValidatedProfile  # noqa: E402
from questionnaire.run_b01 import execute  # noqa: E402


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


class B011Tests(unittest.TestCase):
    def test_supplement_checks(self) -> None:
        v2 = _load(REPO / "research/product-first/r08-b/datasets/fixtures-v2.json")
        supplement = _load(REPO / "research/product-first/r08-b/datasets/fixtures-b01.1.json")
        catalog = _load(CONFIGS / "field-catalog.json")
        options = _load(OPTIONS)["cards"]
        raw_matrix = _load(CONFIGS / "intent-compatibility-matrix.json")
        matrix = load_matrix(raw_matrix)
        constraints = _load(CONFIGS / "constraint-modes.json")
        result = run_b011_checks(v2, supplement, catalog, options, matrix, constraints, date(2026, 11, 29), matrix_document=raw_matrix)
        self.assertEqual(result["failures"], [])
        self.assertGreaterEqual(result["malformedCases"], 18)
        self.assertGreaterEqual(result["purposeCases"], 12)
        self.assertGreaterEqual(result["trustCases"], 11)

    def test_receipt_cannot_be_constructed(self) -> None:
        with self.assertRaises(TypeError):
            ValidatedProfile(object())

    def test_repeat_run_does_not_change_frozen_bytes(self) -> None:
        manifest = verify_frozen(REPO)
        before = {item["path"]: (REPO / item["path"]).read_bytes() for item in manifest["artifacts"]}
        manifest_bytes = (REPO / MANIFEST_REL).read_bytes()
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            one = execute(output_dir=Path(first))
            two = execute(output_dir=Path(second))
        self.assertTrue(one["ok"])
        self.assertTrue(two["ok"])
        self.assertNotEqual(one["runId"], two["runId"])
        self.assertFalse(one["wroteFrozenArtifacts"])
        after = {item["path"]: (REPO / item["path"]).read_bytes() for item in manifest["artifacts"]}
        self.assertEqual(before, after)
        self.assertEqual((REPO / MANIFEST_REL).read_bytes(), manifest_bytes)

    def test_tamper_is_detected(self) -> None:
        result = run_tamper_checks(REPO)
        self.assertEqual(result["failures"], [])
        self.assertEqual([item["id"] for item in result["cases"]], ["user-answer", "reference-answer", "field-catalog", "intent-matrix", "delete-manifest"])
        self.assertTrue(all(item["detected"] for item in result["cases"]))


if __name__ == "__main__":
    unittest.main()
