"""B05-03 delivery gate, mutual accept, capacity, and actor checks."""

from __future__ import annotations

import unittest

from decision_b05.capacity import CapacityLedger
from decision_b05.date_intelligence import assess_feasibility, build_date_opportunity, build_match_explanation
from decision_b05.delivery_contracts import build_complete_synthetic_receipt, enrich_delivery_input
from decision_b05.delivery_gate import evaluate_delivery_gate
from decision_b05.fixtures_b05_03 import load_n100_selected
from decision_b05.state_machines import ACTOR_MODEL, MatchRuntime


class TestB0503DeliveryGate(unittest.TestCase):
    def test_historical_receipt_id_only_fails(self):
        decision = load_n100_selected(1)[0]
        din = enrich_delivery_input(decision, source_run="b05-02-20261202T060000Z", complete_receipt=None)
        gate = evaluate_delivery_gate(din)
        self.assertFalse(gate["readyForResearchDelivery"])
        self.assertIn(gate["gateStatus"], {"INELIGIBLE", "INVALID_INPUT"})

    def test_complete_receipt_can_pass(self):
        decision = load_n100_selected(1)[0]
        owner, cand = decision["pairId"].split("__")[0], decision["pairId"].split("__")[1]
        receipt = build_complete_synthetic_receipt(
            owner_id=owner,
            candidate_id=cand,
            purpose="ROMANTIC_MATCH",
            snapshot_owner=decision["snapshotOwner"],
            snapshot_candidate=decision["snapshotCandidate"],
        )
        din = enrich_delivery_input(decision, source_run="b05-02-20261202T060000Z", complete_receipt=receipt)
        gate = evaluate_delivery_gate(
            din,
            capacity_available={owner: True, cand: True},
        )
        self.assertTrue(gate["readyForResearchDelivery"])
        self.assertEqual(din["objectivePolicy"], "G2_RAW_PAIR_UTILITY")
        self.assertEqual(din["actualObjectiveWeight"], decision["rawPairUtility"])
        self.assertFalse(din["fairnessUsedAsSelectionObjective"])


class TestB0503MutualAccept(unittest.TestCase):
    def test_model_cannot_accept(self):
        decision = load_n100_selected(1)[0]
        owner, cand = decision["pairId"].split("__")[0], decision["pairId"].split("__")[1]
        receipt = build_complete_synthetic_receipt(
            owner_id=owner,
            candidate_id=cand,
            purpose="ROMANTIC_MATCH",
            snapshot_owner=decision["snapshotOwner"],
            snapshot_candidate=decision["snapshotCandidate"],
        )
        din = enrich_delivery_input(decision, source_run="b05-02", complete_receipt=receipt)
        gate = evaluate_delivery_gate(din, capacity_available={owner: True, cand: True})
        cap = CapacityLedger([owner, cand])
        rt = MatchRuntime(cap)
        rt.create_from_ready(din, gate, build_match_explanation(din, receipt))
        mid = f"match3__{decision['pairId']}"
        rt.open_invitation(mid, idempotency_key="inv")
        bad = rt.accept(mid, owner, idempotency_key="forge", actor_type=ACTOR_MODEL)
        self.assertFalse(bad["ok"])
        snap = rt.snapshot_aggregate(mid)
        self.assertNotEqual(snap["invite_a"], "ACCEPTED")

    def test_both_accept_required(self):
        decision = load_n100_selected(2)[1]
        owner, cand = decision["pairId"].split("__")[0], decision["pairId"].split("__")[1]
        receipt = build_complete_synthetic_receipt(
            owner_id=owner,
            candidate_id=cand,
            purpose="ROMANTIC_MATCH",
            snapshot_owner=decision["snapshotOwner"],
            snapshot_candidate=decision["snapshotCandidate"],
        )
        din = enrich_delivery_input(decision, source_run="b05-02", complete_receipt=receipt)
        gate = evaluate_delivery_gate(din, capacity_available={owner: True, cand: True})
        cap = CapacityLedger([owner, cand])
        rt = MatchRuntime(cap)
        rt.create_from_ready(din, gate, build_match_explanation(din, receipt))
        mid = f"match3__{decision['pairId']}"
        rt.open_invitation(mid, idempotency_key="inv")
        rt.accept(mid, owner, idempotency_key="a")
        self.assertEqual(rt.snapshot_aggregate(mid)["delivery_state"], "INVITATION_OPEN")
        rt.accept(mid, cand, idempotency_key="b")
        self.assertEqual(rt.snapshot_aggregate(mid)["delivery_state"], "MUTUAL_ACCEPTED")


class TestB0503DateFeasibility(unittest.TestCase):
    def test_no_time_overlap_infeasible(self):
        decision = load_n100_selected(1)[0]
        owner, cand = decision["pairId"].split("__")[0], decision["pairId"].split("__")[1]
        receipt = build_complete_synthetic_receipt(
            owner_id=owner,
            candidate_id=cand,
            purpose="ROMANTIC_MATCH",
            snapshot_owner=decision["snapshotOwner"],
            snapshot_candidate=decision["snapshotCandidate"],
        )
        din = enrich_delivery_input(decision, source_run="b05-02", complete_receipt=receipt)
        opp = build_date_opportunity(din, receipt, "match-x")
        feas = assess_feasibility(opportunity=opp, owner_willing=True, candidate_willing=True, time_overlap=False)
        self.assertEqual(feas["feasibilityStatus"], "INFEASIBLE")
        self.assertTrue(opp["hypothetical"])
        self.assertFalse(opp["realConsent"])


if __name__ == "__main__":
    unittest.main()
