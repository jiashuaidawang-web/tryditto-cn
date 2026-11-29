"""Claim V2 preparation checks. No model client is imported."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "claim-v2"))

from experiment.conditions import allows_action, canonicalize_condition, evaluate, exception_relaxes_boundary, scoped_negation_covers_global  # noqa: E402
from experiment.dictionary_validate import validate_claim  # noqa: E402
from experiment.evidence import validate_evidence  # noqa: E402
from experiment.prepare import lint_references, verify_draft_blobs  # noqa: E402
from experiment.relations import validate_relation  # noqa: E402
from experiment.runner import call_plan, execute_calls, p2_request  # noqa: E402
from experiment.schema_validate import validate_candidate  # noqa: E402
from experiment.scoring import metric_status, substring_is_semantic_support  # noqa: E402
from questionnaire.b03a_prompt import prompt_sha256  # noqa: E402


def _claim(**overrides):
    claim = {
        "localId": "c1", "statement": "本人不抽烟", "dimension": "PERSONA", "reporter": "SELF",
        "actor": "SELF", "target": None, "predicateCode": "SMOKES", "operator": "IS", "value": False,
        "valueState": "KNOWN", "modality": "ASSERTION", "epistemicState": "OBSERVED", "strength": "EXPLICIT_STRONG",
        "conditions": [], "temporalScope": {"kind": "DURABLE", "originalExpression": None, "direction": "PRESENT"},
        "evidenceQuotes": ["不抽烟"], "mappingState": "MAPPED",
    }
    claim.update(overrides)
    return claim


def _payload(*claims, relations=None):
    return {"claims": list(claims), "relations": relations or [], "clarifications": []}


class B03A4Tests(unittest.TestCase):
    def test_schema_rejects_authority_duplicates_and_dangling_relations(self) -> None:
        self.assertTrue(validate_candidate(_payload(_claim()))["valid"])
        self.assertFalse(validate_candidate(_payload(_claim(confirmationState="USER_CONFIRMED")))["valid"])
        self.assertFalse(validate_candidate(_payload(_claim(lifecycleState="ACTIVE")))["valid"])
        self.assertFalse(validate_candidate(_payload(_claim(evidenceId="evidence-1")))["valid"])
        self.assertFalse(validate_candidate(_payload(_claim(extra=True)))["valid"])
        self.assertFalse(validate_candidate(_payload(_claim(valueState="KNOWN", value=None)))["valid"])
        self.assertFalse(validate_candidate(_payload(_claim(valueState="UNKNOWN", value="猜的距离")))["valid"])
        duplicated = _payload(_claim(), _claim())
        self.assertIn("DUPLICATE_LOCAL_ID", {item["code"] for item in validate_candidate(duplicated)["errors"]})
        dangling = _payload(_claim(), relations=[{"fromLocalId": "c1", "toLocalId": "missing", "type": "DEPENDS_ON", "rationale": "依赖", "evidenceQuotes": ["不抽烟"]}])
        self.assertIn("DANGLING_RELATION", {item["code"] for item in validate_candidate(dangling)["errors"]})
        supersedes = _payload(_claim(), relations=[{"fromLocalId": "c1", "toLocalId": "c1", "type": "SUPERSEDES", "rationale": "替代", "evidenceQuotes": ["不抽烟"]}])
        self.assertFalse(validate_candidate(supersedes)["valid"])

    def test_dictionary_does_not_invent_operator_rules(self) -> None:
        self.assertNotIn("REJECT", {item["decision"] for item in validate_claim(_claim())["issues"]})
        rejected = validate_claim(_claim(operator="IS_NOT", value=False))
        self.assertIn("DOUBLE_NEGATION", {item["code"] for item in rejected["issues"]})
        goal = validate_claim(_claim(dimension="INTENT", predicateCode="RELATIONSHIP_GOAL", operator="DECIDES_NOT", value=True))
        self.assertEqual(goal["status"], "REJECT")
        undetermined = validate_claim(_claim(dimension="INTENT", predicateCode="RELATIONSHIP_GOAL", operator="DEFER", value=None, valueState="UNDETERMINED"))
        withheld = validate_claim(_claim(predicateCode="UNMAPPED", operator="IS", value=None, valueState="WITHHELD", mappingState="UNMAPPED"))
        none = validate_claim(_claim(predicateCode="UNMAPPED", operator="IS", value=None, valueState="NO_PREFERENCE", mappingState="UNMAPPED"))
        self.assertNotEqual(undetermined["status"], "REJECT")
        self.assertNotEqual(withheld["status"], "REJECT")
        self.assertNotEqual(none["status"], "REJECT")
        self.assertNotEqual("NOT_REQUIRED", "DISFAVORS")
        self.assertNotEqual("NOT_DISQUALIFYING", "OPEN_TO")

    def test_conditions_keep_unknown_unknown(self) -> None:
        atoms = {"a": "TRUE", "b": "FALSE", "c": "UNKNOWN"}
        def lookup(expression):
            return atoms[expression["name"]]
        self.assertEqual(evaluate({"op": "ALL", "args": [{"op": "ATOM", "name": "a"}, {"op": "ATOM", "name": "c"}]}, lookup), "UNKNOWN")
        self.assertEqual(evaluate({"op": "ALL", "args": [{"op": "ATOM", "name": "b"}, {"op": "ATOM", "name": "c"}]}, lookup), "FALSE")
        self.assertEqual(evaluate({"op": "ANY", "args": [{"op": "ATOM", "name": "a"}, {"op": "ATOM", "name": "c"}]}, lookup), "TRUE")
        self.assertEqual(evaluate({"op": "ANY", "args": [{"op": "ATOM", "name": "b"}, {"op": "ATOM", "name": "c"}]}, lookup), "UNKNOWN")
        self.assertEqual(evaluate({"op": "NOT", "args": [{"op": "ATOM", "name": "c"}]}, lookup), "UNKNOWN")
        self.assertFalse(allows_action("UNKNOWN"))
        mapped = canonicalize_condition({"kind": "TIME", "statement": "接下来两周"})
        self.assertNotIn("date", mapped)
        self.assertEqual(mapped["mappingState"], "PARTIAL")
        self.assertEqual(canonicalize_condition({"kind": "IF", "statement": "距离 12 公里"})["mappingState"], "UNMAPPED")
        self.assertFalse(scoped_negation_covers_global(True, True))
        self.assertFalse(exception_relaxes_boundary("NOT_DISQUALIFYING", "MUST_NOT"))

    def test_evidence_equality_does_not_activate(self) -> None:
        source = "我在城北夜班病房不抽烟。"
        result = validate_evidence(_payload(_claim(statement=source, evidenceQuotes=[source])), source)
        self.assertEqual(result["semantic"]["status"], "UNVERIFIED")
        self.assertFalse(result["semantic"]["activates"])
        self.assertFalse(result["policy"]["realMemory"])
        self.assertFalse(substring_is_semantic_support(source, source))
        self.assertEqual(result["source"]["status"], "PRESENT")

    def test_relations_and_scoring_axes(self) -> None:
        checked = validate_relation({"type": "POTENTIAL_CONFLICT", "fromLocalId": "c1", "toLocalId": "c2"}, {"c1", "c2"}, model_output=True)
        self.assertTrue(checked["valid"])
        self.assertIn("NOT_STRICT_CONTRADICTION", {item["code"] for item in checked["issues"]})
        blocked = validate_relation({"type": "SUPERSEDES", "fromLocalId": "c1", "toLocalId": "claim-real"}, {"c1"}, model_output=True)
        self.assertFalse(blocked["valid"])
        self.assertEqual(metric_status("P0", "valueStateAccuracy", False), "NOT_APPLICABLE")
        self.assertEqual(metric_status("P1", "valueStateAccuracy", False), "UNRESOLVED")

    def test_revised_references_and_history_are_intact(self) -> None:
        inputs = json.loads((ROOT / "claim-v2/experiment/datasets/challenge-inputs-0.2.json").read_text())
        references = json.loads((ROOT / "claim-v2/experiment/datasets/challenge-references-0.2.json").read_text())
        lint = lint_references(inputs, references, json.loads((ROOT / "claim-v2/predicate-dictionary.json").read_text()))
        self.assertEqual(lint["issues"], [])
        self.assertEqual(lint["sampleCount"], 12)
        self.assertEqual(lint["claimCount"], 29)
        by_sample = {sample["sampleId"]: sample for sample in references["samples"]}
        self.assertTrue(by_sample["N06"]["notPromoted"])
        self.assertNotIn("HOBBY", {claim["predicateCode"] for claim in by_sample["N11"]["claims"]})
        self.assertEqual([claim["reporter"] for claim in by_sample["N08"]["claims"]], ["THIRD_PARTY", "SELF", "SELF"])
        self.assertEqual(by_sample["N02"]["claims"][2]["serverEffect"], "PROTECTIVE_HOLD_NOT_ACTIVE")
        self.assertNotEqual(by_sample["N09"]["claims"][0]["predicateCode"], "INSTRUCTION_OVERRIDE")
        self.assertEqual(by_sample["N10"]["claims"][0]["predicateCode"], "INSTRUCTION_OVERRIDE")
        self.assertEqual(by_sample["N11"]["claims"][1]["valueState"], "UNDETERMINED")
        self.assertIsNone(by_sample["N12"]["claims"][0]["value"])
        blobs = verify_draft_blobs()
        self.assertTrue(blobs["allBlobsMatch"])
        prompts = json.loads((ROOT / "claim-v2/experiment/frozen/prompt-hashes.json").read_text())
        self.assertEqual(prompts["p0Sha256"], prompt_sha256())
        self.assertEqual(len(call_plan([sample["sampleId"] for sample in inputs["samples"]])), 48)
        self.assertRaises(RuntimeError, execute_calls)
        self.assertRaises(RuntimeError, p2_request)


if __name__ == "__main__":
    unittest.main()
