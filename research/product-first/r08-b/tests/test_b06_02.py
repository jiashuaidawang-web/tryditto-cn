"""B06-02 Global Learning regressions."""

from __future__ import annotations

import unittest

from learning_b06.point_in_time_features import build_feature_snapshot
from learning_b06.training_consent import evaluate_training_consent, issue_training_consent
from learning_b06.training_contamination import run_training_contamination_suite
from learning_b06.trusted_registry import TrustedSourceRegistry


class TrustedRegistryTests(unittest.TestCase):
    def test_id_content_conflict(self):
        reg = TrustedSourceRegistry()
        r1 = reg.register(event_id="e1", payload={"a": 1}, kind="X", registered_at="t")
        self.assertEqual(r1["status"], "REGISTERED")
        r2 = reg.register(event_id="e1", payload={"a": 2}, kind="X", registered_at="t")
        self.assertEqual(r2["status"], "ID_CONTENT_CONFLICT")
        r3 = reg.register(event_id="e1", payload={"a": 1}, kind="X", registered_at="t")
        self.assertEqual(r3["status"], "IDEMPOTENT_HIT")

    def test_verify_requires_registry(self):
        reg = TrustedSourceRegistry()
        v = reg.verify(event_id="missing", payload={"a": 1})
        self.assertFalse(v["ok"])


class ConsentTests(unittest.TestCase):
    def test_personal_not_global(self):
        at = "2026-12-02T00:00:00Z"
        c = issue_training_consent(user_id="u", issued_at=at, effective_at=at)
        c["purpose"] = "PERSONAL_LEARNING"
        from learning_b06.versioning import digest

        c["trustedReceiptDigest"] = digest({k: c[k] for k in c if k != "trustedReceiptDigest"})
        ev = evaluate_training_consent(receipt=c, user_id="u", as_of=at)
        self.assertFalse(ev["allowed"])


class FeatureTests(unittest.TestCase):
    def test_unknown_cannot_have_value(self):
        with self.assertRaises(ValueError):
            build_feature_snapshot(
                subject_user_id="a",
                counterpart_user_id="b",
                direction="A_TO_B",
                purpose="ROMANTIC_MATCH",
                matching_decision_id="md",
                source_knowledge_versions={},
                source_assessment_digest="x",
                feature_values={
                    "SIMILARITY": 1,
                    "COMPLEMENTARITY": 50,
                    "PREFERENCE_SATISFACTION": 1,
                    "COMPATIBILITY": 1,
                    "SHARED_POSSIBILITY": 1,
                },
                feature_statuses={
                    "SIMILARITY": "KNOWN",
                    "COMPLEMENTARITY": "UNKNOWN",
                    "PREFERENCE_SATISFACTION": "KNOWN",
                    "COMPATIBILITY": "KNOWN",
                    "SHARED_POSSIBILITY": "KNOWN",
                },
                personal_policy_version="P1",
                model_version=None,
                prompt_version=None,
                feature_as_of="2026-01-01T00:00:00Z",
                available_at="2026-01-01T00:00:00Z",
                recorded_at="2026-01-02T00:00:00Z",
                decision_at="2026-01-02T00:00:00Z",
            )

    def test_future_available_rejected(self):
        with self.assertRaises(ValueError):
            build_feature_snapshot(
                subject_user_id="a",
                counterpart_user_id="b",
                direction="A_TO_B",
                purpose="ROMANTIC_MATCH",
                matching_decision_id="md",
                source_knowledge_versions={},
                source_assessment_digest="x",
                feature_values={
                    "SIMILARITY": 1,
                    "COMPLEMENTARITY": 1,
                    "PREFERENCE_SATISFACTION": 1,
                    "COMPATIBILITY": 1,
                    "SHARED_POSSIBILITY": 1,
                },
                feature_statuses={d: "KNOWN" for d in (
                    "SIMILARITY",
                    "COMPLEMENTARITY",
                    "PREFERENCE_SATISFACTION",
                    "COMPATIBILITY",
                    "SHARED_POSSIBILITY",
                )},
                personal_policy_version="P1",
                model_version=None,
                prompt_version=None,
                feature_as_of="2026-01-01T00:00:00Z",
                available_at="2026-01-03T00:00:00Z",
                recorded_at="2026-01-03T00:00:00Z",
                decision_at="2026-01-02T00:00:00Z",
            )


class ContaminationTests(unittest.TestCase):
    def test_suite_handles_all(self):
        result = run_training_contamination_suite()
        self.assertTrue(result["allHandled"])
        self.assertFalse(result["hardcodedZeroMetrics"])
        self.assertGreater(result["casesExecuted"], 10)


if __name__ == "__main__":
    unittest.main()
