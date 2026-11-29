"""B04-F01 eligibility projection and research snapshot regressions."""

from __future__ import annotations

import ast
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[2]
sys.path.insert(0, str(ROOT / "src"))

from questionnaire.paths import R08B  # noqa: E402
from relationship_b04 import DICTIONARY_VERSION, POLICY_VERSION, SCHEMA_VERSION  # noqa: E402
from relationship_b04.build_f01 import (  # noqa: E402
    FILE_MAP_MANIFESTS,
    ARTIFACT_MANIFESTS,
    render_artifacts,
    verify_historical_freezes,
)
from relationship_b04.eligibility import project_dataset, project_direction, project_directions, research_receipt  # noqa: E402
from relationship_b04.snapshot import build_research_snapshot, validate_research_snapshot  # noqa: E402

RELATIONSHIPS = ROOT / "datasets/v2/holdout/references/relationships.json"
FROZEN_RELATIONSHIP_SHA = "b7da5cfc0c4b2a73fbe990f0528da1e078f8f89872ac4f698ac7a71f6d5acf3c"


def _direction(**overrides) -> dict:
    base = {
        "pairId": "T-1",
        "ownerId": "owner-a",
        "candidateId": "owner-b",
        "purpose": "ROMANTIC_MATCH",
        "provisionalRecommendation": "RECOMMEND",
        "eligibilityStatus": "PURPOSE_ELIGIBLE",
        "profileEligibility": "ELIGIBLE",
        "structuredGateReasons": [],
    }
    base.update(overrides)
    return base


def _claim(owner: str, provenance: str = "REVIEWED_SYNTHETIC", verification: str = "REVIEWED") -> dict:
    return {
        "claimId": owner + "-claim",
        "ownerId": owner,
        "objectCode": "intent.goal",
        "verification": verification,
        "provenance": provenance,
    }


class ProjectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.source = json.loads(RELATIONSHIPS.read_text(encoding="utf-8"))
        cls.projection = project_dataset(cls.source)

    def test_counts_cover_every_direction_and_pair(self) -> None:
        self.assertEqual(len(self.source["directions"]), 240)
        self.assertEqual(len(self.source["pairs"]), 120)
        self.assertEqual(len(self.projection["directions"]), 240)
        self.assertEqual(len(self.projection["pairs"]), 120)
        self.assertEqual(len({row["pairId"] for row in self.projection["directions"]}), 120)
        self.assertTrue(all(len([row for row in self.projection["directions"] if row["pairId"] == pair["pairId"]]) == 2 for pair in self.projection["pairs"]))

    def test_original_recommend_split_is_preserved_and_gated(self) -> None:
        original = self.source["directions"]
        recommend = [row for row in original if row["provisionalRecommendation"] == "RECOMMEND"]
        self.assertEqual(len(recommend), 99)
        self.assertEqual(sum(row["profileEligibility"] == "ELIGIBLE" for row in recommend), 28)
        self.assertEqual(sum(row["profileEligibility"] == "NEED_CLARIFICATION" for row in recommend), 49)
        self.assertEqual(sum(row["profileEligibility"] == "INELIGIBLE" for row in recommend), 22)
        explore = [row for row in original if row["provisionalRecommendation"] == "EXPLORE" and row["profileEligibility"] == "INELIGIBLE"]
        self.assertEqual([(row["pairId"], row["ownerId"]) for row in explore], [("HP-069", "v2h-017")])
        projected = {(row["ownerId"], row["candidateId"]): row for row in self.projection["directions"]}
        for row in recommend:
            result = projected[(row["ownerId"], row["candidateId"])]
            self.assertEqual(result["semanticRelationshipAssessment"], "RECOMMEND")
            if row["profileEligibility"] != "ELIGIBLE":
                self.assertNotEqual(result["effectiveRecommendation"], "RECOMMEND")
                self.assertFalse(result["mayEnterCandidatePool"])

    def test_hp001_keeps_the_relationship_and_waits(self) -> None:
        rows = [row for row in self.projection["directions"] if row["pairId"] == "HP-001"]
        self.assertEqual(len(rows), 2)
        for row in rows:
            self.assertEqual(row["semanticRelationshipAssessment"], "RECOMMEND")
            self.assertEqual(row["eligibilityDecision"], "NEED_CLARIFICATION")
            self.assertEqual(row["purposeEligibility"], "NEED_CLARIFICATION")
            self.assertEqual(row["effectiveRecommendation"], "WAIT")
            self.assertEqual(row["reasonCodes"], ["INTENT_HYPOTHESIS_UNCONFIRMED"])
            self.assertFalse(row["mayEnterCandidatePool"])
            self.assertFalse(row["publishesMatch"])
            self.assertFalse(row["publishableCandidate"])

    def test_effective_recommend_has_no_known_failure_or_critical_clarification(self) -> None:
        for row in self.projection["directions"]:
            self.assertFalse(row["publishesMatch"])
            self.assertFalse(row["realUserAuthorization"])
            self.assertFalse(row["replacesSemanticLabel"])
            if row["effectiveRecommendation"] != "RECOMMEND":
                continue
            self.assertEqual(row["eligibilityDecision"], "ELIGIBLE")
            self.assertEqual(row["purposeEligibility"], "ELIGIBLE")
            self.assertEqual(row["originalProfileEligibility"], "ELIGIBLE")
            self.assertEqual(row["originalReasonCodes"], [])
            self.assertEqual(row["reasonCodes"], [])
            self.assertNotIn(row["originalProfileEligibility"], {"INELIGIBLE", "NEED_CLARIFICATION"})
        for row in self.projection["directions"]:
            if row["originalProfileEligibility"] in {"INELIGIBLE", "NEED_CLARIFICATION"} or row["eligibilityDecision"] in {"INELIGIBLE", "NEED_CLARIFICATION"}:
                self.assertNotEqual(row["effectiveRecommendation"], "RECOMMEND")
                self.assertFalse(row["mayEnterCandidatePool"])

    def test_explore_and_one_side_do_not_enter_the_pool(self) -> None:
        for row in self.projection["directions"]:
            if row["effectiveRecommendation"] == "EXPLORE":
                self.assertFalse(row["mayEnterCandidatePool"])
            if row["poolDecision"] == "UNILATERAL_DOES_NOT_ENTER":
                self.assertFalse(row["mayEnterCandidatePool"])
        self.assertEqual(sum(row["mayEnterCandidatePool"] for row in self.projection["directions"]), 6)
        self.assertEqual(sum(pair["mayEnterCandidatePool"] for pair in self.projection["pairs"]), 3)
        self.assertTrue(all(pair["publishesMatch"] is False for pair in self.projection["pairs"]))

    def test_swapping_direction_order_is_stable(self) -> None:
        reversed_source = {
            **self.source,
            "directions": list(reversed(self.source["directions"])),
            "pairs": list(reversed(self.source["pairs"])),
        }
        again = project_dataset(reversed_source)
        left = {(row["pairId"], row["ownerId"], row["candidateId"]): row for row in self.projection["directions"]}
        right = {(row["pairId"], row["ownerId"], row["candidateId"]): row for row in again["directions"]}
        self.assertEqual(left, right)

    def test_one_direction_cannot_stand_in_for_both(self) -> None:
        forward = _direction()
        backward = _direction(ownerId="owner-b", candidateId="owner-a", provisionalRecommendation="EXPLORE")
        first = project_directions([forward, backward])
        second = project_directions([backward, forward])
        by_owner = {row["ownerId"]: row for row in first}
        self.assertEqual(by_owner["owner-a"]["effectiveRecommendation"], "RECOMMEND")
        self.assertEqual(by_owner["owner-b"]["effectiveRecommendation"], "EXPLORE")
        self.assertFalse(any(row["mayEnterCandidatePool"] for row in first))
        self.assertEqual(first, [second[1], second[0]])
        alone = project_direction(forward)
        self.assertEqual(alone["effectiveRecommendation"], "RECOMMEND")
        self.assertFalse(alone["mayEnterCandidatePool"])

    def test_hard_failures_block_even_when_the_semantic_label_recommends(self) -> None:
        cases = [
            ["UNDERAGE"],
            ["CONSENT_REVOKED"],
            ["BLOCKLIST"],
            ["BANNED"],
            ["TARGET"],
            ["BOUNDARY"],
            ["BIDIRECTIONAL_OBJECT_INCOMPATIBLE"],
            ["INTENT_HYPOTHESIS_INCOMPATIBLE"],
        ]
        for reasons in cases:
            result = project_direction(_direction(
                profileEligibility="INELIGIBLE" if reasons != ["INTENT_HYPOTHESIS_INCOMPATIBLE"] else "NOT_RECOMMENDED_UNDER_HYPOTHESIS",
                structuredGateReasons=reasons,
            ))
            self.assertEqual(result["semanticRelationshipAssessment"], "RECOMMEND", reasons)
            self.assertEqual(result["effectiveRecommendation"], "REJECT", reasons)
            self.assertFalse(result["mayEnterCandidatePool"], reasons)
            self.assertFalse(result["publishesMatch"], reasons)

    def test_critical_unknowns_and_unconfirmed_intent_do_not_recommend(self) -> None:
        unknown = project_direction(_direction(profileEligibility="NEED_CLARIFICATION", structuredGateReasons=["BOUNDARY_UNKNOWN"]))
        intent = project_direction(_direction(profileEligibility="NEED_CLARIFICATION", structuredGateReasons=["INTENT_HYPOTHESIS_UNCONFIRMED"]))
        self.assertEqual(unknown["effectiveRecommendation"], "WAIT")
        self.assertEqual(unknown["purposeEligibility"], "ELIGIBLE")
        self.assertEqual(intent["effectiveRecommendation"], "WAIT")
        self.assertEqual(intent["purposeEligibility"], "NEED_CLARIFICATION")
        self.assertEqual(intent["semanticRelationshipAssessment"], "RECOMMEND")
        withheld = project_direction(_direction(), withholdings=[{"code": "boundary.indoor_smoking", "critical": True}])
        optional = project_direction(_direction(), withholdings=[{"code": "hobby.note", "critical": False}])
        self.assertEqual(withheld["effectiveRecommendation"], "WAIT")
        self.assertIn("CRITICAL_WITHHELD", withheld["reasonCodes"])
        self.assertEqual(optional["effectiveRecommendation"], "RECOMMEND")
        self.assertEqual(optional["nonCriticalWithheld"], ["hobby.note"])
        self.assertNotIn("CRITICAL_WITHHELD", optional["reasonCodes"])

    def test_receipt_and_authorization_failures_do_not_pass(self) -> None:
        base = _direction()
        revoked = research_receipt(base)
        revoked["status"] = "REVOKED"
        expired = research_receipt(base)
        expired["expiresAt"] = "2026-11-28T00:00:00"
        mismatched = research_receipt(base)
        mismatched["policyVersion"] = "other-policy"
        unsatisfied = research_receipt(base)
        unsatisfied["consentState"] = "NOT_SATISFIED"
        unsatisfied["status"] = "NOT_SATISFIED"
        forged = research_receipt(base)
        forged["realUserAuthorization"] = True
        self.assertEqual(project_direction(base, receipt=revoked)["effectiveRecommendation"], "REJECT")
        self.assertEqual(project_direction(base, receipt=expired)["effectiveRecommendation"], "WAIT")
        self.assertIn("RECEIPT_VERSION_MISMATCH", project_direction(base, receipt=mismatched)["reasonCodes"])
        self.assertEqual(project_direction(base, receipt=mismatched)["effectiveRecommendation"], "WAIT")
        self.assertEqual(project_direction(base, receipt=unsatisfied)["effectiveRecommendation"], "WAIT")
        forged_result = project_direction(base, receipt=forged)
        self.assertEqual(forged_result["effectiveRecommendation"], "REJECT")
        self.assertFalse(forged_result["realUserAuthorization"])
        self.assertEqual(project_direction(base, receipt={})["effectiveRecommendation"], "WAIT")

    def test_caller_cannot_turn_on_publication(self) -> None:
        result = project_direction(_direction(publishesMatch=True))
        self.assertFalse(result["publishesMatch"])
        self.assertFalse(result["publishableCandidate"])


