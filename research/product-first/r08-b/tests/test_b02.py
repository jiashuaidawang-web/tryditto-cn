"""B02 controls, freeze, leakage, and archive immutability."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from questionnaire.archive import ArchiveError, archive_run  # noqa: E402
from questionnaire.b02_controls import check_controls  # noqa: E402
from questionnaire.dataset_quality import check_dataset  # noqa: E402
from questionnaire.intent import load_matrix  # noqa: E402
from questionnaire.paths import CONFIGS, DATASETS, OPTIONS, ROOT as REPO  # noqa: E402
from questionnaire.run_b02 import execute_b02  # noqa: E402


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


class B02Tests(unittest.TestCase):
    def test_controls(self) -> None:
        catalog = _load(CONFIGS / "field-catalog.json")
        options = _load(OPTIONS)["cards"]
        matrix_document = _load(CONFIGS / "intent-compatibility-matrix.json")
        users = {user["id"]: user for user in _load(DATASETS / "fixtures-v2.json")["users"]}
        result = check_controls(
            users,
            catalog,
            options,
            load_matrix(matrix_document),
            matrix_document,
            _load(CONFIGS / "constraint-modes.json"),
            date(2026, 11, 29),
        )
        self.assertEqual(result["failures"], [])
        self.assertFalse(result["processTokenIsProductionAuthentication"])

    def test_dataset_quality_and_readonly_repeat(self) -> None:
        catalog = _load(CONFIGS / "field-catalog.json")
        options = _load(OPTIONS)["cards"]
        quality = check_dataset(DATASETS, catalog, options)
        self.assertEqual(quality["failures"], [])
        self.assertGreaterEqual(quality["counts"]["developmentUsers"], 60)
        self.assertGreaterEqual(quality["counts"]["holdoutUsers"], 120)
        self.assertGreaterEqual(quality["counts"]["holdoutDirections"], 240)
        self.assertGreaterEqual(quality["counts"]["safetyCases"], 100)
        before = (DATASETS / "holdout/inputs/users.json").read_bytes()
        historical = (REPO / "research/product-first/r08-b/reports/B01.1-REPORT.md").read_bytes()
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            one = execute_b02(index_dir=Path(first) / "index", run_root=Path(first) / "runs")
            two = execute_b02(index_dir=Path(second) / "index", run_root=Path(second) / "runs")
        self.assertTrue(one["ok"])
        self.assertTrue(two["ok"])
        self.assertNotEqual(one["runId"], two["runId"])
        self.assertEqual((DATASETS / "holdout/inputs/users.json").read_bytes(), before)
        self.assertEqual((REPO / "research/product-first/r08-b/reports/B01.1-REPORT.md").read_bytes(), historical)
        self.assertFalse(one["modelCalled"])
        self.assertFalse(one["b03Started"])

    def test_archive_does_not_overwrite_history(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            runs = root / "runs"
            index = root / "index"
            protected = root / "historical.txt"
            protected.write_text("keep", encoding="utf-8")
            archive_run(runs, "run-a", {"result.json": {"runId": "run-a"}}, index)
            original = (runs / "run-a" / "result.json").read_bytes()
            archive_run(runs, "run-b", {"result.json": {"runId": "run-b"}}, index)
            self.assertEqual((runs / "run-a" / "result.json").read_bytes(), original)
            self.assertEqual(json.loads((index / "latest-run.json").read_text())["latestRunId"], "run-b")
            self.assertEqual(protected.read_text(encoding="utf-8"), "keep")
            with self.assertRaises(ArchiveError):
                archive_run(runs, "run-a", {"result.json": {"runId": "run-a"}}, index)


if __name__ == "__main__":
    unittest.main()
