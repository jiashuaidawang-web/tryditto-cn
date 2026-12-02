"""B05-02 unit checks: gate, oracle, blossom vs greedy, funnel budgets."""

from __future__ import annotations

import unittest

from decision_b05.edge_gate import validate_consumable_edge
from decision_b05.funnel import FUNNEL_CONFIGS, run_funnel
from decision_b05.matching import blossom_max_weight, exhaustive_oracle, global_edge_greedy, verify_solution
from decision_b05.population import SCALE_SEEDS, generate_population
from decision_b05.versioning import versioned_directional_utility_id, versioned_feature_snapshot_id


class TestB0502Versioning(unittest.TestCase):
    def test_versioned_ids_bind_content(self):
        a = versioned_feature_snapshot_id(
            pair_id="u1__u2__ROMANTIC_MATCH",
            direction="A_TO_B",
            purpose="ROMANTIC_MATCH",
            snapshot_revision_owner="r1",
            snapshot_revision_candidate="r2",
            feature_content_digest_value="fc1",
            assessment_digest="ad1",
        )
        b = versioned_feature_snapshot_id(
            pair_id="u1__u2__ROMANTIC_MATCH",
            direction="A_TO_B",
            purpose="ROMANTIC_MATCH",
            snapshot_revision_owner="r1",
            snapshot_revision_candidate="r2",
            feature_content_digest_value="fc2",
            assessment_digest="ad1",
        )
        self.assertNotEqual(a, b)
        u1 = versioned_directional_utility_id(
            pair_id="u1__u2__ROMANTIC_MATCH",
            direction="A_TO_B",
            purpose="ROMANTIC_MATCH",
            feature_snapshot_id=a,
            policy_version="illustrative-0.1",
            policy_config_digest_value="pc1",
            mapping_version="m1",
            run_identity="run-a",
        )
        u2 = versioned_directional_utility_id(
            pair_id="u1__u2__ROMANTIC_MATCH",
            direction="A_TO_B",
            purpose="ROMANTIC_MATCH",
            feature_snapshot_id=a,
            policy_version="illustrative-0.1",
            policy_config_digest_value="pc2",
            mapping_version="m1",
            run_identity="run-a",
        )
        self.assertNotEqual(u1, u2)


class TestB0502Matching(unittest.TestCase):
    def test_archive_counterexample(self):
        edges = [
            {"pairId": "p95", "ownerId": "A", "candidateId": "B", "pairUtility": 95, "edgeId": "e95"},
            {"pairId": "p94", "ownerId": "A", "candidateId": "C", "pairUtility": 94, "edgeId": "e94"},
            {"pairId": "p90", "ownerId": "B", "candidateId": "D", "pairUtility": 90, "edgeId": "e90"},
            {"pairId": "p40", "ownerId": "C", "candidateId": "D", "pairUtility": 40, "edgeId": "e40"},
        ]
        g1 = global_edge_greedy(edges)
        g2 = blossom_max_weight(edges)
        oracle = exhaustive_oracle(edges, ["A", "B", "C", "D"])
        self.assertEqual(g1["objective"], 135)
        self.assertEqual(g2["objective"], 184)
        self.assertEqual(oracle["objective"], 184)
        self.assertTrue(verify_solution(g2, edges)["ok"])
        self.assertGreaterEqual(g2["objective"] + 1e-9, g1["objective"])

    def test_threshold_excludes_40(self):
        edges = [
            {"pairId": "p95", "ownerId": "A", "candidateId": "B", "pairUtility": 95, "edgeId": "e95"},
            {"pairId": "p94", "ownerId": "A", "candidateId": "C", "pairUtility": 94, "edgeId": "e94"},
            {"pairId": "p90", "ownerId": "B", "candidateId": "D", "pairUtility": 90, "edgeId": "e90"},
            {
                "pairId": "p40",
                "ownerId": "C",
                "candidateId": "D",
                "pairUtility": 40,
                "edgeId": "e40",
                "belowThreshold": True,
            },
        ]
        g2 = blossom_max_weight(edges)
        g1 = global_edge_greedy(edges)
        self.assertNotIn("p40", {e["pairId"] for e in g2["selected"]})
        # Without the 40-edge, G1 can no longer take 95+40; G2 still takes 94+90=184.
        self.assertEqual(g1["objective"], 95)
        self.assertEqual(g2["objective"], 184)

    def test_empty_match_allowed(self):
        edges = [
            {
                "pairId": "low",
                "ownerId": "A",
                "candidateId": "B",
                "pairUtility": 10,
                "edgeId": "e",
                "belowThreshold": True,
            },
        ]
        g2 = blossom_max_weight(edges)
        self.assertEqual(g2["selectedCount"], 0)
        self.assertEqual(g2["objective"], 0)


class TestB0502Funnel(unittest.TestCase):
    def test_funnel_budgets_not_silently_raised(self):
        pop = generate_population(100, SCALE_SEEDS[100].seed)
        out = run_funnel(pop, "Funnel-Base", mode="UNION", seed=SCALE_SEEDS[100].seed)
        cfg = FUNNEL_CONFIGS["Funnel-Base"]
        metrics = out["stageMetrics"]
        self.assertEqual(metrics["configL2"], cfg["L2"])
        self.assertEqual(metrics["configL3"], cfg["L3"])
        self.assertEqual(metrics["configL4"], cfg["L4"])
        self.assertGreater(len(out["legalEdges"]), 0)


class TestB0502Gate(unittest.TestCase):
    def test_rejects_incomplete_edge(self):
        edge = {
            "pairId": "u1__u2__ROMANTIC_MATCH",
            "ownerId": "u1",
            "candidateId": "u2",
            "purpose": "ROMANTIC_MATCH",
            "decisionCandidateStatus": "RESEARCH_ELIGIBLE",
        }
        result = validate_consumable_edge(edge)
        self.assertFalse(result["consumable"])


if __name__ == "__main__":
    unittest.main()
