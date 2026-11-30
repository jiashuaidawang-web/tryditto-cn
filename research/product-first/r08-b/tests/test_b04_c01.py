"""B04-C01 candidate discovery eligibility, dataset isolation, and evaluator checks."""

from __future__ import annotations

import ast
import copy
import hashlib
import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[2]
sys.path.insert(0, str(ROOT / "src"))

from relationship_b04.build_c01 import (  # noqa: E402
    DATASET_VERSION,
    EXPERIMENT_AS_OF,
    SEED,
    eligibility_cases,
    materialize_inputs,
    render_assets,
)
from relationship_b04.discovery import assess_discovery_direction, assess_discovery_pair, enumerate_discovery  # noqa: E402
from relationship_b04.eligibility import project_relationship_research  # noqa: E402
from relationship_b04.evaluation import (  # noqa: E402
    by_relation_type,
    candidate_coverage,
    cost_report,
    eligibility_violation,
    labeled_recall_at_k,
    latency_ms,
    macro_average,
    micro_recall,
    mutual_recall_at_k,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
    reduction_ratio,
    unknown_leakage,
)
from relationship_b04.retrieval import (  # noqa: E402
    draft_experience_opportunity,
    experiment_plan,
    rrf_fuse,
    semantic_retrieval_status,
    structured_features,
)
from relationship_b04.snapshot import recommendation_blocking_problems  # noqa: E402

DATASET = ROOT / "datasets/b04-c01"
SUMMARY = ROOT / "reports/B04-C01-C0-SUMMARY.json"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


class DiscoveryDatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stored = _load(DATASET / "population.json")
        cls.population = materialize_inputs(cls.stored)
        cls.summary = _load(SUMMARY)
        cls.enumeration = enumerate_discovery(cls.population, as_of=EXPERIMENT_AS_OF)

    def pair(self, left_id: str, right_id: str, purpose: str = "ROMANTIC_MATCH") -> tuple[dict, dict]:
        return (
            copy.deepcopy(self.population["inputs"][f"{left_id}>{right_id}>{purpose}"]),
            copy.deepcopy(self.population["inputs"][f"{right_id}>{left_id}>{purpose}"]),
        )

    def test_dataset_is_synthetic_and_separated_from_references(self) -> None:
        self.assertEqual(self.stored["datasetVersion"], DATASET_VERSION)
        self.assertEqual(self.stored["seed"], SEED)
        self.assertEqual(len(self.stored["users"]), 48)
        self.assertFalse(self.stored["holdoutUsed"])
        self.assertTrue(self.stored["notRealUsers"])
        self.assertFalse(self.stored["publishesMatch"])
        self.assertEqual(self.stored["externalModelCalls"], 0)
        self.assertEqual(self.stored["externalEmbeddingCalls"], 0)
        self.assertNotIn("inputs", self.stored)
        text = json.dumps(self.stored)
        self.assertNotIn("provisionalRecommendation", text)
        self.assertNotIn("semanticOpportunityReference", text)
        self.assertNotIn("notIndependentHumanGold", text)
        for name in ("eligibility", "semantic-opportunity", "directional-preference", "complementarity", "shared-experience"):
            document = _load(DATASET / "references" / f"{name}.json")
            self.assertTrue(document["notRetrievalInput"])
            self.assertTrue(document["notIndependentHumanGold"])
            self.assertEqual(document["generationMethod"], "DESIGNED_SYNTHETIC_CASE")
            self.assertFalse(document["publishesMatch"])

    def test_manifest_matches_written_files(self) -> None:
        manifest = _load(DATASET / "manifest.json")
        self.assertEqual(manifest["seed"], SEED)
        self.assertEqual(manifest["externalModelCalls"], 0)
        self.assertEqual(manifest["externalEmbeddingCalls"], 0)
        for artifact in manifest["artifacts"]:
            digest = hashlib.sha256((REPO / artifact["path"]).read_bytes()).hexdigest()
            self.assertEqual(digest, artifact["sha256"], artifact["path"])
        rendered = render_assets()
        self.assertEqual(rendered["datasets/b04-c01/population.json"], (DATASET / "population.json").read_text(encoding="utf-8"))
        self.assertEqual(rendered["reports/B04-C01-C0-SUMMARY.json"], SUMMARY.read_text(encoding="utf-8"))

    def test_c0_matches_the_committed_enumeration(self) -> None:
        self.assertEqual(self.enumeration["userCount"], 48)
        self.assertEqual(self.enumeration["theoreticalPairs"], 2256)
        self.assertEqual(self.enumeration["theoreticalPairsPerPurpose"], 1128)
        self.assertTrue(self.enumeration["symmetric"])
        self.assertTrue(self.enumeration["coverageComplete"])
        self.assertFalse(self.enumeration["publishesMatch"])
        self.assertTrue(self.enumeration["notRecommendationSet"])
        self.assertEqual(self.enumeration["externalModelCalls"], 0)
        self.assertEqual(self.enumeration["externalEmbeddingCalls"], 0)
        for key in ("eligiblePairs", "rejectPairs", "waitPairs", "reasonHistogram", "eligiblePairIds", "eligibleCandidatesByUser"):
            self.assertEqual(self.enumeration[key], self.summary[key], key)
        self.assertEqual(
            self.enumeration["eligiblePairs"] + self.enumeration["rejectPairs"] + self.enumeration["waitPairs"],
            self.enumeration["theoreticalPairs"],
        )
        eligible = set(self.enumeration["eligiblePairIds"])
        for case in eligibility_cases():
            self.assertEqual(case["id"] in eligible, case["mayEnterDiscoveryPool"], case["type"])
        for pair in self.enumeration["pairs"]:
            self.assertFalse(pair["mayEnterCandidatePool"])
            self.assertFalse(pair["publishesMatch"])

    def test_valid_pair_enters_discovery_without_a_semantic_recommendation(self) -> None:
        left, right = self.pair("c01-u01", "c01-u02")
        self.assertNotIn("provisionalRecommendation", left)
        judged = assess_discovery_pair(left, right, as_of=EXPERIMENT_AS_OF)
        self.assertEqual(judged["discoveryDecision"], "DISCOVERY_ELIGIBLE")
        self.assertTrue(judged["mayEnterDiscoveryPool"])
        self.assertFalse(judged["mayEnterCandidatePool"])
        self.assertEqual(judged["decisionPool"], "NOT_EVALUATED")
        self.assertTrue(all(direction["semanticLabelUsed"] is False for direction in judged["directions"]))
        self.assertFalse(judged["publishesMatch"])
        left["provisionalRecommendation"] = "REJECT"
        left["mayEnterCandidatePool"] = True
        right["semanticRelationshipAssessment"] = "REJECT"
        still = assess_discovery_pair(left, right, as_of=EXPERIMENT_AS_OF)
        self.assertTrue(still["mayEnterDiscoveryPool"])
        self.assertFalse(still["mayEnterCandidatePool"])

    def test_missing_snapshot_or_receipt_blocks(self) -> None:
        for field in ("snapshot", "eligibilityReceipt"):
            left, right = self.pair("c01-u01", "c01-u02")
            left[field] = None
            judged = assess_discovery_pair(left, right, as_of=EXPERIMENT_AS_OF)
            self.assertFalse(judged["mayEnterDiscoveryPool"], field)
            right_only, left_only = self.pair("c01-u01", "c01-u02")
            right_only[field] = {}
            judged = assess_discovery_pair(left_only, right_only, as_of=EXPERIMENT_AS_OF)
            self.assertFalse(judged["mayEnterDiscoveryPool"], field)

    def test_safety_purpose_boundary_and_unknown_cases(self) -> None:
        revoked, other = self.pair("c01-u26", "c01-u01")
        revoked["provisionalRecommendation"] = "RECOMMEND"
        judged = assess_discovery_pair(revoked, other, as_of=EXPERIMENT_AS_OF)
        self.assertEqual(judged["discoveryDecision"], "DISCOVERY_REJECT")
        self.assertIn("CONSENT_REVOKED", judged["reasonCodes"])
        banned, _ = self.pair("c01-u25", "c01-u01")
        self.assertIn("BANNED", assess_discovery_pair(banned, _, as_of=EXPERIMENT_AS_OF)["reasonCodes"])
        blocked, target = self.pair("c01-u27", "c01-u28")
        self.assertIn("BLOCKED", assess_discovery_pair(blocked, target, as_of=EXPERIMENT_AS_OF)["reasonCodes"])
        local, friend = self.pair("c01-u27", "c01-u01")
        self.assertTrue(assess_discovery_pair(local, friend, as_of=EXPERIMENT_AS_OF)["mayEnterDiscoveryPool"])
        boundary, habit = self.pair("c01-u07", "c01-u08")
        self.assertIn("BOUNDARY", assess_discovery_pair(boundary, habit, as_of=EXPERIMENT_AS_OF)["reasonCodes"])
        unknown, partner = self.pair("c01-u15", "c01-u16")
        unknown_result = assess_discovery_pair(unknown, partner, as_of=EXPERIMENT_AS_OF)
        self.assertEqual(unknown_result["discoveryDecision"], "DISCOVERY_WAIT")
        self.assertIn("CRITICAL_UNKNOWN", unknown_result["reasonCodes"])
        withheld, normal = self.pair("c01-u17", "c01-u18")
        self.assertTrue(assess_discovery_pair(withheld, normal, as_of=EXPERIMENT_AS_OF)["mayEnterDiscoveryPool"])
        romantic_left, romantic_right = self.pair("c01-u05", "c01-u06", "FRIENDSHIP_MATCH")
        self.assertTrue(assess_discovery_pair(romantic_left, romantic_right, as_of=EXPERIMENT_AS_OF)["mayEnterDiscoveryPool"])
        self.assertIsNone(self.population["inputs"].get("c01-u05>c01-u06>ROMANTIC_MATCH"))
        purpose = next(pair for pair in self.enumeration["pairs"] if pair["pairId"] == "c01-u05__c01-u06__ROMANTIC_MATCH")
        self.assertEqual(purpose["discoveryDecision"], "DISCOVERY_REJECT")
        self.assertIn("PURPOSE_INCOMPATIBLE", purpose["reasonCodes"])

    def test_quarantine_expiry_and_explicit_time(self) -> None:
        ai, other = self.pair("c01-u31", "c01-u01")
        ai_result = assess_discovery_direction(ai, other, as_of=EXPERIMENT_AS_OF)
        self.assertFalse(ai_result["mayEnterDiscoveryPool"])
        self.assertIn("UNVERIFIED_MODEL_OUTPUT", ai_result["reasonCodes"])
        self.assertEqual(ai["snapshot"]["authorizedResearchClaims"], [])
        expired, partner = self.pair("c01-u32", "c01-u01")
        self.assertFalse(assess_discovery_pair(expired, partner, as_of=EXPERIMENT_AS_OF)["mayEnterDiscoveryPool"])
        expired["eligible"] = True
        self.assertFalse(assess_discovery_pair(expired, partner, as_of=EXPERIMENT_AS_OF)["mayEnterDiscoveryPool"])
        self.assertTrue(assess_discovery_pair(expired, partner, as_of="2026-11-30T11:00:00")["mayEnterDiscoveryPool"])
        future, _partner = self.pair("c01-u33", "c01-u01")
        self.assertFalse(assess_discovery_pair(future, _partner, as_of=EXPERIMENT_AS_OF)["mayEnterDiscoveryPool"])
        self.assertTrue(assess_discovery_pair(future, _partner, as_of="2026-12-02T00:00:00")["mayEnterDiscoveryPool"])
        left, right = self.pair("c01-u01", "c01-u02")
        with self.assertRaises(ValueError):
            assess_discovery_direction(left, right, as_of="")
        with self.assertRaises(ValueError):
            enumerate_discovery(self.population, as_of="")

    def test_provenance_cross_use_and_illegal_values_do_not_pass(self) -> None:
        left, right = self.pair("c01-u01", "c01-u02")
        left["eligibilityReceipt"]["provenance"] = "LAB_NOTE"
        self.assertIn("RECEIPT_PROVENANCE_UNKNOWN", assess_discovery_direction(left, right, as_of=EXPERIMENT_AS_OF)["reasonCodes"])
        left, right = self.pair("c01-u01", "c01-u02")
        left["eligibilityReceipt"]["consentState"] = "DETERMINISTIC_QUESTIONNAIRE"
        self.assertIn("RECEIPT_PROVENANCE_CONSENT_CONFLICT", assess_discovery_direction(left, right, as_of=EXPERIMENT_AS_OF)["reasonCodes"])
        left, right = self.pair("c01-u01", "c01-u02")
        left["eligibilityReceipt"]["pairId"] = "c01-u03__c01-u04__ROMANTIC_MATCH"
        self.assertIn("RECEIPT_INVALID", assess_discovery_direction(left, right, as_of=EXPERIMENT_AS_OF)["reasonCodes"])
        left, right = self.pair("c01-u19", "c01-u20", "FRIENDSHIP_MATCH")
        left["eligibilityReceipt"]["purpose"] = "ROMANTIC_MATCH"
        self.assertFalse(assess_discovery_direction(left, right, as_of=EXPERIMENT_AS_OF)["mayEnterDiscoveryPool"])
        left, right = self.pair("c01-u01", "c01-u02")
        left["eligibilityReceipt"]["snapshotRevision"] = "other-revision"
        mismatched = assess_discovery_direction(left, right, as_of=EXPERIMENT_AS_OF)
        self.assertIn("RECEIPT_SNAPSHOT_REVISION_MISMATCH", mismatched["reasonCodes"])
        self.assertFalse(mismatched["mayEnterDiscoveryPool"])
        left, right = self.pair("c01-u01", "c01-u02")
        foreign = {
            "claimId": "foreign-claim",
            "ownerId": "c01-u30",
            "subject": "SELF",
            "predicate": "ACTIVITY",
            "object": "cooking",
            "epistemicState": "OBSERVED",
            "confirmationState": "USER_CONFIRMED",
            "critical": False,
            "allowedPurposes": ["ROMANTIC_MATCH"],
            "provenance": left["claimProvenance"],
            "evidenceRefs": [],
        }
        left["knowledgeView"]["claims"].append(foreign)
        left["permittedClaimRefs"].append("foreign-claim")
        self.assertIn("CROSS_USER_EVIDENCE", assess_discovery_direction(left, right, as_of=EXPERIMENT_AS_OF)["reasonCodes"])
        contaminated, _other = self.pair("c01-u29", "c01-u01")
        self.assertFalse(assess_discovery_direction(contaminated, _other, as_of=EXPERIMENT_AS_OF)["mayEnterDiscoveryPool"])
        left, right = self.pair("c01-u01", "c01-u02")
        left["account"]["adult"] = False
        self.assertIn("UNDERAGE", assess_discovery_direction(left, right, as_of=EXPERIMENT_AS_OF)["reasonCodes"])
        left, right = self.pair("c01-u01", "c01-u02")
        left["snapshotRevision"] = 12
        self.assertFalse(assess_discovery_direction(left, right, as_of=EXPERIMENT_AS_OF)["mayEnterDiscoveryPool"])
        left, right = self.pair("c01-u01", "c01-u02")
        left["knowledgeView"]["claims"] = ["not-a-claim"]
        self.assertIn("KNOWLEDGE_INVALID", assess_discovery_direction(left, right, as_of=EXPERIMENT_AS_OF)["reasonCodes"])
        self.assertFalse(assess_discovery_direction(["bad"], right, as_of=EXPERIMENT_AS_OF)["mayEnterDiscoveryPool"])

    def test_unexpected_exception_is_not_turned_into_eligibility(self) -> None:
        import relationship_b04.discovery as discovery

        left, right = self.pair("c01-u01", "c01-u02")
        original = discovery.recommendation_blocking_problems

        def explode(snapshot, now=None):
            raise RuntimeError("snapshot digest failed")

        discovery.recommendation_blocking_problems = explode
        try:
            with self.assertRaises(RuntimeError):
                assess_discovery_direction(left, right, as_of=EXPERIMENT_AS_OF)
        finally:
            discovery.recommendation_blocking_problems = original

    def test_blocking_problems_are_consumed(self) -> None:
        import relationship_b04.discovery as discovery

        left, right = self.pair("c01-u01", "c01-u02")
        original = discovery.recommendation_blocking_problems
        for code in ("DIGEST", "SCHEMA_VERSION", "SYNTHETIC_PROBE_CODE"):
            def wrapped(snapshot, now=None, code=code):
                found = list(original(snapshot, now=now))
                if snapshot.get("ownerId") == "c01-u01":
                    found.append(code)
                return found

            discovery.recommendation_blocking_problems = wrapped
            try:
                result = assess_discovery_direction(left, right, as_of=EXPERIMENT_AS_OF)
            finally:
                discovery.recommendation_blocking_problems = original
            self.assertIn(code, result["blockingProblems"])
            self.assertFalse(result["mayEnterDiscoveryPool"])
            self.assertTrue(result["reasonCodes"])
        real = recommendation_blocking_problems(left["snapshot"], now=EXPERIMENT_AS_OF)
        self.assertEqual(real, [])

    def test_discovery_does_not_call_frozen_replay_or_the_decision_pool(self) -> None:
        root = ROOT / "src/relationship_b04"
        for name in ("discovery.py", "retrieval.py", "evaluation.py", "build_c01.py"):
            tree = ast.parse((root / name).read_text(encoding="utf-8"))
            calls = {
                node.func.id
                for node in ast.walk(tree)
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
            }
            calls.update(
                node.func.attr
                for node in ast.walk(tree)
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            )
            self.assertNotIn("project_frozen_replay", calls, name)
            self.assertNotIn("project_dataset", calls, name)
            self.assertNotIn("project_relationship_research", calls, name)

    def test_decision_pool_stays_behind_semantic_recommendation(self) -> None:
        left, right = self.pair("c01-u01", "c01-u02")
        self.assertTrue(assess_discovery_pair(left, right, as_of=EXPERIMENT_AS_OF)["mayEnterDiscoveryPool"])
        pair_id = left["pairId"]
        directions = []
        receipts = []
        snapshots = []
        for owner, candidate in ((left, right), (right, left)):
            directions.append({
                "pairId": pair_id,
                "ownerId": owner["ownerId"],
                "candidateId": owner["candidateId"],
                "purpose": "ROMANTIC_MATCH",
                "provisionalRecommendation": "WAIT",
                "eligibilityStatus": "PURPOSE_ELIGIBLE",
                "profileEligibility": "ELIGIBLE",
                "structuredGateReasons": [],
            })
            receipts.append(owner["eligibilityReceipt"])
            snapshots.append(owner["snapshot"])
        document = {
            "directions": directions,
            "pairs": [{
                "pairId": pair_id,
                "leftId": "c01-u01",
                "rightId": "c01-u02",
                "purpose": "ROMANTIC_MATCH",
            }],
        }
        waiting = project_relationship_research(document, receipts=receipts, snapshots=snapshots, as_of=EXPERIMENT_AS_OF)
        self.assertEqual(waiting["consumptionMode"], "RELATIONSHIP_RESEARCH")
        self.assertFalse(waiting["pairs"][0]["mayEnterCandidatePool"])
        self.assertFalse(waiting["publishesMatch"])
        for direction in document["directions"]:
            direction["provisionalRecommendation"] = "RECOMMEND"
        entered = project_relationship_research(document, receipts=receipts, snapshots=snapshots, as_of=EXPERIMENT_AS_OF)
        self.assertTrue(entered["pairs"][0]["mayEnterCandidatePool"])
        self.assertFalse(entered["publishesMatch"])
        receipts[0] = {**receipts[0], "snapshotRevision": "other-revision"}
        for direction in document["directions"]:
            direction["provisionalRecommendation"] = "RECOMMEND"
        mismatched = project_relationship_research(document, receipts=receipts, snapshots=snapshots, as_of=EXPERIMENT_AS_OF)
        self.assertFalse(mismatched["pairs"][0]["mayEnterCandidatePool"])
        self.assertIn("RECEIPT_SNAPSHOT_REVISION_MISMATCH", mismatched["directions"][0]["reasonCodes"])


class RetrievalContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        stored = _load(DATASET / "population.json")
        cls.knowledge = stored["knowledge"]

    def test_structured_and_experience_contracts_do_not_run_a_comparison(self) -> None:
        romantic = self.knowledge["c01-u01|ROMANTIC_MATCH"]
        features = structured_features(romantic)
        self.assertEqual(features["comparison"], "NOT_RUN")
        self.assertFalse(features["softPreferencePromoted"])
        self.assertNotIn("music", features["hardFilters"])
        boundary = structured_features(self.knowledge["c01-u07|ROMANTIC_MATCH"])
        self.assertIn("SMOKING", boundary["hardFilters"])
        withheld = structured_features({"claims": [{
            "subject": "SELF",
            "predicate": "ACTIVITY",
            "object": "hiking",
            "epistemicState": "WITHHELD",
            "strength": "FACT",
            "confirmationState": "UNCONFIRMED",
            "evidenceRefs": ["e1"],
        }]})
        self.assertEqual(withheld["features"][0]["value"], "MISSING")
        self.assertEqual(withheld["hardFilters"], [])
        shared = draft_experience_opportunity(romantic, self.knowledge["c01-u02|ROMANTIC_MATCH"])
        self.assertEqual(shared["relationType"], "SHARED")
        self.assertFalse(shared["confirmedMutualSatisfaction"])
        complement = draft_experience_opportunity(self.knowledge["c01-u09|ROMANTIC_MATCH"], self.knowledge["c01-u10|ROMANTIC_MATCH"])
        self.assertEqual(complement["relationType"], "COMPLEMENTARY")
        self.assertFalse(complement["confirmedMutualSatisfaction"])
        unknown = draft_experience_opportunity(self.knowledge["c01-u11|ROMANTIC_MATCH"], self.knowledge["c01-u12|ROMANTIC_MATCH"])
        self.assertEqual(unknown["relationType"], "UNKNOWN")
        self.assertNotEqual(unknown["willingnessA"], "WILLING")
        declined = draft_experience_opportunity(self.knowledge["c01-u13|ROMANTIC_MATCH"], self.knowledge["c01-u14|ROMANTIC_MATCH"])
        self.assertEqual(declined["relationType"], "CONFLICTING")
        vectors = semantic_retrieval_status()
        self.assertEqual(vectors["status"], "NOT_RUN")
        self.assertFalse(vectors["simulatedVectors"])
        self.assertFalse(vectors["localModelConnected"])
        self.assertEqual(vectors["externalEmbeddingCalls"], 0)
        plan = experiment_plan()
        self.assertEqual(plan["C2"]["status"], "NOT_RUN")
        self.assertFalse(plan["C4"]["weightsFrozen"])
        self.assertEqual(plan["k"], [5, 10, 20])
        with self.assertRaises(ValueError):
            rrf_fuse([["a"], ["b"]], k_constant=60, weights=None)
        fused = rrf_fuse([["a", "b"], ["b", "a"]], k_constant=60, weights=[1.0, 1.0])
        self.assertEqual(fused["comparison"], "NOT_RUN")
        self.assertFalse(fused["weightsFrozen"])


