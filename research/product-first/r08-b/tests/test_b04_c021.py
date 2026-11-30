"""B04-C02.1 binary precision, evidence content binding, and legacy isolation."""

from __future__ import annotations

import ast
import copy
import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from relationship_b04.build_c01 import EXPERIMENT_AS_OF  # noqa: E402
from relationship_b04.build_c02 import materialize_inputs, write_c021_assets  # noqa: E402
from relationship_b04.discovery import assess_discovery_pair  # noqa: E402
from relationship_b04.evaluation import judged_at_k  # noqa: E402
from relationship_b04.knowledge import (  # noqa: E402
    claim_content_digest,
    claim_evidence_binding,
    evidence_digest,
    public_retrieval_view,
    verify_discovery_knowledge,
)

FROZEN_SHA256 = {
    "datasets/b04-c02/population.json": "4f115de43f204a37dbdea29ff312e17220023bc0e7bc35f7cc4a783c90749e08",
    "datasets/b04-c02/manifest.json": "6603366d86303372c4116c4c35d63e30b65b773a09a35e447dc7ea4e953cfbbe",
    "datasets/b04-c02/references/judgments.json": "2d59d4b5bcbbb0fb6413597e9c423c6c54666d63578d3c13c70cd41f05263625",
    "datasets/b04-c02/references/directional.json": "9f39a58dfa48389b0adab2a0a8a3b71dd60d1facecc5db739954fb1f98dc3cf9",
    "datasets/b04-c02/activity-relations.json": "46391ef7dd4f12a7b5dc5aad908d0e41f78cb2c20fa20ad383b7d18633411393",
    "reports/B04-C02-RETRIEVAL-RESULTS.json": "1d8b9ca19ff6d9caae7ce4a0e9ac60fb60c76965e80467c6890eabde590c193a",
    "reports/B04-C02-C0-SUMMARY.json": "4132d49107e9c8e3e92f035b775d4b52a8177df1bff26102c31a418f3319c859",
    "reports/B04-C02-REPORT.md": "bfb0611e842859c49a2a5396f72944c8a0cf18423393a60275a6593b96b4aa6b",
    "reports/B04-C02-TIMING.json": "1754190b3d7078198711c85155383b2b38436a9c4948b040dd4482044e7cdbb9",
    "datasets/b04-c01/population.json": "8680189856ef6fc88e78d3fc7ffa710018f245e10d3ebed7a0d7e072201a1e62",
}


def _bound_input() -> dict:
    claim = {
        "claimId": "c1",
        "ownerId": "u",
        "subject": "SELF",
        "dimension": "EXPERIENCE",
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
        "evidenceRefs": ["e1"],
        "scope": {"kind": "SELF_REPORT", "purpose": "ROMANTIC_MATCH"},
    }
    evidence = {
        "evidenceId": "e1",
        "ownerId": "u",
        "role": "OWNER_REQUIREMENT",
        "sourceType": "REVIEWED_SYNTHETIC",
        "ref": "c1",
    }
    record = {
        "claimId": "c1",
        "ownerId": "u",
        "objectCode": "ACTIVITY",
        "provenance": "REVIEWED_SYNTHETIC",
        "contentDigest": claim_content_digest(claim),
        "evidenceDigest": evidence_digest(["e1"]),
        "evidenceContentDigest": claim_evidence_binding(claim, {"e1": evidence}),
    }
    return {
        "ownerId": "u",
        "purpose": "ROMANTIC_MATCH",
        "claimProvenance": "REVIEWED_SYNTHETIC",
        "permittedClaimRefs": ["c1"],
        "knowledgeView": {"claims": [claim], "evidence": [evidence]},
        "snapshot": {"authorizedResearchClaims": [record]},
    }


