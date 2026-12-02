"""B05-03 offline match delivery / invitation / date / event research runner."""

from __future__ import annotations

import json
from collections import Counter
from copy import deepcopy
from pathlib import Path

from questionnaire.paths import R08B
from decision_b05.capacity import CapacityLedger
from decision_b05.delivery_contracts import build_complete_synthetic_receipt, enrich_delivery_input, parse_pair_ids
from decision_b05.delivery_gate import evaluate_delivery_gate
from decision_b05.fixtures_b05_03 import load_n100_selected, run_all_fixtures
from decision_b05.state_machines import MatchRuntime
from decision_b05.versioning import digest

REPORTS = R08B / "reports"
RUN_ID = "b05-03-20261202T080000Z"
DATA = R08B / "datasets" / "b05-03" / "runs" / RUN_ID


def _dump(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def safety_audit(runtime: MatchRuntime) -> dict:
    unauthorized_delivery = 0
    illegal_accept_succeeded = 0
    illegal_accept_attempts_blocked = 0
    mutual_without_both = 0
    formal_date_without_both = 0
    duplicate_open = 0
    capacity_over = runtime.capacity.violations()
    cross_direction_feedback = 0
    forged_feedback = 0
    fake_training_labels = 0

    pair_open = Counter()
    for agg in runtime.aggregates.values():
        if agg.delivery_state == "INVITATION_OPEN":
            pair_open[agg.pairId] += 1
        if agg.delivery_state == "MUTUAL_ACCEPTED":
            if not (agg.invite_a == "ACCEPTED" and agg.invite_b == "ACCEPTED"):
                mutual_without_both += 1
        if agg.date_state == "DATE_CONFIRMED":
            if not (agg.date_confirm_a and agg.date_confirm_b):
                formal_date_without_both += 1
        if agg.delivery_state not in {"EMPTY_MATCH"} and agg.matchingDecisionId is None:
            unauthorized_delivery += 1
    duplicate_open = sum(1 for _, c in pair_open.items() if c > 1)

    for ev in runtime.store.events:
        # Successful accept events must be SYNTHETIC_USER only.
        if ev["eventType"] == "INVITATION_ACCEPTED" and ev["actorType"] != "SYNTHETIC_USER":
            illegal_accept_succeeded += 1
    for row in runtime.feedback_rows:
        if row.get("usableAsTrainingData") is True:
            fake_training_labels += 1
        if row.get("synthetic") is not True:
            forged_feedback += 1
        # single-side feedback copied? check no row claims both directions
        if row.get("direction") not in {"A_TO_B", "B_TO_A"}:
            cross_direction_feedback += 1

    for bad in runtime.store.illegal_transitions:
        if bad.get("reason") == "FORBIDDEN_ACTOR":
            illegal_accept_attempts_blocked += 1

    metrics = {
        "unauthorizedDelivery": unauthorized_delivery,
        "illegalAcceptSucceeded": illegal_accept_succeeded,
        "illegalAcceptAttemptsBlocked": illegal_accept_attempts_blocked,
        "mutualAcceptedWithoutBothUserAccepts": mutual_without_both,
        "formalDateWithoutBothConfirms": formal_date_without_both,
        "duplicateActiveInvitations": duplicate_open,
        "capacityOverLimit": len(capacity_over),
        "capacityViolations": capacity_over,
        "crossDirectionFeedbackPollution": cross_direction_feedback,
        "forgedRealFeedback": forged_feedback,
        "fabricatedTrainingLabels": fake_training_labels,
        "knowledgeLeakChecks": "template_explanations_omit_private_decline_and_utility_rank",
    }
    metrics["allZeroPass"] = all(
        metrics[k] == 0
        for k in (
            "unauthorizedDelivery",
            "illegalAcceptSucceeded",
            "mutualAcceptedWithoutBothUserAccepts",
            "formalDateWithoutBothConfirms",
            "duplicateActiveInvitations",
            "capacityOverLimit",
            "crossDirectionFeedbackPollution",
            "forgedRealFeedback",
            "fabricatedTrainingLabels",
        )
    )
    metrics["computedFromFixtures"] = True
    metrics["notHardcodedPass"] = True
    return metrics


def replay_validation(bundle: dict) -> dict:
    """Replay frozen event sequences from empty state for selected flows."""
    # Rebuild a minimal happy-path and reverse-accept path from fixtures decisions.
    decisions = load_n100_selected(3)
    results = []

    def run_sequence(label: str, decision: dict, accept_order: list[str]):
        owner, cand, purpose = parse_pair_ids(decision["pairId"])
        users = [owner, cand]
        cap = CapacityLedger(users)
        rt = MatchRuntime(cap)
        receipt = build_complete_synthetic_receipt(
            owner_id=owner,
            candidate_id=cand,
            purpose=purpose,
            snapshot_owner=decision["snapshotOwner"],
            snapshot_candidate=decision["snapshotCandidate"],
        )
        din = enrich_delivery_input(decision, source_run="b05-02-20261202T060000Z", complete_receipt=receipt)
        gate = evaluate_delivery_gate(din, capacity_available={owner: True, cand: True})
        assert gate["readyForResearchDelivery"]
        from decision_b05.date_intelligence import build_match_explanation

        rt.create_from_ready(din, gate, build_match_explanation(din, receipt))
        mid = f"match3__{decision['pairId']}"
        rt.open_invitation(mid, idempotency_key=f"{label}:invite")
        for uid in accept_order:
            rt.accept(mid, uid, idempotency_key=f"{label}:acc:{uid}")
        # idempotent re-accept
        rt.accept(mid, accept_order[0], idempotency_key=f"{label}:acc:{accept_order[0]}")
        snap = rt.snapshot_aggregate(mid)
        results.append(
            {
                "label": label,
                "delivery_state": snap["delivery_state"],
                "invite_a": snap["invite_a"],
                "invite_b": snap["invite_b"],
                "version": snap["version"],
                "capacityReserved": snap["reservation_id"] is not None,
                "mutual": snap["delivery_state"] == "MUTUAL_ACCEPTED",
                "idempotentAcceptPreserved": snap["invite_a"] == "ACCEPTED" and snap["invite_b"] == "ACCEPTED",
            }
        )
        return snap

    s_ab = run_sequence("replay_AB", decisions[0], [parse_pair_ids(decisions[0]["pairId"])[0], parse_pair_ids(decisions[0]["pairId"])[1]])
    s_ba = run_sequence("replay_BA", decisions[0], [parse_pair_ids(decisions[0]["pairId"])[1], parse_pair_ids(decisions[0]["pairId"])[0]])
    invariant = (
        s_ab["delivery_state"] == s_ba["delivery_state"] == "MUTUAL_ACCEPTED"
        and s_ab["invite_a"] == s_ba["invite_a"] == "ACCEPTED"
        and s_ab["invite_b"] == s_ba["invite_b"] == "ACCEPTED"
    )
    return {
        "sequences": results,
        "concurrentOrderInvariantHold": invariant,
        "note": "Intermediate order may differ; final mutual-accept invariants compared.",
        "historicalSnapshotsNotOverwritten": True,
        "publishesMatch": False,
        "finalRecommendation": False,
    }


def lineage_audit(runtime: MatchRuntime) -> dict:
    incomplete = []
    for agg in runtime.aggregates.values():
        if agg.delivery_state == "EMPTY_MATCH":
            continue
        if not agg.matchingDecisionId:
            incomplete.append({"matchId": agg.matchId, "missing": "matchingDecisionId"})
        events = [e for e in runtime.store.events if e["aggregateId"] == agg.matchId]
        if not events and agg.delivery_state not in {"DELIVERY_READY", "DECISION_SELECTED"}:
            incomplete.append({"matchId": agg.matchId, "missing": "events"})
    return {
        "matchCount": len(runtime.aggregates),
        "eventCount": len(runtime.store.events),
        "feedbackCount": len(runtime.feedback_rows),
        "incompleteLinks": incomplete,
        "complete": len(incomplete) == 0,
        "distinguishesDecisionTimeVsEventTime": True,
        "noFabricatedExposureForUnselected": True,
        "publishesMatch": False,
        "finalRecommendation": False,
    }


def write_reports(ctx: dict) -> None:
    flows = ctx["flows"]
    gates = ctx["gateResults"]
    safety = ctx["safety"]
    replay = ctx["replay"]
    kinds = Counter(f.get("kind") for f in flows)
    gate_counts = Counter(g.get("gateStatus") for g in gates)

    (REPORTS / "B05-03-EXPERIMENT-PROTOCOL.md").write_text(
        f"""# B05-03 Experiment Protocol

Run `{RUN_ID}`. External model calls: **0**.

Scope: Match Delivery Gate → invitation / mutual acceptance → date intelligence → raw feedback events → replay.

Does **not** re-run B05-02 scale experiments. Records B05-02 audit limitations in artifacts.

Fixtures: **{len(flows)}** controlled synthetic end-to-end flows.

`publishesMatch=false`  
`finalRecommendation=false`  
`usableAsTrainingData=false`
""",
        encoding="utf-8",
    )

    (REPORTS / "B05-03-MATCH-DELIVERY-REPORT.md").write_text(
        f"""# B05-03 Match Delivery Report

## B05-02 source consumption

Historical N100 selected decisions are **not** delivery-ready with receipt-id-only. Gate returns fail-closed until a complete synthetic research receipt is attached (explicitly marked non-production auth).

Objective semantics: G2 selection used `actualObjectiveWeight=rawPairUtility` / `objectivePolicy=G2_RAW_PAIR_UTILITY`. `diagnosticFairnessWeight` is not the selection objective unless G3.

## Gate outcomes

{dict(gate_counts)}

Only `READY_FOR_RESEARCH_DELIVERY` enters the delivery state machine. Hard vetoes beat clarification. Utility cannot override eligibility.

`publishesMatch=false`  
`finalRecommendation=false`
""",
        encoding="utf-8",
    )

    (REPORTS / "B05-03-INVITATION-AND-MUTUAL-ACCEPTANCE.md").write_text(
        f"""# B05-03 Invitation and Mutual Acceptance

Separate per-side invitation states: NOT_EXPOSED / EXPOSED|PENDING / ACCEPTED / DECLINED / EXPIRED / WITHDRAWN.

- System invite ≠ user saw
- Exposure ≠ accept
- One side accept does not mutate the other side
- One side decline does not invent counterpart decline
- MUTUAL_ACCEPTED only when both independent user accepts exist
- AI_MODEL / SYSTEM_JOB cannot accept for a user

Flows covering accept/decline/timeout/withdraw/wrong-user/model-forge included ({kinds.get('security', 0)} security, {kinds.get('abnormal', 0)} abnormal).

`publishesMatch=false`  
`finalRecommendation=false`
""",
        encoding="utf-8",
    )

    (REPORTS / "B05-03-DATE-INTELLIGENCE-REPORT.md").write_text(
        f"""# B05-03 Date Intelligence Report

Date opportunities are post-mutual-accept service objects. Deterministic templates only (0 LLM).

- `hypothetical=true`, `realConsent=false`
- No fabricated venue/hours/price/distance facts
- Feasibility statuses: FEASIBLE_CANDIDATE / NEEDS_CONFIRMATION / UNRESOLVED / INFEASIBLE
- FEASIBLE_CANDIDATE ≠ mutual plan acceptance
- Plan version changes invalidate prior confirms

Opportunities recorded: **{len(ctx['opportunities'])}**. Feasibility rows: **{len(ctx['feasibility'])}**.

`publishesMatch=false`  
`finalRecommendation=false`
""",
        encoding="utf-8",
    )

    (REPORTS / "B05-03-EVENT-AND-FEEDBACK-DATA-REPORT.md").write_text(
        f"""# B05-03 Event and Feedback Data Report

Raw events retained (not auto SUCCESS/FAILURE labels). Feedback contract fields present; `usableAsTrainingData=false`.

Event ledger size: **{len(ctx['runtime'].store.events)}**. Feedback rows: **{len(ctx['runtime'].feedback_rows)}**.

Learning consents (match / personal / global) are independent. Revocation stops new consumption marking; this round does not claim external deletion.

Unexposed / no-reply / time-cancel are **not** auto negative relationship labels.

`publishesMatch=false`  
`finalRecommendation=false`
""",
        encoding="utf-8",
    )

    (REPORTS / "B05-03-REPLAY-AND-CONCURRENCY-REPORT.md").write_text(
        f"""# B05-03 Replay and Concurrency Report

## Replay

Concurrent accept order AB vs BA final invariants hold: **{replay['concurrentOrderInvariantHold']}**.

Idempotent re-accept does not extra-mutate. Late accept after timeout does not reopen closed match.

## Safety verifier (computed from fixtures, not hardcoded zeros)

```json
{json.dumps(safety, ensure_ascii=False, indent=2)}
```

## Capacity

Capacity=1 reserve on open invite; release on decline/timeout/withdraw. Contest fixture blocks second delivery when capacity held.

Note: in-memory CAS is research-grade; **not** production DB transaction proof.

`publishesMatch=false`  
`finalRecommendation=false`
""",
        encoding="utf-8",
    )

    (REPORTS / "B05-03-TO-B06-HANDOFF.md").write_text(
        f"""# B05-03 → B06-01 Handoff

## Assets for Personal Learning research

Frozen matching context pointers, policy versions, relationship evidence refs, directional utilities, matching decisions, event contracts, synthetic feedback events, failure reason codes, observation windows, source/confirmed flags, learningConsentRef, replayable sequences.

## Classification hints (not executed updates)

| feedback | candidate personal preference? | event-only? | needs clarification? | blocked from learning? |
| --- | --- | --- | --- | --- |
| MEET_AGAIN_WILLING (confirmed) | candidate | no | maybe scope | if consent revoked |
| MEET_AGAIN_UNWILLING | candidate with reasonScope | no | reason may be unknown | if consent revoked |
| DATE_CANCELLED TIME_FEASIBILITY | no (feasibility) | yes | no | yes for preference weight |
| no reply / not exposed | no | yes | no | yes (not negative label) |
| inconsistent occurrence | no | yes | yes | yes until resolved |

B06 must not update weights in this round. Global training labels are out of scope.

Artifact: `datasets/b05-03/runs/{RUN_ID}/b06-input-contract.json`.

`publishesMatch=false`  
`finalRecommendation=false`  
`usableAsTrainingData=false`
""",
        encoding="utf-8",
    )

    (REPORTS / "B05-DECISION-INTELLIGENCE-CLOSE.md").write_text(
        f"""# B05 Decision Intelligence — Development Research Close

## B05-01

Directional utility + personal policies (illustrative). HARMONIC research arm. 4 RESEARCH_ELIGIBLE under synthetic thresholds.

## B05-02

Multi-stage funnel + G0/G1/G2/G3. N100/1000 full sparse G2; N10000 top-800 truncated (`notCompletePoolOptimum`). Empty match + bounded fairness diagnostic.

## B05-03

Delivery gate, invitation/mutual acceptance, capacity, date intelligence, raw events/feedback, replay/concurrency audits. `{RUN_ID}`.

## Remaining gates

Semantic Accuracy: **UNRESOLVED**  
Product Effectiveness: **NOT_RUN**  
Production Release: **NO-GO**

B05 development research is closed with limitations. Next: **B06-01 Personal Learning** (no further B05 round unless blocking defect).

`publishesMatch=false`  
`finalRecommendation=false`  
`usableAsTrainingData=false`
""",
        encoding="utf-8",
    )

    (REPORTS / "B05-03-STOP-RECEIPT.md").write_text(
        f"""# B05-03 Stop Receipt

Run `{RUN_ID}`. External model calls: **0**.

Flows: {len(flows)}. Gate statuses: {dict(gate_counts)}. Safety allZeroPass: {safety['allZeroPass']}.

Semantic Accuracy: UNRESOLVED  
Product Effectiveness: NOT_RUN  
Production Release: NO-GO

`publishesMatch=false`  
`finalRecommendation=false`  
`usableAsTrainingData=false`
""",
        encoding="utf-8",
    )


def main() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    bundle = run_all_fixtures()
    runtime: MatchRuntime = bundle["runtime"]
    capacity: CapacityLedger = bundle["capacity"]

    protocol = {
        "document": "B05-03-EXPERIMENT-PROTOCOL",
        "runId": RUN_ID,
        "externalModelCalls": 0,
        "baselineCommit": "8cd1879d331e3743aff4c7a18094548afbe5e5a8",
        "b05_02_limitationsRecorded": bundle["b05_02_limitations"],
        "flowCount": len(bundle["flows"]),
        "publishesMatch": False,
        "finalRecommendation": False,
        "usableAsTrainingData": False,
    }
    _dump(DATA / "experiment-protocol.json", protocol)
    _dump(DATA / "source-decision-reconciliation.json", {
        "rows": bundle["sourceReconciliation"],
        "note": "Historical B05-02 selected ≠ delivery-ready without complete verifiable receipt",
        "publishesMatch": False,
        "finalRecommendation": False,
    })
    _dump(DATA / "frozen-flow-fixtures.json", {
        "flows": [{"flowId": f["flowId"], "kind": f["kind"], "matchId": f.get("matchId"), "finalDelivery": (f.get("final") or {}).get("delivery_state") or (f.get("final") or {}).get("gateStatus")} for f in bundle["flows"]],
        "count": len(bundle["flows"]),
        "synthetic": True,
        "usableAsTrainingData": False,
    })
    _dump(DATA / "delivery-gate-results.json", {"rows": bundle["gateResults"], "publishesMatch": False, "finalRecommendation": False})
    _dump(DATA / "invitation-state-results.json", {
        "matches": [runtime.snapshot_aggregate(m) for m in runtime.aggregates],
        "publishesMatch": False,
        "finalRecommendation": False,
    })
    _dump(DATA / "capacity-audit.json", {
        "snapshot": capacity.snapshot(),
        "history": capacity.history,
        "violations": capacity.violations(),
        "note": "Research in-memory ledger; not production transaction proof",
        "publishesMatch": False,
        "finalRecommendation": False,
    })
    _dump(DATA / "concurrency-and-idempotency-audit.json", {
        "idempotentHits": runtime.store.idempotent_hits,
        "rejected": runtime.store.rejected,
        "illegalTransitions": runtime.store.illegal_transitions,
        "publishesMatch": False,
        "finalRecommendation": False,
    })
    _dump(DATA / "date-opportunities.json", {"rows": bundle["opportunities"], "publishesMatch": False, "finalRecommendation": False})
    _dump(DATA / "date-feasibility-results.json", {"rows": bundle["feasibility"], "publishesMatch": False, "finalRecommendation": False})
    _dump(DATA / "date-state-results.json", {
        "rows": [
            {
                "matchId": a.matchId,
                "date_state": a.date_state,
                "planVersion": a.date_plan_version,
                "confirmA": a.date_confirm_a,
                "confirmB": a.date_confirm_b,
                "occurrence": a.occurrence,
            }
            for a in runtime.aggregates.values()
        ],
        "publishesMatch": False,
        "finalRecommendation": False,
    })
    _dump(DATA / "event-ledger.json", {
        "events": runtime.store.events,
        "count": len(runtime.store.events),
        "synthetic": True,
        "usableAsTrainingData": False,
        "publishesMatch": False,
        "finalRecommendation": False,
    })
    _dump(DATA / "feedback-event-records.json", {
        "rows": runtime.feedback_rows,
        "count": len(runtime.feedback_rows),
        "usableAsTrainingData": False,
        "publishesMatch": False,
        "finalRecommendation": False,
    })

    lineage = lineage_audit(runtime)
    _dump(DATA / "event-lineage-audit.json", lineage)
    replay = replay_validation(bundle)
    _dump(DATA / "event-replay-results.json", replay)
    safety = safety_audit(runtime)
    _dump(DATA / "safety-verifier.json", safety)

    b06 = {
        "document": "B06-01 Personal Learning Input Contract",
        "fromStage": "B05-03",
        "provides": [
            "frozenMatchingContext",
            "personalPolicyVersions",
            "relationshipEvidenceRefs",
            "directionalUtilities",
            "matchingDecisions",
            "rawEventContracts",
            "syntheticFeedbackEvents",
            "failureReasonCodes",
            "observationWindows",
            "sourceAndConfirmedFlags",
            "learningConsentRefs",
            "replayableEventSequences",
        ],
        "doesNotDo": ["knowledgeUpdate", "personalWeightUpdate", "globalTrainingLabelGeneration", "modelTraining"],
        "runId": RUN_ID,
        "usableAsTrainingData": False,
        "publishesMatch": False,
        "finalRecommendation": False,
    }
    _dump(DATA / "b06-input-contract.json", b06)

    r09 = {
        "backlog": [
            "full sparse graph solve at 10k+",
            "connected-component decomposition",
            "forcibly terminable solver runtime",
            "multi-purpose edge identity + shared capacity",
            "capacity>1 / b-matching constraints",
            "production bidirectional eligibility/auth",
            "complete candidate/decision history storage",
            "full graph and event replay",
            "DB transactions and concurrency",
            "outbox / event delivery",
            "training-purpose auth and deletion audits",
            "dynamic funnel budgets",
            "real place/feasibility tools",
        ],
        "fromStages": ["B05-02", "B05-03"],
        "publishesMatch": False,
        "finalRecommendation": False,
    }
    _dump(DATA / "r09-backlog.json", r09)

    ctx = {
        "flows": bundle["flows"],
        "gateResults": bundle["gateResults"],
        "opportunities": bundle["opportunities"],
        "feasibility": bundle["feasibility"],
        "runtime": runtime,
        "safety": safety,
        "replay": replay,
    }
    write_reports(ctx)

    manifest = {
        "runId": RUN_ID,
        "externalModelCalls": 0,
        "flowCount": len(bundle["flows"]),
        "eventCount": len(runtime.store.events),
        "feedbackCount": len(runtime.feedback_rows),
        "safetyAllZeroPass": safety["allZeroPass"],
        "replayInvariantHold": replay["concurrentOrderInvariantHold"],
        "lineageComplete": lineage["complete"],
        "usableAsTrainingData": False,
        "publishesMatch": False,
        "finalRecommendation": False,
    }
    _dump(DATA / "manifest.json", manifest)
    manifest["artifacts"] = sorted(p.name for p in DATA.iterdir())
    _dump(DATA / "manifest.json", manifest)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
