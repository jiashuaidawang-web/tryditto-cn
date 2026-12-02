"""Independent Training Evidence Gate for B06-02.

Does not trust confirmed=true, synthetic=true, usableAsTrainingData,
historical PASS, bare event IDs, or caller consentAllowed alone.
Trusted registry must bind eventId to frozen content digest.
"""

from __future__ import annotations

from learning_b06.b06_02_constants import B06_01_AUDIT_LIMITATIONS, TRAINING_PURPOSE
from learning_b06.training_consent import both_users_training_allowed
from learning_b06.trusted_registry import TrustedSourceRegistry
from learning_b06.versioning import digest, with_gate_flags


REQUIRED = (
    "sourceEventId",
    "sourceKind",
    "matchingRunId",
    "matchingDecisionId",
    "candidateSetId",
    "subjectUserId",
    "counterpartUserId",
    "direction",
    "purpose",
    "featureSnapshotId",
    "featureSnapshotDigest",
    "decisionAt",
    "featureAsOf",
    "featureAvailableAt",
    "committedStatus",
    "exposureStatus",
    "trainingConsentRefSubject",
    "synthetic",
)


def evaluate_training_evidence(
    record: dict,
    *,
    registry: TrustedSourceRegistry,
    subject_consent: dict | None,
    counterpart_consent: dict | None,
    decisions: dict[str, dict],
    candidate_sets: dict[str, dict],
    as_of_build: str,
    uses_counterpart_personal_data: bool = True,
) -> dict:
    reasons = []
    missing = [k for k in REQUIRED if k not in record]
    if missing:
        reasons.append(f"MISSING_FIELDS:{','.join(missing)}")

    # Never trust these alone
    if record.get("confirmed") is True:
        reasons.append("CONFIRMED_FLAG_INSUFFICIENT_ALONE")
    # Note: confirmed alone is insufficient but not an automatic reject if other checks pass;
    # we only reject if THAT is the only trust path. Tracked as reason when historical.

    if record.get("usableAsTrainingData") is True:
        reasons.append("USABLE_AS_TRAINING_CLAIM_REJECTED_THIS_ROUND")

    if record.get("callerConsentAllowed") is True and subject_consent is None:
        reasons.append("CALLER_CONSENT_ALLOWED_INSUFFICIENT")

    # Trusted registry: ID + content
    payload = record.get("frozenPayload") or {}
    verify = registry.verify(event_id=record.get("sourceEventId") or "", payload=payload)
    if not verify["ok"]:
        reasons.append(verify["status"])

    if record.get("committedStatus") != "COMMITTED_EVENT":
        reasons.append("EVENT_NOT_COMMITTED")

    md_id = record.get("matchingDecisionId")
    if md_id not in decisions:
        reasons.append("MATCHING_DECISION_MISSING")
    else:
        decision = decisions[md_id]
        if {decision.get("ownerId"), decision.get("candidateId")} != {
            record.get("subjectUserId"),
            record.get("counterpartUserId"),
        } and {decision.get("subjectUserId"), decision.get("counterpartUserId")} != {
            record.get("subjectUserId"),
            record.get("counterpartUserId"),
        }:
            # tolerate owner/candidate naming
            owners = {
                decision.get("ownerId"),
                decision.get("candidateId"),
                decision.get("subjectUserId"),
                decision.get("counterpartUserId"),
            }
            owners.discard(None)
            if record.get("subjectUserId") not in owners or record.get("counterpartUserId") not in owners:
                reasons.append("PAIR_IDENTITY_MISMATCH")

    cs_id = record.get("candidateSetId")
    if cs_id not in candidate_sets:
        reasons.append("CANDIDATE_SET_MISSING")
    else:
        members = set(candidate_sets[cs_id].get("memberPairIds") or [])
        pair = record.get("pairId") or (
            f"{record.get('subjectUserId')}__{record.get('counterpartUserId')}__"
            f"{record.get('purpose') or 'ROMANTIC_MATCH'}"
        )
        if pair not in members:
            reasons.append("CANDIDATE_NOT_IN_SET")

    if record.get("direction") not in {"A_TO_B", "B_TO_A"}:
        reasons.append("INVALID_DIRECTION")

    # Point-in-time: feature available before decision
    feature_available = record.get("featureAvailableAt")
    decision_at = record.get("decisionAt")
    if feature_available and decision_at and feature_available > decision_at:
        reasons.append("FUTURE_FEATURE_AVAILABLE_AT")
    feature_as_of = record.get("featureAsOf")
    if feature_as_of and decision_at and feature_as_of > decision_at:
        reasons.append("FUTURE_FEATURE_AS_OF")

    # Training consent at consumption time
    consent = both_users_training_allowed(
        subject_receipt=subject_consent,
        counterpart_receipt=counterpart_consent,
        subject_user_id=record.get("subjectUserId") or "",
        counterpart_user_id=record.get("counterpartUserId") or "",
        as_of=as_of_build,
        counterpart_scopes_needed=uses_counterpart_personal_data,
    )
    if not consent["allowed"]:
        reasons.extend(consent["reasons"])

    # Same ID different content already caught by registry.verify
    # Historical assets without registry entry remain quarantined
    if record.get("historicalSource"):
        reasons.append("HISTORICAL_ASSET_NOT_INDEPENDENTLY_VERIFIED")

    # Strip "CONFIRMED_FLAG_INSUFFICIENT_ALONE" as soft advisory if other hard fails absent
    hard = [r for r in reasons if r != "CONFIRMED_FLAG_INSUFFICIENT_ALONE"]
    # confirmed alone advisory shouldn't block if everything else passes
    accepted = len(hard) == 0
    status = "ACCEPTED_RESEARCH_TRAINING_EVIDENCE" if accepted else _map(hard)

    return with_gate_flags(
        {
            "sourceEventId": record.get("sourceEventId"),
            "status": status,
            "accepted": accepted,
            "reasons": sorted(set(reasons)),
            "registryVerification": verify,
            "consentEvaluation": consent,
            "trustedBecauseConfirmedAlone": False,
            "trustedBecauseSyntheticAlone": False,
            "trustedBecauseUsableFlagAlone": False,
            "trustedBecauseBareEventIdAlone": False,
            "trustedBecauseCallerConsentAllowedAlone": False,
            "b06_01_limitations_not_relied_upon": list(B06_01_AUDIT_LIMITATIONS),
            "researchDatasetEligible": accepted,
            "usableAsTrainingData": False,
        }
    )


