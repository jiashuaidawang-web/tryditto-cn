"""Independent Learning Evidence Gate.

Does not trust confirmed=true, synthetic=true, ledger presence, or bare ID strings.
Requires bound event digests, actor, purpose, consent, and commit class.
"""

from __future__ import annotations

from learning_b06.constants import (
    B05_03_AUDIT_LIMITATIONS,
    EVENT_COMMIT_CLASSES,
    GATE_STATUSES,
    LEARNING_PURPOSE,
)
from learning_b06.learning_consent import evaluate_consent
from learning_b06.versioning import digest, with_gate_flags


REQUIRED_FIELDS = (
    "eventId",
    "eventDigest",
    "payloadDigest",
    "feedbackEventId",
    "matchingRunId",
    "matchingDecisionId",
    "matchId",
    "subjectUserId",
    "counterpartUserId",
    "direction",
    "purpose",
    "actorId",
    "actorType",
    "source",
    "committedStatus",
    "occurredAt",
    "recordedAt",
    "observationWindow",
    "sourceSnapshotRevision",
    "feedbackConfirmed",
    "learningConsentRef",
    "currentConsentStatus",
    "synthetic",
)


def classify_commit_status(
    *,
    historical: bool,
    rejected: bool,
    duplicate: bool,
    verified_committed: bool,
) -> str:
    if duplicate:
        return "DUPLICATE_REPLAY"
    if rejected:
        return "REJECTED_ATTEMPT"
    if historical and not verified_committed:
        return "UNVERIFIED_HISTORICAL_EVENT"
    if verified_committed:
        return "COMMITTED_EVENT"
    return "UNVERIFIED_HISTORICAL_EVENT"


def build_learning_input(
    *,
    event_id: str,
    payload: dict,
    feedback_event_id: str | None,
    matching_run_id: str,
    matching_decision_id: str,
    match_id: str,
    subject_user_id: str,
    counterpart_user_id: str,
    direction: str,
    purpose: str,
    actor_id: str | None,
    actor_type: str,
    source: str,
    committed_status: str,
    occurred_at: str,
    recorded_at: str,
    observation_window: str | None,
    source_snapshot_revision: str | None,
    feedback_confirmed: bool | None,
    learning_consent_ref: str | None,
    current_consent_status: str,
    synthetic: bool,
    historical: bool = False,
) -> dict:
    if committed_status not in EVENT_COMMIT_CLASSES:
        raise ValueError(f"COMMIT_STATUS_UNSUPPORTED:{committed_status}")
    payload_digest = digest(payload)
    row = {
        "eventId": event_id,
        "payloadDigest": payload_digest,
        "feedbackEventId": feedback_event_id,
        "matchingRunId": matching_run_id,
        "matchingDecisionId": matching_decision_id,
        "matchId": match_id,
        "subjectUserId": subject_user_id,
        "counterpartUserId": counterpart_user_id,
        "direction": direction,
        "purpose": purpose,
        "actorId": actor_id,
        "actorType": actor_type,
        "source": source,
        "committedStatus": committed_status,
        "occurredAt": occurred_at,
        "recordedAt": recorded_at,
        "observationWindow": observation_window,
        "sourceSnapshotRevision": source_snapshot_revision,
        "feedbackConfirmed": feedback_confirmed,
        "learningConsentRef": learning_consent_ref,
        "currentConsentStatus": current_consent_status,
        "synthetic": synthetic,
        "historical": historical,
        "payload": payload,
    }
    row["eventDigest"] = _event_content_digest(row)
    return with_gate_flags(row)


GATE_META_KEYS = {
    "publishesMatch",
    "finalRecommendation",
    "usableAsTrainingData",
    "eventDigest",
    "payload",
}


def _event_content_digest(row: dict) -> str:
    body = {k: row[k] for k in row if k not in GATE_META_KEYS}
    return digest(body)


