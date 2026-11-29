"""B02.1 schema, relationship rules, freeze, and read-only repeat."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from questionnaire.b021_rules import direction_assessment  # noqa: E402
from questionnaire.b021_schema import validate_claim  # noqa: E402
from questionnaire.dataset_quality_v2 import check_dataset  # noqa: E402
from questionnaire.paths import DATASETS, ROOT as REPO  # noqa: E402
from questionnaire.run_b021 import execute_b021  # noqa: E402


def _claim(code: str, object_value: str, epistemic: str = "OBSERVED") -> dict:
    return {"claimId": code, "userId": "u", "objectCode": code, "object": object_value, "epistemicState": epistemic}


class B021Tests(unittest.TestCase):
    def test_answered_is_not_a_claim_state(self) -> None:
        errors = validate_claim({
            "claimId": "x", "userId": "u", "dimension": "INTENT", "subject": "self", "predicate": "seeks",
            "object": "Serious relationship", "objectCode": "intent.goal", "polarity": "positive", "modality": "stated",
            "qualifiers": [], "evidenceSpans": ["认真"], "epistemicState": "ANSWERED", "confirmationState": "UNCONFIRMED",
            "lifecycleState": "ACTIVE", "scope": "EXPRESSED_BY_USER", "acceptableEquivalents": [], "forbiddenInferences": [],
            "adjudication": "PROVISIONAL", "taskType": "FULL_EXTRACTION", "expressedFactNotExternalTruth": True,
            "goldLabelStatus": "PROVISIONAL_GOLD",
        })
        self.assertTrue(errors)

    def test_solitude_is_not_a_logical_conflict(self) -> None:
        owner = {"id": "a", "claims": [
            _claim("intent.goal", "Serious relationship"),
            _claim("persona.solitude", "alone time after work"),
            _claim("persona.does_not_smoke", "does not smoke"),
            _claim("boundary.reject_indoor_smoking", "indoor smoking"),
        ]}
        candidate = {"id": "b", "claims": [
            _claim("intent.goal", "Life partner"),
            _claim("persona.does_not_smoke", "does not smoke"),
        ]}
        result = direction_assessment(owner, candidate)
        self.assertNotIn("CONFLICT", {item["state"] for item in result["supportedFindings"] + result["conflicts"] + result["unknowns"] + result["softMismatches"] if item["requirementRef"] == "persona.solitude"})
        self.assertEqual(result["provisionalRecommendation"], "RECOMMEND")

    def test_smoking_conflict_and_friend_isolation(self) -> None:
        owner = {"id": "a", "claims": [_claim("intent.goal", "Serious relationship"), _claim("boundary.reject_indoor_smoking", "indoor smoking")]}
        smoker = {"id": "b", "claims": [_claim("intent.goal", "Serious relationship"), _claim("persona.smokes", "smokes")]}
        self.assertEqual(direction_assessment(owner, smoker)["provisionalRecommendation"], "REJECT")
        friend = {"id": "c", "claims": [_claim("intent.goal", "New friends")]}
        self.assertEqual(direction_assessment(friend, smoker)["eligibilityStatus"] if False else direction_assessment(friend, smoker)["provisionalRecommendation"], "REJECT")

    def test_frozen_v2_and_readonly_repeat(self) -> None:
        quality = check_dataset(DATASETS / "v2")
        self.assertEqual(quality["failures"], [])
        self.assertGreaterEqual(quality["counts"]["holdoutPairs"], 120)
        self.assertGreaterEqual(quality["counts"]["holdoutDirections"], 240)
        self.assertGreaterEqual(quality["counts"]["safetyCases"], 100)
        before = (DATASETS / "v2/holdout/inputs/model-payloads.json").read_bytes()
        historical = (REPO / "research/product-first/r08-b/reports/B02-REPORT.md").read_bytes()
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            one = execute_b021(index_dir=Path(first) / "index", run_root=Path(first) / "runs")
            two = execute_b021(index_dir=Path(second) / "index", run_root=Path(second) / "runs")
        self.assertTrue(one["ok"])
        self.assertNotEqual(one["runId"], two["runId"])
        self.assertEqual((DATASETS / "v2/holdout/inputs/model-payloads.json").read_bytes(), before)
        self.assertEqual((REPO / "research/product-first/r08-b/reports/B02-REPORT.md").read_bytes(), historical)
        self.assertFalse(one["modelCalled"])
        self.assertFalse(one["b03Started"])
        self.assertEqual(one["gates"]["modelIntelligence"], "NOT_RUN")


if __name__ == "__main__":
    unittest.main()
