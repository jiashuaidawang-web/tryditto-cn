"""E0 rule and context checks. The full baseline run is the experiment script."""

from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from relationship_b04.c4_scope_supplement import _metric_block  # noqa: E402
from relationship_b04.e0_rules import assess_pair  # noqa: E402
from relationship_b04.reasoning_context import model_input, resolve_sides, trust_problems  # noqa: E402


def claim(**overrides):
    payload = {
        "claimId": overrides.get("claimId", "c"),
        "ownerId": "a",
        "subject": "SELF",
        "dimension": "ACTIVITY",
        "predicate": "ACTIVITY",
        "object": "cooking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "critical": False,
        "strength": "FACT",
        "participation": "DOES",
        "motivation": "SOCIAL",
        "stance": None,
        "allowedPurposes": ["ROMANTIC_MATCH"],
        "provenance": "REVIEWED_SYNTHETIC",
        "evidenceRefs": ["e"],
        "scope": {"kind": "SELF_REPORT"},
    }
    payload.update(overrides)
    return payload


class RuleTests(unittest.TestCase):
    def test_missing_preference_fact_stays_unknown(self):
        owner = [claim(claimId="p", predicate="PREFERS", subject="PARTNER", object="music", evidenceRefs=["owner-p"])]
        counterpart = [claim(claimId="a", ownerId="b", object="cooking", evidenceRefs=["other-a"])]
        result = assess_pair("a__b__ROMANTIC_MATCH", "ROMANTIC_MATCH", "a", "b", owner, counterpart, "digest")
        preference = [item for item in result["preferenceSatisfaction"] if item["direction"] == "A_TO_B"]
        self.assertEqual(preference[0]["status"], "UNKNOWN")
        forward = next(item for item in result["directionAssessments"] if item["direction"] == "A_TO_B")
        self.assertNotEqual(forward["comparisonStatus"], "SUPPORTED")
        self.assertFalse(result["publishesMatch"])
        self.assertFalse(result["effectiveRecommendation"])
        self.assertNotIn("compatibilityScore", result)

    def test_explicit_decline_is_conflict_and_does_not_support_the_other_direction(self):
        owner = [claim(claimId="p", predicate="PREFERS", subject="PARTNER", object="music", evidenceRefs=["owner-p"])]
        counterpart = [claim(
            claimId="d",
            ownerId="b",
            predicate="ACTIVITY_INTENTION",
            object="music",
            stance="DECLINED",
            participation=None,
            evidenceRefs=["other-d"],
        )]
        result = assess_pair("a__b__ROMANTIC_MATCH", "ROMANTIC_MATCH", "a", "b", owner, counterpart, "digest")
        forward = next(item for item in result["directionAssessments"] if item["direction"] == "A_TO_B")
        backward = next(item for item in result["directionAssessments"] if item["direction"] == "B_TO_A")
        self.assertEqual(forward["dimensionStatus"]["PREFERENCE_SATISFACTION"], "CONFLICT")
        self.assertEqual(backward["dimensionStatus"]["PREFERENCE_SATISFACTION"], "NOT_APPLICABLE")

    def test_specific_willingness_is_required_for_a_shared_possibility(self):
        owner = [claim(claimId="a1", object="cooking", evidenceRefs=["ea"])]
        counterpart = [claim(claimId="b1", ownerId="b", object="cooking", evidenceRefs=["eb"])]
        result = assess_pair("a__b__ROMANTIC_MATCH", "ROMANTIC_MATCH", "a", "b", owner, counterpart, "digest")
        self.assertEqual(result["sharedPossibilities"], [])
        forward = next(item for item in result["directionAssessments"] if item["direction"] == "A_TO_B")
        self.assertEqual(forward["dimensionStatus"]["SIMILARITY"], "SUPPORTED")
        self.assertEqual(forward["comparisonStatus"], "UNKNOWN")
        owner.append(claim(claimId="a2", predicate="ACTIVITY_INTENTION", object="cooking", stance="WILLING", participation=None, evidenceRefs=["ea2"]))
        counterpart.append(claim(claimId="b2", ownerId="b", predicate="ACTIVITY_INTENTION", object="cooking", stance="WILLING", participation=None, evidenceRefs=["eb2"]))
        confirmed = assess_pair("a__b__ROMANTIC_MATCH", "ROMANTIC_MATCH", "a", "b", owner, counterpart, "digest")
        self.assertTrue(confirmed["sharedPossibilities"])
        self.assertTrue(all(item["status"] == "SUPPORTED" for item in confirmed["sharedPossibilities"]))

    def test_scope_b_keeps_slices_without_positives(self):
        labels = {
            "has-positive": {"p": "POSITIVE", "n": "NEGATIVE"},
            "empty-label": {"u": "UNJUDGED"},
        }
        orders = {"C1": {"has-positive": ["p"], "empty-label": ["u"]}}
        metrics = _metric_block(orders, labels, (1,))
        scope_a = metrics["C1"]["1"]["scopeA"]
        scope_b = metrics["C1"]["1"]["scopeB"]
        self.assertEqual(scope_a["slices"], 1)
        self.assertEqual(scope_b["slices"], 2)
        self.assertEqual(scope_a["precisionOnPositiveSlices"]["returned"], 1)
        self.assertEqual(scope_b["precisionOnAllLegalSlices"]["returned"], 2)


class ContextTests(unittest.TestCase):
    def test_verified_flag_does_not_authorize_a_missing_snapshot(self):
        problems, verified = trust_problems({"verified": True, "kind": "VERIFIED_DISCOVERY_KNOWLEDGE", "ownerId": "a"}, "2026-11-30T12:00:00")
        self.assertIn("SNAPSHOT_MISSING", problems)
        self.assertIsNone(verified)
        resolved = resolve_sides("b04-c02.1", {"verified": True, "ownerId": "a"}, {"verified": True, "ownerId": "b"}, clock="2026-11-30T12:00:00")
        self.assertEqual(resolved["status"], "NOT_READY")
        self.assertFalse(resolved["forgedAuthorization"])

    def test_model_input_drops_a_selection_slot(self):
        context = {"pairId": "p", "coverageSlot": "MUTUAL_PREFERENCE", "judgment": "SUPPORTED", "publishesMatch": False}
        projected = model_input(context)
        self.assertNotIn("coverageSlot", projected)
        self.assertNotIn("judgment", projected)
        self.assertEqual(projected["pairId"], "p")

    def test_digest_mismatch_blocks_a_copied_side(self):
        from relationship_b04.build_c02 import materialize_inputs
        from relationship_b04.discovery import C021_POOL_VERSION
        from questionnaire.paths import R08B
        import json

        stored = json.loads((R08B / "datasets/b04-c02.1/population.json").read_text(encoding="utf-8"))
        inputs = materialize_inputs(stored, pool_version=C021_POOL_VERSION)["inputs"]
        left = copy.deepcopy(next(iter(inputs.values())))
        right = copy.deepcopy(inputs[f"{left['candidateId']}>{left['ownerId']}>{left['purpose']}"])
        left["snapshot"]["sourceDigest"] = "0" * 64
        left["sourceDigest"] = left["snapshot"]["sourceDigest"]
        left["verified"] = True
        resolved = resolve_sides("b04-c02.1", left, right, clock="2026-11-30T12:00:00")
        self.assertEqual(resolved["status"], "NOT_READY")
        self.assertTrue(any("DIGEST" in reason for reason in resolved["reasons"]))