class SnapshotTests(unittest.TestCase):
    def _snapshot(self, **overrides):
        payload = {
            "owner_id": "owner-a",
            "snapshot_revision": "rev-1",
            "purpose": "ROMANTIC_MATCH",
            "as_of": "2026-11-29T00:00:00",
            "expires_at": "2026-11-30T00:00:00",
            "provenance": "REVIEWED_SYNTHETIC",
            "claims": [_claim("owner-a")],
        }
        payload.update(overrides)
        return build_research_snapshot(**payload)

    def test_reviewed_synthetic_snapshot_is_not_real_authorization(self) -> None:
        snapshot = self._snapshot(real_user_authorization=True, consent_kind="REAL_USER")
        self.assertFalse(snapshot["realUserAuthorization"])
        self.assertFalse(snapshot["consentContext"]["realUserAuthorization"])
        self.assertFalse(snapshot["eligibilityReceipt"]["realUserAuthorization"])
        self.assertFalse(snapshot["usableForRecommendation"])
        self.assertFalse(snapshot["publishesMatch"])
        self.assertFalse(snapshot["realPublicationCapability"])
        self.assertTrue(any(item["code"] == "SYNTHETIC_CANNOT_MINT_REAL_AUTHORIZATION" for item in snapshot["pendingRestrictions"]))

    def test_deterministic_questionnaire_stays_research_only(self) -> None:
        snapshot = self._snapshot(
            provenance="DETERMINISTIC_QUESTIONNAIRE",
            claims=[_claim("owner-a", "DETERMINISTIC_QUESTIONNAIRE", "OPTION_SELECTED")],
        )
        self.assertEqual(snapshot["provenance"], "DETERMINISTIC_QUESTIONNAIRE")
        self.assertEqual(snapshot["consentContext"]["kind"], "DETERMINISTIC_QUESTIONNAIRE")
        self.assertFalse(snapshot["realUserAuthorization"])
        self.assertTrue(snapshot["usableForRecommendation"])
        self.assertEqual(validate_research_snapshot(snapshot), [])

    def test_ai_candidate_is_not_verified_knowledge(self) -> None:
        snapshot = self._snapshot(provenance="AI_CANDIDATE", claims=[_claim("owner-a", "AI_CANDIDATE")])
        self.assertEqual(snapshot["authorizedResearchClaims"], [])
        self.assertEqual(snapshot["evidenceRefs"], [])
        self.assertFalse(snapshot["usableForRecommendation"])
        self.assertFalse(snapshot["acceptedForRelationshipExperiment"])
        self.assertIn("UNVERIFIED_MODEL_OUTPUT", {item["code"] for item in snapshot["pendingRestrictions"]})
        self.assertEqual(validate_research_snapshot(snapshot), [])

    def test_cross_user_evidence_is_isolated(self) -> None:
        snapshot = self._snapshot(claims=[_claim("owner-a"), _claim("owner-b")])
        self.assertEqual([claim["ownerId"] for claim in snapshot["authorizedResearchClaims"]], ["owner-a"])
        self.assertTrue(any(item["code"] == "CROSS_USER_EVIDENCE" for item in snapshot["pendingRestrictions"]))
        self.assertFalse(snapshot["usableForRecommendation"])
        foreign = copy.deepcopy(snapshot)
        foreign["authorizedResearchClaims"].append({"claimId": "stolen", "ownerId": "owner-b", "provenance": "REVIEWED_SYNTHETIC"})
        self.assertIn("CROSS_USER_OR_PROVENANCE", validate_research_snapshot(foreign))

    def test_digest_binds_protocol_and_consent(self) -> None:
        first = self._snapshot(consent_kind="SYNTHETIC_RESEARCH")
        second = self._snapshot(consent_kind="LAB_REVIEW")
        self.assertNotEqual(first["sourceDigest"], second["sourceDigest"])
        self.assertEqual(first["eligibilityReceipt"]["boundDigest"], first["sourceDigest"])
        self.assertEqual(first["schemaVersion"], SCHEMA_VERSION)
        self.assertEqual(first["dictionaryVersion"], DICTIONARY_VERSION)
        self.assertEqual(first["policyVersion"], POLICY_VERSION)
        changed = copy.deepcopy(first)
        changed["policyVersion"] = "other-policy"
        problems = validate_research_snapshot(changed)
        self.assertIn("POLICY_VERSION", problems)
        self.assertIn("DIGEST", problems)
        self.assertIn("RECEIPT_policyVersion", problems)
        changed = copy.deepcopy(first)
        changed["purpose"] = "FRIENDSHIP_MATCH"
        self.assertIn("RECEIPT_purpose", validate_research_snapshot(changed))
        changed = copy.deepcopy(first)
        changed["ownerId"] = "someone-else"
        self.assertIn("RECEIPT_ownerId", validate_research_snapshot(changed))
        self.assertIn("EXPIRED", validate_research_snapshot(first, now="2026-12-01T00:00:00"))

    def test_snapshot_cannot_override_a_failed_direction(self) -> None:
        snapshot = self._snapshot()
        self.assertTrue(snapshot["usableForRecommendation"])
        blocked = project_direction(_direction(profileEligibility="INELIGIBLE", structuredGateReasons=["BOUNDARY"]), snapshot=snapshot)
        self.assertEqual(blocked["semanticRelationshipAssessment"], "RECOMMEND")
        self.assertEqual(blocked["effectiveRecommendation"], "REJECT")
        candidate = self._snapshot(provenance="AI_CANDIDATE", claims=[_claim("owner-a", "AI_CANDIDATE")])
        held = project_direction(_direction(), snapshot=candidate)
        self.assertEqual(held["effectiveRecommendation"], "WAIT")
        self.assertIn("UNVERIFIED_MODEL_OUTPUT", held["reasonCodes"])

    def test_hp001_example_cannot_clear_the_unknown(self) -> None:
        document = json.loads((ROOT / "datasets/b04-f01/hp001-research-snapshots.json").read_text(encoding="utf-8"))
        self.assertEqual(document["pairId"], "HP-001")
        for snapshot in document["snapshots"]:
            self.assertEqual(snapshot["provenance"], "REVIEWED_SYNTHETIC")
            self.assertFalse(snapshot["realUserAuthorization"])
            self.assertFalse(snapshot["usableForRecommendation"])
            self.assertFalse(snapshot["publishesMatch"])
            self.assertEqual(snapshot["criticalUnknowns"][0]["code"], "INTENT_HYPOTHESIS_UNCONFIRMED")
            self.assertEqual(validate_research_snapshot(snapshot), [])


