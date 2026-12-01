"""Offline checks for the L4-B execution plan. No embedding call is made."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from relationship_b04.l4b_execute import prepare  # noqa: E402


class L4BExecutePlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = prepare()

    def test_eligibility_matches_the_frozen_reference(self):
        eligibility = self.plan["eligibility"]
        self.assertEqual(eligibility["recomputed"], {"ELIGIBLE": 288, "WAIT": 48, "REJECT": 48})
        self.assertTrue(eligibility["trackRFormalRecallAllowed"])
        self.assertTrue(eligibility["restrictedSyntheticOneDirection"])
        self.assertFalse(eligibility["bilateralRealAuthorization"])

    def test_review_overlay_matches_the_named_texts(self):
        self.assertTrue(self.plan["overlay"]["written"])
        self.assertEqual(self.plan["overlay"]["items"][0]["status"], "REVIEWED_BY_CHATGPT")
        self.assertEqual(self.plan["overlay"]["items"][1]["status"], "REVIEW_DISPUTED")

    def test_request_plan_stays_inside_the_budget(self):
        self.assertTrue(self.plan["plan"]["withinBudget"])
        self.assertEqual(self.plan["plan"]["scope"], "FULL")
        self.assertEqual(self.plan["plan"]["hypothesisLeakDigests"], [])
        self.assertLessEqual(self.plan["plan"]["uniqueTexts"], 2048)
        self.assertTrue(self.plan["audit"]["oracleIsNotIndependentGold"])