class BinaryPrecisionTests(unittest.TestCase):
    def test_positive_and_negative(self) -> None:
        metric = judged_at_k(["a", "b"], {"a": "POSITIVE", "b": "NEGATIVE"}, 2)
        self.assertEqual(metric["binaryJudgedPrecision"]["value"], 0.5)
        self.assertEqual(metric["binaryJudgedCount"], 2)
        self.assertEqual(metric["completePrecision"]["status"], "OK")

    def test_positive_and_ambiguous_keeps_ambiguous_out_of_the_denominator(self) -> None:
        metric = judged_at_k(["a", "b"], {"a": "POSITIVE", "b": "AMBIGUOUS"}, 2)
        self.assertEqual(metric["binaryJudgedPrecision"]["value"], 1.0)
        self.assertEqual(metric["binaryJudgedCount"], 1)
        self.assertEqual(metric["ambiguousAtK"]["ambiguous"], 1)
        self.assertEqual(metric["completePrecision"]["status"], "UNRESOLVED")

    def test_negative_and_ambiguous(self) -> None:
        metric = judged_at_k(["a", "b"], {"a": "NEGATIVE", "b": "AMBIGUOUS"}, 2)
        self.assertEqual(metric["binaryJudgedPrecision"]["value"], 0.0)
        self.assertEqual(metric["binaryJudgedCount"], 1)
        self.assertEqual(metric["knownPositiveRecall"]["status"], "UNRESOLVED")
        self.assertEqual(metric["completePrecision"]["status"], "UNRESOLVED")

    def test_all_four_labels(self) -> None:
        metric = judged_at_k(
            ["p", "n", "a", "u"],
            {"p": "POSITIVE", "n": "NEGATIVE", "a": "AMBIGUOUS", "u": "UNJUDGED"},
            4,
        )
        self.assertEqual(metric["binaryJudgedPrecision"]["value"], 0.5)
        self.assertEqual(metric["binaryJudgedCount"], 2)
        self.assertEqual(metric["ambiguousAtK"]["ambiguous"], 1)
        self.assertEqual(metric["unjudgedAtK"]["unjudged"], 1)
        self.assertEqual(metric["completePrecision"]["status"], "UNRESOLVED")
        self.assertEqual(metric["knownPositiveMisses"], 0)

    def test_all_ambiguous_and_all_unjudged_and_empty(self) -> None:
        ambiguous = judged_at_k(["a"], {"a": "AMBIGUOUS"}, 1)
        unjudged = judged_at_k(["a"], {}, 1)
        empty = judged_at_k([], {"a": "POSITIVE"}, 1)
        unlabeled = judged_at_k(["a", "b"], {"a": "AMBIGUOUS", "b": "UNJUDGED"}, 2)
        for metric in (ambiguous, unjudged, empty, unlabeled):
            self.assertEqual(metric["binaryJudgedPrecision"]["status"], "UNRESOLVED")
            self.assertEqual(metric["binaryJudgedCount"], 0)
            self.assertEqual(metric["completePrecision"]["status"], "UNRESOLVED")
        self.assertEqual(empty["reason"], "empty ranking")
        self.assertEqual(empty["knownPositiveMisses"], 1)


class EvidenceBindingTests(unittest.TestCase):
    def test_each_evidence_tamper_fails_closed(self) -> None:
        intact = verify_discovery_knowledge(_bound_input())
        self.assertTrue(intact["ok"])
        self.assertFalse(intact["exposesHardBoundaryText"])

        def mutate(change) -> dict:
            item = copy.deepcopy(_bound_input())
            change(item)
            return verify_discovery_knowledge(item)

        source = mutate(lambda item: item["knowledgeView"]["evidence"][0].__setitem__("sourceType", "OTHER"))
        role = mutate(lambda item: item["knowledgeView"]["evidence"][0].__setitem__("role", "OTHER"))
        ref = mutate(lambda item: item["knowledgeView"]["evidence"][0].__setitem__("ref", "other-claim"))
        owner = mutate(lambda item: item["knowledgeView"]["evidence"][0].__setitem__("ownerId", "other"))
        for result in (source, role, ref, owner):
            self.assertFalse(result["ok"])
            self.assertIn("EVIDENCE_CONTENT_MISMATCH", result["problems"])
        self.assertIn("CROSS_USER_EVIDENCE", owner["problems"])

        replaced = copy.deepcopy(_bound_input())
        other = dict(replaced["knowledgeView"]["evidence"][0])
        other["evidenceId"] = "e2"
        other["ref"] = "e2"
        replaced["knowledgeView"]["evidence"].append(other)
        claim = replaced["knowledgeView"]["claims"][0]
        claim["evidenceRefs"] = ["e2"]
        record = replaced["snapshot"]["authorizedResearchClaims"][0]
        record["contentDigest"] = claim_content_digest(claim)
        record["evidenceDigest"] = evidence_digest(["e2"])
        replaced_result = verify_discovery_knowledge(replaced)
        self.assertFalse(replaced_result["ok"])
        self.assertIn("EVIDENCE_CONTENT_MISMATCH", replaced_result["problems"])

        missing = copy.deepcopy(_bound_input())
        missing["knowledgeView"]["evidence"] = []
        missing_result = verify_discovery_knowledge(missing)
        self.assertFalse(missing_result["ok"])
        self.assertIn("EVIDENCE_MISMATCH", missing_result["problems"])

        duplicate = copy.deepcopy(_bound_input())
        duplicate["knowledgeView"]["evidence"].append(dict(duplicate["knowledgeView"]["evidence"][0]))
        self.assertIn("DUPLICATE_EVIDENCE_ID", verify_discovery_knowledge(duplicate)["problems"])

        legacy = copy.deepcopy(_bound_input())
        del legacy["snapshot"]["authorizedResearchClaims"][0]["evidenceContentDigest"]
        legacy_result = verify_discovery_knowledge(legacy)
        self.assertFalse(legacy_result["ok"])
        self.assertIn("LEGACY_UNBOUND", legacy_result["problems"])
        self.assertEqual(legacy_result["eligibilityClaims"], [])
        with self.assertRaises(ValueError):
            public_retrieval_view(legacy_result)

    def test_frozen_c02_snapshot_is_legacy_unbound(self) -> None:
        stored = json.loads((ROOT / "datasets/b04-c02/population.json").read_text(encoding="utf-8"))
        inputs = materialize_inputs(stored)["inputs"]
        left = inputs["c01-u01>c01-u02>ROMANTIC_MATCH"]
        right = inputs["c01-u02>c01-u01>ROMANTIC_MATCH"]
        verified = verify_discovery_knowledge(left)
        self.assertIn("LEGACY_UNBOUND", verified["problems"])
        pair = assess_discovery_pair(left, right, as_of=EXPERIMENT_AS_OF)
        self.assertFalse(pair["mayEnterDiscoveryPool"])
        self.assertIn("LEGACY_UNBOUND", pair["reasonCodes"])


