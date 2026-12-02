"""Episodic memory contract and feedback classification.

Episodic memory stores verified personal events.
It does not upgrade counterpart long-term persona.
Historical memory ≠ current intent.
"""

from __future__ import annotations

from learning_b06.constants import FEEDBACK_CLASSES
from learning_b06.versioning import digest, with_gate_flags


def classify_feedback(
    *,
    feedback_type: str,
    reason_code: str | None,
    reason_scope: str | None,
    confirmed: bool,
    explicit_preference_text: str | None = None,
    explicit_correction: bool = False,
    blocked: bool = False,
) -> str:
    if blocked:
        return "BLOCKED"
    if explicit_correction and confirmed:
        return "EXPLICIT_KNOWLEDGE_CORRECTION"
    if explicit_preference_text and confirmed:
        return "EXPLICIT_CONFIRMED_PREFERENCE"

    ft = feedback_type or ""
    if ft in {"NO_EXPOSURE", "NO_REPLY", "TIMEOUT"}:
        return "NO_LEARNING_SIGNAL"
    if ft in {"DATE_CANCELLED", "TIME_CONFLICT"} or reason_code in {
        "TIME_FEASIBILITY",
        "EXTERNAL",
        "USER_STATE",
    }:
        if reason_scope == "EVENT" or reason_code in {"TIME_FEASIBILITY", "EXTERNAL"}:
            return "FEASIBILITY_FEEDBACK"
        return "EVENT_ONLY"
    if ft in {"MUTUAL_ACCEPT", "ONE_SIDED_ACCEPT", "DATE_COMPLETED", "MATCH_EXPOSED"}:
        return "EVENT_ONLY"
    if ft == "MEET_AGAIN_WILLING":
        if reason_code or explicit_preference_text:
            return "PREFERENCE_HYPOTHESIS" if not confirmed else "PREFERENCE_HYPOTHESIS"
        return "EVENT_ONLY"  # positive without specific reason → event only
    if ft == "MEET_AGAIN_UNWILLING":
        if not reason_code or reason_code == "UNKNOWN":
            return "EVENT_ONLY"  # no guessed preference
        if reason_scope == "EVENT":
            return "PREFERENCE_HYPOTHESIS"  # candidate only, needs confirmation
        if reason_scope == "PREFERENCE" and confirmed:
            return "PREFERENCE_HYPOTHESIS"
        return "NEEDS_CLARIFICATION"
    if ft in {"ONE_SIDED_REJECT", "CANCEL"}:
        if reason_code in {"RELATIONSHIP"} and reason_scope == "EVENT":
            return "PREFERENCE_HYPOTHESIS"
        if reason_code in {"TIME_FEASIBILITY", "EXTERNAL"}:
            return "FEASIBILITY_FEEDBACK"
        return "NEEDS_CLARIFICATION"
    if ft == "COMMUNICATION_EXPERIENCE":
        return "PREFERENCE_HYPOTHESIS" if confirmed else "NEEDS_CLARIFICATION"
    if ft == "EXPLICIT_INTEREST":
        return "EXPLICIT_CONFIRMED_PREFERENCE" if confirmed else "UNCONFIRMED_PLACEHOLDER"
    return "NEEDS_CLARIFICATION"


def build_memory_event(
    *,
    memory_event_id: str,
    owner_id: str,
    event_type: str,
    source_event_refs: list[str],
    matching_decision_id: str | None,
    match_id: str | None,
    purpose: str,
    event_scope: str,
    observed_facts: dict,
    occurred_at: str,
    recorded_at: str,
    source_provenance: str,
    confirmation_status: str,
    learning_consent_ref: str,
    memory_version: int,
    retention_status: str = "ACTIVE",
    synthetic: bool = True,
) -> dict:
    body = {
        "memoryEventId": memory_event_id,
        "ownerId": owner_id,
        "eventType": event_type,
        "sourceEventRefs": list(source_event_refs),
        "matchingDecisionId": matching_decision_id,
        "matchId": match_id,
        "purpose": purpose,
        "eventScope": event_scope,
        "observedFacts": observed_facts,
        "occurredAt": occurred_at,
        "recordedAt": recorded_at,
        "sourceProvenance": source_provenance,
        "confirmationStatus": confirmation_status,
        "learningConsentRef": learning_consent_ref,
        "memoryVersion": memory_version,
        "retentionStatus": retention_status,
        "layer": "EPISODIC_MEMORY",
        "upgradesCounterpartPersona": False,
        "equalsCurrentIntent": False,
        "storesFabricatedSharedExperience": False,
        "synthetic": synthetic,
    }
    row = with_gate_flags(body)
    row["sourceDigest"] = digest({k: row[k] for k in row if k != "sourceDigest"})
    return row


def feedback_to_memory(
    *,
    owner_id: str,
    gate_accepted_input: dict,
    feedback_class: str,
    memory_version: int,
) -> dict | None:
    if feedback_class == "BLOCKED":
        return None
    if gate_accepted_input.get("committedStatus") != "COMMITTED_EVENT":
        return None
    payload = gate_accepted_input.get("payload") or {}
    return build_memory_event(
        memory_event_id=f"mem__{gate_accepted_input['eventId']}",
        owner_id=owner_id,
        event_type=payload.get("feedbackType") or payload.get("eventType") or "LEARNING_EVENT",
        source_event_refs=[gate_accepted_input["eventId"]],
        matching_decision_id=gate_accepted_input.get("matchingDecisionId"),
        match_id=gate_accepted_input.get("matchId"),
        purpose=gate_accepted_input.get("purpose") or "PERSONAL_LEARNING",
        event_scope=payload.get("reasonScope") or "EVENT",
        observed_facts={
            "feedbackClass": feedback_class,
            "feedbackType": payload.get("feedbackType"),
            "reasonCode": payload.get("reasonCode"),
            "reasonScope": payload.get("reasonScope"),
            "observedValue": payload.get("observedValue"),
            "counterpartUserId": gate_accepted_input.get("counterpartUserId"),
            "direction": gate_accepted_input.get("direction"),
            "explicitPreference": payload.get("explicitPreference"),
        },
        occurred_at=gate_accepted_input["occurredAt"],
        recorded_at=gate_accepted_input["recordedAt"],
        source_provenance="B06-01-COMMITTED_SYNTHETIC",
        confirmation_status="CONFIRMED" if gate_accepted_input.get("feedbackConfirmed") else "UNCONFIRMED",
        learning_consent_ref=gate_accepted_input.get("learningConsentRef") or "",
        memory_version=memory_version,
        synthetic=True,
    )


def assert_feedback_class_valid(value: str) -> str:
    if value not in FEEDBACK_CLASSES and value != "UNCONFIRMED_PLACEHOLDER":
        raise ValueError(f"FEEDBACK_CLASS_UNSUPPORTED:{value}")
    return value
