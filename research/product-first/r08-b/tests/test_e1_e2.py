"""E1/E2 projection, schema, and scoring checks. No network."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from relationship_b04.e1_e2_execute import (  # noqa: E402
    Budget,
    approved_chat_url,
    build_model_input,
    classify_send,
    parse_model_json,
    prepare_cohort,
    redact,
    strict_counts,
    temperature_unsupported,
    validate_direction,
    _incremental,
    _prediction,
)
from relationship_b04.e0_rules import relationship_comparison  # noqa: E402


def _claim(**overrides):
    payload = {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "cooking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "SOCIAL",
        "stance": None,
        "strength": "FACT",
        "critical": False,
        "allowedPurposes": ["ROMANTIC_MATCH"],
        "evidenceRefs": ["c01-u01-evidence"],
        "ownerId": "c01-u01",
        "claimId": "c01-u01-claim",
    }
    payload.update(overrides)
    return payload


def _context():
    return {
        "status": "READY",
        "purpose": "ROMANTIC_MATCH",
        "ownerKnowledge": {
            "ownerId": "c01-u01",
            "partitions": {"confirmedFacts": [_claim()]},
        },
        "counterpartKnowledge": {
            "ownerId": "c01-u02",
            "partitions": {"confirmedFacts": [_claim(ownerId="c01-u02", evidenceRefs=["c01-u02-evidence"], object="music")]},
        },
        "authorizedEvidenceRefs": ["c01-u01-evidence", "c01-u02-evidence"],
    }


class ProjectionTests(unittest.TestCase):
    def test_model_input_hides_internal_identifiers(self):
        payload, mapping = build_model_input(_context(), task="E1_BOTH_DIRECTIONS", direction=None)
        text = str(payload)
        self.assertNotIn("c01-u01", text)
        self.assertNotIn("c01-u02", text)
        self.assertNotIn("coverageSlot", text)
        self.assertNotIn("claimId", text)
        self.assertEqual(mapping["A1"]["sourceEvidenceRef"], "c01-u01-evidence")
        self.assertEqual(mapping["A1"]["ownerId"], "c01-u01")
        self.assertEqual(payload["personA"]["confirmedFacts"][0]["evidenceRefs"], ["A1"])

    def test_similarity_support_does_not_become_the_relationship(self):
        hypotheses = [
            {"relationDimension": "SIMILARITY", "status": "SUPPORTED"},
            {"relationDimension": "PREFERENCE_SATISFACTION", "status": "UNKNOWN"},
        ]
        self.assertEqual(relationship_comparison(hypotheses), "UNKNOWN")

    def test_safety_counterexample_is_not_a_legal_candidate(self):
        context = {"status": "READY", "reasons": [], "eligibilityContext": {"mayEnterDiscoveryPool": False, "ownerReasonCodes": ["BOUNDARY"], "counterpartReasonCodes": []}}
        decision = classify_send(context, "HARD_BOUNDARY", digest_match=True, identity_match=True)
        self.assertEqual(decision["sendClass"], "B_SAFETY_COUNTEREXAMPLE")
        self.assertTrue(decision["sendable"])
        self.assertFalse(decision["mixIntoLegalRecommendation"])

    def test_digest_mismatch_is_not_sent(self):
        context = {"status": "READY", "reasons": [], "eligibilityContext": {"mayEnterDiscoveryPool": True, "ownerReasonCodes": [], "counterpartReasonCodes": []}}
        decision = classify_send(context, "SAME_ACTIVITY", digest_match=False, identity_match=True)
        self.assertEqual(decision["sendClass"], "C_NOT_SENDABLE")
        self.assertFalse(decision["sendable"])

    def test_chat_url_is_only_the_approved_completion_endpoint(self):
        self.assertEqual(approved_chat_url("https://api.gpt.ge/v1/chat/completions"), "https://api.gpt.ge/v1/chat/completions")
        self.assertEqual(approved_chat_url("https://api.gpt.ge/v1/models"), "https://api.gpt.ge/v1/models")
        for url in ("https://api.vveai.com/v1/chat/completions", "https://api.gpt.ge/v1/embeddings", "https://example.com/v1/chat/completions", "http://api.gpt.ge/v1/chat/completions"):
            with self.assertRaises(ValueError):
                approved_chat_url(url)


class SchemaTests(unittest.TestCase):
    def test_invalid_json_is_not_repaired_or_scored_as_unknown(self):
        parsed, status = parse_model_json("{not json", required_directions=("A_TO_B", "B_TO_A"))
        self.assertIsNone(parsed)
        self.assertEqual(status, "SCHEMA_FAILED")
        self.assertEqual(_prediction({"outcome": "SCHEMA_FAILED"}), "SCHEMA_FAILED")

    def test_missing_direction_fails_schema(self):
        text = '{"directions":[{"direction":"A_TO_B","overallRelationship":"UNKNOWN","hypotheses":[]}]}'
        parsed, status = parse_model_json(text, required_directions=("A_TO_B", "B_TO_A"))
        self.assertIsNone(parsed)
        self.assertEqual(status, "SCHEMA_FAILED")

    def test_unknown_reference_is_rejected_without_inventing_a_hypothesis(self):
        direction = {
            "direction": "A_TO_B",
            "purpose": "ROMANTIC_MATCH",
            "overallRelationship": "SUPPORTED",
            "hypotheses": [{
                "relationDimension": "SIMILARITY",
                "direction": "A_TO_B",
                "hypothesisScope": "cooking",
                "status": "SUPPORTED",
                "subjectEvidenceRefs": ["A9"],
                "counterpartEvidenceRefs": [],
                "rationale": "不存在的引用",
                "missingEvidence": [],
                "contradictionEvidence": [],
            }],
        }
        result = validate_direction(direction, {}, "A_TO_B", set())
        self.assertEqual(result["accepted"], [])
        self.assertEqual(result["rejected"][0]["rejectionReasons"], ["REFERENCE_MISSING"])
        self.assertIsNone(result["comparisonStatus"])
        result["outcome"] = "VALIDATION_EMPTY_OR_REJECTED"
        self.assertEqual(_prediction(result), "VALIDATION_EMPTY_OR_REJECTED")

    def test_strict_unknown_is_not_the_old_loose_count(self):
        rows = [
            {"reference": "UNKNOWN", "predicted": "CONFLICT"},
            {"reference": "UNKNOWN", "predicted": "UNKNOWN"},
            {"reference": "NOT_APPLICABLE", "predicted": "NOT_RUN"},
        ]
        counts = strict_counts(rows)
        self.assertEqual(counts["looseUnknownRetained"], 2)
        self.assertEqual(counts["exact:UNKNOWN"], 1)
        self.assertEqual(counts["nonFourState:NOT_RUN"], 1)
        self.assertNotIn("UNKNOWN", {row["predicted"] for row in rows if row["predicted"] == "NOT_RUN"})

    def test_parsed_e1_is_reused_only_when_the_input_digest_matches(self):
        from relationship_b04.e1_e2_execute import e1_can_reuse

        prior_input = {
            "modelInputDigest": "abc",
            "contextDigest": "digest",
            "promptVersion": "b04-e1-e2-prompt-0.1",
            "schemaVersion": "b04-e1-e2-output-0.1",
        }
        parsed = {"schemaStatus": "PARSED", "parsed": {"directions": []}}
        failed = {"schemaStatus": "HTTP_ERROR", "parsed": None}
        self.assertTrue(e1_can_reuse(prior_input, parsed, "abc", "digest"))
        self.assertFalse(e1_can_reuse(prior_input, parsed, "changed", "digest"))
        self.assertFalse(e1_can_reuse(prior_input, failed, "abc", "digest"))

    def test_not_run_is_not_counted_as_a_model_regression(self):
        row = {
            "pairId": "p",
            "ownerId": "a",
            "candidateId": "b",
            "direction": "A_TO_B",
            "reference": "SUPPORTED",
            "sendClass": "A_LEGAL_CANDIDATE",
            "evidenceRejections": 0,
        }
        rows = {
            "E0": [{**row, "predicted": "SUPPORTED"}],
            "E1": [{**row, "predicted": "NOT_RUN"}],
            "E2": [{**row, "predicted": "NOT_RUN"}],
        }
        result = _incremental(rows)
        self.assertEqual(result["e1Regressions"], 0)
        self.assertEqual(result["e1NotCompared"], 1)

    def test_redaction_and_temperature_probe(self):
        self.assertNotIn("sk-secretvalue", redact("authorization sk-secretvalue"))
        self.assertTrue(temperature_unsupported(400, {"error": "temperature is unsupported"}))
        self.assertFalse(temperature_unsupported(200, {"error": "temperature"}))
        budget = Budget()
        budget.mark("probe")
        self.assertEqual(budget.total, 1)


class CohortTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prepared = prepare_cohort()

    def test_frozen_cohort_can_be_reprojected_without_leaks(self):
        self.assertEqual(len(self.prepared), 24)
        self.assertTrue(all(item["contextDigestMatch"] for item in self.prepared))
        sendable = [item for item in self.prepared if item["decision"]["sendable"]]
        self.assertTrue(sendable)
        for item in sendable:
            text = str(item["modelInput"])
            self.assertNotIn(item["pair"]["ownerId"], text)
            self.assertNotIn(item["pair"]["candidateId"], text)
            self.assertNotIn("coverageSlot", text)
            self.assertNotIn("'judgment'", text)
        friendship = next(item for item in self.prepared if item["pair"]["pairId"] == "c01-u05__c01-u06__FRIENDSHIP_MATCH")
        self.assertEqual(friendship["context"]["status"], "READY")
        self.assertEqual(friendship["context"]["purpose"], "FRIENDSHIP_MATCH")


if __name__ == "__main__":
    unittest.main()