class LegacyIsolationTests(unittest.TestCase):
    def test_new_research_functions_do_not_call_the_draft(self) -> None:
        protected = {
            "persona_similarity",
            "preference_satisfaction",
            "structured_hybrid",
            "rank_persona",
            "rank_preference",
            "rank_hybrid",
            "experience_opportunities",
            "rank_experience",
            "fuse_partial_c1_c3",
        }
        tree = ast.parse((ROOT / "src/relationship_b04/retrieval.py").read_text(encoding="utf-8"))
        offenders = []
        for node in tree.body:
            if not isinstance(node, ast.FunctionDef) or node.name not in protected:
                continue
            for child in ast.walk(node):
                if isinstance(child, ast.Call):
                    func = child.func
                    name = func.id if isinstance(func, ast.Name) else getattr(func, "attr", "")
                    if name == "draft_experience_opportunity":
                        offenders.append(node.name)
        builder = (ROOT / "src/relationship_b04/build_c02.py").read_text(encoding="utf-8")
        self.assertEqual(offenders, [])
        self.assertNotIn("draft_experience_opportunity", builder)


class RevisionRunTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.files = write_c021_assets()
        cls.results = json.loads(cls.files["reports/B04-C02.1-RETRIEVAL-RESULTS.json"])
        cls.summary = json.loads(cls.files["reports/B04-C02.1-C0-SUMMARY.json"])
        cls.reconciliation = json.loads(cls.files["reports/B04-C02.1-PRECISION-RECONCILIATION.json"])

    def test_frozen_assets_and_revised_metrics(self) -> None:
        for relative, digest in FROZEN_SHA256.items():
            self.assertEqual(hashlib.sha256((ROOT / relative).read_bytes()).hexdigest(), digest, relative)
        self.assertEqual(self.summary["eligiblePairs"], 784)
        self.assertTrue(self.summary["reconciliation"]["c02EligibleUnchanged"])
        self.assertTrue(self.summary["reconciliation"]["c01"]["unchanged"])
        self.assertTrue(self.results["rankingsMatchFrozenC02"])
        self.assertFalse(self.results["weightsChanged"])
        self.assertFalse(self.results["winnerDeclared"])
        self.assertFalse(self.results["publishesMatch"])
        self.assertEqual(self.results["externalModelCalls"], 0)
        self.assertEqual(self.results["externalEmbeddingCalls"], 0)
        self.assertEqual(self.results["c2"], "NOT_RUN")
        self.assertNotEqual(self.results["configSha256"], "655fc7a7c8fe2d074c368160cc2d65e435091cbb9b727fa3f7197e5b9e72fb49")
        self.assertTrue(self.reconciliation["rankingsMatchFrozenC02"])
        for method, per_k in self.results["metrics"]["methods"].items():
            for k in ("5", "10", "20"):
                row = per_k[k]
                self.assertEqual(row["eligibilityViolationMacro"]["value"], 0.0, (method, k))
                self.assertEqual(row["completePrecision"], "UNRESOLVED", (method, k))
                self.assertIn("binaryJudgedPrecisionMacro", row)
                self.assertIn("ambiguousAtKMacro", row)
                compared = self.reconciliation["methods"][method][k]
                self.assertTrue(compared["withdrawnDenominatorMatchesC02"], (method, k))
        population = json.loads((ROOT / "datasets/b04-c02.1/population.json").read_text(encoding="utf-8"))
        self.assertIn("evidenceContentDigest", json.dumps(population["snapshots"]))
        self.assertNotIn("provisionalRecommendation", json.dumps(population))