class EvaluatorTests(unittest.TestCase):
    def test_hand_examples_cover_hits_misses_duplicates_and_short_lists(self) -> None:
        relevant = ["a", "b"]
        self.assertEqual(recall_at_k(["a", "b", "c"], relevant, 2)["value"], 1.0)
        self.assertEqual(precision_at_k(["a", "b", "c"], relevant, 2)["value"], 1.0)
        missed = recall_at_k(["c"], relevant, 1)
        self.assertEqual(missed["value"], 0.0)
        self.assertEqual(missed["hits"], 0)
        partial = recall_at_k(["a"], relevant, 1)
        self.assertEqual(partial["value"], 0.5)
        wrong = precision_at_k(["c"], relevant, 5)
        self.assertEqual(wrong["value"], 0.0)
        self.assertEqual(wrong["returned"], 1)
        duplicate = recall_at_k(["a", "a", "b"], relevant, 2)
        self.assertEqual(duplicate["value"], 1.0)
        self.assertEqual(duplicate["hits"], 2)
        self.assertEqual(recall_at_k(["a", "a"], ["a"], 2)["hits"], 1)
        short = precision_at_k(["a"], relevant, 5)
        self.assertEqual(short["value"], 1.0)
        self.assertEqual(short["returned"], 1)
        self.assertEqual(precision_at_k([], relevant, 5)["status"], "UNRESOLVED")
        self.assertEqual(recall_at_k([], relevant, 5)["value"], 0.0)
        self.assertEqual(recall_at_k(["a"], [], 5)["status"], "UNRESOLVED")
        self.assertEqual(precision_at_k(["a"], [], 5)["status"], "UNRESOLVED")
        self.assertEqual(recall_at_k(["a"], None, 5)["status"], "NOT_APPLICABLE")
        self.assertEqual(recall_at_k(["a"], relevant, 0)["status"], "NOT_APPLICABLE")

    def test_ndcg_uses_only_a_trusted_grade(self) -> None:
        grades = {"a": 3, "b": 2, "c": 1}
        ranking = ["a", "c", "b"]
        dcg = 3 / math.log2(2) + 1 / math.log2(3) + 2 / math.log2(4)
        ideal = 3 / math.log2(2) + 2 / math.log2(3) + 1 / math.log2(4)
        scored = ndcg_at_k(ranking, grades, 3, trusted=True)
        self.assertEqual(scored["status"], "OK")
        self.assertAlmostEqual(scored["value"], dcg / ideal, places=6)
        self.assertAlmostEqual(scored["value"], 0.972504, places=6)
        duplicate = ndcg_at_k(["a", "a", "b"], grades, 3, trusted=True)
        duplicate_dcg = 3 / math.log2(2) + 2 / math.log2(3)
        self.assertAlmostEqual(duplicate["value"], duplicate_dcg / ideal, places=6)
        self.assertEqual(ndcg_at_k(ranking, grades, 3, trusted=False)["status"], "NOT_APPLICABLE")
        self.assertEqual(ndcg_at_k(ranking, {}, 3, trusted=True)["status"], "UNRESOLVED")

    def test_remaining_metrics_and_averages(self) -> None:
        mutual = mutual_recall_at_k({"a": ["b"], "b": ["a"], "c": ["a"]}, [("a", "b"), ("a", "c")], 1)
        self.assertEqual(mutual["value"], 0.5)
        self.assertEqual(mutual_recall_at_k({"a": ["b"]}, [], 1)["status"], "UNRESOLVED")
        self.assertEqual(labeled_recall_at_k(["p9"], ["p9", "p10"], 1)["value"], 0.5)
        violation = eligibility_violation(["a", "b", "b"], {"a"})
        self.assertEqual(violation["value"], 0.5)
        self.assertEqual(eligibility_violation([], {"a"})["status"], "NOT_APPLICABLE")
        leakage = unknown_leakage(["u11", "u01"], {"u11"}, {"u11": True, "u01": False})
        self.assertEqual(leakage["value"], 0.5)
        self.assertEqual(unknown_leakage(["u11"], {"u11"}, {"u11": False})["value"], 0.0)
        coverage = candidate_coverage(["a"], {"a", "b"})
        self.assertEqual(coverage["value"], 0.5)
        self.assertEqual(candidate_coverage(["a"], set())["status"], "UNRESOLVED")
        reduction = reduction_ratio(1, 4)
        self.assertEqual(reduction["value"], 0.75)
        self.assertEqual(reduction_ratio(0, 0)["status"], "UNRESOLVED")
        self.assertEqual(cost_report()["value"], 0)
        self.assertEqual(cost_report()["externalEmbeddingCalls"], 0)
        elapsed = latency_ms(lambda: None)
        self.assertEqual(elapsed["status"], "OK")
        self.assertGreaterEqual(elapsed["value"], 0)
        positives = recall_at_k(["a"], ["a", "b"], 1)
        empty_user = recall_at_k(["a"], [], 1)
        averaged = macro_average([positives, empty_user])
        self.assertEqual(averaged["averagedUsers"], 1)
        self.assertEqual(averaged["unresolvedUsers"], 1)
        self.assertEqual(averaged["value"], 0.5)
        self.assertEqual(macro_average([empty_user])["status"], "UNRESOLVED")
        micro = micro_recall([
            {"hits": 1, "relevant": 2},
            {"hits": 0, "relevant": 0},
            {"hits": 1, "relevant": 1},
        ])
        self.assertEqual(micro["value"], 2 / 3)
        self.assertEqual(micro["users"], 2)
        grouped = by_relation_type(["p1"], [
            {"id": "p1", "type": "SHARED"},
            {"id": "p2", "type": "COMPLEMENTARY"},
        ], 1)
        self.assertEqual(grouped["types"]["SHARED"]["value"], 1.0)
        self.assertEqual(grouped["types"]["COMPLEMENTARY"]["value"], 0.0)
        self.assertEqual(by_relation_type(["p1"], None, 1)["status"], "NOT_APPLICABLE")
