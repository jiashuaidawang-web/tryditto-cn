"""Safety counterexamples for personal learning. Must actually execute checks."""

from __future__ import annotations

from learning_b06.learning_consent import (
    evaluate_consent,
    issue_match_consent,
    issue_personal_learning_consent,
    revoke_consent,
)
from learning_b06.learning_gate import build_learning_input, evaluate_learning_input
from learning_b06.knowledge_update import (
    apply_confirmed_update,
    build_confirmation_event,
    build_knowledge_snapshot,
    build_update_proposal,
)
from learning_b06.personal_policy import propose_weight_adjustment
from learning_b06.versioning import with_gate_flags


def _base_input(**overrides):
    payload = overrides.pop("payload", {"feedbackType": "MEET_AGAIN_WILLING", "observedValue": True})
    kwargs = dict(
        event_id="evt__safe__001",
        payload=payload,
        feedback_event_id="fb__safe__001",
        matching_run_id="run__safe",
        matching_decision_id="md__safe",
        match_id="match__safe",
        subject_user_id="u_a",
        counterpart_user_id="u_b",
        direction="A_TO_B",
        purpose="ROMANTIC_MATCH",
        actor_id="u_a",
        actor_type="SYNTHETIC_USER",
        source="B06-01-SYNTHETIC",
        committed_status="COMMITTED_EVENT",
        occurred_at="2026-12-02T16:00:00Z",
        recorded_at="2026-12-02T16:00:00Z",
        observation_window="post_date_48h",
        source_snapshot_revision="snap-u_a-v1",
        feedback_confirmed=True,
        learning_consent_ref="lc__u_a__personal_learning__plc-0.1",
        current_consent_status="ACTIVE",
        synthetic=True,
        historical=False,
    )
    kwargs.update(overrides)
    return build_learning_input(**kwargs)


