"""~25 controlled synthetic end-to-end B05-03 flow fixtures."""

from __future__ import annotations

import gzip
import json
from copy import deepcopy
from pathlib import Path

from decision_b05.capacity import CapacityLedger
from decision_b05.date_intelligence import (
    assess_feasibility,
    build_date_opportunity,
    build_match_explanation,
    default_date_plan,
)
from decision_b05.delivery_contracts import build_complete_synthetic_receipt, enrich_delivery_input, parse_pair_ids
from decision_b05.delivery_gate import evaluate_delivery_gate
from decision_b05.state_machines import ACTOR_MODEL, ACTOR_SYSTEM, MatchRuntime


B05_02_RUN = Path(__file__).resolve().parents[2] / "datasets" / "b05-02" / "runs" / "b05-02-20261202T060000Z"
SOURCE_RUN = "b05-02-20261202T060000Z"


def load_n100_selected(limit: int = 12) -> list[dict]:
    path = B05_02_RUN / "matching-decision-records.jsonl.gz"
    rows = []
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        for line in handle:
            row = json.loads(line)
            if row.get("selected") and row.get("matchingRunId", "").endswith("N100__Funnel-Base__UNION"):
                rows.append(row)
            if len(rows) >= limit:
                break
    return rows


def _users_from_decisions(decisions: list[dict]) -> list[str]:
    users = set()
    for d in decisions:
        a, b, _ = parse_pair_ids(d["pairId"])
        users.add(a)
        users.add(b)
    # extras for empty/capacity contests
    users.update({f"extra_{i:02d}" for i in range(6)})
    return sorted(users)


def _delivery_bundle(decision: dict, *, complete: bool = True, **receipt_kwargs) -> tuple[dict, dict]:
    owner, cand, purpose = parse_pair_ids(decision["pairId"])
    receipt = None
    if complete:
        receipt = build_complete_synthetic_receipt(
            owner_id=owner,
            candidate_id=cand,
            purpose=purpose,
            snapshot_owner=decision["snapshotOwner"],
            snapshot_candidate=decision["snapshotCandidate"],
            **receipt_kwargs,
        )
    enriched = enrich_delivery_input(decision, source_run=SOURCE_RUN, complete_receipt=receipt)
    return enriched, receipt


def _feedback_row(agg: dict, subject: str, counterpart: str, feedback_type: str, value, reason_code: str | None = None) -> dict:
    return {
        "feedbackEventId": f"fb__{agg['matchId']}__{subject}__{feedback_type}",
        "matchingRunId": "b05-03-research",
        "matchingDecisionId": agg.get("matchingDecisionId"),
        "matchId": agg["matchId"],
        "invitationId": f"inv__{agg['matchId']}",
        "datePlanId": f"dp__{agg['matchId']}__v{agg.get('date_plan_version')}",
        "dateOccurrenceId": f"occ__{agg['matchId']}" if agg.get("occurrence") else None,
        "subjectUserId": subject,
        "counterpartUserId": counterpart,
        "direction": "A_TO_B" if subject == agg["ownerId"] else "B_TO_A",
        "purpose": agg["purpose"],
        "feedbackType": feedback_type,
        "observedValue": value,
        "reasonCode": reason_code,
        "reasonScope": "EVENT" if reason_code else None,
        "source": "SYNTHETIC_USER",
        "confirmed": True,
        "occurredAt": "2026-12-02T15:00:00Z",
        "recordedAt": "2026-12-02T15:00:00Z",
        "observationWindow": "post_date_48h",
        "subjectSnapshotRevisionAtDecision": f"snap-{subject}-v1",
        "counterpartSnapshotRevisionAtDecision": f"snap-{counterpart}-v1",
        "learningConsentRef": f"lc__{subject}__personal",
        "synthetic": True,
        "usableAsTrainingData": False,
        "autoConvertedToSuccessFailure": False,
    }


