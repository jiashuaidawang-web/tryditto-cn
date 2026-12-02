"""B05-01 offline utility/policy/aggregation tests. No network."""

from __future__ import annotations

import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from decision_b05.aggregation import aggregate_pair, compare_all_arms  # noqa: E402
from decision_b05.constants import DEFAULT_ARM_CANDIDATE, IMBALANCE_LAMBDA, POLICY_IDS  # noqa: E402
from decision_b05.execute import RUN_ID, run_experiment  # noqa: E402
from decision_b05.fixtures import build_frozen_fixtures  # noqa: E402
from decision_b05.policies import PolicyValidationError, build_policy_registry, validate_policy_weights  # noqa: E402
from decision_b05.utility import compute_directional_utility  # noqa: E402
from decision_b05.features import features_from_spec  # noqa: E402
from decision_b05.eligibility_gate import audit_eligibility  # noqa: E402


class AggregationInvariantTests(unittest.TestCase):
    def test_swap_symmetry_and_equal_case(self):
        for u, v in [(95, 30), (82, 85), (0, 0), (40, 40)]:
            left = compare_all_arms(u, v)["arms"]
            right = compare_all_arms(v, u)["arms"]
            for arm in left:
                self.assertEqual(left[arm]["pairUtility"], right[arm]["pairUtility"])
            if u == v:
                for arm in ("ARITHMETIC", "GEOMETRIC", "HARMONIC", "MIN"):
                    self.assertAlmostEqual(left[arm]["pairUtility"], u)

    def test_harmonic_zero_and_order(self):
        self.assertEqual(aggregate_pair(0, 50, "HARMONIC")["pairUtility"], 0.0)
        self.assertEqual(aggregate_pair(0, 0, "HARMONIC")["pairUtility"], 0.0)
        arms = compare_all_arms(95, 30)["arms"]
        a, g, h, m = (
            arms["ARITHMETIC"]["pairUtility"],
            arms["GEOMETRIC"]["pairUtility"],
            arms["HARMONIC"]["pairUtility"],
            arms["MIN"]["pairUtility"],
        )
        self.assertGreaterEqual(a + 1e-9, g)
        self.assertGreaterEqual(g + 1e-9, h)
        self.assertGreaterEqual(h + 1e-9, m)
        self.assertTrue(math.isfinite(arms["IMBALANCE_PENALTY"]["pairUtility"]))

    def test_unknown_not_filled(self):
        result = aggregate_pair(80, None, "HARMONIC")
        self.assertIsNone(result["pairUtility"])
        self.assertEqual(result["status"], "UNDEFINED")


class PolicyAndUtilityTests(unittest.TestCase):
    def test_illegal_policy_rejected(self):
        with self.assertRaises(PolicyValidationError):
            validate_policy_weights(
                {
                    "SIMILARITY": -1,
                    "COMPLEMENTARITY": 25,
                    "PREFERENCE_SATISFACTION": 25,
                    "COMPATIBILITY": 25,
                    "SHARED_POSSIBILITY": 26,
                }
            )

    def test_known_zero_not_unknown(self):
        registry = build_policy_registry()
        feats = features_from_spec(
            "A_TO_B",
            {
                "SIMILARITY": {"status": "KNOWN", "value": 50},
                "COMPLEMENTARITY": {"status": "KNOWN", "value": 50},
                "PREFERENCE_SATISFACTION": {"status": "KNOWN", "value": 0},
                "COMPATIBILITY": {"status": "KNOWN", "value": 50},
                "SHARED_POSSIBILITY": {"status": "KNOWN", "value": 50},
            },
            pair_id="p",
            snapshot_revision="s",
            assessment_digest="a",
        )
        util = compute_directional_utility(feats, registry["policies"]["P1"])
        self.assertEqual(util["utilityStatus"], "KNOWN")
        self.assertIsNotNone(util["finalUtility"])
        unknown = features_from_spec(
            "A_TO_B",
            {
                "SIMILARITY": {"status": "UNKNOWN", "value": None},
                "COMPLEMENTARITY": {"status": "KNOWN", "value": 50},
                "PREFERENCE_SATISFACTION": {"status": "KNOWN", "value": 50},
                "COMPATIBILITY": {"status": "KNOWN", "value": 50},
                "SHARED_POSSIBILITY": {"status": "KNOWN", "value": 50},
            },
            pair_id="p2",
            snapshot_revision="s",
            assessment_digest="a",
        )
        util_u = compute_directional_utility(unknown, registry["policies"]["P1"])
        self.assertIsNone(util_u["finalUtility"])
        self.assertNotEqual(util_u["utilityStatus"], "KNOWN")

    def test_all_na_undefined(self):
        registry = build_policy_registry()
        feats = features_from_spec(
            "A_TO_B",
            {dim: {"status": "NOT_APPLICABLE", "value": None} for dim in (
                "SIMILARITY",
                "COMPLEMENTARITY",
                "PREFERENCE_SATISFACTION",
                "COMPATIBILITY",
                "SHARED_POSSIBILITY",
            )},
            pair_id="p3",
            snapshot_revision="s",
            assessment_digest="a",
        )
        util = compute_directional_utility(feats, registry["policies"]["P1"])
        self.assertEqual(util["utilityStatus"], "UNDEFINED")
        self.assertIsNone(util["finalUtility"])


class ExperimentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.summary = run_experiment(RUN_ID)

    def test_fixture_count_and_no_publish(self):
        fixtures = build_frozen_fixtures()
        self.assertEqual(fixtures["pairCount"], 24)
        self.assertEqual(fixtures["directionCount"], 48)
        self.assertFalse(fixtures["usableAsTrainingData"])
        self.assertFalse(self.summary["publishesMatch"])
        self.assertEqual(self.summary["externalModelCalls"], 0)

    def test_policy_ranking_changes(self):
        group = "u40-multi-candidate"
        rankings = self.summary["rankings"][group]
        orders = {policy: [row["candidateId"] for row in rankings[policy]] for policy in POLICY_IDS}
        # At least one policy order differs from another.
        self.assertTrue(any(orders["P1"] != orders[other] for other in ("P2", "P3", "P4")))

    def test_hard_boundary_not_rescued(self):
        self.assertTrue(all(not row["rescued"] for row in self.summary["hardBoundaryRescue"]))

    def test_artifacts_exist(self):
        run_dir = ROOT / "datasets" / "b05-01" / "runs" / RUN_ID
        for name in (
            "experiment-protocol.json",
            "frozen-fixtures.json",
            "feature-snapshots.json",
            "personal-policy-registry.json",
            "directional-utility-records.json",
            "aggregation-results.json",
            "candidate-rankings.json",
            "unknown-state-analysis.json",
            "threshold-analysis.json",
            "eligibility-audit.json",
            "decision-candidate-edges.json",
            "replay-validation.json",
            "manifest.json",
        ):
            path = run_dir / name
            self.assertTrue(path.exists(), name)
            payload = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(payload, dict):
                self.assertFalse(payload.get("publishesMatch", False))
        replay = json.loads((run_dir / "replay-validation.json").read_text(encoding="utf-8"))
        self.assertTrue(replay["allReplayOk"])
        edges = json.loads((run_dir / "decision-candidate-edges.json").read_text(encoding="utf-8"))
        eligible = edges["defaultArmEligible"]
        self.assertEqual(self.summary["researchEligibleEdgesDefaultArm"], len(eligible))
        self.assertTrue(all(edge["aggregationArm"] == DEFAULT_ARM_CANDIDATE for edge in eligible))
        self.assertAlmostEqual(IMBALANCE_LAMBDA, 0.25)

    def test_reports_exist(self):
        reports = ROOT / "reports"
        for name in (
            "B05-01-EXPERIMENT-PROTOCOL.md",
            "B05-01-DIRECTIONAL-UTILITY-REPORT.md",
            "B05-01-PERSONAL-MATCHING-POLICY-REPORT.md",
            "B05-01-BIDIRECTIONAL-AGGREGATION-COMPARISON.md",
            "B05-01-DECISION-CANDIDATE-EDGE-CONTRACT.md",
            "B05-01-LEARNING-DATA-REPLAY-REPORT.md",
            "B05-01-TO-B05-02-HANDOFF.md",
        ):
            text = (reports / name).read_text(encoding="utf-8")
            compact = text.replace("`", "").replace(" ", "").replace('"', "").replace(":", "=")
            self.assertIn("publishesMatch=false", compact, name)
            self.assertIn("finalRecommendation=false", compact, name)

    def test_legacy_manifest_untouched_digest_path(self):
        path = ROOT / "datasets" / "b05-inputs" / "B05-FROZEN-RESEARCH-INPUT-MANIFEST.json"
        self.assertTrue(path.exists())
        # Eligibility does not trust PASS alone.
        fixtures = build_frozen_fixtures()
        hb = next(pair for pair in fixtures["pairs"] if pair["caseId"] == "hard-boundary")
        hb["eligibilityReceipt"]["hardBoundaryConflict"] = True
        audit = audit_eligibility(hb)
        self.assertFalse(audit["selectable"])


if __name__ == "__main__":
    unittest.main()
