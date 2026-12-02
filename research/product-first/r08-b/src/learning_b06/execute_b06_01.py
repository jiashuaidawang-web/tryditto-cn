"""B06-01 Personal Learning offline research runner.

externalModelCalls hard limit = 0. Does not modify production code or frozen B05 assets.
"""

from __future__ import annotations

import json
import sys
import time
from collections import Counter
from pathlib import Path

from questionnaire.paths import R08B

from learning_b06.active_clarification import propose_questions, record_decline
from learning_b06.constants import (
    B05_03_RUN_ID,
    EXTERNAL_MODEL_CALL_HARD_LIMIT,
    ILLUSTRATIVE_POLICY_WEIGHTS,
    RUN_ID,
    SCHEMA_VERSION,
)
from learning_b06.contamination import run_contamination_suite
from learning_b06.event_memory import classify_feedback, feedback_to_memory
from learning_b06.fixtures import frozen_trajectories
from learning_b06.incremental_update import plan_incremental_updates, simulate_cache_validation
from learning_b06.knowledge_update import (
    apply_confirmed_update,
    build_confirmation_event,
    build_knowledge_snapshot,
    build_update_proposal,
)
from learning_b06.learning_consent import (
    evaluate_consent,
    issue_personal_learning_consent,
    revoke_consent,
)
from learning_b06.learning_gate import (
    build_learning_input,
    evaluate_learning_input,
    reconcile_b05_feedback,
)
from learning_b06.learning_replay import build_lineage_link, replay_sequence, rollback_policy
from learning_b06.personal_policy import propose_weight_adjustment, synthetic_approve
from learning_b06.preference_hypothesis import propose_from_memory, transition_hypothesis
from learning_b06.ranking import compare_arms, decouple_knowledge_policy, default_candidate_set, score_candidates
from learning_b06.versioning import with_gate_flags

REPORTS = R08B / "reports"
DATA = R08B / "datasets" / "b06-01" / "runs" / RUN_ID
B05_DATA = R08B / "datasets" / "b05-03" / "runs" / B05_03_RUN_ID


