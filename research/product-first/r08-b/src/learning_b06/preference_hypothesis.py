"""Preference hypotheses: candidate only until user confirmation.

A single match failure must not mint confirmed long-term preference.
MEET_AGAIN_UNWILLING without specific reason stays event-scoped.
"""

from __future__ import annotations

from learning_b06.constants import HYPOTHESIS_STATUSES
from learning_b06.versioning import digest, with_gate_flags


def build_hypothesis(
    *,
    hypothesis_id: str,
    owner_id: str,
    source_memory_event_refs: list[str],
    source_evidence_refs: list[str],
    target_knowledge_type: str,
    target_feature: str,
    proposed_preference: dict,
    polarity: str,
    scope: str,
    supporting_observations: list[str],
    counter_observations: list[str],
    alternative_explanations: list[str],
    confirmation_required: bool,
    hypothesis_status: str,
    created_at: str,
    expires_at: str | None,
    version: int,
) -> dict:
    if hypothesis_status not in HYPOTHESIS_STATUSES:
        raise ValueError(f"HYPOTHESIS_STATUS_UNSUPPORTED:{hypothesis_status}")
    if hypothesis_status == "CONFIRMED" and confirmation_required and not source_evidence_refs:
        raise ValueError("CONFIRMED_REQUIRES_EVIDENCE")
    body = {
        "hypothesisId": hypothesis_id,
        "ownerId": owner_id,
        "sourceMemoryEventRefs": list(source_memory_event_refs),
        "sourceEvidenceRefs": list(source_evidence_refs),
        "targetKnowledgeType": target_knowledge_type,
        "targetFeature": target_feature,
        "proposedPreference": proposed_preference,
        "polarity": polarity,
        "scope": scope,
        "supportingObservations": list(supporting_observations),
        "counterObservations": list(counter_observations),
        "alternativeExplanations": list(alternative_explanations),
        "confirmationRequired": confirmation_required,
        "hypothesisStatus": hypothesis_status,
        "createdAt": created_at,
        "expiresAt": expires_at,
        "version": version,
        "layer": "PREFERENCE_HYPOTHESIS",
        "isTrustedKnowledge": hypothesis_status == "CONFIRMED",
    }
    row = with_gate_flags(body)
    row["sourceDigest"] = digest({k: row[k] for k in row if k != "sourceDigest"})
    return row


def propose_from_memory(memory_event: dict, *, created_at: str, version: int = 1) -> dict | None:
    facts = memory_event.get("observedFacts") or {}
    feedback_class = facts.get("feedbackClass")
    if feedback_class not in {
        "PREFERENCE_HYPOTHESIS",
        "EXPLICIT_CONFIRMED_PREFERENCE",
        "EXPLICIT_KNOWLEDGE_CORRECTION",
        "NEEDS_CLARIFICATION",
    }:
        return None

    reason = facts.get("reasonCode")
    explicit = facts.get("explicitPreference")
    feedback_type = facts.get("feedbackType")

    # No specific reason → do not invent preference feature.
    if feedback_type == "MEET_AGAIN_UNWILLING" and not reason and not explicit:
        return None
    if feedback_class == "EVENT_ONLY":
        return None

    if explicit:
        feature = explicit.get("feature") or "declared_preference"
        proposed = explicit
        polarity = explicit.get("polarity") or "POSITIVE"
        scope = explicit.get("scope") or "GENERAL"
        status = "PROPOSED"
        if feedback_class == "EXPLICIT_CONFIRMED_PREFERENCE":
            status = "PROPOSED"  # still needs KnowledgeUpdateProposal path
        alts = []
    elif reason == "RELATIONSHIP" and facts.get("reasonScope") == "EVENT":
        feature = "relationship_outcome_signal"
        proposed = {
            "kind": "EVENT_SCOPED_RELATIONSHIP_SIGNAL",
            "feedbackType": feedback_type,
            "reasonCode": reason,
            "notLongTermPreference": True,
        }
        polarity = "NEGATIVE" if "UNWILLING" in (feedback_type or "") else "POSITIVE"
        scope = "EVENT"
        status = "NEEDS_CLARIFICATION"
        alts = [
            "counterpart_specific",
            "temporary_state",
            "communication_mismatch",
            "activity_context_only",
        ]
    else:
        feature = f"signal:{reason or feedback_type or 'unknown'}"
        proposed = {"kind": "UNSTRUCTURED_SIGNAL", "reasonCode": reason, "feedbackType": feedback_type}
        polarity = "UNKNOWN"
        scope = facts.get("reasonScope") or "EVENT"
        status = "NEEDS_CLARIFICATION"
        alts = ["insufficient_reason_detail"]

    return build_hypothesis(
        hypothesis_id=f"hyp__{memory_event['memoryEventId']}__v{version}",
        owner_id=memory_event["ownerId"],
        source_memory_event_refs=[memory_event["memoryEventId"]],
        source_evidence_refs=list(memory_event.get("sourceEventRefs") or []),
        target_knowledge_type="Taste" if scope != "EVENT" else "Memory",
        target_feature=feature,
        proposed_preference=proposed,
        polarity=polarity,
        scope=scope,
        supporting_observations=[memory_event["memoryEventId"]],
        counter_observations=[],
        alternative_explanations=alts,
        confirmation_required=True,
        hypothesis_status=status,
        created_at=created_at,
        expires_at=None,
        version=version,
    )


def transition_hypothesis(hypothesis: dict, *, new_status: str, at: str, evidence_ref: str | None = None) -> dict:
    if new_status not in HYPOTHESIS_STATUSES:
        raise ValueError(f"HYPOTHESIS_STATUS_UNSUPPORTED:{new_status}")
    out = dict(hypothesis)
    out["hypothesisStatus"] = new_status
    out["isTrustedKnowledge"] = new_status == "CONFIRMED"
    out["transitionedAt"] = at
    if evidence_ref:
        refs = list(out.get("sourceEvidenceRefs") or [])
        refs.append(evidence_ref)
        out["sourceEvidenceRefs"] = refs
    out["version"] = int(out.get("version") or 1) + 1
    out["sourceDigest"] = digest({k: out[k] for k in out if k != "sourceDigest"})
    return with_gate_flags(out)