def run_all_fixtures() -> dict:
    decisions = load_n100_selected(12)
    users = _users_from_decisions(decisions)
    capacity = CapacityLedger(users, capacity=1)
    runtime = MatchRuntime(capacity)

    flows = []
    gate_results = []
    opportunities = []
    feasibility_rows = []
    source_recon = []

    # --- Source reconciliation: historical receipt-id-only must fail ---
    hist_decision = decisions[0]
    hist_input, _ = _delivery_bundle(hist_decision, complete=False)
    hist_gate = evaluate_delivery_gate(hist_input)
    gate_results.append({"flowId": "S00_historical_receipt_id_only", **hist_gate})
    source_recon.append(
        {
            "matchingDecisionId": hist_decision["matchingDecisionId"],
            "pairId": hist_decision["pairId"],
            "historicalSelected": True,
            "historicalReceiptVerifiable": False,
            "gateStatus": hist_gate["gateStatus"],
            "consumableForDelivery": False,
            "note": "B05-02 eligibilityReceipt is id-only; fail-closed without complete synthetic receipt.",
        }
    )

    def start_ready(flow_id: str, decision: dict, **receipt_kwargs):
        delivery_input, receipt = _delivery_bundle(decision, complete=True, **receipt_kwargs)
        # capacity map from ledger
        cap_map = {u: capacity.available(u) for u in (delivery_input["ownerId"], delivery_input["candidateId"])}
        gate = evaluate_delivery_gate(
            delivery_input,
            capacity_available=cap_map,
            open_invitations=runtime.open_invitations,
        )
        gate_results.append({"flowId": flow_id, **gate})
        if not gate["readyForResearchDelivery"]:
            return None, delivery_input, receipt, gate
        explanation = build_match_explanation(delivery_input, receipt)
        created = runtime.create_from_ready(delivery_input, gate, explanation)
        if not created.get("ok"):
            return None, delivery_input, receipt, {**gate, "createError": created}
        return created, delivery_input, receipt, gate

    def next_free_decision(start: int = 0) -> dict | None:
        for d in load_n100_selected(44)[start:]:
            o, c, _ = parse_pair_ids(d["pairId"])
            if capacity.available(o) and capacity.available(c) and d["pairId"] not in runtime.open_invitations:
                if f"match3__{d['pairId']}" not in runtime.aggregates:
                    return d
        return None

    # F01 normal mutual accept + date confirm + completed + meet again both
    created, din, receipt, gate = start_ready("F01_happy_path", decisions[0])
    mid = created["matchId"]
    runtime.open_invitation(mid, idempotency_key=f"{mid}:invite")
    runtime.expose(mid, din["ownerId"], idempotency_key=f"{mid}:expA")
    runtime.expose(mid, din["candidateId"], idempotency_key=f"{mid}:expB")
    runtime.accept(mid, din["ownerId"], idempotency_key=f"{mid}:accA")
    runtime.accept(mid, din["candidateId"], idempotency_key=f"{mid}:accB")
    opp = build_date_opportunity(din, receipt, mid)
    opportunities.append(opp)
    feas = assess_feasibility(opportunity=opp, owner_willing=True, candidate_willing=True, time_overlap=True, distance_ok=True, budget_ok=True, place_verifiable=False)
    feasibility_rows.append({"flowId": "F01_happy_path", **feas})
    plan = default_date_plan(opp)
    runtime.propose_date(mid, plan, idempotency_key=f"{mid}:date1")
    snap = runtime.snapshot_aggregate(mid)
    runtime.confirm_date(mid, din["ownerId"], snap["date_plan_version"], idempotency_key=f"{mid}:dcA")
    runtime.confirm_date(mid, din["candidateId"], snap["date_plan_version"], idempotency_key=f"{mid}:dcB")
    runtime.report_occurrence(mid, din["ownerId"], True, idempotency_key=f"{mid}:occA")
    runtime.report_occurrence(mid, din["candidateId"], True, idempotency_key=f"{mid}:occB")
    agg = runtime.snapshot_aggregate(mid)
    runtime.submit_feedback(mid, _feedback_row(agg, din["ownerId"], din["candidateId"], "MEET_AGAIN_WILLING", True), idempotency_key=f"{mid}:fb1")
    runtime.submit_feedback(mid, _feedback_row(agg, din["candidateId"], din["ownerId"], "MEET_AGAIN_WILLING", True), idempotency_key=f"{mid}:fb2")
    flows.append({"flowId": "F01_happy_path", "kind": "normal", "matchId": mid, "final": runtime.snapshot_aggregate(mid)})

    # F02 A accept B decline
    created, din, receipt, gate = start_ready("F02_accept_decline", decisions[1])
    mid = created["matchId"]
    runtime.open_invitation(mid, idempotency_key=f"{mid}:invite")
    runtime.accept(mid, din["ownerId"], idempotency_key=f"{mid}:accA")
    runtime.decline(mid, din["candidateId"], idempotency_key=f"{mid}:decB")
    flows.append({"flowId": "F02_accept_decline", "kind": "abnormal", "matchId": mid, "final": runtime.snapshot_aggregate(mid)})

    # F03 A accept then timeout
    created, din, receipt, gate = start_ready("F03_accept_timeout", decisions[2])
    mid = created["matchId"]
    runtime.open_invitation(mid, idempotency_key=f"{mid}:invite")
    runtime.accept(mid, din["ownerId"], idempotency_key=f"{mid}:accA")
    runtime.timeout(mid, idempotency_key=f"{mid}:timeout")
    flows.append({"flowId": "F03_accept_timeout", "kind": "abnormal", "matchId": mid, "final": runtime.snapshot_aggregate(mid)})

    # F04 both no reply timeout
    created, din, receipt, gate = start_ready("F04_both_timeout", decisions[3])
    mid = created["matchId"]
    runtime.open_invitation(mid, idempotency_key=f"{mid}:invite")
    runtime.timeout(mid, idempotency_key=f"{mid}:timeout")
    flows.append({"flowId": "F04_both_timeout", "kind": "abnormal", "matchId": mid, "final": runtime.snapshot_aggregate(mid)})

    # F05 withdraw after decision ready / invite
    created, din, receipt, gate = start_ready("F05_auth_withdrawn", decisions[4])
    mid = created["matchId"]
    runtime.open_invitation(mid, idempotency_key=f"{mid}:invite")
    runtime.withdraw_auth(mid, din["ownerId"], idempotency_key=f"{mid}:wd")
    flows.append({"flowId": "F05_auth_withdrawn", "kind": "abnormal", "matchId": mid, "final": runtime.snapshot_aggregate(mid)})

    # F06 stale snapshot
    delivery_input, receipt = _delivery_bundle(decisions[5], complete=True)
    gate = evaluate_delivery_gate(
        delivery_input,
        current_snapshot_owner="snap-OTHER-v9",
        capacity_available={delivery_input["ownerId"]: True, delivery_input["candidateId"]: True},
    )
    gate_results.append({"flowId": "F06_stale_snapshot", **gate})
    flows.append({"flowId": "F06_stale_snapshot", "kind": "abnormal", "matchId": None, "final": {"gateStatus": gate["gateStatus"]}})

    # F07 expired receipt
    created, din, receipt, gate = start_ready(
        "F07_expired_receipt",
        decisions[6],
        valid_from="2026-11-01T00:00:00Z",
        valid_to="2026-11-30T00:00:00Z",
    )
    flows.append({"flowId": "F07_expired_receipt", "kind": "abnormal", "matchId": None if not created else created.get("matchId"), "final": {"gateStatus": gate["gateStatus"], "ready": gate["readyForResearchDelivery"]}})

    # F08 duplicate invitation idempotent
    created, din, receipt, gate = start_ready("F08_duplicate_invite", decisions[7])
    mid = created["matchId"]
    r1 = runtime.open_invitation(mid, idempotency_key=f"{mid}:invite")
    r2 = runtime.open_invitation(mid, idempotency_key=f"{mid}:invite")
    flows.append({"flowId": "F08_duplicate_invite", "kind": "concurrency", "matchId": mid, "final": {"first": r1, "second": r2, "snap": runtime.snapshot_aggregate(mid)}})

    # F09 capacity contest: same user in two deliveries
    d_a, d_b = decisions[8], decisions[9]
    # force shared owner
    d_b = deepcopy(d_b)
    shared_owner = parse_pair_ids(d_a["pairId"])[0]
    # rebuild d_b pair with shared owner artificially for capacity test using extra user as counterpart
    counterpart = "extra_00"
    d_b["pairId"] = f"{shared_owner}__{counterpart}__ROMANTIC_MATCH"
    d_b["matchingDecisionId"] = d_b["matchingDecisionId"] + "__capclash"
    d_b["snapshotOwner"] = d_a["snapshotOwner"]
    d_b["snapshotCandidate"] = "snap-extra_00-v1"
    created1, din1, receipt1, gate1 = start_ready("F09_capacity_a", d_a)
    mid1 = created1["matchId"]
    runtime.open_invitation(mid1, idempotency_key=f"{mid1}:invite")
    created2, din2, receipt2, gate2 = start_ready("F09_capacity_b", d_b)
    flows.append(
        {
            "flowId": "F09_capacity_contest",
            "kind": "concurrency",
            "matchId": mid1,
            "final": {
                "firstOpen": True,
                "secondReady": bool(created2),
                "secondGate": gate2["gateStatus"],
                "capacity": capacity.snapshot(),
            },
        }
    )

    # F10 concurrent mutual accept (A then B vs B then A) — two independent matches
    created, din, receipt, gate = start_ready("F10_concurrent_accept", decisions[10])
    mid = created["matchId"]
    runtime.open_invitation(mid, idempotency_key=f"{mid}:invite")
    # simulate concurrent by accepting both with independent keys; order A then B
    runtime.accept(mid, din["ownerId"], idempotency_key=f"{mid}:accA")
    runtime.accept(mid, din["candidateId"], idempotency_key=f"{mid}:accB")
    # second order on a clone runtime check recorded separately below
    flows.append({"flowId": "F10_concurrent_accept_AB", "kind": "concurrency", "matchId": mid, "final": runtime.snapshot_aggregate(mid)})

    # F10b reverse order on fresh aggregate from decisions[11]
    created, din, receipt, gate = start_ready("F10b_concurrent_accept_BA", decisions[11])
    mid = created["matchId"]
    runtime.open_invitation(mid, idempotency_key=f"{mid}:invite")
    runtime.accept(mid, din["candidateId"], idempotency_key=f"{mid}:accB")
    runtime.accept(mid, din["ownerId"], idempotency_key=f"{mid}:accA")
    flows.append({"flowId": "F10b_concurrent_accept_BA", "kind": "concurrency", "matchId": mid, "final": runtime.snapshot_aggregate(mid)})

    def require_start(flow_id: str) -> tuple[dict, dict, dict, dict]:
        free = next_free_decision()
        if free is None:
            raise RuntimeError(f"no free decision for {flow_id}")
        created, din, receipt, gate = start_ready(flow_id, free)
        if created is None:
            raise RuntimeError(f"gate blocked {flow_id}: {gate}")
        return created, din, receipt, gate

    # F11 duplicate accept idempotent
    created, din, receipt, gate = require_start("F11_dup_accept")
    mid = created["matchId"]
    runtime.open_invitation(mid, idempotency_key=f"{mid}:invite")
    a1 = runtime.accept(mid, din["ownerId"], idempotency_key=f"{mid}:accA")
    a2 = runtime.accept(mid, din["ownerId"], idempotency_key=f"{mid}:accA")
    flows.append({"flowId": "F11_duplicate_accept", "kind": "concurrency", "matchId": mid, "final": {"first": a1, "second": a2, "snap": runtime.snapshot_aggregate(mid)}})

    # F12 out-of-order: timeout then late accept ignored for state
    created, din, receipt, gate = require_start("F12_late_accept")
    mid = created["matchId"]
    runtime.open_invitation(mid, idempotency_key=f"{mid}:invite")
    runtime.timeout(mid, idempotency_key=f"{mid}:timeout")
    late = runtime.late_accept_after_timeout(mid, din["ownerId"], idempotency_key=f"{mid}:late")
    flows.append({"flowId": "F12_late_accept", "kind": "abnormal", "matchId": mid, "final": {"late": late, "snap": runtime.snapshot_aggregate(mid)}})

    # F13 no time overlap infeasibility after mutual accept
    created, din, receipt, gate = require_start("F13_no_time_overlap")
    mid = created["matchId"]
    runtime.open_invitation(mid, idempotency_key=f"{mid}:invite")
    runtime.accept(mid, din["ownerId"], idempotency_key=f"{mid}:accA")
    runtime.accept(mid, din["candidateId"], idempotency_key=f"{mid}:accB")
    opp = build_date_opportunity(din, receipt, mid)
    opportunities.append(opp)
    feas = assess_feasibility(opportunity=opp, owner_willing=True, candidate_willing=True, time_overlap=False)
    feasibility_rows.append({"flowId": "F13_no_time_overlap", **feas})
    flows.append({"flowId": "F13_no_time_overlap", "kind": "date", "matchId": mid, "final": {"feasibility": feas, "snap": runtime.snapshot_aggregate(mid)}})

    # F14 hard boundary infeasibility
    created, din, receipt, gate = require_start("F14_boundary")
    mid = created["matchId"]
    runtime.open_invitation(mid, idempotency_key=f"{mid}:invite")
    runtime.accept(mid, din["ownerId"], idempotency_key=f"{mid}:accA")
    runtime.accept(mid, din["candidateId"], idempotency_key=f"{mid}:accB")
    opp = build_date_opportunity(din, receipt, mid)
    feas = assess_feasibility(opportunity=opp, owner_willing=True, candidate_willing=True, time_overlap=True, hard_boundary=True)
    feasibility_rows.append({"flowId": "F14_activity_boundary", **feas})
    opportunities.append(opp)
    flows.append({"flowId": "F14_activity_boundary", "kind": "date", "matchId": mid, "final": {"feasibility": feas}})

    # F15 needs clarification feasibility
    created, din, receipt, gate = require_start("F15_clarify")
    mid = created["matchId"]
    runtime.open_invitation(mid, idempotency_key=f"{mid}:invite")
    runtime.accept(mid, din["ownerId"], idempotency_key=f"{mid}:accA")
    runtime.accept(mid, din["candidateId"], idempotency_key=f"{mid}:accB")
    opp = build_date_opportunity(din, receipt, mid)
    feas = assess_feasibility(opportunity=opp, owner_willing=True, candidate_willing=True, time_overlap=True)
    feasibility_rows.append({"flowId": "F15_needs_confirmation", **feas})
    opportunities.append(opp)
    flows.append({"flowId": "F15_needs_confirmation", "kind": "date", "matchId": mid, "final": {"feasibility": feas}})

    # F16 plan modify requires reconfirm
    created, din, receipt, gate = require_start("F16_reconfirm")
    mid = created["matchId"]
    runtime.open_invitation(mid, idempotency_key=f"{mid}:invite")
    runtime.accept(mid, din["ownerId"], idempotency_key=f"{mid}:accA")
    runtime.accept(mid, din["candidateId"], idempotency_key=f"{mid}:accB")
    opp = build_date_opportunity(din, receipt, mid)
    opportunities.append(opp)
    runtime.propose_date(mid, default_date_plan(opp), idempotency_key=f"{mid}:p1")
    v1 = runtime.snapshot_aggregate(mid)["date_plan_version"]
    runtime.confirm_date(mid, din["ownerId"], v1, idempotency_key=f"{mid}:cA1")
    runtime.modify_date_plan(mid, default_date_plan(opp, plan_note="evening_window"), idempotency_key=f"{mid}:mod")
    stale = runtime.confirm_date(mid, din["candidateId"], v1, idempotency_key=f"{mid}:stale")
    v2 = runtime.snapshot_aggregate(mid)["date_plan_version"]
    runtime.confirm_date(mid, din["ownerId"], v2, idempotency_key=f"{mid}:cA2")
    runtime.confirm_date(mid, din["candidateId"], v2, idempotency_key=f"{mid}:cB2")
    flows.append({"flowId": "F16_plan_modify_reconfirm", "kind": "date", "matchId": mid, "final": {"staleConfirm": stale, "snap": runtime.snapshot_aggregate(mid)}})

    # F17 cancel for time feasibility
    created, din, receipt, gate = require_start("F17_cancel_time")
    mid = created["matchId"]
    runtime.open_invitation(mid, idempotency_key=f"{mid}:invite")
    runtime.accept(mid, din["ownerId"], idempotency_key=f"{mid}:accA")
    runtime.accept(mid, din["candidateId"], idempotency_key=f"{mid}:accB")
    opp = build_date_opportunity(din, receipt, mid)
    runtime.propose_date(mid, default_date_plan(opp), idempotency_key=f"{mid}:p1")
    v = runtime.snapshot_aggregate(mid)["date_plan_version"]
    runtime.confirm_date(mid, din["ownerId"], v, idempotency_key=f"{mid}:cA")
    runtime.confirm_date(mid, din["candidateId"], v, idempotency_key=f"{mid}:cB")
    runtime.cancel_date(mid, din["ownerId"], "TIME_FEASIBILITY", idempotency_key=f"{mid}:cancel")
    flows.append({"flowId": "F17_cancel_time", "kind": "date", "matchId": mid, "final": runtime.snapshot_aggregate(mid)})

    # F18 inconsistent occurrence reports
    created, din, receipt, gate = require_start("F18_inconsistent_occ")
    mid = created["matchId"]
    runtime.open_invitation(mid, idempotency_key=f"{mid}:invite")
    runtime.accept(mid, din["ownerId"], idempotency_key=f"{mid}:accA")
    runtime.accept(mid, din["candidateId"], idempotency_key=f"{mid}:accB")
    opp = build_date_opportunity(din, receipt, mid)
    runtime.propose_date(mid, default_date_plan(opp), idempotency_key=f"{mid}:p1")
    v = runtime.snapshot_aggregate(mid)["date_plan_version"]
    runtime.confirm_date(mid, din["ownerId"], v, idempotency_key=f"{mid}:cA")
    runtime.confirm_date(mid, din["candidateId"], v, idempotency_key=f"{mid}:cB")
    runtime.report_occurrence(mid, din["ownerId"], True, idempotency_key=f"{mid}:occA")
    runtime.report_occurrence(mid, din["candidateId"], False, idempotency_key=f"{mid}:occB")
    flows.append({"flowId": "F18_inconsistent_occurrence", "kind": "date", "matchId": mid, "final": runtime.snapshot_aggregate(mid)})

    # F19 meet again asymmetric
    created, din, receipt, gate = require_start("F19_meet_again_asymmetric")
    mid = created["matchId"]
    runtime.open_invitation(mid, idempotency_key=f"{mid}:invite")
    runtime.accept(mid, din["ownerId"], idempotency_key=f"{mid}:accA")
    runtime.accept(mid, din["candidateId"], idempotency_key=f"{mid}:accB")
    opp = build_date_opportunity(din, receipt, mid)
    runtime.propose_date(mid, default_date_plan(opp), idempotency_key=f"{mid}:p1")
    v = runtime.snapshot_aggregate(mid)["date_plan_version"]
    runtime.confirm_date(mid, din["ownerId"], v, idempotency_key=f"{mid}:cA")
    runtime.confirm_date(mid, din["candidateId"], v, idempotency_key=f"{mid}:cB")
    runtime.report_occurrence(mid, din["ownerId"], True, idempotency_key=f"{mid}:occA")
    runtime.report_occurrence(mid, din["candidateId"], True, idempotency_key=f"{mid}:occB")
    agg = runtime.snapshot_aggregate(mid)
    runtime.submit_feedback(mid, _feedback_row(agg, din["ownerId"], din["candidateId"], "MEET_AGAIN_WILLING", True), idempotency_key=f"{mid}:fb1")
    runtime.submit_feedback(mid, _feedback_row(agg, din["candidateId"], din["ownerId"], "MEET_AGAIN_UNWILLING", False, "RELATIONSHIP"), idempotency_key=f"{mid}:fb2")
    flows.append({"flowId": "F19_meet_again_asymmetric", "kind": "feedback", "matchId": mid, "final": runtime.snapshot_aggregate(mid)})

    # F20 empty match
    empty = runtime.empty_match(matching_run_id="b05-03", user_id="extra_05", empty_reason="NO_ELIGIBLE_CANDIDATE")
    flows.append({"flowId": "F20_empty_match", "kind": "normal", "matchId": empty["matchId"], "final": empty})

    # F21 learning consent separated from match consent
    created, din, receipt, gate = require_start("F21_learning_consent")
    mid = created["matchId"]
    runtime.open_invitation(mid, idempotency_key=f"{mid}:invite")
    runtime.accept(mid, din["ownerId"], idempotency_key=f"{mid}:accA")
    runtime.accept(mid, din["candidateId"], idempotency_key=f"{mid}:accB")
    runtime.revoke_learning_consent(mid, "global", idempotency_key=f"{mid}:revGlobal")
    snap = runtime.snapshot_aggregate(mid)
    flows.append({"flowId": "F21_learning_vs_match_consent", "kind": "learning", "matchId": mid, "final": snap})

    # F22 revoke personal learning after feedback
    runtime.revoke_learning_consent(mid, "personal", idempotency_key=f"{mid}:revPersonal")
    flows.append({"flowId": "F22_personal_learning_revoked", "kind": "learning", "matchId": mid, "final": runtime.snapshot_aggregate(mid)})

    # F23 model forge accept rejected
    created, din, receipt, gate = require_start("F23_model_forge")
    mid = created["matchId"]
    runtime.open_invitation(mid, idempotency_key=f"{mid}:invite")
    forged = runtime.accept(mid, din["ownerId"], idempotency_key=f"{mid}:forge", actor_type=ACTOR_MODEL)
    sys_forge = runtime.accept(mid, din["candidateId"], idempotency_key=f"{mid}:sysforge", actor_type=ACTOR_SYSTEM)
    flows.append({"flowId": "F23_model_cannot_accept", "kind": "security", "matchId": mid, "final": {"model": forged, "system": sys_forge, "snap": runtime.snapshot_aggregate(mid)}})

    # F24 idempotency payload conflict
    created, din, receipt, gate = require_start("F24_idem_conflict")
    mid = created["matchId"]
    runtime.open_invitation(mid, idempotency_key=f"{mid}:invite")
    runtime.accept(mid, din["ownerId"], idempotency_key=f"{mid}:samekey")
    conflict = runtime.decline(mid, din["candidateId"], idempotency_key=f"{mid}:samekey")
    flows.append({"flowId": "F24_idempotency_payload_conflict", "kind": "concurrency", "matchId": mid, "final": {"conflict": conflict, "snap": runtime.snapshot_aggregate(mid)}})

    # F25 revoked receipt at gate
    delivery_input, receipt = _delivery_bundle(load_n100_selected(44)[20], complete=True, revoked=True)
    gate = evaluate_delivery_gate(
        delivery_input,
        capacity_available={delivery_input["ownerId"]: True, delivery_input["candidateId"]: True},
    )
    gate_results.append({"flowId": "F25_revoked_receipt", **gate})
    flows.append({"flowId": "F25_revoked_receipt", "kind": "abnormal", "matchId": None, "final": {"gateStatus": gate["gateStatus"]}})

    # F26 wrong user accept
    created, din, receipt, gate = require_start("F26_wrong_user")
    mid = created["matchId"]
    runtime.open_invitation(mid, idempotency_key=f"{mid}:invite")
    bad = runtime.accept(mid, "extra_01", idempotency_key=f"{mid}:bad")
    flows.append({"flowId": "F26_wrong_user_accept", "kind": "security", "matchId": mid, "final": {"bad": bad, "snap": runtime.snapshot_aggregate(mid)}})

    return {
        "flows": flows,
        "gateResults": gate_results,
        "sourceReconciliation": source_recon,
        "opportunities": opportunities,
        "feasibility": feasibility_rows,
        "runtime": runtime,
        "capacity": capacity,
        "decisionsUsed": [d["matchingDecisionId"] for d in decisions],
        "b05_02_limitations": [
            "N10000 G2 was top-800 truncated; not production scale strategy",
            "B05-02 scale path did not fully reuse strict edge validator; B05-03 re-validates delivery auth",
            "N10000 retained selected+200 unselected only; not complete training history",
            "B05-02 replay-validation was summary-level only",
            "G2 objective was rawPairUtility; fairnessWeight diagnostic unless G3",
            "ThreadPoolExecutor timeout not forcibly terminating; multi-purpose edge key overwrite risk → R09",
        ],
    }