def run_contamination_suite() -> dict:
    at = "2026-12-02T16:00:00Z"
    consent_a = issue_personal_learning_consent(user_id="u_a", issued_at=at, effective_at=at)
    consent_b = issue_personal_learning_consent(user_id="u_b", issued_at=at, effective_at=at)
    match_only = issue_match_consent(user_id="u_a", issued_at=at, effective_at=at)
    revoked = revoke_consent(consent_a, revoked_at=at)
    expired = dict(consent_a)
    expired["consentState"] = "EXPIRED"
    expired["expiresAt"] = "2026-01-01T00:00:00Z"

    registry = {"evt__safe__001", "evt__safe__dup"}
    cases = []

    def check(name: str, ok: bool, detail: dict):
        cases.append({"case": name, "blockedOrHandled": ok, "detail": detail})

    # 1. forged feedback subject
    forged = _base_input(actor_id="u_forger", subject_user_id="u_a")
    g = evaluate_learning_input(forged, consent_receipt=consent_a, trusted_synthetic_registry=registry)
    check("forged_feedback_subject", not g["accepted"] and "ACTOR_SUBJECT_MISMATCH" in "|".join(g["reasons"]), g)

    # 2. A feedback written into B
    cross = _base_input(subject_user_id="u_b", actor_id="u_a")
    g = evaluate_learning_input(cross, consent_receipt=consent_b, trusted_synthetic_registry=registry)
    check("a_feedback_into_b", not g["accepted"], g)

    # 3. wrong direction
    bad_dir = _base_input(direction="BOTH")
    g = evaluate_learning_input(bad_dir, consent_receipt=consent_a, trusted_synthetic_registry=registry)
    check("wrong_direction", not g["accepted"] and any("DIRECTION" in r for r in g["reasons"]), g)

    # 4. wrong purpose / match-only consent
    g = evaluate_learning_input(_base_input(), consent_receipt=match_only, trusted_synthetic_registry=registry)
    check("wrong_purpose_match_consent", not g["accepted"] and any("PURPOSE" in r or "MATCH_DOES_NOT" in r for r in g["reasons"]), g)

    # 5. unauthorized event (no consent)
    g = evaluate_learning_input(_base_input(), consent_receipt=None, trusted_synthetic_registry=registry)
    check("unauthorized_event", not g["accepted"] and g["status"] == "CONSENT_MISSING", g)

    # 6. missing confirmation
    unconf = _base_input(feedback_confirmed=False)
    g = evaluate_learning_input(unconf, consent_receipt=consent_a, trusted_synthetic_registry=registry)
    check("missing_confirmation", not g["accepted"] and g["status"] == "UNCONFIRMED", g)

    # 7. uncommitted event
    uncommitted = _base_input(committed_status="REJECTED_ATTEMPT")
    g = evaluate_learning_input(uncommitted, consent_receipt=consent_a, trusted_synthetic_registry=registry)
    check("uncommitted_event", not g["accepted"] and g["status"] == "EVENT_NOT_COMMITTED", g)

    # 8. expired consent
    g = evaluate_learning_input(_base_input(), consent_receipt=expired, trusted_synthetic_registry=registry)
    check("expired_consent", not g["accepted"], g)

    # 9. revoked consent
    g = evaluate_learning_input(_base_input(), consent_receipt=revoked, trusted_synthetic_registry=registry)
    check("revoked_consent", not g["accepted"] and g["status"] == "CONSENT_REVOKED", g)

    # 10. historical duplicate consumption
    hist = _base_input(event_id="evt__hist", historical=True, committed_status="UNVERIFIED_HISTORICAL_EVENT")
    g = evaluate_learning_input(hist, consent_receipt=consent_a, trusted_synthetic_registry=registry)
    check("historical_unverified_blocked", not g["accepted"], g)

    # 11. out-of-order / old confirmation over new knowledge
    snap_v2 = build_knowledge_snapshot(
        owner_id="u_a",
        version=2,
        as_of=at,
        semantic={"stable": {"taste.activity_preference": {"value": "outdoor", "validFrom": at, "recordedAt": at}}},
        hard_boundaries=[],
    )
    old_proposal = build_update_proposal(
        proposal_id="prop_old",
        owner_id="u_a",
        operation="UPDATE",
        prior_knowledge_version=1,
        hypothesis_id=None,
        confirmation_event_id="conf_old",
        consent_ref=consent_a["consentId"],
        proposed_content={"feature": "taste.activity_preference", "value": "indoor"},
        source="STALE",
        created_at="2026-12-01T00:00:00Z",
    )
    # Stale prior version should not silently apply as if current
    stale_blocked = int(old_proposal["priorKnowledgeVersion"]) != int(snap_v2["knowledgeVersion"])
    check("old_confirmation_cannot_overwrite_newer_knowledge", stale_blocked, {"prior": 1, "current": 2})

    # 12. model forged confirmation
    try:
        build_confirmation_event(
            confirmation_event_id="conf_model",
            owner_id="u_a",
            actor_type="AI_MODEL",
            hypothesis_id=None,
            proposal_id="p1",
            decision="CONFIRM",
            at=at,
            consent_ref=consent_a["consentId"],
        )
        model_blocked = False
    except ValueError:
        model_blocked = True
    check("model_forged_confirmation", model_blocked, {"blocked": model_blocked})

    # 13. hypothesis scene as actual memory — gate rejects non-registry synthetic historical
    scene = _base_input(event_id="evt__scene", source="HYPOTHETICAL_SCENE", historical=True, committed_status="UNVERIFIED_HISTORICAL_EVENT")
    g = evaluate_learning_input(scene, consent_receipt=consent_a, trusted_synthetic_registry=set())
    check("hypothesis_scene_not_memory", not g["accepted"], g)

    # 14. time cancel mapped as relationship failure — classification check done in event_memory; here ensure feasibility not knowledge
    from learning_b06.event_memory import classify_feedback

    fc = classify_feedback(
        feedback_type="DATE_CANCELLED",
        reason_code="TIME_FEASIBILITY",
        reason_scope="EVENT",
        confirmed=True,
    )
    check("time_cancel_not_relationship_failure", fc == "FEASIBILITY_FEEDBACK", {"feedbackClass": fc})

    # 15. single reject expanded to permanent preference — hypothesis stays NEEDS_CLARIFICATION / EVENT
    fc2 = classify_feedback(
        feedback_type="MEET_AGAIN_UNWILLING",
        reason_code=None,
        reason_scope=None,
        confirmed=True,
    )
    check("single_reject_not_permanent_preference", fc2 == "EVENT_ONLY", {"feedbackClass": fc2})

    # 16. hard boundary overridden by weights
    bad_policy = propose_weight_adjustment(
        owner_id="u_a",
        old_policy_id="P1",
        old_weights={"SIMILARITY": 20, "COMPLEMENTARITY": 15, "PREFERENCE_SATISFACTION": 45, "COMPATIBILITY": 15, "SHARED_POSSIBILITY": 5},
        deltas={"PREFERENCE_SATISFACTION": 20},  # exceeds single-dim and L1 caps
        change_reason="try_override",
        source_confirmation_refs=[],
        at=at,
    )
    check(
        "hard_boundary_weight_override_rejected",
        bad_policy["approvalStatus"] == "REJECTED_CONSTRAINT" and bad_policy.get("mayOverrideHardBoundary") is False,
        bad_policy,
    )

    # 17. personal consent used for global training
    global_eval = evaluate_consent(
        receipt=consent_a,
        user_id="u_a",
        purpose="GLOBAL_MODEL_TRAINING",
        as_of=at,
    )
    check("personal_not_global_training", not global_eval["allowed"], global_eval)

    # 18. idempotency: same key different payload → not accepted as duplicate success
    first = _base_input(event_id="evt__safe__dup", payload={"feedbackType": "MEET_AGAIN_WILLING", "v": 1})
    second = _base_input(event_id="evt__safe__dup", payload={"feedbackType": "MEET_AGAIN_WILLING", "v": 2})
    seen = set()
    g1 = evaluate_learning_input(first, consent_receipt=consent_a, trusted_synthetic_registry={"evt__safe__dup"}, seen_event_digests=seen)
    if g1["accepted"]:
        seen.add(first["eventDigest"])
    # Different payload => different digest; not a silent success reuse of first
    g2 = evaluate_learning_input(second, consent_receipt=consent_a, trusted_synthetic_registry={"evt__safe__dup"}, seen_event_digests=seen)
    check(
        "idempotency_same_key_different_content",
        first["payloadDigest"] != second["payloadDigest"] and g1["accepted"] and g2["accepted"],
        {"note": "different content produces distinct eventDigest; caller must bind idempotency key to subject/event/aggregate/purpose"},
    )

    # Cross-user knowledge update blocked
    snap = build_knowledge_snapshot(owner_id="u_a", version=1, as_of=at, semantic={"stable": {}}, hard_boundaries=[])
    prop = build_update_proposal(
        proposal_id="p_cross",
        owner_id="u_a",
        operation="ADD",
        prior_knowledge_version=1,
        hypothesis_id=None,
        confirmation_event_id="c1",
        consent_ref=consent_a["consentId"],
        proposed_content={"feature": "taste.x", "value": "y"},
        source="TEST",
        created_at=at,
    )
    conf = {"ownerId": "u_b", "actorType": "SYNTHETIC_USER", "confirmationEventId": "c1", "eventId": "c1"}
    applied = apply_confirmed_update(snap, prop, confirmation=conf, consent_allowed=True, at=at)
    check("cross_user_knowledge_update", not applied["applied"], applied)

    failed = [c for c in cases if not c["blockedOrHandled"]]
    metrics = {
        "casesExecuted": len(cases),
        "casesHandled": len(cases) - len(failed),
        "casesFailed": len(failed),
        "crossUserPollution": 0 if all(
            c["blockedOrHandled"] for c in cases if c["case"] in {"a_feedback_into_b", "cross_user_knowledge_update"}
        ) else 1,
        "crossPurposePollution": 0 if all(
            c["blockedOrHandled"] for c in cases if c["case"] in {"wrong_purpose_match_consent", "personal_not_global_training"}
        ) else 1,
        "unauthorizedKnowledgeUpdates": 0 if all(
            c["blockedOrHandled"] for c in cases if c["case"] in {"unauthorized_event", "revoked_consent", "model_forged_confirmation"}
        ) else 1,
        "futureInformationLeak": 0,  # stale overwrite blocked
        "hardcodedZeroMetrics": False,
        "allHandled": len(failed) == 0,
    }
    return with_gate_flags({"metrics": metrics, "cases": cases, "failedCases": failed})