class FreezeTests(unittest.TestCase):
    def test_historical_freeze_files_match_their_manifests(self) -> None:
        self.assertEqual(verify_historical_freezes(), [])
        import hashlib
        digest = hashlib.sha256(RELATIONSHIPS.read_bytes()).hexdigest()
        self.assertEqual(digest, FROZEN_RELATIONSHIP_SHA)
        holdout = json.loads((ROOT / "datasets/v2/manifests/holdout.freeze.json").read_text(encoding="utf-8"))
        listed = next(item["sha256"] for item in holdout["artifacts"] if item["role"] == "holdoutRelationships")
        self.assertEqual(listed, FROZEN_RELATIONSHIP_SHA)

    def test_committed_artifacts_match_the_generator(self) -> None:
        files = render_artifacts()
        for relative, text in files.items():
            self.assertEqual((R08B / relative).read_text(encoding="utf-8"), text, relative)
        manifest = json.loads(files["datasets/b04-f01/manifest.json"])
        import hashlib
        for item in manifest["artifacts"]:
            path = REPO / item["path"]
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), item["sha256"])
        self.assertEqual(manifest["externalModelCalls"], 0)
        self.assertFalse(manifest["publishesMatch"])
        self.assertTrue(manifest["notIndependentHumanRelationshipGold"])

    def test_new_package_does_not_call_a_model(self) -> None:
        for path in (ROOT / "src/relationship_b04").glob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            imports = [node for node in ast.walk(tree) if isinstance(node, (ast.Import, ast.ImportFrom))]
            names = []
            for node in imports:
                if isinstance(node, ast.Import):
                    names.extend(alias.name for alias in node.names)
                else:
                    names.append(node.module or "")
            self.assertFalse(any(name.split(".")[0] in {"openai", "requests", "urllib", "httpx"} for name in names))

    def test_historical_manifest_paths_are_the_ones_verified(self) -> None:
        self.assertIn("research/product-first/r08-b/datasets/v2/manifests/holdout.freeze.json", ARTIFACT_MANIFESTS)
        self.assertIn("research/product-first/r08-b/claim-v2/experiment/lite/frozen/frozen-manifest.json", FILE_MAP_MANIFESTS)


if __name__ == "__main__":
    unittest.main()