def _map(reasons: list[str]) -> str:
    priority = (
        ("CONTENT_DIGEST_MISMATCH", "ID_CONTENT_CONFLICT"),
        ("NOT_IN_TRUSTED_REGISTRY", "NOT_IN_TRUSTED_REGISTRY"),
        ("EVENT_NOT_COMMITTED", "EVENT_NOT_COMMITTED"),
        ("MATCHING_DECISION_MISSING", "INVALID_LINEAGE"),
        ("PAIR_IDENTITY", "INVALID_ACTOR"),
        ("INVALID_DIRECTION", "INVALID_DIRECTION"),
        ("FUTURE_FEATURE", "FUTURE_KNOWLEDGE_LEAK"),
        ("CONSENT_REVOKED", "CONSENT_REVOKED"),
        ("PURPOSE_NOT_ALLOWED", "PURPOSE_NOT_ALLOWED"),
        ("CONSENT_MISSING", "CONSENT_MISSING"),
        ("COUNTERPART_TRAINING", "COUNTERPART_CONSENT_MISSING"),
        ("HISTORICAL_ASSET", "HISTORICAL_UNVERIFIED"),
        ("USABLE_AS_TRAINING", "QUARANTINED"),
        ("CANDIDATE_", "INVALID_LINEAGE"),
    )
    for needle, status in priority:
        if any(needle in r for r in reasons):
            return status
    return "QUARANTINED"


def reconcile_historical_assets(
    *,
    b05_feedback_count: int,
    b05_event_count: int,
    b06_accepted_events: int,
    b06_memories: int,
    b06_hypotheses: int,
    b06_confirmations: int,
) -> dict:
    """All historical B05/B06-01 learning assets stay isolated from real training."""
    return with_gate_flags(
        {
            "b05_03": {
                "events": b05_event_count,
                "feedback": b05_feedback_count,
                "acceptedForGlobalTraining": 0,
                "isolated": b05_feedback_count + b05_event_count,
                "reason": "B05_03_AUDIT_LIMITATIONS_AND_NO_GLOBAL_TRAINING_CONSENT",
            },
            "b06_01": {
                "acceptedLearningEvents": b06_accepted_events,
                "memories": b06_memories,
                "hypotheses": b06_hypotheses,
                "confirmations": b06_confirmations,
                "acceptedForGlobalTraining": 0,
                "isolated": b06_accepted_events + b06_memories + b06_hypotheses + b06_confirmations,
                "reason": "SYNTHETIC_PERSONAL_LEARNING_NOT_GLOBAL_TRAINING_AUTHORIZED",
            },
            "fabricatedHistoricalRealUserConsent": False,
            "rewroteHistoricalRuns": False,
        }
    )
