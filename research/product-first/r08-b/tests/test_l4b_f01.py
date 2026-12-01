"""L4-B dev-v0.2 reconciliation checks. No embedding model is called."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from relationship_b04.l4b_f01 import ADMIN_MARKERS, freeze  # noqa: E402


class L4BF01Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = freeze()
        cls.root = ROOT / "datasets/b04-c022/l4-b/dev-v0.2"
        cls.v01 = ROOT / "datasets/b04-c022/l4-b/dev-v0.1"
        cls.reports = ROOT / "reports"

    def test_dev_v01_stays_untouched(self):
        status = subprocess.check_output(
            ["git", "status", "--porcelain", "datasets/b04-c022/l4-b/dev-v0.1"],
            cwd=ROOT,
            text=True,
        )
        self.assertEqual(status, "")
        manifest = json.loads((self.v01 / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["summary"]["cases"], 96)
        self.assertEqual(manifest["summary"]["candidates"], 768)

    def test_tracks_and_reviews_stay_pending(self):
        self.assertEqual(self.manifest["embeddingRequests"], 0)
        self.assertEqual(self.manifest["generativeEvaluationRequests"], 0)
        self.assertFalse(self.manifest["holdoutLabelsGenerated"])
        self.assertEqual(self.manifest["reviewStatus"], "PENDING_INDEPENDENT_REVIEW")
        self.assertFalse(self.manifest["publishesMatch"])
        self.assertEqual(self.manifest["tracks"]["S"]["cases"], 96)
        self.assertEqual(self.manifest["tracks"]["S"]["comparisons"], 768)
        self.assertEqual(self.manifest["tracks"]["R"]["cases"], 48)
        self.assertEqual(self.manifest["tracks"]["R"]["candidates"], 384)
        references = _jsonl(self.root / "track-s-references.jsonl") + _jsonl(self.root / "track-r-references.jsonl")
        self.assertTrue(references)
        self.assertTrue(all(row["reviewStatus"] == "PENDING_INDEPENDENT_REVIEW" and row["publishesMatch"] is False for row in references))

    def test_named_semantic_revisions(self):
        migration = json.loads((self.root / "migration-from-dev-v0.1.json").read_text(encoding="utf-8"))
        mapping = {row["originalId"]: row for row in migration["rows"]}
        comparisons = {row["comparisonId"]: row for row in _jsonl(self.root / "track-s-comparisons.jsonl")}
        references = {}
        for row in _jsonl(self.root / "track-s-references.jsonl"):
            references.setdefault(row["candidateId"], {})[row["referenceDimension"]] = row["value"]
        revised = mapping["l4b-dev-s01-01a-c3"]
        self.assertEqual(revised["status"], "REVISED")
        self.assertIn("很少看第二遍", comparisons[revised["newId"]]["comparisonText"])
        self.assertEqual(references[revised["newId"]]["comparisonKind"], "FACTUAL_DIFFERENCE")
        poster = mapping["l4b-dev-s01-01a-c4"]
        self.assertEqual(references[poster["newId"]]["comparisonKind"], "RELATED_BUT_DISTINCT")
        withheld = mapping["l4b-dev-s08-04a-c2"]
        self.assertEqual(withheld["status"], "RETAINED")
        self.assertEqual(references[withheld["newId"]]["semanticEquivalence"], "EQUIVALENT")
        self.assertEqual(references[withheld["newId"]]["comparisonKind"], "SAME_FACT_PARAPHRASE")

    def test_relationship_positives_are_scoped_and_s08_is_empty(self):
        cases = _jsonl(self.root / "track-r-cases.jsonl")
        references = _jsonl(self.root / "track-r-references.jsonl")
        by_case = {}
        for case in cases:
            by_case.setdefault(case["primaryCategory"], []).append(case["hasLegalPositive"])
        self.assertEqual(set(by_case), {f"S0{index}" for index in range(1, 9)})
        self.assertTrue(all(len(rows) == 6 for rows in by_case.values()))
        self.assertEqual(by_case["S08"], [False] * 6)
        self.assertGreater(sum(sum(rows) for rows in by_case.values()), 0)
        supported = {row["candidateId"] for row in references if row["referenceDimension"] == "relationshipHypothesis" and row["value"] == "SUPPORTED"}
        confirmed = {row["candidateId"] for row in references if row["referenceDimension"] == "mutualConfirmedIntent" and row["value"] == "CONFIRMED"}
        self.assertTrue(supported)
        self.assertFalse(confirmed)

    def test_canonical_refuses_lossy_hiking_and_oracle_executes(self):
        decisions = [
            item
            for row in _jsonl(self.root / "canonical-knowledge.jsonl")
            if "夜间" in row["text"]
            for item in row["decisions"]
            if item["object"] == "hiking"
        ]
        self.assertTrue(decisions)
        self.assertTrue(all(item["safeToConsume"] is False for item in decisions))
        oracle = _jsonl(self.root / "oracle-knowledge.jsonl")
        self.assertEqual(len(oracle), 48)
        self.assertTrue(all(row["executed"] and row["notUserIntelligenceExtraction"] for row in oracle))
        self.assertIsInstance(oracle[0]["executed"][0]["experienceOpportunities"], list)

    def test_model_input_is_text_only_and_position_is_audit_only(self):
        payload = json.loads((self.root / "model-input-manifest.json").read_text(encoding="utf-8"))
        self.assertTrue(payload["notSent"])
        self.assertEqual(payload["embeddingRequests"], 0)
        for row in payload["inputs"]:
            self.assertEqual(set(row), {"inputId", "track", "caseId", "role", "text", "publishesMatch"})
            self.assertFalse(any(marker in row["text"] for marker in ADMIN_MARKERS))
        candidates = _jsonl(self.root / "track-r-candidates.jsonl")
        self.assertTrue(all("originalIndex" not in row and "relationshipHypothesis" not in row for row in candidates))
        mapping = json.loads((self.root / "opaque-id-mapping.json").read_text(encoding="utf-8"))
        self.assertTrue(mapping["trackR"])
        self.assertIn("originalIndex", mapping["trackR"][0])

    def test_review_book_covers_both_tracks(self):
        book = (self.reports / "B04-C02.2-L4-B-F01-REVIEW-BOOK.md").read_text(encoding="utf-8")
        self.assertIn("## Track S", book)
        self.assertIn("## Track R", book)
        self.assertEqual(book.count("\n#### "), 144)
        for category in (f"S0{index}" for index in range(1, 9)):
            self.assertTrue((self.reports / "l4b-f01" / f"track-s-{category}.md").exists())
            self.assertTrue((self.reports / "l4b-f01" / f"track-r-{category}.md").exists())


def _jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
