"""Offline checks for equal-weight C4 fusion. No model call is made."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from relationship_b04.c4_execute import FUSION_ID, K_CONSTANT, WEIGHT, _tally, fuse_lanes  # noqa: E402


class C4FusionTests(unittest.TestCase):
    def test_single_lane_keeps_its_order(self):
        fused = fuse_lanes({"C1": ["b", "a", "c"]}, ("C1",), {"a", "b", "c"})
        self.assertEqual(fused["order"], ["b", "a", "c"])
        self.assertEqual(fused["weights"], [WEIGHT])
        self.assertEqual(fused["kConstant"], K_CONSTANT)
        self.assertFalse(fused["weightsFrozen"])
        self.assertEqual(fused["externalModelCalls"], 0)
        self.assertFalse(fused["publishesMatch"])

    def test_second_lane_can_enter_without_growing_the_decision_budget(self):
        fused = fuse_lanes(
            {"C1": ["a", "b"], "C2": ["c", "a"]},
            ("C1", "C2"),
            {"a", "b", "c", "outside"},
        )
        self.assertEqual(fused["order"][0], "a")
        self.assertIn("c", fused["order"])
        self.assertNotIn("outside", fused["order"])
        self.assertEqual(fused["order"][:1], ["a"])
        self.assertEqual(FUSION_ID, "b04-c04-equal-rrf-0.1")

    def test_ineligible_candidate_is_dropped(self):
        fused = fuse_lanes({"C1": ["blocked", "kept"]}, ("C1",), {"kept"})
        self.assertEqual(fused["order"], ["kept"])

    def test_unknown_and_unresolved_stay_separate(self):
        tally = _tally(["UNRESOLVED", "UNKNOWN", "UNRESOLVED"])
        self.assertEqual(tally["UNKNOWN"], 1)
        self.assertEqual(tally["UNRESOLVED"], 2)
        self.assertLess(list(tally).index("UNKNOWN"), list(tally).index("UNRESOLVED"))
