"""L4-B dataset checks. No embedding model is called."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from relationship_b04.l4b_build import (  # noqa: E402
    MODEL_INPUT_FILES,
    REFERENCE_FILES,
    expand,
    validate,
)
from relationship_b04.l4b_families import all_families  # noqa: E402


class L4BDatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = expand(all_families())
        cls.problems = validate(cls.bundle)
        cls.root = ROOT / "datasets/b04-c022/l4-b/dev-v0.1"

    def test_authored_cases_match_the_frozen_files(self):
        self.assertEqual(self.problems, [])
        manifest = json.loads((self.root / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["summary"]["cases"], 96)
        self.assertEqual(manifest["summary"]["candidates"], 768)
        self.assertEqual(manifest["summary"]["families"], 48)
        self.assertEqual(manifest["embeddingRequests"], 0)
        self.assertFalse(manifest["holdoutLabelsGenerated"])
        self.assertEqual(set(manifest["summary"]["categories"].values()), {12})
        self.assertEqual(manifest["summary"]["reviewStatus"], "PENDING_INDEPENDENT_REVIEW")
        self.assertEqual(manifest["summary"]["referenceClass"], "DESIGNED_SYNTHETIC_REFERENCE")

    def test_references_stay_out_of_model_input(self):
        for name in MODEL_INPUT_FILES:
            text = (self.root / name).read_text(encoding="utf-8")
            self.assertNotIn("referenceDimension", text)
            self.assertNotIn("reviewStatus", text)
            self.assertNotIn('"publishesMatch": true', text)
        for name in REFERENCE_FILES:
            rows = [json.loads(line) for line in (self.root / name).read_text(encoding="utf-8").splitlines()]
            self.assertTrue(all(row["reviewStatus"] == "PENDING_INDEPENDENT_REVIEW" for row in rows))
            self.assertTrue(all(row["evidenceRefs"] or row["ambiguityReason"] for row in rows))

    def test_review_book_contains_every_case_and_candidate(self):
        book = (ROOT / "reports/B04-C02.2-L4-B-REVIEW-BOOK.md").read_text(encoding="utf-8")
        for case in self.bundle["cases"]:
            self.assertIn(case["caseId"], book)
            self.assertIn(case["subjectText"], book)
        for candidate in self.bundle["candidates"]:
            self.assertIn(candidate["text"], book)
        self.assertIn("PENDING_INDEPENDENT_REVIEW", book)
        holdout = (ROOT / "reports/B04-C02.2-L4-B-HOLDOUT-PLAN.md").read_text(encoding="utf-8")
        self.assertIn("不生成、不使用、不公开正式 Holdout", holdout)
        for case in self.bundle["cases"]:
            self.assertIn(case["caseFamilyId"], holdout)

    def test_canonical_does_not_pretend_the_eight_codes_cover_the_facts(self):
        rows = [json.loads(line) for line in (self.root / "canonical-knowledge.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(rows), 96)
        self.assertTrue(all(row["expressibleFacts"] == [] for row in rows))
        self.assertTrue(all(row["unexpressibleFacts"] for row in rows))
        self.assertTrue(all(row["notUserIntelligenceExtraction"] for row in rows))
