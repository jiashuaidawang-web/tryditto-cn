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
from relationship_b04.snapshot import build_research_snapshot, refresh_snapshot_digest, validate_research_snapshot  # noqa: E402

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
        cls.receipts = [research_receipt(row) for row in cls.source["directions"]]
        cls.projection = project_dataset(cls.source, receipts=cls.receipts)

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
        directions = list(reversed(self.source["directions"]))
        reversed_source = {
            **self.source,
            "directions": directions,
            "pairs": list(reversed(self.source["pairs"])),
        }
        again = project_dataset(reversed_source, receipts=[research_receipt(row) for row in directions])
        left = {(row["pairId"], row["ownerId"], row["candidateId"]): row for row in self.projection["directions"]}
        right = {(row["pairId"], row["ownerId"], row["candidateId"]): row for row in again["directions"]}
        self.assertEqual(left, right)

    def test_one_direction_cannot_stand_in_for_both(self) -> None:
        forward = _direction()
        backward = _direction(ownerId="owner-b", candidateId="owner-a", provisionalRecommendation="EXPLORE")
        forward_receipt = research_receipt(forward)
        backward_receipt = research_receipt(backward)
        first = project_directions([forward, backward], receipts=[forward_receipt, backward_receipt])
        second = project_directions([backward, forward], receipts=[backward_receipt, forward_receipt])
        by_owner = {row["ownerId"]: row for row in first}
        self.assertEqual(by_owner["owner-a"]["effectiveRecommendation"], "RECOMMEND")
        self.assertEqual(by_owner["owner-b"]["effectiveRecommendation"], "EXPLORE")
        self.assertFalse(any(row["mayEnterCandidatePool"] for row in first))
        self.assertEqual(first, [second[1], second[0]])
        alone = project_direction(forward, receipt=forward_receipt)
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
            direction = _direction(
                profileEligibility="INELIGIBLE" if reasons != ["INTENT_HYPOTHESIS_INCOMPATIBLE"] else "NOT_RECOMMENDED_UNDER_HYPOTHESIS",
                structuredGateReasons=reasons,
            )
            result = project_direction(direction, receipt=research_receipt(direction))
            self.assertEqual(result["semanticRelationshipAssessment"], "RECOMMEND", reasons)
            self.assertEqual(result["effectiveRecommendation"], "REJECT", reasons)
            self.assertFalse(result["mayEnterCandidatePool"], reasons)
            self.assertFalse(result["publishesMatch"], reasons)

    def test_critical_unknowns_and_unconfirmed_intent_do_not_recommend(self) -> None:
        unknown_direction = _direction(profileEligibility="NEED_CLARIFICATION", structuredGateReasons=["BOUNDARY_UNKNOWN"])
        intent_direction = _direction(profileEligibility="NEED_CLARIFICATION", structuredGateReasons=["INTENT_HYPOTHESIS_UNCONFIRMED"])
        unknown = project_direction(unknown_direction, receipt=research_receipt(unknown_direction))
        intent = project_direction(intent_direction, receipt=research_receipt(intent_direction))
        self.assertEqual(unknown["effectiveRecommendation"], "WAIT")
        self.assertEqual(unknown["purposeEligibility"], "ELIGIBLE")
        self.assertEqual(intent["effectiveRecommendation"], "WAIT")
        self.assertEqual(intent["purposeEligibility"], "NEED_CLARIFICATION")
        self.assertEqual(intent["semanticRelationshipAssessment"], "RECOMMEND")
        withheld_direction = _direction()
        optional_direction = _direction()
        withheld = project_direction(withheld_direction, receipt=research_receipt(withheld_direction), withholdings=[{"code": "boundary.indoor_smoking", "critical": True}])
        optional = project_direction(optional_direction, receipt=research_receipt(optional_direction), withholdings=[{"code": "hobby.note", "critical": False}])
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
        direction = _direction(publishesMatch=True)
        result = project_direction(direction, receipt=research_receipt(direction))
        self.assertFalse(result["publishesMatch"])
        self.assertFalse(result["publishableCandidate"])
        self.assertFalse(research_receipt(direction)["realUserAuthorization"])
        self.assertFalse(research_receipt(direction)["publishesMatch"])

    def test_missing_or_unknown_receipt_waits_and_revocation_rejects(self) -> None:
        direction = _direction()
        other = _direction(ownerId="owner-b", candidateId="owner-a", pairId="T-1")
        for result in (
            project_direction(direction),
            project_direction(direction, receipt=None),
            project_direction(direction, receipt={}),
        ):
            self.assertEqual(result["semanticRelationshipAssessment"], "RECOMMEND")
            self.assertEqual(result["effectiveRecommendation"], "WAIT")
            self.assertIn("RECEIPT_MISSING", result["reasonCodes"])
            self.assertFalse(result["publishesMatch"])
        batch = project_directions([direction, other])
        dataset = project_dataset({
            "directions": [direction, other],
            "pairs": [{"pairId": "T-1", "leftId": "owner-a", "rightId": "owner-b", "purpose": "ROMANTIC_MATCH"}],
        })
        for row in [*batch, *dataset["directions"]]:
            self.assertEqual(row["effectiveRecommendation"], "WAIT")
            self.assertIn("RECEIPT_MISSING", row["reasonCodes"])
        missing_consent = research_receipt(direction)
        del missing_consent["consentState"]
        unknown_consent = research_receipt(direction)
        unknown_consent["consentState"] = "UNKNOWN"
        unrecognized_consent = research_receipt(direction)
        unrecognized_consent["consentState"] = "MAYBE"
        for receipt in (missing_consent, unknown_consent, unrecognized_consent):
            result = project_direction(direction, receipt=receipt)
            self.assertEqual(result["effectiveRecommendation"], "WAIT", receipt.get("consentState"))
            self.assertIn("RECEIPT_CONSENT_UNKNOWN", result["reasonCodes"])
        revoked = research_receipt(direction)
        revoked["status"] = "REVOKED"
        revoked_result = project_direction(direction, receipt=revoked)
        self.assertEqual(revoked_result["effectiveRecommendation"], "REJECT")
        self.assertIn("CONSENT_REVOKED", revoked_result["reasonCodes"])
        accepted = project_direction(direction, receipt=research_receipt(direction))
        self.assertEqual(accepted["effectiveRecommendation"], "RECOMMEND")
        self.assertEqual(accepted["reasonCodes"], [])
        own, borrowed = research_receipt(direction), research_receipt(direction)
        separated = project_directions([direction, other], receipts=[own, borrowed])
        self.assertEqual(separated[0]["effectiveRecommendation"], "RECOMMEND")
        self.assertEqual(separated[1]["effectiveRecommendation"], "WAIT")
        self.assertIn("RECEIPT_INVALID", separated[1]["reasonCodes"])

    def test_pool_requires_a_real_reciprocal_pair(self) -> None:
        left = _direction(pairId="T-9")
        right = _direction(ownerId="owner-b", candidateId="owner-a", pairId="T-9")
        receipts = [research_receipt(left), research_receipt(right)]

        duplicate = project_directions([left, dict(left)], receipts=[research_receipt(left), research_receipt(left)])
        self.assertTrue(all(row["poolDecision"] == "PAIR_DUPLICATE_DIRECTION" for row in duplicate))
        self.assertTrue(all(row["effectiveRecommendation"] == "RECOMMEND" and row["mayEnterCandidatePool"] is False for row in duplicate))

        missing = project_directions([left], receipts=[research_receipt(left)])
        self.assertEqual(missing[0]["poolDecision"], "PAIR_MISSING_REVERSE")
        self.assertEqual(missing[0]["effectiveRecommendation"], "RECOMMEND")
        self.assertFalse(missing[0]["mayEnterCandidatePool"])

        self_pair = _direction(ownerId="owner-a", candidateId="owner-a", pairId="T-self")
        self_rows = project_directions([self_pair], receipts=[research_receipt(self_pair)])
        self.assertEqual(self_rows[0]["poolDecision"], "PAIR_SELF")
        self.assertFalse(self_rows[0]["mayEnterCandidatePool"])

        sideways = _direction(ownerId="owner-a", candidateId="owner-c", pairId="T-9")
        nonreciprocal = project_directions(
            [left, sideways],
            receipts=[research_receipt(left), research_receipt(sideways)],
        )
        self.assertTrue(all(row["poolDecision"] == "PAIR_NOT_RECIPROCAL" for row in nonreciprocal))
        self.assertTrue(all(row["mayEnterCandidatePool"] is False for row in nonreciprocal))

        mismatched = _direction(ownerId="owner-b", candidateId="owner-a", pairId="T-9", purpose="FRIENDSHIP_MATCH")
        purpose_rows = project_directions([left, mismatched], receipts=[research_receipt(left), research_receipt(mismatched)])
        self.assertTrue(all(row["poolDecision"] == "PAIR_PURPOSE_MISMATCH" for row in purpose_rows))
        self.assertTrue(all(row["effectiveRecommendation"] == "RECOMMEND" and row["mayEnterCandidatePool"] is False for row in purpose_rows))

        explore = _direction(ownerId="owner-b", candidateId="owner-a", pairId="T-9", provisionalRecommendation="EXPLORE")
        explore_rows = project_directions([left, explore], receipts=[research_receipt(left), research_receipt(explore)])
        self.assertEqual({row["poolDecision"] for row in explore_rows}, {"UNILATERAL_DOES_NOT_ENTER", "GATES_DO_NOT_ENTER"})
        self.assertTrue(all(row["mayEnterCandidatePool"] is False and row["publishesMatch"] is False for row in explore_rows))

        entered = project_directions([left, right], receipts=receipts)
        swapped = project_directions([right, left], receipts=[receipts[1], receipts[0]])
        self.assertTrue(all(row["mayEnterCandidatePool"] and row["poolDecision"] == "ENTER_RESEARCH_POOL" for row in entered))
        self.assertTrue(all(row["publishesMatch"] is False for row in entered))
        self.assertEqual(
            sorted((row["ownerId"], row["effectiveRecommendation"], row["mayEnterCandidatePool"], row["poolDecision"]) for row in entered),
            sorted((row["ownerId"], row["effectiveRecommendation"], row["mayEnterCandidatePool"], row["poolDecision"]) for row in swapped),
        )
        bad_meta = [{"pairId": "T-9", "leftId": "owner-a", "rightId": "owner-z", "purpose": "ROMANTIC_MATCH"}]
        meta_rows = project_directions([left, right], receipts=receipts, pairs=bad_meta)
        self.assertTrue(all(row["poolDecision"] == "PAIR_METADATA_MISMATCH" and row["mayEnterCandidatePool"] is False for row in meta_rows))
        dataset = project_dataset({"directions": [left, right], "pairs": bad_meta}, receipts=receipts)
        self.assertEqual(dataset["pairs"][0]["poolDecision"], "PAIR_METADATA_MISMATCH")
        self.assertFalse(dataset["pairs"][0]["mayEnterCandidatePool"])
        self.assertFalse(dataset["pairs"][0]["publishesMatch"])
        self.assertTrue(all(row["semanticRelationshipAssessment"] == "RECOMMEND" for row in dataset["directions"]))

    def test_pool_requires_subjects_and_unique_pair_metadata(self) -> None:
        left = _direction(pairId="T-9")
        right = _direction(ownerId="owner-b", candidateId="owner-a", pairId="T-9")
        receipts = [research_receipt(left), research_receipt(right)]
        meta = {"pairId": "T-9", "leftId": "owner-a", "rightId": "owner-b", "purpose": "ROMANTIC_MATCH"}
        entered = project_dataset({"directions": [left, right], "pairs": [meta]}, receipts=receipts)
        self.assertEqual(entered["pairs"][0]["poolDecision"], "ENTER_RESEARCH_POOL")
        self.assertTrue(entered["pairs"][0]["mayEnterCandidatePool"])
        self.assertTrue(all(row["mayEnterCandidatePool"] for row in entered["directions"]))
        self.assertEqual((entered["pairs"][0]["leftId"], entered["pairs"][0]["rightId"], entered["pairs"][0]["purpose"]), ("owner-a", "owner-b", "ROMANTIC_MATCH"))

        blank = _direction(ownerId="", candidateId="owner-b", pairId="T-empty")
        blank_reverse = _direction(ownerId="owner-b", candidateId="", pairId="T-empty")
        blank_rows = project_directions(
            [blank, blank_reverse],
            receipts=[research_receipt(blank), research_receipt(blank_reverse)],
            pairs=[{"pairId": "T-empty", "leftId": "", "rightId": "owner-b", "purpose": "ROMANTIC_MATCH"}],
        )
        blank_dataset = project_dataset({
            "directions": [blank, blank_reverse],
            "pairs": [{"pairId": "T-empty", "leftId": "", "rightId": "owner-b", "purpose": "ROMANTIC_MATCH"}],
        }, receipts=[research_receipt(blank), research_receipt(blank_reverse)])
        self.assertTrue(all(row["semanticRelationshipAssessment"] == "RECOMMEND" and row["effectiveRecommendation"] == "RECOMMEND" for row in blank_rows))
        self.assertTrue(all(row["poolDecision"] == "PAIR_SUBJECT_INVALID" and row["mayEnterCandidatePool"] is False for row in blank_rows))
        self.assertEqual(blank_dataset["pairs"][0]["poolDecision"], "PAIR_SUBJECT_INVALID")
        self.assertFalse(blank_dataset["pairs"][0]["mayEnterCandidatePool"])
        self.assertFalse(blank_dataset["pairs"][0]["publishesMatch"])

        duplicate_rows = project_directions([left, right], receipts=receipts, pairs=[meta, dict(meta)])
        duplicate = project_dataset({"directions": [left, right], "pairs": [meta, dict(meta)]}, receipts=receipts)
        self.assertTrue(all(row["effectiveRecommendation"] == "RECOMMEND" and row["semanticRelationshipAssessment"] == "RECOMMEND" for row in duplicate_rows))
        self.assertTrue(all(row["poolDecision"] == "PAIR_METADATA_DUPLICATE" and row["mayEnterCandidatePool"] is False for row in duplicate_rows))
        self.assertTrue(all(pair["poolDecision"] == "PAIR_METADATA_DUPLICATE" and pair["mayEnterCandidatePool"] is False and pair["publishesMatch"] is False for pair in duplicate["pairs"]))

        conflict = {**meta, "purpose": "FRIENDSHIP_MATCH"}
        first = project_dataset({"directions": [left, right], "pairs": [meta, conflict]}, receipts=receipts)
        second = project_dataset({"directions": [left, right], "pairs": [conflict, meta]}, receipts=receipts)
        self.assertEqual(first["pairs"], second["pairs"])
        self.assertEqual(first["pairs"][0]["poolDecision"], "PAIR_METADATA_DUPLICATE")
        self.assertFalse(first["pairs"][0]["mayEnterCandidatePool"])
        self.assertEqual((first["pairs"][0]["leftId"], first["pairs"][0]["rightId"], first["pairs"][0]["purpose"]), ("owner-a", "owner-b", "ROMANTIC_MATCH"))
        self.assertTrue(all(row["mayEnterCandidatePool"] is False and row["effectiveRecommendation"] == "RECOMMEND" for row in first["directions"]))
        self.assertEqual(
            [(row["ownerId"], row["poolDecision"]) for row in first["directions"]],
            [(row["ownerId"], row["poolDecision"]) for row in second["directions"]],
        )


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
        blocked_direction = _direction(profileEligibility="INELIGIBLE", structuredGateReasons=["BOUNDARY"])
        blocked = project_direction(blocked_direction, receipt=research_receipt(blocked_direction), snapshot=snapshot)
        self.assertEqual(blocked["semanticRelationshipAssessment"], "RECOMMEND")
        self.assertEqual(blocked["effectiveRecommendation"], "REJECT")
        candidate = self._snapshot(provenance="AI_CANDIDATE", claims=[_claim("owner-a", "AI_CANDIDATE")])
        held_direction = _direction()
        held = project_direction(held_direction, receipt=research_receipt(held_direction), snapshot=candidate)
        self.assertEqual(held["effectiveRecommendation"], "WAIT")
        self.assertIn("UNVERIFIED_MODEL_OUTPUT", held["reasonCodes"])

    def test_snapshot_is_revalidated_at_consumption(self) -> None:
        direction = _direction()
        receipt = research_receipt(direction)
        fresh = self._snapshot()
        fresh["usableForRecommendation"] = True
        fresh["problems"] = []
        accepted = project_direction(direction, receipt=receipt, snapshot=fresh, as_of="2026-11-29T00:00:00")
        self.assertEqual(accepted["effectiveRecommendation"], "RECOMMEND")
        self.assertEqual(accepted["reasonCodes"], [])

        expired = project_direction(direction, receipt=receipt, snapshot=fresh, as_of="2026-12-01T00:00:00")
        self.assertEqual(expired["effectiveRecommendation"], "WAIT")
        self.assertIn("SNAPSHOT_EXPIRED", expired["reasonCodes"])
        exact = project_direction(direction, receipt=receipt, snapshot=fresh, as_of=fresh["expiresAt"])
        self.assertEqual(exact["effectiveRecommendation"], "WAIT")
        self.assertIn("SNAPSHOT_EXPIRED", exact["reasonCodes"])

        future = self._snapshot(as_of="2026-12-01T00:00:00", expires_at="2026-12-02T00:00:00")
        future["usableForRecommendation"] = True
        future["problems"] = []
        not_yet = project_direction(direction, receipt=receipt, snapshot=future, as_of="2026-11-29T00:00:00")
        self.assertEqual(not_yet["effectiveRecommendation"], "WAIT")
        self.assertIn("SNAPSHOT_NOT_YET_EFFECTIVE", not_yet["reasonCodes"])
        self.assertNotIn("SNAPSHOT_DIGEST_MISMATCH", not_yet["reasonCodes"])

        broken = copy.deepcopy(fresh)
        broken["sourceDigest"] = "0" * 64
        broken["usableForRecommendation"] = True
        broken["problems"] = []
        digest_result = project_direction(direction, receipt=receipt, snapshot=broken)
        self.assertEqual(digest_result["effectiveRecommendation"], "WAIT")
        self.assertIn("SNAPSHOT_DIGEST_MISMATCH", digest_result["reasonCodes"])

        other_owner = self._snapshot(owner_id="owner-b")
        other_owner["usableForRecommendation"] = True
        other_owner["problems"] = []
        owner_result = project_direction(direction, receipt=receipt, snapshot=other_owner)
        self.assertIn("SNAPSHOT_OWNER_MISMATCH", owner_result["reasonCodes"])
        self.assertNotIn("SNAPSHOT_DIGEST_MISMATCH", owner_result["reasonCodes"])
        self.assertEqual(owner_result["effectiveRecommendation"], "WAIT")

        other_purpose = self._snapshot(purpose="FRIENDSHIP_MATCH")
        purpose_result = project_direction(direction, receipt=receipt, snapshot=other_purpose)
        self.assertIn("SNAPSHOT_PURPOSE_MISMATCH", purpose_result["reasonCodes"])
        self.assertEqual(purpose_result["effectiveRecommendation"], "WAIT")

        wrong_version = copy.deepcopy(fresh)
        wrong_version["schemaVersion"] = "other-schema"
        wrong_version["consentContext"]["schemaVersion"] = "other-schema"
        wrong_version["eligibilityReceipt"]["schemaVersion"] = "other-schema"
        refresh_snapshot_digest(wrong_version)
        wrong_version["usableForRecommendation"] = True
        wrong_version["problems"] = []
        version_result = project_direction(direction, receipt=receipt, snapshot=wrong_version)
        self.assertIn("SNAPSHOT_VERSION_MISMATCH", version_result["reasonCodes"])
        self.assertNotIn("SNAPSHOT_DIGEST_MISMATCH", version_result["reasonCodes"])
        self.assertEqual(version_result["effectiveRecommendation"], "WAIT")

        missing_receipt = project_direction(direction, receipt=None, snapshot=fresh)
        self.assertEqual(missing_receipt["effectiveRecommendation"], "WAIT")
        self.assertIn("RECEIPT_MISSING", missing_receipt["reasonCodes"])
        self.assertNotIn("SNAPSHOT_EXPIRED", missing_receipt["reasonCodes"])

        dated = copy.deepcopy(fresh)
        dated["asOf"] = "2026-11-29"
        dated["expiresAt"] = "2026-11-30"
        dated["eligibilityReceipt"]["asOf"] = "2026-11-29"
        dated["eligibilityReceipt"]["expiresAt"] = "2026-11-30"
        refresh_snapshot_digest(dated)
        dated_exact = project_direction(direction, receipt=receipt, snapshot=dated, as_of="2026-11-30")
        self.assertIn("SNAPSHOT_EXPIRED", dated_exact["reasonCodes"])
        invalid = copy.deepcopy(fresh)
        invalid["asOf"] = "not-a-time"
        invalid["eligibilityReceipt"]["asOf"] = "not-a-time"
        refresh_snapshot_digest(invalid)
        invalid["usableForRecommendation"] = True
        invalid["problems"] = []
        invalid_result = project_direction(direction, receipt=receipt, snapshot=invalid)
        self.assertEqual(invalid_result["effectiveRecommendation"], "WAIT")
        self.assertIn("SNAPSHOT_TIME_INVALID", invalid_result["reasonCodes"])

    def test_embedded_snapshot_consent_is_judged_on_its_own(self) -> None:
        direction = _direction()
        receipt = research_receipt(direction)
        fresh = self._snapshot()
        fresh["usableForRecommendation"] = True
        fresh["problems"] = []
        accepted = project_direction(direction, receipt=receipt, snapshot=fresh)
        self.assertEqual(accepted["effectiveRecommendation"], "RECOMMEND")
        self.assertEqual(accepted["reasonCodes"], [])
        self.assertEqual(fresh["consentContext"]["kind"], "SYNTHETIC_RESEARCH")
        self.assertEqual(fresh["eligibilityReceipt"]["consentKind"], "SYNTHETIC_RESEARCH")
        self.assertEqual(fresh["eligibilityReceipt"]["status"], "RESEARCH_VALID")

        questionnaire = self._snapshot(
            provenance="DETERMINISTIC_QUESTIONNAIRE",
            claims=[_claim("owner-a", "DETERMINISTIC_QUESTIONNAIRE", "OPTION_SELECTED")],
        )
        questionnaire_result = project_direction(direction, receipt=receipt, snapshot=questionnaire)
        self.assertEqual(questionnaire_result["effectiveRecommendation"], "RECOMMEND")
        self.assertEqual(questionnaire_result["reasonCodes"], [])
        self.assertEqual(questionnaire["consentContext"]["kind"], "DETERMINISTIC_QUESTIONNAIRE")
        self.assertEqual(questionnaire["eligibilityReceipt"]["consentKind"], "DETERMINISTIC_QUESTIONNAIRE")

        unknown = copy.deepcopy(fresh)
        unknown["eligibilityReceipt"]["consentKind"] = "UNKNOWN"
        refresh_snapshot_digest(unknown)
        unknown["usableForRecommendation"] = True
        unknown["problems"] = []
        unknown_result = project_direction(direction, receipt=receipt, snapshot=unknown)
        self.assertEqual(unknown_result["semanticRelationshipAssessment"], "RECOMMEND")
        self.assertEqual(unknown_result["effectiveRecommendation"], "WAIT")
        self.assertIn("SNAPSHOT_CONSENT_UNKNOWN", unknown_result["reasonCodes"])
        for absent in ("SNAPSHOT_DIGEST_MISMATCH", "SNAPSHOT_VERSION_MISMATCH", "SNAPSHOT_EXPIRED", "RECEIPT_MISSING", "CONSENT_REVOKED", "SNAPSHOT_CONSENT_MISMATCH"):
            self.assertNotIn(absent, unknown_result["reasonCodes"])

        revoked = copy.deepcopy(fresh)
        revoked["eligibilityReceipt"]["status"] = "REVOKED"
        refresh_snapshot_digest(revoked)
        revoked["usableForRecommendation"] = True
        revoked["problems"] = []
        revoked_result = project_direction(direction, receipt=receipt, snapshot=revoked)
        self.assertEqual(revoked_result["semanticRelationshipAssessment"], "RECOMMEND")
        self.assertEqual(revoked_result["effectiveRecommendation"], "REJECT")
        self.assertIn("CONSENT_REVOKED", revoked_result["reasonCodes"])
        self.assertNotIn("SNAPSHOT_CONSENT_UNKNOWN", revoked_result["reasonCodes"])
        self.assertNotIn("SNAPSHOT_DIGEST_MISMATCH", revoked_result["reasonCodes"])

        mismatched = copy.deepcopy(fresh)
        mismatched["eligibilityReceipt"]["consentKind"] = "DETERMINISTIC_QUESTIONNAIRE"
        refresh_snapshot_digest(mismatched)
        mismatched["usableForRecommendation"] = True
        mismatched["problems"] = []
        mismatch_result = project_direction(direction, receipt=receipt, snapshot=mismatched)
        self.assertEqual(mismatch_result["effectiveRecommendation"], "WAIT")
        self.assertIn("SNAPSHOT_CONSENT_MISMATCH", mismatch_result["reasonCodes"])
        self.assertNotIn("SNAPSHOT_CONSENT_UNKNOWN", mismatch_result["reasonCodes"])
        self.assertNotIn("CONSENT_REVOKED", mismatch_result["reasonCodes"])
        self.assertNotIn("SNAPSHOT_DIGEST_MISMATCH", mismatch_result["reasonCodes"])
        self.assertNotIn("SNAPSHOT_VERSION_MISMATCH", mismatch_result["reasonCodes"])

    def _research_snapshot(self, owner: str, provenance: str = "REVIEWED_SYNTHETIC") -> dict:
        verification = "OPTION_SELECTED" if provenance == "DETERMINISTIC_QUESTIONNAIRE" else "REVIEWED"
        snapshot = self._snapshot(
            owner_id=owner,
            provenance=provenance,
            claims=[_claim(owner, provenance, verification)],
        )
        snapshot["usableForRecommendation"] = True
        snapshot["problems"] = []
        return snapshot

    def _with_receipt(self, snapshot: dict, **changes) -> dict:
        edited = copy.deepcopy(snapshot)
        for key, value in changes.items():
            if value is None:
                edited["eligibilityReceipt"].pop(key, None)
            else:
                edited["eligibilityReceipt"][key] = value
        refresh_snapshot_digest(edited)
        edited["usableForRecommendation"] = True
        edited["problems"] = []
        return edited

    def _projected_pair(self, snapshots: list[dict], recommendation: str = "RECOMMEND") -> dict:
        left = _direction(pairId="T-embed", provisionalRecommendation=recommendation)
        right = _direction(
            ownerId="owner-b",
            candidateId="owner-a",
            pairId="T-embed",
            provisionalRecommendation=recommendation,
        )
        return project_dataset(
            {
                "directions": [left, right],
                "pairs": [{
                    "pairId": "T-embed",
                    "leftId": "owner-a",
                    "rightId": "owner-b",
                    "purpose": "ROMANTIC_MATCH",
                }],
            },
            receipts=[research_receipt(left), research_receipt(right)],
            snapshots=snapshots,
        )

    def _assert_closed(self, dataset: dict, effective: str, reason: str) -> None:
        self.assertEqual(dataset["externalModelCalls"], 0)
        self.assertFalse(dataset["publishesMatch"])
        pair = dataset["pairs"][0]
        self.assertNotEqual(pair["poolDecision"], "ENTER_RESEARCH_POOL")
        self.assertFalse(pair["mayEnterCandidatePool"])
        self.assertFalse(pair["publishesMatch"])
        self.assertEqual(len(dataset["directions"]), 2)
        for row in dataset["directions"]:
            self.assertEqual(row["semanticRelationshipAssessment"], row["originalSemanticRecommendation"])
            self.assertEqual(row["effectiveRecommendation"], effective)
            self.assertNotIn(row["effectiveRecommendation"], {"RECOMMEND", "EXPLORE"})
            self.assertIn(reason, row["reasonCodes"])
            self.assertFalse(row["mayEnterCandidatePool"])
            self.assertNotEqual(row["poolDecision"], "ENTER_RESEARCH_POOL")
            self.assertFalse(row["publishesMatch"])
            self.assertFalse(row["publishableCandidate"])
            if effective != "REJECT":
                self.assertNotIn("CONSENT_REVOKED", row["reasonCodes"])

    def test_embedded_receipt_status_provenance_and_revocation_conflict(self) -> None:
        synthetic = [
            self._research_snapshot("owner-a"),
            self._research_snapshot("owner-b"),
        ]
        accepted = self._projected_pair(synthetic)
        self.assertEqual(accepted["pairs"][0]["poolDecision"], "ENTER_RESEARCH_POOL")
        self.assertTrue(all(
            row["effectiveRecommendation"] == "RECOMMEND" and row["reasonCodes"] == [] and row["mayEnterCandidatePool"]
            for row in accepted["directions"]
        ))
        questionnaire = [
            self._research_snapshot("owner-a", "DETERMINISTIC_QUESTIONNAIRE"),
            self._research_snapshot("owner-b", "DETERMINISTIC_QUESTIONNAIRE"),
        ]
        questionnaire_result = self._projected_pair(questionnaire)
        self.assertEqual(questionnaire_result["pairs"][0]["poolDecision"], "ENTER_RESEARCH_POOL")
        self.assertTrue(all(
            row["effectiveRecommendation"] == "RECOMMEND"
            and row["reasonCodes"] == []
            and row["mayEnterCandidatePool"]
            and snapshots["eligibilityReceipt"]["status"] == "RESEARCH_VALID"
            and snapshots["eligibilityReceipt"]["consentKind"] == "DETERMINISTIC_QUESTIONNAIRE"
            for row, snapshots in zip(questionnaire_result["directions"], questionnaire)
        ))

        for status in (None, "UNKNOWN", "BLOCKED", "NEED_CLARIFICATION"):
            broken = [
                self._with_receipt(synthetic[0], status=status),
                self._with_receipt(synthetic[1], status=status),
            ]
            for snapshot in broken:
                self.assertTrue(snapshot["usableForRecommendation"])
                self.assertEqual(snapshot["problems"], [])
                self.assertNotEqual(snapshot["eligibilityReceipt"].get("status"), "RESEARCH_VALID")
            self._assert_closed(self._projected_pair(broken), "WAIT", "SNAPSHOT_RECEIPT_STATUS_INVALID")
            self._assert_closed(
                self._projected_pair(broken, recommendation="EXPLORE"),
                "WAIT",
                "SNAPSHOT_RECEIPT_STATUS_INVALID",
            )

        mismatched = [
            self._with_receipt(synthetic[0], provenance="DETERMINISTIC_QUESTIONNAIRE"),
            self._with_receipt(synthetic[1], provenance="DETERMINISTIC_QUESTIONNAIRE"),
        ]
        for snapshot in mismatched:
            self.assertEqual(snapshot["provenance"], "REVIEWED_SYNTHETIC")
            self.assertEqual(snapshot["eligibilityReceipt"]["provenance"], "DETERMINISTIC_QUESTIONNAIRE")
            self.assertEqual(snapshot["eligibilityReceipt"]["status"], "RESEARCH_VALID")
        provenance_result = self._projected_pair(mismatched)
        self._assert_closed(provenance_result, "WAIT", "SNAPSHOT_MISMATCH")
        for row in provenance_result["directions"]:
            self.assertNotIn("SNAPSHOT_DIGEST_MISMATCH", row["reasonCodes"])
            self.assertNotIn("SNAPSHOT_CONSENT_MISMATCH", row["reasonCodes"])
            self.assertNotIn("SNAPSHOT_RECEIPT_STATUS_INVALID", row["reasonCodes"])
        self._assert_closed(self._projected_pair(mismatched, recommendation="EXPLORE"), "WAIT", "SNAPSHOT_MISMATCH")

        conflicts = (
            {"consentKind": "REVOKED", "consentState": "SYNTHETIC_RESEARCH"},
            {"consentKind": "SYNTHETIC_RESEARCH", "consentState": "WITHDRAWN"},
        )
        for changes in conflicts:
            revoked = [self._with_receipt(synthetic[0], **changes), self._with_receipt(synthetic[1], **changes)]
            for snapshot in revoked:
                self.assertEqual(snapshot["eligibilityReceipt"]["status"], "RESEARCH_VALID")
                self.assertNotEqual(snapshot["eligibilityReceipt"]["consentKind"], snapshot["eligibilityReceipt"]["consentState"])
                self.assertEqual(validate_research_snapshot(snapshot), ["RECEIPT_REVOKED"])
            revoked_result = self._projected_pair(revoked)
            self._assert_closed(revoked_result, "REJECT", "CONSENT_REVOKED")
            for row in revoked_result["directions"]:
                self.assertNotIn("SNAPSHOT_CONSENT_MISMATCH", row["reasonCodes"])
                self.assertNotIn("SNAPSHOT_CONSENT_UNKNOWN", row["reasonCodes"])
                self.assertNotIn("SNAPSHOT_RECEIPT_STATUS_INVALID", row["reasonCodes"])
            self._assert_closed(
                self._projected_pair(revoked, recommendation="EXPLORE"),
                "REJECT",
                "CONSENT_REVOKED",
            )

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
            # urllib stays in the audited L1 adapter and the E1/E2/E3/E4 chat runners.
            # The runners are not imported by scoring, and unit tests do not send.
            banned = {"openai", "requests", "httpx"}
            if path.name not in {
                "embedding_openai_adapter.py",
                "e1_e2_execute.py",
                "e1_e2_domestic_execute.py",
                "e3_e4_execute.py",
            }:
                banned.add("urllib")
            self.assertFalse(any(name.split(".")[0] in banned for name in names), path.name)

    def test_historical_manifest_paths_are_the_ones_verified(self) -> None:
        self.assertIn("research/product-first/r08-b/datasets/v2/manifests/holdout.freeze.json", ARTIFACT_MANIFESTS)
        self.assertIn("research/product-first/r08-b/claim-v2/experiment/lite/frozen/frozen-manifest.json", FILE_MAP_MANIFESTS)


