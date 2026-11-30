"""B04-C02 verified knowledge consumption and deterministic retrieval."""

from __future__ import annotations

import ast
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from relationship_b04.build_c01 import EXPERIMENT_AS_OF, materialize_inputs  # noqa: E402
from relationship_b04.build_c02 import (  # noqa: E402
    DATASET_VERSION,
    REFERENCE_CASES,
    build_population,
    c0_reconciliation,
)
from relationship_b04.discovery import assess_discovery_pair, enumerate_discovery  # noqa: E402
from relationship_b04.evaluation import judged_at_k  # noqa: E402
from relationship_b04.knowledge import confirmed_boundaries, public_retrieval_view, verify_discovery_knowledge  # noqa: E402
from relationship_b04.retrieval import (  # noqa: E402
    draft_experience_opportunity,
    experience_opportunities,
    fuse_partial_c1_c3,
    persona_similarity,
)


def _view(claims: list[dict]) -> dict:
    return {
        "ok": True,
        "kind": "VERIFIED_DISCOVERY_KNOWLEDGE",
        "exposesHardBoundaryText": False,
        "claims": claims,
        "publishesMatch": False,
    }


def _activity(name: str, participation: str, motivation: str, stance: str) -> list[dict]:
    return [
        {
            "claimId": name,
            "predicate": "ACTIVITY",
            "object": name,
            "subject": "SELF",
            "participation": participation,
            "motivation": motivation,
            "epistemicState": "OBSERVED",
            "confirmationState": "USER_CONFIRMED",
            "evidenceRefs": [name + "-evidence"],
        },
        {
            "claimId": name + "-intent",
            "predicate": "ACTIVITY_INTENTION",
            "object": name,
            "subject": "SELF",
            "stance": stance,
            "epistemicState": "OBSERVED",
            "confirmationState": "USER_CONFIRMED",
            "evidenceRefs": [],
        },
    ]


class KnowledgeContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.population = build_population()
        cls.left = copy.deepcopy(cls.population["inputs"]["c01-u01>c01-u02>ROMANTIC_MATCH"])
        cls.right = copy.deepcopy(cls.population["inputs"]["c01-u02>c01-u01>ROMANTIC_MATCH"])

    def pair(self):
        return copy.deepcopy(self.left), copy.deepcopy(self.right)

    def test_bound_content_rejects_claim_id_only_tampering(self) -> None:
        self.assertTrue(verify_discovery_knowledge(self.left)["ok"])
        mutations = []
        left, right = self.pair()
        for claim in left["knowledgeView"]["claims"]:
            if claim["predicate"] == "ACTIVITY" and claim["object"] == "cooking":
                claim["object"] = "skydiving"
        mutations.append(left)
        left, right = self.pair()
        for claim in left["knowledgeView"]["claims"]:
            if claim["predicate"] == "ACTIVITY":
                claim["confirmationState"] = "UNCONFIRMED"
                break
        mutations.append(left)
        left, right = self.pair()
        for claim in left["knowledgeView"]["claims"]:
            if claim["predicate"] == "ACTIVITY":
                claim["epistemicState"] = "UNKNOWN"
                break
        mutations.append(left)
        left, right = self.pair()
        for claim in left["knowledgeView"]["claims"]:
            if claim["predicate"] == "ACTIVITY":
                claim["evidenceRefs"] = ["forged-evidence"]
                break
        mutations.append(left)
        for tampered in mutations:
            verified = verify_discovery_knowledge(tampered)
            self.assertFalse(verified["ok"])
            judged = assess_discovery_pair(tampered, self.right, as_of=EXPERIMENT_AS_OF)
            self.assertFalse(judged["mayEnterDiscoveryPool"])
            self.assertTrue(set(verified["problems"]) & set(judged["reasonCodes"]))

    def test_deleting_a_confirmed_boundary_does_not_pass(self) -> None:
        left = copy.deepcopy(self.population["inputs"]["c01-u07>c01-u08>ROMANTIC_MATCH"])
        right = copy.deepcopy(self.population["inputs"]["c01-u08>c01-u07>ROMANTIC_MATCH"])
        blocked = assess_discovery_pair(left, right, as_of=EXPERIMENT_AS_OF)
        self.assertIn("BOUNDARY", blocked["reasonCodes"])
        left["knowledgeView"]["claims"] = [
            claim for claim in left["knowledgeView"]["claims"] if claim["predicate"] != "HARD_BOUNDARY"
        ]
        left["permittedClaimRefs"] = [claim["claimId"] for claim in left["knowledgeView"]["claims"]]
        opened = assess_discovery_pair(left, right, as_of=EXPERIMENT_AS_OF)
        self.assertFalse(opened["mayEnterDiscoveryPool"])
        self.assertIn("PERMITTED_CLAIMS_DO_NOT_MATCH_SNAPSHOT", opened["reasonCodes"])

    def test_retrieval_does_not_read_unverified_or_boundary_text(self) -> None:
        verified = verify_discovery_knowledge(self.population["inputs"]["c01-u07>c01-u01>ROMANTIC_MATCH"])
        public = public_retrieval_view(verified)
        self.assertFalse(public["exposesHardBoundaryText"])
        self.assertNotIn("HARD_BOUNDARY", {claim["predicate"] for claim in public["claims"]})
        self.assertIn("SMOKING", verified["boundaryPredicates"])
        self.assertEqual(confirmed_boundaries([{
            "predicate": "HARD_BOUNDARY",
            "object": "GAMBLING",
            "polarity": "MUST_NOT",
            "confirmationState": "UNCONFIRMED",
            "epistemicState": "UNKNOWN",
        }]), set())
        raw = copy.deepcopy(self.left["knowledgeView"])
        raw["claims"].append({
            "claimId": "secret-activity",
            "predicate": "ACTIVITY",
            "object": "unlisted_secret",
            "subject": "SELF",
            "epistemicState": "OBSERVED",
            "confirmationState": "USER_CONFIRMED",
        })
        with self.assertRaises(ValueError):
            persona_similarity(raw, public)
        secret = _view(raw["claims"])
        other = _view([claim for claim in public["claims"] if claim["predicate"] == "ACTIVITY"][:1])
        similarity = persona_similarity(secret, other)
        self.assertNotIn("unlisted_secret", similarity.get("supports") or [])

    def test_pair_structure_consent_version_and_enumeration(self) -> None:
        left, right = self.pair()
        left["account"]["ownerId"] = "c01-u99"
        self.assertFalse(assess_discovery_pair(left, right, as_of=EXPERIMENT_AS_OF)["mayEnterDiscoveryPool"])
        left, right = self.pair()
        left["account"].pop("consent")
        self.assertIn("ACCOUNT_CONSENT_UNKNOWN", assess_discovery_pair(left, right, as_of=EXPERIMENT_AS_OF)["reasonCodes"])
        left, right = self.pair()
        left["account"]["consent"] = "UNKNOWN"
        self.assertFalse(assess_discovery_pair(left, right, as_of=EXPERIMENT_AS_OF)["mayEnterDiscoveryPool"])
        left, right = self.pair()
        left["schemaVersion"] = "other-schema"
        self.assertIn("INPUT_SNAPSHOT_VERSION_MISMATCH", assess_discovery_pair(left, right, as_of=EXPERIMENT_AS_OF)["reasonCodes"])
        left, right = self.pair()
        left["eligibilityReceipt"]["provenance"] = "DETERMINISTIC_QUESTIONNAIRE"
        left["eligibilityReceipt"]["consentState"] = "DETERMINISTIC_QUESTIONNAIRE"
        self.assertIn("RECEIPT_SNAPSHOT_PROVENANCE_CONFLICT", assess_discovery_pair(left, right, as_of=EXPERIMENT_AS_OF)["reasonCodes"])
        left, right = self.pair()
        left["receiptConflict"] = True
        self.assertIn("RECEIPT_CONFLICT", assess_discovery_pair(left, right, as_of=EXPERIMENT_AS_OF)["reasonCodes"])
        users = copy.deepcopy(self.population["users"])
        users.append(dict(users[0]))
        with self.assertRaises(ValueError):
            enumerate_discovery({"users": users, "inputs": self.population["inputs"]}, as_of=EXPERIMENT_AS_OF)
        swapped = {
            "c01-u01>c01-u02>ROMANTIC_MATCH": self.right,
            "c01-u02>c01-u01>ROMANTIC_MATCH": self.left,
        }
        enumerated = enumerate_discovery(
            {"users": [user for user in self.population["users"] if user["id"] in {"c01-u01", "c01-u02"}], "inputs": swapped},
            as_of=EXPERIMENT_AS_OF,
        )
        romantic = [item for item in enumerated["pairs"] if item["purpose"] == "ROMANTIC_MATCH"][0]
        self.assertFalse(romantic["mayEnterDiscoveryPool"])
        self.assertIn("INPUT_KEY_MISMATCH", romantic["reasonCodes"])