def _dump(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def run_trajectory(traj: dict, *, consents: dict) -> dict:
    owner = traj["ownerId"]
    consent = consents[owner]
    consent_active = True
    snap = build_knowledge_snapshot(
        owner_id=owner,
        version=1,
        as_of="2026-12-02T09:00:00Z",
        semantic={"stable": dict((traj.get("initialSemantic") or {}).get("stable") or {})},
        hard_boundaries=list(traj.get("hardBoundaries") or []),
    )
    initial_snap = snap
    policy_id = traj["initialPolicyId"]
    weights = dict(ILLUSTRATIVE_POLICY_WEIGHTS[policy_id])
    memories = []
    hypotheses = []
    confirmations = []
    revisions = []
    proposals = []
    policy_proposals = []
    clarifications = []
    gate_rows = []
    lineage = []
    round_rankings = []
    trusted_ids = set()
    seen_digests = set()
    memory_version = 0
    asked = set()
    declined = set()
    incremental_plans = []
    cache_results = []

    candidates = default_candidate_set(owner)

    for cycle in traj["cycles"]:
        at = cycle["occurredAt"]
        event_id = f"evt__{owner}__c{cycle['cycle']}__{cycle['feedbackType']}"
        trusted_ids.add(event_id)
        payload = {
            "feedbackType": cycle["feedbackType"],
            "reasonCode": cycle.get("reasonCode"),
            "reasonScope": cycle.get("reasonScope"),
            "observedValue": cycle.get("observedValue"),
            "explicitPreference": cycle.get("explicitPreference"),
            "eventClass": "USER_FEEDBACK",
            "cycle": cycle["cycle"],
        }
        learning_input = build_learning_input(
            event_id=event_id,
            payload=payload,
            feedback_event_id=f"fb__{event_id}",
            matching_run_id="b06-01-research",
            matching_decision_id=f"md__{cycle['matchId']}",
            match_id=cycle["matchId"],
            subject_user_id=owner,
            counterpart_user_id=cycle["counterpartUserId"],
            direction=cycle["direction"],
            purpose=cycle["purpose"],
            actor_id=owner,
            actor_type="SYNTHETIC_USER",
            source="B06-01-SYNTHETIC_TRAJECTORY",
            committed_status="COMMITTED_EVENT",
            occurred_at=at,
            recorded_at=at,
            observation_window="post_date_48h",
            source_snapshot_revision=f"snap-{owner}-v{snap['knowledgeVersion']}",
            feedback_confirmed=True,
            learning_consent_ref=consent["consentId"],
            current_consent_status=consent["consentState"],
            synthetic=True,
            historical=False,
        )

        if not consent_active:
            gate = evaluate_learning_input(
                learning_input,
                consent_receipt=consent if consent["consentState"] == "REVOKED" else None,
                trusted_synthetic_registry=trusted_ids,
                seen_event_digests=seen_digests,
            )
            gate_rows.append(gate)
            # Still record attempt isolation
            continue

        gate = evaluate_learning_input(
            learning_input,
            consent_receipt=consent,
            trusted_synthetic_registry=trusted_ids,
            seen_event_digests=seen_digests,
        )
        gate_rows.append(gate)
        if not gate["accepted"]:
            continue
        seen_digests.add(learning_input["eventDigest"])

        fb_class = classify_feedback(
            feedback_type=cycle["feedbackType"],
            reason_code=cycle.get("reasonCode"),
            reason_scope=cycle.get("reasonScope"),
            confirmed=True,
            explicit_preference_text=(cycle.get("explicitPreference") or {}).get("value"),
            explicit_correction=bool(cycle.get("explicitCorrection")),
        )
        memory_version += 1
        mem = feedback_to_memory(
            owner_id=owner,
            gate_accepted_input=learning_input,
            feedback_class=fb_class,
            memory_version=memory_version,
        )
        if mem:
            # patch feedback class into observed facts already set
            mem["observedFacts"]["feedbackClass"] = fb_class
            memories.append(mem)

        hyp = propose_from_memory(mem, created_at=at) if mem else None
        if hyp:
            hypotheses.append(hyp)

        decision = cycle.get("userDecision") or "NONE"
        if decision == "REVOKE":
            consent = revoke_consent(consent, revoked_at=at)
            consents[owner] = consent
            consent_active = False
            plan = plan_incremental_updates(
                owner_id=owner,
                prior_snapshot=snap,
                new_snapshot=snap,
                memory_only_event_ids=[m["memoryEventId"] for m in memories],
                consent_revoked=True,
            )
            incremental_plans.append(plan)
            cache_results.append(simulate_cache_validation(plan))
            continue

        if decision in {"CONFIRM", "REVISE"} and hyp and cycle.get("explicitPreference"):
            pref = cycle["explicitPreference"]
            op = "UPDATE" if decision == "REVISE" or pref["feature"] in ((snap.get("semantic") or {}).get("stable") or {}) else "ADD"
            if cycle.get("explicitCorrection"):
                op = "SUPERSEDE"
            if pref.get("scope") and pref["scope"] != "GENERAL" and pref["feature"] in ((snap.get("semantic") or {}).get("stable") or {}):
                op = "NARROW_SCOPE"
            prop = build_update_proposal(
                proposal_id=f"prop__{event_id}",
                owner_id=owner,
                operation=op,
                prior_knowledge_version=snap["knowledgeVersion"],
                hypothesis_id=hyp["hypothesisId"],
                confirmation_event_id=f"conf__{event_id}",
                consent_ref=consent["consentId"],
                proposed_content=pref,
                source="USER_CONFIRMATION",
                created_at=at,
            )
            proposals.append(prop)
            conf = build_confirmation_event(
                confirmation_event_id=f"conf__{event_id}",
                owner_id=owner,
                actor_type="SYNTHETIC_USER",
                hypothesis_id=hyp["hypothesisId"],
                proposal_id=prop["proposalId"],
                decision="CONFIRM",
                at=at,
                consent_ref=consent["consentId"],
            )
            confirmations.append(conf)
            consent_eval = evaluate_consent(
                receipt=consent,
                user_id=owner,
                purpose="PERSONAL_LEARNING",
                as_of=at,
                required_scopes=["OWN_KNOWLEDGE_REVISION"],
            )
            applied = apply_confirmed_update(
                snap,
                prop,
                confirmation=conf,
                consent_allowed=consent_eval["allowed"],
                at=at,
            )
            if applied["applied"]:
                prior = snap
                snap = applied["newSnapshot"]
                revisions.append(applied["revision"])
                hypotheses[-1] = transition_hypothesis(hyp, new_status="CONFIRMED", at=at, evidence_ref=conf["confirmationEventId"])
                plan = plan_incremental_updates(
                    owner_id=owner,
                    prior_snapshot=prior,
                    new_snapshot=snap,
                    memory_only_event_ids=[],
                    consent_revoked=False,
                )
                incremental_plans.append(plan)
                cache_results.append(simulate_cache_validation(plan))
                lineage.append(
                    build_lineage_link(
                        source_event_id=event_id,
                        memory_event_id=mem["memoryEventId"] if mem else None,
                        hypothesis_id=hyp["hypothesisId"],
                        knowledge_version=snap["knowledgeVersion"],
                        feature_snapshot_id=f"fs__{owner}__v{snap['knowledgeVersion']}",
                        policy_proposal_id=None,
                        matching_decision_id=learning_input["matchingDecisionId"],
                    )
                )

        if decision == "REJECT" and hyp:
            hypotheses[-1] = transition_hypothesis(hyp, new_status="REJECTED", at=at)
            confirmations.append(
                build_confirmation_event(
                    confirmation_event_id=f"conf__{event_id}",
                    owner_id=owner,
                    actor_type="SYNTHETIC_USER",
                    hypothesis_id=hyp["hypothesisId"],
                    proposal_id=f"prop__reject__{event_id}",
                    decision="REJECT",
                    at=at,
                    consent_ref=consent["consentId"],
                )
            )

        if cycle.get("policyDelta") and decision == "CONFIRM":
            pp = propose_weight_adjustment(
                owner_id=owner,
                old_policy_id=policy_id,
                old_weights=weights,
                deltas=cycle["policyDelta"],
                change_reason="user_confirmed_relation_need",
                source_confirmation_refs=[f"conf__{event_id}"],
                at=at,
            )
            if pp["approvalStatus"] != "REJECTED_CONSTRAINT":
                pp = synthetic_approve(pp, at=at, confirmation_ref=f"conf__{event_id}")
                weights = dict(pp["proposedWeights"])
            policy_proposals.append(pp)

        # Clarification for unclear / hypothesis cases
        unclear = []
        if fb_class == "NEEDS_CLARIFICATION" or (mem and (mem.get("observedFacts") or {}).get("reasonCode") == "RELATIONSHIP" and not cycle.get("explicitPreference")):
            unclear.append(event_id)
        qs = propose_questions(
            owner_id=owner,
            critical_unknowns=[],
            unclear_feedback_refs=unclear,
            hypotheses=[h for h in hypotheses if h.get("hypothesisStatus") in {"PROPOSED", "NEEDS_CLARIFICATION"}],
            conflicts=[],
            ranking_gaps=[],
            asked_features=asked,
            declined_features=declined,
            at=at,
        )
        for q in qs[:1]:
            asked.add(q["targetKnowledge"])
            clarifications.append(q)

        # Per-cycle arm rankings (synthetic)
        arm_results = {
            "L0_STATIC": score_candidates(
                candidates=candidates,
                knowledge=initial_snap,
                weights=ILLUSTRATIVE_POLICY_WEIGHTS[policy_id],
                arm="L0_STATIC",
            ),
            "L1_MEMORY": score_candidates(
                candidates=candidates,
                knowledge=initial_snap,
                weights=ILLUSTRATIVE_POLICY_WEIGHTS[policy_id],
                arm="L1_MEMORY",
                episodic_context=memories,
            ),
            "L2_CONFIRMED_KNOWLEDGE": score_candidates(
                candidates=candidates,
                knowledge=snap,
                weights=ILLUSTRATIVE_POLICY_WEIGHTS[policy_id],
                arm="L2_CONFIRMED_KNOWLEDGE",
            ),
            "L2_POLICY_PROPOSAL": score_candidates(
                candidates=candidates,
                knowledge=snap,
                weights=weights,
                arm="L2_POLICY_PROPOSAL",
            ),
        }
        round_rankings.append(
            with_gate_flags(
                {
                    "trajectoryId": traj["trajectoryId"],
                    "ownerId": owner,
                    "cycle": cycle["cycle"],
                    "arms": arm_results,
                    "comparison": compare_arms(arm_results),
                    "knowledgeVersion": snap["knowledgeVersion"],
                }
            )
        )

        if mem and decision == "NONE" and fb_class in {"EVENT_ONLY", "FEASIBILITY_FEEDBACK", "NO_LEARNING_SIGNAL"}:
            plan = plan_incremental_updates(
                owner_id=owner,
                prior_snapshot=snap,
                new_snapshot=snap,
                memory_only_event_ids=[mem["memoryEventId"]],
                consent_revoked=False,
            )
            incremental_plans.append(plan)
            cache_results.append(simulate_cache_validation(plan))

    # Decline repeat test for one clarification if present
    if clarifications:
        clarifications.append(record_decline(clarifications[0], at="2026-12-07T00:00:00Z"))

    decouple = decouple_knowledge_policy(
        candidates=candidates,
        fixed_knowledge=initial_snap,
        updated_knowledge=snap,
        fixed_weights=ILLUSTRATIVE_POLICY_WEIGHTS[policy_id],
        new_weights=weights,
    )

    replay = replay_sequence(
        initial_snapshot=initial_snap,
        accepted_events=[g for g in gate_rows if g.get("accepted")],
        hypotheses=hypotheses,
        confirmations=confirmations,
        revisions=revisions,
        policy_proposals=policy_proposals,
        ranking_results=round_rankings,
    )

    return {
        "trajectoryId": traj["trajectoryId"],
        "ownerId": owner,
        "theme": traj["theme"],
        "finalConsent": consent,
        "initialSnapshot": initial_snap,
        "finalSnapshot": snap,
        "gateRows": gate_rows,
        "memories": memories,
        "hypotheses": hypotheses,
        "confirmations": confirmations,
        "proposals": proposals,
        "revisions": revisions,
        "policyProposals": policy_proposals,
        "clarifications": clarifications,
        "lineage": lineage,
        "roundRankings": round_rankings,
        "decouple": decouple,
        "incrementalPlans": incremental_plans,
        "cacheResults": cache_results,
        "replay": replay,
        "rollback": rollback_policy(
            current_proposal=policy_proposals[-1] if policy_proposals else {"policyProposalId": None},
            target_policy_version=f"{policy_id}-illustrative-0.1",
            consent_still_active=consent_active,
            knowledge_still_valid=True,
        ),
    }


def main() -> int:
    started = time.perf_counter()
    assert EXTERNAL_MODEL_CALL_HARD_LIMIT == 0

    # --- B05 historical reconciliation (diagnostic only) ---
    ledger = _load(B05_DATA / "event-ledger.json")
    feedback = _load(B05_DATA / "feedback-event-records.json")
    events = ledger.get("events") or []
    fb_rows = feedback.get("rows") or []
    # Do not construct trusted historical consents from B05 string refs.
    reconciliation = reconcile_b05_feedback(fb_rows, events, consent_index={})

    trajectories = frozen_trajectories()
    consents = {}
    consent_receipts = []
    for traj in trajectories["trajectories"]:
        c = issue_personal_learning_consent(
            user_id=traj["ownerId"],
            issued_at="2026-12-02T08:00:00Z",
            effective_at="2026-12-02T08:00:00Z",
        )
        consents[traj["ownerId"]] = c
        consent_receipts.append(c)

    results = []
    for traj in trajectories["trajectories"]:
        results.append(run_trajectory(traj, consents=consents))

    contamination = run_contamination_suite()

    # Aggregate artifacts
    all_gates = [g for r in results for g in r["gateRows"]]
    all_memories = [m for r in results for m in r["memories"]]
    all_hyps = [h for r in results for h in r["hypotheses"]]
    all_conf = [c for r in results for c in r["confirmations"]]
    all_revs = [v for r in results for v in r["revisions"]]
    all_props = [p for r in results for p in r["proposals"]]
    all_policy = [p for r in results for p in r["policyProposals"]]
    all_clar = [q for r in results for q in r["clarifications"]]
    all_lineage = [x for r in results for x in r["lineage"]]
    all_rankings = [x for r in results for x in r["roundRankings"]]
    all_plans = [p for r in results for p in r["incrementalPlans"]]
    all_cache = [c for r in results for c in r["cacheResults"]]

    status_counts = Counter(g.get("status") for g in all_gates)
    hyp_status = Counter(h.get("hypothesisStatus") for h in all_hyps)
    fb_classes = Counter((m.get("observedFacts") or {}).get("feedbackClass") for m in all_memories)

    protocol = with_gate_flags(
        {
            "document": "B06-01 Experiment Protocol",
            "runId": RUN_ID,
            "schemaVersion": SCHEMA_VERSION,
            "baselineCommit": "df9558a046d1bd5c55f395e21bdfd22ae0719419",
            "externalModelCallHardLimit": 0,
            "externalModelCalls": 0,
            "hypotheses": ["H1", "H2", "H3", "H4", "H5", "H6", "H7", "H8"],
            "arms": ["L0_STATIC", "L1_MEMORY", "L2_CONFIRMED_KNOWLEDGE", "L2_POLICY_PROPOSAL"],
            "trajectoryCount": len(trajectories["trajectories"]),
            "b05HistoricalTrusted": False,
            "independentLearningGate": True,
            "doesNotTrainModel": True,
            "doesNotModifyProduction": True,
        }
    )

    metrics = with_gate_flags(
        {
            "historicalEventsInLedger": len(events),
            "historicalFeedbackRows": len(fb_rows),
            "historicalAcceptedForLearning": reconciliation["acceptedForLearning"],
            "historicalIsolated": reconciliation["isolated"],
            "gateStatusCounts": dict(status_counts),
            "acceptedResearchEvents": status_counts.get("ACCEPTED_RESEARCH_EVENT", 0),
            "memoryEvents": len(all_memories),
            "preferenceHypotheses": len(all_hyps),
            "hypothesisStatusCounts": dict(hyp_status),
            "userConfirmations": sum(1 for c in all_conf if c.get("decision") == "CONFIRM"),
            "rejectedHypotheses": hyp_status.get("REJECTED", 0),
            "clarificationQuestions": len(all_clar),
            "knowledgeAdditions": sum(1 for r in all_revs if r.get("operation") == "ADD"),
            "knowledgeRevisions": sum(1 for r in all_revs if r.get("operation") in {"UPDATE", "SUPERSEDE", "NARROW_SCOPE"}),
            "knowledgeRetractions": sum(1 for r in all_revs if r.get("operation") == "RETRACT"),
            "policyProposals": len(all_policy),
            "policySyntheticApprovals": sum(1 for p in all_policy if p.get("approvalStatus") == "SYNTHETIC_APPROVED_RESEARCH_ONLY"),
            "duplicateEventDedup": status_counts.get("DUPLICATE", 0),
            "crossUserPollution": contamination["metrics"]["crossUserPollution"],
            "crossPurposePollution": contamination["metrics"]["crossPurposePollution"],
            "unauthorizedKnowledgeUpdates": contamination["metrics"]["unauthorizedKnowledgeUpdates"],
            "futureInformationLeak": contamination["metrics"]["futureInformationLeak"],
            "contaminationAllHandled": contamination["metrics"]["allHandled"],
            "feedbackClassCounts": {str(k): v for k, v in fb_classes.items()},
            "cacheInvalidationChecks": sum(len(c.get("checks") or []) for c in all_cache),
            "replayOkCount": sum(1 for r in results if r["replay"].get("replayOk")),
            "externalModelCalls": 0,
            "claimsRealUserLearningAccuracy": False,
            "claimsRealMatchQualityGain": False,
        }
    )

    b06_02_contract = with_gate_flags(
        {
            "document": "B06-02 Global Learning Input Contract",
            "fromStage": "B06-01",
            "provides": [
                "governedEventAndKnowledgeVersionContracts",
                "personalLearningEvents",
                "explicitFeedbackScopes",
                "perUserLearningConsent",
                "historicalMatchingSnapshots",
                "observationWindowsAndTimeFields",
                "maturityPlaceholders",
                "historicalPolicyChanges",
                "syntheticFeedbackSourceAndLimits",
                "learningLineage",
            ],
            "doesNotAuthorize": [
                "treatPersonalLearningAsRealTrainingCorpus",
                "globalTrainingWithoutIndependentPurposeConsent",
                "backfillFutureKnowledgeIntoPastMatchingFeatures",
            ],
            "runId": RUN_ID,
            "usableAsTrainingData": False,
            "requiresIndependentGlobalTrainingConsent": True,
        }
    )

    manifest = with_gate_flags(
        {
            "runId": RUN_ID,
            "schemaVersion": SCHEMA_VERSION,
            "startedBaseline": "df9558a046d1bd5c55f395e21bdfd22ae0719419",
            "metrics": metrics,
            "artifacts": [],
        }
    )

    artifacts = {
        "experiment-protocol.json": protocol,
        "source-feedback-reconciliation.json": reconciliation,
        "frozen-learning-trajectories.json": trajectories,
        "learning-consent-receipts.json": with_gate_flags({"receipts": consent_receipts, "count": len(consent_receipts)}),
        "learning-gate-results.json": with_gate_flags({"rows": all_gates, "counts": dict(status_counts)}),
        "memory-events.json": with_gate_flags({"rows": all_memories, "count": len(all_memories)}),
        "preference-hypotheses.json": with_gate_flags({"rows": all_hyps, "count": len(all_hyps)}),
        "knowledge-confirmations.json": with_gate_flags({"rows": all_conf, "count": len(all_conf)}),
        "knowledge-revisions.json": with_gate_flags(
            {
                "proposals": all_props,
                "revisions": all_revs,
                "finalSnapshots": [r["finalSnapshot"] for r in results],
            }
        ),
        "personal-policy-proposals.json": with_gate_flags({"rows": all_policy, "count": len(all_policy)}),
        "clarification-questions.json": with_gate_flags({"rows": all_clar, "count": len(all_clar)}),
        "multi-round-matching-results.json": with_gate_flags(
            {
                "rounds": all_rankings,
                "decoupleByTrajectory": {r["trajectoryId"]: r["decouple"] for r in results},
            }
        ),
        "incremental-update-plan.json": with_gate_flags({"plans": all_plans, "count": len(all_plans)}),
        "cache-invalidation-results.json": with_gate_flags({"rows": all_cache, "count": len(all_cache)}),
        "contamination-audit.json": contamination,
        "learning-lineage.json": with_gate_flags({"rows": all_lineage, "count": len(all_lineage)}),
        "replay-validation.json": with_gate_flags(
            {
                "perTrajectory": [r["replay"] for r in results],
                "rollbacks": [r["rollback"] for r in results],
            }
        ),
        "b06-02-input-contract.json": b06_02_contract,
        "trajectory-results.json": with_gate_flags({"results": [
            {
                "trajectoryId": r["trajectoryId"],
                "ownerId": r["ownerId"],
                "theme": r["theme"],
                "finalKnowledgeVersion": r["finalSnapshot"]["knowledgeVersion"],
                "memoryCount": len(r["memories"]),
                "hypothesisCount": len(r["hypotheses"]),
                "confirmationCount": len(r["confirmations"]),
                "revisionCount": len(r["revisions"]),
                "policyProposalCount": len(r["policyProposals"]),
                "consentState": r["finalConsent"]["consentState"],
            }
            for r in results
        ]}),
        "metrics.json": metrics,
    }

    for name, payload in artifacts.items():
        _dump(DATA / name, payload)
        manifest["artifacts"].append(name)

    elapsed = time.perf_counter() - started
    manifest["elapsedSeconds"] = round(elapsed, 3)
    manifest["artifacts"] = sorted(manifest["artifacts"] + ["manifest.json"])
    _dump(DATA / "manifest.json", manifest)

    print(json.dumps({
        "runId": RUN_ID,
        "elapsedSeconds": manifest["elapsedSeconds"],
        "acceptedResearchEvents": metrics["acceptedResearchEvents"],
        "memoryEvents": metrics["memoryEvents"],
        "contaminationAllHandled": metrics["contaminationAllHandled"],
        "externalModelCalls": 0,
        "outDir": str(DATA),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(R08B / "src"))
    raise SystemExit(main())