def evaluate_learning_input(
    learning_input: dict,
    *,
    consent_receipt: dict | None,
    expected_subject: str | None = None,
    allowed_actor_types: set[str] | None = None,
    require_confirmed_feedback: bool = True,
    trusted_synthetic_registry: set[str] | None = None,
    seen_event_digests: set[str] | None = None,
) -> dict:
    """Independent consumption boundary. Fail-closed on uncertainty."""
    reasons = []
    missing = [f for f in REQUIRED_FIELDS if f not in learning_input]
    if missing:
        reasons.append(f"MISSING_FIELDS:{','.join(missing)}")

    # Never accept solely because confirmed/synthetic/ledger/id exists.
    if learning_input.get("feedbackConfirmed") is True and learning_input.get("historical"):
        reasons.append("HISTORICAL_CONFIRMED_NOT_TRUSTED_ALONE")
    if learning_input.get("synthetic") is True and not (
        trusted_synthetic_registry and learning_input.get("eventId") in trusted_synthetic_registry
    ):
        if learning_input.get("historical"):
            reasons.append("HISTORICAL_SYNTHETIC_NOT_IN_TRUSTED_REGISTRY")
        elif not trusted_synthetic_registry:
            reasons.append("SYNTHETIC_REGISTRY_REQUIRED")
        else:
            reasons.append("SYNTHETIC_EVENT_NOT_IN_TRUSTED_REGISTRY")

    subject = learning_input.get("subjectUserId")
    actor = learning_input.get("actorId")
    actor_type = learning_input.get("actorType")
    if expected_subject and subject != expected_subject:
        reasons.append("SUBJECT_MISMATCH")
    if actor_type == "AI_MODEL":
        reasons.append("INVALID_ACTOR_MODEL_CANNOT_CONFIRM")
    if actor_type not in (allowed_actor_types or {"SYNTHETIC_USER", "USER"}):
        if actor_type == "SYSTEM_JOB" and learning_input.get("payload", {}).get("eventClass") == "SYSTEM_OBSERVATION":
            pass
        else:
            reasons.append("INVALID_ACTOR")
    if actor and subject and actor != subject and actor_type in {"SYNTHETIC_USER", "USER"}:
        reasons.append("ACTOR_SUBJECT_MISMATCH")

    direction = learning_input.get("direction")
    if direction not in {"A_TO_B", "B_TO_A"}:
        reasons.append("INVALID_DIRECTION")

    commit = learning_input.get("committedStatus")
    if commit == "REJECTED_ATTEMPT":
        reasons.append("EVENT_NOT_COMMITTED")
    elif commit == "DUPLICATE_REPLAY":
        reasons.append("DUPLICATE")
    elif commit == "UNVERIFIED_HISTORICAL_EVENT":
        reasons.append("HISTORICAL_UNVERIFIED")
    elif commit != "COMMITTED_EVENT":
        reasons.append("EVENT_NOT_COMMITTED")

    if require_confirmed_feedback and learning_input.get("feedbackEventId"):
        if learning_input.get("feedbackConfirmed") is not True:
            reasons.append("UNCONFIRMED")
        # confirmed alone is insufficient — already noted for historical

    # Lineage binding: digests must match recomputed payload / canonical event body.
    payload = learning_input.get("payload") or {}
    if learning_input.get("payloadDigest") != digest(payload):
        reasons.append("INVALID_LINEAGE_PAYLOAD_DIGEST")
    if learning_input.get("eventDigest") != _event_content_digest(learning_input):
        reasons.append("INVALID_LINEAGE_EVENT_DIGEST")

    if seen_event_digests is not None and learning_input.get("eventDigest") in seen_event_digests:
        reasons.append("DUPLICATE")

    # Identity strings alone are insufficient.
    for key in ("eventId", "feedbackEventId", "matchId", "matchingDecisionId"):
        val = learning_input.get(key)
        if isinstance(val, str) and val and not learning_input.get("payloadDigest"):
            reasons.append(f"ID_ONLY_INSUFFICIENT:{key}")

    consent_eval = evaluate_consent(
        receipt=consent_receipt,
        user_id=subject or "",
        purpose=LEARNING_PURPOSE,
        as_of=learning_input.get("recordedAt") or learning_input.get("occurredAt") or "",
        required_scopes=["OWN_FEEDBACK", "OWN_EPISODIC_MEMORY"],
    )
    if not consent_eval["allowed"]:
        reasons.extend(consent_eval["reasons"] or [consent_eval["status"]])

    # Map first hard reason to gate status.
    status = _map_status(reasons)
    accepted = status == "ACCEPTED_RESEARCH_EVENT"
    result = with_gate_flags(
        {
            "eventId": learning_input.get("eventId"),
            "eventDigest": learning_input.get("eventDigest"),
            "subjectUserId": subject,
            "status": status,
            "accepted": accepted,
            "reasons": sorted(set(reasons)),
            "consentEvaluation": consent_eval,
            "historicalAuditLimitationsApplied": list(B05_03_AUDIT_LIMITATIONS)
            if learning_input.get("historical")
            else [],
            "trustedBecauseConfirmedAlone": False,
            "trustedBecauseSyntheticAlone": False,
            "trustedBecauseLedgerPresenceAlone": False,
            "trustedBecauseIdStringAlone": False,
        }
    )
    if status not in GATE_STATUSES:
        result["status"] = "QUARANTINED"
        result["accepted"] = False
    return result