class ExperienceAndMetricTests(unittest.TestCase):
    def test_does_attends_without_a_relation_is_not_complementary(self) -> None:
        cooking = _view(_activity("cooking", "DOES", "SOCIAL", "WILLING"))
        shows = _view(_activity("live_shows", "ATTENDS", "SOCIAL", "WILLING"))
        guitar = _view(_activity("guitar", "DOES", "CRAFT", "WILLING"))
        cooked = experience_opportunities(cooking, shows)
        self.assertTrue(cooked)
        self.assertNotEqual(cooked[0]["relationType"], "COMPLEMENTARY")
        self.assertEqual(cooked[0]["activityRelation"], "NO_KNOWN_RELATION")
        self.assertFalse(cooked[0]["confirmedMutualSatisfaction"])
        complemented = experience_opportunities(guitar, shows)
        self.assertEqual(complemented[0]["relationType"], "COMPLEMENTARY")
        self.assertFalse(complemented[0]["confirmedMutualSatisfaction"])
        willing = {"predicate": "SHARED_INTENTION", "object": "WILLING", "epistemicState": "OBSERVED", "confirmationState": "USER_CONFIRMED"}
        heuristic = draft_experience_opportunity(
            {"claims": [*cooking["claims"], willing]},
            {"claims": [*shows["claims"], willing]},
        )
        self.assertEqual(heuristic["relationType"], "COMPLEMENTARY")
        self.assertEqual(heuristic["status"], "LEGACY_UNSAFE_HEURISTIC")
        self.assertEqual(heuristic["researchUse"], "HISTORICAL_REPRODUCTION_ONLY")
        self.assertFalse(heuristic["c1c3c4MayCall"])
        unknown = _view(_activity("hiking", "DOES", "SOCIAL", "UNKNOWN"))
        for claim in unknown["claims"]:
            if claim["predicate"] == "ACTIVITY_INTENTION":
                claim["epistemicState"] = "UNKNOWN"
                claim["confirmationState"] = "UNCONFIRMED"
        opportunities = experience_opportunities(unknown, _view(_activity("hiking", "DOES", "SOCIAL", "WILLING")))
        self.assertEqual(opportunities[0]["relationType"], "UNKNOWN")
        self.assertFalse(opportunities[0]["willingnessConfirmed"])

    def test_incomplete_labels_are_not_complete_precision(self) -> None:
        metric = judged_at_k(["a", "b", "c"], {"a": "POSITIVE", "c": "NEGATIVE"}, 3)
        self.assertEqual(metric["knownPositiveRecall"]["value"], 1.0)
        self.assertEqual(metric["judgedPrecision"]["value"], 0.5)
        self.assertEqual(metric["completePrecision"]["status"], "UNRESOLVED")
        self.assertEqual(metric["unjudgedAtK"]["value"], 1 / 3)
        self.assertEqual(judged_at_k(["b"], {"a": "POSITIVE"}, 1)["knownPositiveRecall"]["misses"], 1)
        fused = fuse_partial_c1_c3(["a", "b"], ["b", "c"], eligible={"a", "b"}, weights=[1, 1], k_constant=60)
        self.assertNotIn("c", fused["order"])
        self.assertFalse(fused["completeC4"])
        self.assertFalse(fused["c2Available"])
        with self.assertRaises(ValueError):
            fuse_partial_c1_c3(["a"], ["a"], eligible={"a"}, weights=[-1, 1], k_constant=60)

    def test_modules_do_not_read_references_or_call_models(self) -> None:
        root = ROOT / "src/relationship_b04"
        for name in ("retrieval.py", "knowledge.py", "activity_relations.py"):
            tree = ast.parse((root / name).read_text(encoding="utf-8"))
            calls = {
                node.func.attr
                for node in ast.walk(tree)
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            }
            self.assertFalse(any("embedding" in call.lower() or call in {"project_frozen_replay", "project_dataset"} for call in calls))


class DatasetRunTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.results = json.loads((ROOT / "reports/B04-C02-RETRIEVAL-RESULTS.json").read_text(encoding="utf-8"))
        cls.summary = json.loads((ROOT / "reports/B04-C02-C0-SUMMARY.json").read_text(encoding="utf-8"))

    def test_c01_assets_remain_and_c0_ids_match(self) -> None:
        self.assertTrue((ROOT / "datasets/b04-c01/population.json").exists())
        self.assertEqual(self.summary["reconciliation"]["unchanged"], True)
        self.assertEqual(self.summary["reconciliation"]["oldEligible"], 784)
        self.assertEqual(self.summary["eligiblePairs"], 784)
        self.assertEqual(self.summary["reconciliation"]["added"], [])
        population = json.loads((ROOT / "datasets/b04-c02/population.json").read_text(encoding="utf-8"))
        self.assertEqual(population["datasetVersion"], DATASET_VERSION)
        self.assertNotIn("evidenceContentDigest", json.dumps(population["snapshots"]))
        self.assertNotIn("provisionalRecommendation", json.dumps(population))
        self.assertNotIn("pairJudgmentReference", json.dumps(population))
        self.assertGreaterEqual(len(REFERENCE_CASES), 60)
        self.assertEqual(self.results["externalModelCalls"], 0)
        self.assertEqual(self.results["externalEmbeddingCalls"], 0)
        self.assertFalse(self.results["simulatedVectors"])
        self.assertEqual(self.results["c2"], "NOT_RUN")
        self.assertFalse(self.results["winnerDeclared"])
        self.assertFalse(self.results["publishesMatch"])
        self.assertEqual(self.results["falseComplementary"], [])
        self.assertEqual(self.results["willingnessUpgradeCount"], 0)
        self.assertEqual(self.results["configSha256"], "655fc7a7c8fe2d074c368160cc2d65e435091cbb9b727fa3f7197e5b9e72fb49")
        for method, per_k in self.results["metrics"]["methods"].items():
            self.assertEqual(per_k["10"]["eligibilityViolationMacro"]["value"], 0.0, method)
            self.assertEqual(per_k["10"]["criticalUnknownLeakageCount"], 0, method)
            self.assertEqual(per_k["10"]["completePrecision"], "UNRESOLVED", method)
            self.assertIn("mutualRecallByPurpose", per_k["10"])
            self.assertIn("complementarityRecall", per_k["10"])
            self.assertIn("sharedExperienceRecall", per_k["10"])
        fresh = build_population()
        enumeration = enumerate_discovery({"users": fresh["users"], "inputs": fresh["inputs"]}, as_of=EXPERIMENT_AS_OF)
        self.assertEqual(enumeration["eligiblePairIds"], self.summary["eligiblePairIds"])
        reconciliation = c0_reconciliation(enumeration)
        self.assertTrue(reconciliation["unchanged"])
        c01 = json.loads((ROOT / "datasets/b04-c01/population.json").read_text(encoding="utf-8"))
        self.assertEqual(len(materialize_inputs(c01)["users"]), 48)
