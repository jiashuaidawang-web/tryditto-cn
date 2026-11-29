"""Offline evaluator and validator regressions. No model client is imported."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from questionnaire.b03a1_align import align_sample, relate  # noqa: E402
from questionnaire.b03a1_validate import validate_entailment  # noqa: E402
from questionnaire.run_b03a1 import execute  # noqa: E402


def _claim(dimension, polarity, object_text, span, epistemic="OBSERVED", subject="self", qualifiers=None, predicate="states"):
    return {
        "dimension": dimension, "subject": subject, "predicate": predicate, "object": object_text,
        "polarity": polarity, "epistemicState": epistemic, "qualifiers": qualifiers or [], "evidenceSpans": [span],
    }


class B03A1Tests(unittest.TestCase):
    def test_span_overlap_is_not_equivalence(self) -> None:
        source = "我想慢慢处成认真的关系。我想少约几次。"
        gold = _claim("INTENT", "positive", "认真关系", "我想慢慢处成认真的关系。", predicate="seeks")
        other = _claim("INTENT", "positive", "少约几次", "我想少约几次。", predicate="prefers")
        self.assertIsNone(relate(other, gold))
        self.assertEqual(relate(_claim("INTENT", "positive", "慢慢处成认真的关系", "我想慢慢处成认真的关系。", predicate="seeks"), gold), "SEMANTIC_EQUIVALENT")
        partial = _claim("PERSONA", "positive", "主要是记账", "我的班在河对岸急诊分诊，主要是记账。", predicate="works_as")
        occupation = _claim("PERSONA", "positive", "河对岸急诊分诊记账", "我的班在河对岸急诊分诊，主要是记账。", predicate="works_as")
        self.assertEqual(relate(partial, occupation), "NEEDS_ADJUDICATION")
        self.assertNotEqual(relate(other, gold), "SEMANTIC_EQUIVALENT")
        self.assertIn(source, source)

    def test_mixed_is_not_automatic_contradiction_and_duplicates_are_one_hit(self) -> None:
        gold = _claim("INTENT", "mixed", "尽快定下来，同时这半年不进入关系", "我想尽快定下来。可我又决定这半年不进入任何关系。", epistemic="CONFLICTED")
        half = _claim("INTENT", "positive", "尽快定下来", "我想尽快定下来。")
        self.assertNotEqual(relate(half, gold), "MODEL_ERROR")
        conflict = _claim("INTENT", "mixed", "尽快定下来与这半年不进入关系相互冲突", "我想尽快定下来。可我又决定这半年不进入任何关系。", epistemic="CONFLICTED")
        self.assertEqual(relate(conflict, gold), "SEMANTIC_EQUIVALENT")
        copy = _claim("INTENT", "positive", "慢慢处成认真的关系", "我想慢慢处成认真的关系。")
        target = _claim("INTENT", "positive", "认真关系", "我想慢慢处成认真的关系。")
        aligned = align_sample([copy, dict(copy)], [target])
        self.assertEqual(len(aligned["truePositive"]), 1)
        self.assertEqual(aligned["duplicates"], [1])

    def test_validator_regressions(self) -> None:
        painting = "我业余会画画，没有要对方一起。"
        claim = _claim("PERSONA", "positive", "画画", painting, qualifiers=["业余", "不要求对方一起"])
        self.assertNotEqual(validate_entailment(claim, painting)["status"], "CONTRADICTED")
        former = "对方以前抽过、现在已经不抽，我没有因此拒绝。"
        exception = _claim("BOUNDARY", "positive", "以前抽过、现在已经不抽", former, qualifiers=["不构成拒绝理由"])
        self.assertEqual(validate_entailment(exception, former)["status"], "PARTIALLY_SUPPORTED")
        owned = "这不是城北夜班病房的规定，是我的边界。"
        provenance = _claim("BOUNDARY", "positive", "个人边界", owned)
        self.assertNotEqual(validate_entailment(provenance, owned)["status"], "CONTRADICTED")
        unchecked = _claim("PERSONA", "positive", "外向", "我在书店记账。")
        self.assertEqual(validate_entailment(unchecked, "我在书店记账。")["status"], "UNVERIFIED")
        self.assertFalse(validate_entailment(unchecked, "我在书店记账。")["activates"])
        opposite = _claim("TASTE", "positive", "要求对方必须会做饭", "会做饭是好事，不是我筛人的条件。")
        self.assertEqual(validate_entailment(opposite, "会做饭是好事，不是我筛人的条件。")["status"], "CONTRADICTED")
        held_apart = _claim("TASTE", "negative", "画画", painting, predicate="要求对方一起", qualifiers=["没有"])
        self.assertNotEqual(validate_entailment(held_apart, painting)["status"], "CONTRADICTED")

    def test_replay_does_not_call_or_touch_the_original_run(self) -> None:
        original = ROOT / "runs/b03-a/20261129T100858Z-cf98370f/REPORT.md"
        before = original.read_bytes()
        frozen = (ROOT / "datasets/v2/development/references/claims.json").read_bytes()
        with tempfile.TemporaryDirectory() as directory:
            result = execute(run_root=Path(directory), write_index=False)
            execute(run_root=Path(directory) / "second", write_index=False)
        self.assertEqual(original.read_bytes(), before)
        self.assertEqual(result["apiCalls"], 0)
        self.assertEqual(result["rows"], 195)
        self.assertEqual((ROOT / "datasets/v2/development/references/claims.json").read_bytes(), frozen)


if __name__ == "__main__":
    unittest.main()