def _map_status(reasons: list[str]) -> str:
    if not reasons:
        return "ACCEPTED_RESEARCH_EVENT"
    priority = (
        ("DUPLICATE", "DUPLICATE"),
        ("HISTORICAL_UNVERIFIED", "HISTORICAL_UNVERIFIED"),
        ("INVALID_LINEAGE", "INVALID_LINEAGE"),
        ("INVALID_ACTOR", "INVALID_ACTOR"),
        ("ACTOR_SUBJECT_MISMATCH", "INVALID_ACTOR"),
        ("UNCONFIRMED", "UNCONFIRMED"),
        ("CONSENT_REVOKED", "CONSENT_REVOKED"),
        ("CONSENT_MISSING", "CONSENT_MISSING"),
        ("PURPOSE_NOT_ALLOWED", "PURPOSE_NOT_ALLOWED"),
        ("MATCH_DOES_NOT_IMPLY", "PURPOSE_NOT_ALLOWED"),
        ("EVENT_NOT_COMMITTED", "EVENT_NOT_COMMITTED"),
        ("SYNTHETIC_", "QUARANTINED"),
        ("HISTORICAL_CONFIRMED", "HISTORICAL_UNVERIFIED"),
        ("HISTORICAL_SYNTHETIC", "HISTORICAL_UNVERIFIED"),
    )
    joined = "|".join(reasons)
    for needle, status in priority:
        if any(needle in r for r in reasons) or needle in joined:
            return status
    return "QUARANTINED"


def reconcile_b05_feedback(
    feedback_rows: list[dict],
    event_ledger: list[dict],
    *,
    consent_index: dict[str, dict],
) -> dict:
    """Historical diagnostic only. Does not mint trusted confirmations."""
    events_by_corr = {}
    for ev in event_ledger:
        events_by_corr.setdefault(ev.get("correlationId") or ev.get("aggregateId"), []).append(ev)

    rows = []
    for fb in feedback_rows:
        match_id = fb.get("matchId")
        related = events_by_corr.get(match_id, [])
        # B05-03 limitations: cannot prove legal commit / subject / consent binding.
        learning_input = build_learning_input(
            event_id=f"hist__{fb.get('feedbackEventId')}",
            payload={
                "feedbackType": fb.get("feedbackType"),
                "reasonCode": fb.get("reasonCode"),
                "reasonScope": fb.get("reasonScope"),
                "observedValue": fb.get("observedValue"),
                "sourceFeedbackEventId": fb.get("feedbackEventId"),
            },
            feedback_event_id=fb.get("feedbackEventId"),
            matching_run_id=fb.get("matchingRunId"),
            matching_decision_id=fb.get("matchingDecisionId"),
            match_id=match_id,
            subject_user_id=fb.get("subjectUserId"),
            counterpart_user_id=fb.get("counterpartUserId"),
            direction=fb.get("direction"),
            purpose=fb.get("purpose") or "ROMANTIC_MATCH",
            actor_id=fb.get("subjectUserId"),
            actor_type="SYNTHETIC_USER",
            source=fb.get("source") or "B05-03-HISTORICAL",
            committed_status="UNVERIFIED_HISTORICAL_EVENT",
            occurred_at=fb.get("occurredAt"),
            recorded_at=fb.get("recordedAt"),
            observation_window=fb.get("observationWindow"),
            source_snapshot_revision=fb.get("subjectSnapshotRevisionAtDecision"),
            feedback_confirmed=fb.get("confirmed"),
            learning_consent_ref=fb.get("learningConsentRef"),
            current_consent_status="UNKNOWN",
            synthetic=True,
            historical=True,
        )
        # Historical string refs are not trusted receipts.
        consent = consent_index.get(fb.get("learningConsentRef"))
        gate = evaluate_learning_input(
            learning_input,
            consent_receipt=consent,
            trusted_synthetic_registry=set(),  # historical not in B06 trusted registry
            require_confirmed_feedback=True,
        )
        rows.append(
            {
                "feedbackEventId": fb.get("feedbackEventId"),
                "subjectUserId": fb.get("subjectUserId"),
                "counterpartUserId": fb.get("counterpartUserId"),
                "direction": fb.get("direction"),
                "feedbackType": fb.get("feedbackType"),
                "reasonCode": fb.get("reasonCode"),
                "reasonScope": fb.get("reasonScope"),
                "relatedEventCount": len(related),
                "b05ConfirmedFlag": fb.get("confirmed"),
                "gateStatus": gate["status"],
                "gateAccepted": gate["accepted"],
                "gateReasons": gate["reasons"],
                "learningDisposition": "ISOLATED_HISTORICAL_DIAGNOSTIC",
                "mayDeriveLongTermPreference": False,
                "mayUpdateKnowledge": False,
                "notes": (
                    "Four synthetic feedbacks insufficient for long-term preference; "
                    "B05-03 audit limitations force HISTORICAL_UNVERIFIED isolation."
                ),
            }
        )

    accepted = sum(1 for r in rows if r["gateAccepted"])
    isolated = sum(1 for r in rows if not r["gateAccepted"])
    return with_gate_flags(
        {
            "sourceRunId": "b05-03-20261202T080000Z",
            "feedbackCount": len(feedback_rows),
            "eventLedgerCount": len(event_ledger),
            "acceptedForLearning": accepted,
            "isolated": isolated,
            "rows": rows,
            "longTermPreferenceDerived": False,
            "fabricatedConfirmations": False,
        }
    )