def _research_api() -> dict:
    """Resolve the consumption-contract symbols without hiding a missing entry."""
    import relationship_b04.eligibility as eligibility
    import relationship_b04.snapshot as snapshot

    return {
        "project_relationship_research": getattr(eligibility, "project_relationship_research", None),
        "project_frozen_replay": getattr(eligibility, "project_frozen_replay", None),
        "recommendation_blocking_problems": getattr(snapshot, "recommendation_blocking_problems", None),
        "embedded_receipt_status_class": getattr(snapshot, "embedded_receipt_status_class", None),
        "FROZEN_REPLAY": getattr(eligibility, "FROZEN_REPLAY", None),
        "RELATIONSHIP_RESEARCH": getattr(eligibility, "RELATIONSHIP_RESEARCH", None),
    }


class ResearchConsumptionContractTests(unittest.TestCase):
    """Counterexamples for the F01 research-consumption contract.

    Assertions describe the required contract. A failure on the baseline is a
    reproduced gap. A pass means the current source already behaves that way.
    """

    def _valid_snapshot(self, owner: str, provenance: str = "REVIEWED_SYNTHETIC") -> dict:
        verification = "OPTION_SELECTED" if provenance == "DETERMINISTIC_QUESTIONNAIRE" else "REVIEWED"
        return build_research_snapshot(
            owner_id=owner,
            snapshot_revision="rev-" + owner,
            purpose="ROMANTIC_MATCH",
            as_of="2026-11-29T00:00:00",
            expires_at="2026-11-30T00:00:00",
            provenance=provenance,
            claims=[_claim(owner, provenance, verification)],
        )

    def _with_status(self, snapshot: dict, status: str | None) -> dict:
        edited = copy.deepcopy(snapshot)
        if status is None:
            edited["eligibilityReceipt"].pop("status", None)
        else:
            edited["eligibilityReceipt"]["status"] = status
        refresh_snapshot_digest(edited)
        edited["usableForRecommendation"] = True
        edited["problems"] = []
        return edited

    def _research_pair(self):
        left = _direction(pairId="T-research")
        right = _direction(ownerId="owner-b", candidateId="owner-a", pairId="T-research")
        meta = {
            "pairId": "T-research",
            "leftId": "owner-a",
            "rightId": "owner-b",
            "purpose": "ROMANTIC_MATCH",
        }
        document = {"directions": [left, right], "pairs": [meta]}
        receipts = [research_receipt(left), research_receipt(right)]
        snapshots = [self._valid_snapshot("owner-a"), self._valid_snapshot("owner-b")]
        return document, receipts, snapshots

    def _require(self, name: str):
        symbol = _research_api()[name]
        if symbol is None:
            self.fail("missing " + name)
        return symbol

    def test_f01a_projection_already_blocks_non_recommendable_status(self) -> None:
        direction = _direction()
        receipt = research_receipt(direction)
        base = self._valid_snapshot("owner-a")
        for status in (None, "UNKNOWN", "BLOCKED", "NEED_CLARIFICATION", "NOT_A_STATUS"):
            snapshot = self._with_status(base, status)
            structural = validate_research_snapshot(snapshot)
            projected = project_direction(direction, receipt=receipt, snapshot=snapshot, as_of="2026-11-29T12:00:00")
            self.assertEqual(structural, [], status)
            self.assertEqual(snapshot["problems"], [])
            self.assertTrue(snapshot["usableForRecommendation"])
            self.assertEqual(projected["effectiveRecommendation"], "WAIT", status)
            self.assertIn("SNAPSHOT_RECEIPT_STATUS_INVALID", projected["reasonCodes"])
            self.assertNotIn(projected["effectiveRecommendation"], {"RECOMMEND", "EXPLORE"})
            self.assertFalse(projected["mayEnterCandidatePool"])
            self.assertFalse(projected["publishesMatch"])
        for status in ("REVOKED", "WITHDRAWN"):
            snapshot = self._with_status(base, status)
            projected = project_direction(direction, receipt=receipt, snapshot=snapshot, as_of="2026-11-29T12:00:00")
            self.assertEqual(validate_research_snapshot(snapshot), ["RECEIPT_REVOKED"])
            self.assertEqual(projected["effectiveRecommendation"], "REJECT", status)
            self.assertIn("CONSENT_REVOKED", projected["reasonCodes"])
            self.assertNotIn("SNAPSHOT_RECEIPT_STATUS_INVALID", projected["reasonCodes"])
        fresh = self._with_status(base, "RESEARCH_VALID")
        accepted = project_direction(direction, receipt=receipt, snapshot=fresh, as_of="2026-11-29T12:00:00")
        self.assertEqual(validate_research_snapshot(fresh), [])
        self.assertEqual(accepted["effectiveRecommendation"], "RECOMMEND")
        self.assertEqual(accepted["reasonCodes"], [])

    def test_f01a_shared_validator_splits_structure_from_recommendation(self) -> None:
        api = _research_api()
        validator = api["recommendation_blocking_problems"]
        status_class = api["embedded_receipt_status_class"]
        if validator is None or status_class is None:
            direction = _direction()
            receipt = research_receipt(direction)
            base = self._valid_snapshot("owner-a")
            gaps = []
            for status in (None, "UNKNOWN", "BLOCKED", "NEED_CLARIFICATION", "NOT_A_STATUS"):
                snapshot = self._with_status(base, status)
                structural = validate_research_snapshot(snapshot)
                projected = project_direction(direction, receipt=receipt, snapshot=snapshot, as_of="2026-11-29T12:00:00")
                if structural == [] and projected["effectiveRecommendation"] != "RECOMMEND":
                    gaps.append(repr(status))
            self.fail(
                "F01-A reproduced: validate_research_snapshot returns no structural problems for "
                + ", ".join(gaps)
                + ", while projection blocks them. No shared recommendation validator exists, so an empty problems list can be misread as recommendation eligibility."
            )
        direction = _direction()
        receipt = research_receipt(direction)
        base = self._valid_snapshot("owner-a")
        expected = {
            None: "UNRECOGNIZED",
            "UNKNOWN": "UNRECOGNIZED",
            "BLOCKED": "HELD",
            "NEED_CLARIFICATION": "HELD",
            "NOT_A_STATUS": "UNRECOGNIZED",
            "RESEARCH_VALID": "RECOMMENDABLE",
            "REVOKED": "REVOKED",
            "WITHDRAWN": "REVOKED",
        }
        for status, kind in expected.items():
            snapshot = self._with_status(base, status)
            self.assertEqual(status_class(snapshot["eligibilityReceipt"].get("status")), kind)
            structural = validate_research_snapshot(snapshot)
            blocking = validator(snapshot, now="2026-11-29T12:00:00")
            projected = project_direction(direction, receipt=receipt, snapshot=snapshot, as_of="2026-11-29T12:00:00")
            if kind == "RECOMMENDABLE":
                self.assertEqual(structural, [])
                self.assertEqual(blocking, [])
                self.assertEqual(projected["effectiveRecommendation"], "RECOMMEND")
            elif kind == "REVOKED":
                self.assertEqual(structural, ["RECEIPT_REVOKED"])
                self.assertIn("RECEIPT_REVOKED", blocking)
                self.assertNotIn("RECEIPT_STATUS_NOT_RECOMMENDABLE", blocking)
                self.assertEqual(projected["effectiveRecommendation"], "REJECT")
                self.assertIn("CONSENT_REVOKED", projected["reasonCodes"])
            else:
                self.assertEqual(structural, [])
                self.assertIn("RECEIPT_STATUS_NOT_RECOMMENDABLE", blocking)
                self.assertFalse(any(code.startswith("MISSING_") or code == "DIGEST" for code in blocking if code == "DIGEST"))
                self.assertNotIn("DIGEST", blocking)
                self.assertEqual(projected["effectiveRecommendation"], "WAIT")
                self.assertIn("SNAPSHOT_RECEIPT_STATUS_INVALID", projected["reasonCodes"])
        clarified = build_research_snapshot(
            owner_id="owner-a",
            snapshot_revision="rev-clarify",
            purpose="ROMANTIC_MATCH",
            as_of="2026-11-29T00:00:00",
            expires_at="2026-11-30T00:00:00",
            provenance="REVIEWED_SYNTHETIC",
            claims=[_claim("owner-a")],
            critical_unknowns=[{"code": "INTENT_UNKNOWN", "critical": True, "statement": "意图仍未确认。"}],
        )
        self.assertEqual(clarified["eligibilityReceipt"]["status"], "NEED_CLARIFICATION")
        self.assertEqual(validate_research_snapshot(clarified), [])
        self.assertFalse(clarified["usableForRecommendation"])
        clarified_blocking = validator(clarified, now="2026-11-29T12:00:00")
        self.assertIn("RECEIPT_STATUS_NOT_RECOMMENDABLE", clarified_blocking)
        self.assertIn("CRITICAL_UNKNOWNS", clarified_blocking)
        clarified["usableForRecommendation"] = True
        clarified["problems"] = []
        self.assertIn("CRITICAL_UNKNOWNS", validator(clarified, now="2026-11-29T12:00:00"))

    def test_f01a_valid_digest_does_not_grant_semantic_eligibility(self) -> None:
        direction = _direction()
        receipt = research_receipt(direction)
        snapshot = self._valid_snapshot("owner-a")
        snapshot["criticalUnknowns"] = [{"code": "INTENT_UNKNOWN", "critical": True, "statement": "意图仍未确认。"}]
        refresh_snapshot_digest(snapshot)
        snapshot["usableForRecommendation"] = True
        snapshot["problems"] = []
        self.assertEqual(validate_research_snapshot(snapshot, now="2026-11-29T12:00:00"), [])
        projected = project_direction(direction, receipt=receipt, snapshot=snapshot, as_of="2026-11-29T12:00:00")
        self.assertEqual(projected["semanticRelationshipAssessment"], "RECOMMEND")
        self.assertEqual(projected["effectiveRecommendation"], "WAIT")
        self.assertIn("CRITICAL_UNKNOWN", projected["reasonCodes"])
        self.assertNotIn(projected["effectiveRecommendation"], {"RECOMMEND", "EXPLORE"})
        self.assertFalse(projected["mayEnterCandidatePool"])
        self.assertFalse(projected["publishesMatch"])

    def test_f01b_research_entry_rejects_missing_snapshots_without_replay_downgrade(self) -> None:
        document, receipts, snapshots = self._research_pair()
        bypass = project_directions(document["directions"], receipts=receipts)
        api = _research_api()
        research = api["project_relationship_research"]
        frozen = api["project_frozen_replay"]
        if research is None or frozen is None:
            self.assertTrue(all(row["effectiveRecommendation"] == "RECOMMEND" and row["mayEnterCandidatePool"] for row in bypass))
            self.fail(
                "F01-B reproduced: project_directions without snapshots returns bilateral RECOMMEND and pool entry. "
                "No FROZEN_REPLAY / RELATIONSHIP_RESEARCH entry exists, so omission, None, and empty snapshots cannot be isolated from historical replay."
            )
        frozen_result = frozen(document, receipts=receipts)
        self.assertEqual(frozen_result["consumptionMode"], "FROZEN_REPLAY")
        self.assertTrue(frozen_result["historicalSemanticReplay"])
        self.assertTrue(frozen_result["notModelInference"])
        self.assertTrue(all(row["effectiveRecommendation"] == "RECOMMEND" and row["mayEnterCandidatePool"] for row in frozen_result["directions"]))
        self.assertTrue(all(row["semanticRelationshipAssessment"] == "RECOMMEND" for row in frozen_result["directions"]))
        self.assertFalse(frozen_result["publishesMatch"])
        for label, supplied in (
            ("none", None),
            ("empty-list", []),
            ("nones", [None, None]),
            ("empty-dicts", [{}, {}]),
        ):
            result = research(document, receipts=receipts, snapshots=supplied)
            self.assertEqual(result["consumptionMode"], "RELATIONSHIP_RESEARCH", label)
            self.assertFalse(result["historicalSemanticReplay"], label)
            self.assertTrue(result["notModelInference"], label)
            self.assertNotEqual(result["consumptionMode"], frozen_result["consumptionMode"])
            self.assertEqual(result["externalModelCalls"], 0, label)
            self.assertFalse(result["publishesMatch"], label)
            self.assertNotEqual(result["pairs"][0]["poolDecision"], "ENTER_RESEARCH_POOL", label)
            for row in result["directions"]:
                self.assertNotIn(row["effectiveRecommendation"], {"RECOMMEND", "EXPLORE"}, label)
                self.assertEqual(row["semanticRelationshipAssessment"], "RECOMMEND", label)
                self.assertFalse(row["mayEnterCandidatePool"], label)
                self.assertFalse(row["publishesMatch"], label)
                self.assertFalse(row["realUserAuthorization"], label)
        held = research(document, receipts=receipts, snapshots=snapshots)
        self.assertEqual(held["consumptionMode"], "RELATIONSHIP_RESEARCH")
        self.assertTrue(all(row["effectiveRecommendation"] == "RECOMMEND" and row["mayEnterCandidatePool"] for row in held["directions"]))

    def test_f01c_receipt_provenance_and_consent_are_bound(self) -> None:
        direction = _direction()
        expected = {
            "missing": ("WAIT", "RECEIPT_PROVENANCE_UNKNOWN"),
            "UNKNOWN": ("WAIT", "RECEIPT_PROVENANCE_UNKNOWN"),
            "AI_CANDIDATE": ("WAIT", "UNVERIFIED_MODEL_OUTPUT"),
            "LAB_NOTE": ("WAIT", "RECEIPT_PROVENANCE_UNKNOWN"),
            "REAL_USER": ("REJECT", "SYNTHETIC_CANNOT_MINT_REAL_AUTHORIZATION"),
            "PRODUCTION": ("REJECT", "SYNTHETIC_CANNOT_MINT_REAL_AUTHORIZATION"),
            "consent-conflict": ("WAIT", "RECEIPT_PROVENANCE_CONSENT_CONFLICT"),
            "provenance-conflict": ("WAIT", "RECEIPT_PROVENANCE_CONSENT_CONFLICT"),
            "questionnaire": ("RECOMMEND", None),
            "real-flag": ("REJECT", "SYNTHETIC_CANNOT_MINT_REAL_AUTHORIZATION"),
            "real-consent": ("REJECT", "SYNTHETIC_CANNOT_MINT_REAL_AUTHORIZATION"),
        }

        def mutate(name: str, receipt: dict) -> None:
            if name == "missing":
                receipt.pop("provenance")
            elif name == "UNKNOWN":
                receipt["provenance"] = "UNKNOWN"
            elif name == "AI_CANDIDATE":
                receipt["provenance"] = "AI_CANDIDATE"
            elif name == "LAB_NOTE":
                receipt["provenance"] = "LAB_NOTE"
            elif name == "REAL_USER":
                receipt["provenance"] = "REAL_USER"
            elif name == "PRODUCTION":
                receipt["provenance"] = "PRODUCTION"
            elif name == "consent-conflict":
                receipt["consentState"] = "DETERMINISTIC_QUESTIONNAIRE"
            elif name == "provenance-conflict":
                receipt["provenance"] = "DETERMINISTIC_QUESTIONNAIRE"
                receipt["consentState"] = "SYNTHETIC_RESEARCH"
            elif name == "questionnaire":
                receipt["provenance"] = "DETERMINISTIC_QUESTIONNAIRE"
                receipt["consentState"] = "DETERMINISTIC_QUESTIONNAIRE"
            elif name == "real-flag":
                receipt["realUserAuthorization"] = True
            elif name == "real-consent":
                receipt["consentState"] = "REAL_USER"

        for name, (effective, reason) in expected.items():
            receipt = research_receipt(direction)
            mutate(name, receipt)
            result = project_direction(direction, receipt=receipt)
            self.assertEqual(result["effectiveRecommendation"], effective, name)
            self.assertEqual(result["semanticRelationshipAssessment"], "RECOMMEND", name)
            self.assertFalse(result["realUserAuthorization"], name)
            self.assertFalse(result["publishesMatch"], name)
            self.assertFalse(result["mayEnterCandidatePool"], name)
            if reason is None:
                self.assertEqual(result["reasonCodes"], [], name)
            else:
                self.assertIn(reason, result["reasonCodes"], name)
            if effective != "RECOMMEND":
                self.assertNotIn(result["effectiveRecommendation"], {"RECOMMEND", "EXPLORE"})

    def test_f01c_revocation_outranks_provenance_clarification(self) -> None:
        direction = _direction()
        receipt = research_receipt(direction)
        receipt["status"] = "WITHDRAWN"
        receipt["provenance"] = "UNKNOWN"
        receipt["consentState"] = "UNKNOWN"
        result = project_direction(direction, receipt=receipt)
        self.assertEqual(result["effectiveRecommendation"], "REJECT")
        self.assertIn("CONSENT_REVOKED", result["reasonCodes"])
        self.assertNotIn("RECEIPT_PROVENANCE_UNKNOWN", result["reasonCodes"])
        self.assertNotIn("RECEIPT_CONSENT_UNKNOWN", result["reasonCodes"])
        self.assertFalse(result["realUserAuthorization"])
        self.assertFalse(result["publishesMatch"])

    def test_f01c_receipt_cannot_cross_pair_direction_or_purpose(self) -> None:
        original = _direction(pairId="T-1")
        receipt = research_receipt(original)
        other_pair = _direction(pairId="T-2")
        crossed_pair = project_direction(other_pair, receipt=receipt)
        self.assertEqual(crossed_pair["effectiveRecommendation"], "WAIT")
        self.assertIn("RECEIPT_INVALID", crossed_pair["reasonCodes"])
        self.assertNotIn(crossed_pair["effectiveRecommendation"], {"RECOMMEND", "EXPLORE"})
        reverse = _direction(ownerId="owner-b", candidateId="owner-a", pairId="T-1")
        crossed_direction = project_direction(reverse, receipt=receipt)
        self.assertEqual(crossed_direction["effectiveRecommendation"], "WAIT")
        self.assertIn("RECEIPT_INVALID", crossed_direction["reasonCodes"])
        other_purpose = _direction(purpose="FRIENDSHIP_MATCH", pairId="T-1")
        crossed_purpose = project_direction(other_purpose, receipt=receipt)
        self.assertEqual(crossed_purpose["effectiveRecommendation"], "WAIT")
        self.assertIn("RECEIPT_INVALID", crossed_purpose["reasonCodes"])
        self.assertNotIn("signature", receipt)
        self.assertNotIn("authorizationSignature", receipt)
        self.assertFalse(receipt["realUserAuthorization"])
        self.assertFalse(any("signature" in key.lower() for key in receipt))

    def test_f01d_research_pool_requires_complete_bilateral_contract(self) -> None:
        document, receipts, snapshots = self._research_pair()
        left, right = document["directions"]
        bypass = project_directions([left, right], receipts=receipts)
        research = _research_api()["project_relationship_research"]
        if research is None:
            self.assertTrue(all(row["mayEnterCandidatePool"] for row in bypass))
            self.fail(
                "F01-D reproduced: project_directions(pairs=None) enters the research pool. "
                "Blank pairId and empty purpose do the same, and no strict research entry requires metadata, subjects, reciprocity, receipts, and snapshots together."
            )
        missing_meta = research(
            {"directions": [left, right]},
            receipts=receipts,
            snapshots=snapshots,
        )
        self.assertTrue(all(row["effectiveRecommendation"] == "RECOMMEND" for row in missing_meta["directions"]))
        self.assertTrue(all(row["semanticRelationshipAssessment"] == "RECOMMEND" for row in missing_meta["directions"]))
        self.assertTrue(all(row["poolDecision"] == "PAIR_METADATA_MISMATCH" and row["mayEnterCandidatePool"] is False for row in missing_meta["directions"]))
        duplicate = research(
            {"directions": [left, right], "pairs": [document["pairs"][0], dict(document["pairs"][0])]},
            receipts=receipts,
            snapshots=snapshots,
        )
        self.assertTrue(all(row["poolDecision"] == "PAIR_METADATA_DUPLICATE" and row["mayEnterCandidatePool"] is False for row in duplicate["directions"]))
        conflict = dict(document["pairs"][0])
        conflict["purpose"] = "FRIENDSHIP_MATCH"
        conflicting = research(
            {"directions": [left, right], "pairs": [document["pairs"][0], conflict]},
            receipts=receipts,
            snapshots=snapshots,
        )
        self.assertFalse(any(row["mayEnterCandidatePool"] for row in conflicting["directions"]))
        self.assertNotEqual(conflicting["pairs"][0]["poolDecision"], "ENTER_RESEARCH_POOL")
        blank_left = _direction(pairId="", ownerId="owner-a", candidateId="owner-b")
        blank_right = _direction(pairId="", ownerId="owner-b", candidateId="owner-a")
        blank = research(
            {
                "directions": [blank_left, blank_right],
                "pairs": [{"pairId": "", "leftId": "owner-a", "rightId": "owner-b", "purpose": "ROMANTIC_MATCH"}],
            },
            receipts=[research_receipt(blank_left), research_receipt(blank_right)],
            snapshots=snapshots,
        )
        self.assertTrue(all(row["poolDecision"] == "PAIR_ID_INVALID" and row["mayEnterCandidatePool"] is False for row in blank["directions"]))
        self.assertTrue(all(row["semanticRelationshipAssessment"] == "RECOMMEND" for row in blank["directions"]))
        empty_left = _direction(pairId="T-empty-purpose", purpose="")
        empty_right = _direction(ownerId="owner-b", candidateId="owner-a", pairId="T-empty-purpose", purpose="")
        empty_purpose = research(
            {
                "directions": [empty_left, empty_right],
                "pairs": [{"pairId": "T-empty-purpose", "leftId": "owner-a", "rightId": "owner-b", "purpose": ""}],
            },
            receipts=[research_receipt(empty_left), research_receipt(empty_right)],
            snapshots=[self._valid_snapshot("owner-a"), self._valid_snapshot("owner-b")],
        )
        self.assertTrue(all(row["mayEnterCandidatePool"] is False for row in empty_purpose["directions"]))
        self.assertTrue(all(str(row["poolDecision"]).startswith("PAIR_") for row in empty_purpose["directions"]))
        explore = _direction(ownerId="owner-b", candidateId="owner-a", pairId="T-research", provisionalRecommendation="EXPLORE")
        unilateral = research(
            {"directions": [left, explore], "pairs": document["pairs"]},
            receipts=[research_receipt(left), research_receipt(explore)],
            snapshots=snapshots,
        )
        self.assertFalse(any(row["mayEnterCandidatePool"] for row in unilateral["directions"]))
        self.assertNotEqual(unilateral["pairs"][0]["poolDecision"], "ENTER_RESEARCH_POOL")
        self.assertTrue(all(row["semanticRelationshipAssessment"] == row["originalSemanticRecommendation"] for row in unilateral["directions"]))

    def test_f01_combination_gaps_do_not_enter_the_research_pool(self) -> None:
        document, receipts, snapshots = self._research_pair()
        research = _research_api()["project_relationship_research"]
        frozen = _research_api()["project_frozen_replay"]
        if research is None or frozen is None:
            self.fail("F01 combination contract is unimplemented: strict research entry is missing")
        one_snapshot = research(document, receipts=receipts, snapshots=[snapshots[0], None])
        by_owner = {row["ownerId"]: row for row in one_snapshot["directions"]}
        self.assertEqual(by_owner["owner-a"]["effectiveRecommendation"], "RECOMMEND")
        self.assertEqual(by_owner["owner-a"]["reasonCodes"], [])
        self.assertEqual(by_owner["owner-b"]["effectiveRecommendation"], "WAIT")
        self.assertIn("SNAPSHOT_MISSING", by_owner["owner-b"]["reasonCodes"])
        self.assertFalse(any(row["mayEnterCandidatePool"] for row in one_snapshot["directions"]))
        self.assertNotEqual(one_snapshot["pairs"][0]["poolDecision"], "ENTER_RESEARCH_POOL")

        bad_receipt = research_receipt(document["directions"][1])
        bad_receipt["provenance"] = "LAB_NOTE"
        one_receipt = research(document, receipts=[receipts[0], bad_receipt], snapshots=snapshots)
        by_owner = {row["ownerId"]: row for row in one_receipt["directions"]}
        self.assertEqual(by_owner["owner-a"]["effectiveRecommendation"], "RECOMMEND")
        self.assertEqual(by_owner["owner-b"]["effectiveRecommendation"], "WAIT")
        self.assertIn("RECEIPT_PROVENANCE_UNKNOWN", by_owner["owner-b"]["reasonCodes"])
        self.assertFalse(any(row["mayEnterCandidatePool"] for row in one_receipt["directions"]))

        revoked = research_receipt(document["directions"][0])
        revoked["status"] = "REVOKED"
        unknown = self._valid_snapshot("owner-b")
        unknown["criticalUnknowns"] = [{"code": "INTENT_UNKNOWN", "critical": True, "statement": "意图仍未确认。"}]
        refresh_snapshot_digest(unknown)
        unknown["usableForRecommendation"] = True
        unknown["problems"] = []
        mixed = research(document, receipts=[revoked, receipts[1]], snapshots=[snapshots[0], unknown])
        by_owner = {row["ownerId"]: row for row in mixed["directions"]}
        self.assertEqual(by_owner["owner-a"]["effectiveRecommendation"], "REJECT")
        self.assertIn("CONSENT_REVOKED", by_owner["owner-a"]["reasonCodes"])
        self.assertEqual(by_owner["owner-b"]["effectiveRecommendation"], "WAIT")
        self.assertIn("CRITICAL_UNKNOWN", by_owner["owner-b"]["reasonCodes"])
        self.assertNotEqual(by_owner["owner-b"]["effectiveRecommendation"], "REJECT")
        self.assertFalse(any(row["mayEnterCandidatePool"] for row in mixed["directions"]))

        illegal = self._with_status(snapshots[0], "NOT_A_STATUS")
        illegal["eligibilityReceipt"]["provenance"] = "DETERMINISTIC_QUESTIONNAIRE"
        refresh_snapshot_digest(illegal)
        illegal["usableForRecommendation"] = True
        illegal["problems"] = []
        combined = research(document, receipts=receipts, snapshots=[illegal, illegal])
        for row in combined["directions"]:
            self.assertEqual(row["effectiveRecommendation"], "WAIT")
            self.assertIn("SNAPSHOT_RECEIPT_STATUS_INVALID", row["reasonCodes"])
            self.assertIn("SNAPSHOT_MISMATCH", row["reasonCodes"])
            self.assertNotIn(row["effectiveRecommendation"], {"RECOMMEND", "EXPLORE"})
            self.assertFalse(row["mayEnterCandidatePool"])
            self.assertFalse(row["publishesMatch"])

        digest_only = self._valid_snapshot("owner-a")
        digest_only["criticalUnknowns"] = [{"code": "BOUNDARY_UNKNOWN", "critical": True, "statement": "关键边界未知。"}]
        refresh_snapshot_digest(digest_only)
        digest_only["problems"] = []
        digest_only["usableForRecommendation"] = True
        self.assertEqual(validate_research_snapshot(digest_only), [])
        semantic = research(document, receipts=receipts, snapshots=[digest_only, snapshots[1]])
        by_owner = {row["ownerId"]: row for row in semantic["directions"]}
        self.assertEqual(by_owner["owner-a"]["effectiveRecommendation"], "WAIT")
        self.assertIn("CRITICAL_UNKNOWN", by_owner["owner-a"]["reasonCodes"])
        self.assertEqual(by_owner["owner-b"]["effectiveRecommendation"], "RECOMMEND")
        self.assertFalse(any(row["mayEnterCandidatePool"] for row in semantic["directions"]))

        positive = research(document, receipts=receipts, snapshots=snapshots)
        self.assertEqual(positive["pairs"][0]["poolDecision"], "ENTER_RESEARCH_POOL")
        self.assertTrue(positive["pairs"][0]["mayEnterCandidatePool"])
        self.assertFalse(positive["pairs"][0]["publishesMatch"])
        self.assertFalse(positive["publishesMatch"])
        self.assertEqual(positive["externalModelCalls"], 0)
        self.assertEqual(positive["consumptionMode"], "RELATIONSHIP_RESEARCH")
        self.assertTrue(positive["notModelInference"])
        self.assertFalse(positive["historicalSemanticReplay"])
        for row in positive["directions"]:
            self.assertEqual(row["effectiveRecommendation"], "RECOMMEND")
            self.assertEqual(row["semanticRelationshipAssessment"], "RECOMMEND")
            self.assertEqual(row["reasonCodes"], [])
            self.assertTrue(row["mayEnterCandidatePool"])
            self.assertFalse(row["publishesMatch"])
            self.assertFalse(row["realUserAuthorization"])

        frozen_result = frozen(document, receipts=receipts)
        self.assertEqual(frozen_result["consumptionMode"], "FROZEN_REPLAY")
        self.assertTrue(frozen_result["historicalSemanticReplay"])
        self.assertTrue(frozen_result["notModelInference"])
        self.assertNotEqual(frozen_result["consumptionMode"], positive["consumptionMode"])
        self.assertTrue(all(row["effectiveRecommendation"] == "RECOMMEND" for row in frozen_result["directions"]))
        blocked = research(document, receipts=receipts, snapshots=None)
        self.assertEqual(blocked["consumptionMode"], "RELATIONSHIP_RESEARCH")
        self.assertTrue(all(row["effectiveRecommendation"] == "WAIT" for row in blocked["directions"]))
        self.assertNotEqual(
            [row["effectiveRecommendation"] for row in frozen_result["directions"]],
            [row["effectiveRecommendation"] for row in blocked["directions"]],
        )


if __name__ == "__main__":
    unittest.main()
