"""B03-A selection, validation, and scoring. No model is called."""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from questionnaire.b03a_prompt import user_message  # noqa: E402
from questionnaire.b03a_score import pair_label, score_sample  # noqa: E402
from questionnaire.b03a_select import build_pilot, model_inputs  # noqa: E402
from questionnaire.b03a_validate import validate_claim  # noqa: E402
from questionnaire.dataset_freeze_v2 import verify_dataset_v2  # noqa: E402
from questionnaire.paths import DATASETS, ROOT as REPO  # noqa: E402
from questionnaire.run_b03a import execute  # noqa: E402


class B03ATests(unittest.TestCase):
    def test_pilot_is_bounded_and_hides_references(self) -> None:
        before = (DATASETS / "v2/development/references/claims.json").read_bytes()
        pilot = build_pilot()
        self.assertEqual(len(pilot["samples"]), 20)
        self.assertEqual((DATASETS / "v2/development/references/claims.json").read_bytes(), before)
        verify_dataset_v2(REPO)
        exposed = json_dumps(model_inputs(pilot))
        self.assertNotIn("objectCode", exposed)
        self.assertNotIn("PROVISIONAL", exposed)
        self.assertNotIn("v2d-", exposed)
        message = user_message("dealbreakers", pilot["samples"][0]["text"])
        self.assertNotIn("objectCode", message)
        inferred = [claim for sample in pilot["samples"] for claim in sample["references"] if claim["epistemicState"] == "INFERRED"]
        self.assertEqual(len(inferred), 1)
        disputed = [claim for claim in pilot["samples"][0]["references"] if claim.get("referenceDispute")]
        self.assertTrue(disputed)

    def test_location_scope_and_confirmation(self) -> None:
        source = "我在城北夜班病房不抽烟。"
        preserved = {
            "dimension": "PERSONA", "subject": "self", "predicate": "denies", "object": "在城北夜班病房不抽烟",
            "polarity": "negative", "modality": "negated", "qualifiers": ["location:城北夜班病房"],
            "evidenceSpans": [source], "epistemicState": "OBSERVED", "scope": "EXPRESSED_BY_USER",
        }
        gold = {
            "claimId": "g", "dimension": "PERSONA", "subject": "self", "predicate": "denies", "object": "does not smoke",
            "polarity": "negative", "qualifiers": [], "evidenceSpans": [source], "epistemicState": "OBSERVED",
            "acceptableEquivalents": [],
        }
        self.assertEqual(pair_label(preserved, gold), "NEEDS_ADJUDICATION")
        widened = dict(preserved, object="任何场所都不抽烟", qualifiers=[])
        self.assertEqual(pair_label(widened, gold), "MISSING_QUALIFIER")
        confirmed = dict(preserved, confirmationState="USER_CONFIRMED")
        decision = validate_claim(confirmed, source)
        self.assertFalse(decision["accepted"])
        self.assertTrue(decision["unauthorizedConfirmation"])
        self.assertEqual(decision["candidate"]["confirmationState"], "UNCONFIRMED")
        forged = dict(preserved, evidenceSpans=["EVIDENCE-404"])
        self.assertFalse(validate_claim(forged, source)["accepted"])

    def test_negation_cannot_support_the_opposite(self) -> None:
        source = "会做饭是好事，不是我筛人的条件。"
        claim = {
            "dimension": "TASTE", "subject": "partner", "predicate": "requires", "object": "要求对方必须会做饭",
            "polarity": "positive", "modality": "stated", "qualifiers": [],
            "evidenceSpans": [source], "epistemicState": "OBSERVED", "scope": "EXPRESSED_BY_USER",
        }
        self.assertEqual(validate_claim(claim, source)["entailment"], "CONTRADICTED")

    def test_semantic_equivalent_is_not_exact_string(self) -> None:
        source = "会做饭是好事，不是我筛人的条件。"
        model = {
            "dimension": "TASTE", "subject": "self", "predicate": "welcomes", "object": "会做饭是好事，不是我筛人的条件。",
            "polarity": "positive", "qualifiers": ["not_a_rejection"], "evidenceSpans": [source], "epistemicState": "OBSERVED",
        }
        gold = {
            "claimId": "g", "dimension": "TASTE", "subject": "self", "object": "partner who cooks", "polarity": "positive",
            "qualifiers": [], "evidenceSpans": [source], "epistemicState": "OBSERVED", "acceptableEquivalents": [],
        }
        self.assertEqual(pair_label(model, gold), "SEMANTIC_EQUIVALENT")
        scored = score_sample({"sampleId": "x", "taskType": "FULL_EXTRACTION", "references": [gold]}, [model], {0})
        self.assertEqual(scored["validated"]["recallHits"], 1)

    def test_execute_without_budget_does_not_call(self) -> None:
        previous = os.environ.pop("B03A_BUDGET_APPROVED", None)
        try:
            with self.assertRaises(SystemExit):
                execute()
        finally:
            if previous is not None:
                os.environ["B03A_BUDGET_APPROVED"] = previous


def json_dumps(payload) -> str:
    import json
    return json.dumps(payload, ensure_ascii=False)


if __name__ == "__main__":
    unittest.main()
