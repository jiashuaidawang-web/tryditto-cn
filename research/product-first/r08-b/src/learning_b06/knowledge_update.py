"""Knowledge update proposals and versioned semantic memory.

Only lawful user confirmation or explicit self-revision may update trusted knowledge.
Model may not substitute for user confirmation.
Cross-user updates are forbidden.
"""

from __future__ import annotations

from learning_b06.constants import KNOWLEDGE_OPS
from learning_b06.versioning import digest, with_gate_flags


def build_knowledge_snapshot(
    *,
    owner_id: str,
    version: int,
    as_of: str,
    semantic: dict,
    hard_boundaries: list[dict],
    current_intent: dict | None = None,
    short_term_state: dict | None = None,
) -> dict:
    body = {
        "knowledgeSnapshotId": f"ks__{owner_id}__v{version}",
        "ownerId": owner_id,
        "knowledgeVersion": version,
        "asOf": as_of,
        "layer": "SEMANTIC_MEMORY",
        "semantic": semantic,
        "hardBoundaries": hard_boundaries,
        "currentIntent": current_intent or {},
        "shortTermState": short_term_state or {},
        "historicalPreferences": semantic.get("historicalPreferences") or [],
        "stableKnowledge": semantic.get("stable") or {},
        "provenance": "B06-01-GOVERNED",
    }
    row = with_gate_flags(body)
    row["contentDigest"] = digest({k: row[k] for k in row if k != "contentDigest"})
    return row


def build_update_proposal(
    *,
    proposal_id: str,
    owner_id: str,
    operation: str,
    prior_knowledge_version: int,
    hypothesis_id: str | None,
    confirmation_event_id: str,
    consent_ref: str,
    proposed_content: dict,
    source: str,
    created_at: str,
) -> dict:
    if operation not in KNOWLEDGE_OPS:
        raise ValueError(f"KNOWLEDGE_OP_UNSUPPORTED:{operation}")
    body = {
        "proposalId": proposal_id,
        "ownerId": owner_id,
        "operation": operation,
        "priorKnowledgeVersion": prior_knowledge_version,
        "hypothesisId": hypothesis_id,
        "confirmationEventId": confirmation_event_id,
        "learningConsentRef": consent_ref,
        "proposedContent": proposed_content,
        "source": source,
        "createdAt": created_at,
        "approvalStatus": "PENDING",
        "modelSubstitutedConfirmation": False,
        "crossUser": False,
        "expandsLocalEventToPermanentTrait": False,
        "overridesHardBoundary": False,
    }
    row = with_gate_flags(body)
    row["contentDigest"] = digest({k: row[k] for k in row if k != "contentDigest"})
    return row


def apply_confirmed_update(
    snapshot: dict,
    proposal: dict,
    *,
    confirmation: dict,
    consent_allowed: bool,
    at: str,
) -> dict:
    """Apply update only when confirmation owner, consent, and proposal bind."""
    audit = {
        "applied": False,
        "reasonCodes": [],
        "newSnapshot": None,
        "revision": None,
    }
    if not consent_allowed:
        audit["reasonCodes"].append("UNAUTHORIZED_UPDATE")
        return with_gate_flags(audit)
    if confirmation.get("ownerId") != proposal.get("ownerId"):
        audit["reasonCodes"].append("CONFIRMATION_OWNER_MISMATCH")
        return with_gate_flags(audit)
    if confirmation.get("ownerId") != snapshot.get("ownerId"):
        audit["reasonCodes"].append("CROSS_USER_UPDATE_BLOCKED")
        return with_gate_flags(audit)
    if confirmation.get("actorType") == "AI_MODEL":
        audit["reasonCodes"].append("MODEL_CANNOT_CONFIRM")
        return with_gate_flags(audit)
    if proposal.get("overridesHardBoundary"):
        audit["reasonCodes"].append("HARD_BOUNDARY_OVERRIDE_BLOCKED")
        return with_gate_flags(audit)
    if proposal.get("operation") == "NO_CHANGE":
        audit["reasonCodes"].append("NO_CHANGE")
        audit["applied"] = False
        return with_gate_flags(audit)

    content = dict(snapshot.get("semantic") or {})
    stable = dict(content.get("stable") or {})
    historical = list(content.get("historicalPreferences") or [])
    proposed = proposal.get("proposedContent") or {}
    feature = proposed.get("feature")
    value = proposed.get("value")
    op = proposal["operation"]

    if op == "ADD":
        if feature in stable:
            audit["reasonCodes"].append("FEATURE_EXISTS_USE_UPDATE")
            return with_gate_flags(audit)
        stable[feature] = {
            "value": value,
            "validFrom": at,
            "recordedAt": at,
            "scope": proposed.get("scope") or "GENERAL",
            "sourceProposalId": proposal["proposalId"],
        }
    elif op == "UPDATE":
        if feature in stable:
            historical.append({"feature": feature, "prior": stable[feature], "supersededAt": at})
        stable[feature] = {
            "value": value,
            "validFrom": at,
            "recordedAt": at,
            "scope": proposed.get("scope") or "GENERAL",
            "sourceProposalId": proposal["proposalId"],
        }
    elif op == "NARROW_SCOPE":
        if feature not in stable:
            audit["reasonCodes"].append("FEATURE_MISSING")
            return with_gate_flags(audit)
        historical.append({"feature": feature, "prior": stable[feature], "supersededAt": at})
        entry = dict(stable[feature])
        entry["scope"] = proposed.get("scope") or entry.get("scope")
        entry["recordedAt"] = at
        entry["sourceProposalId"] = proposal["proposalId"]
        stable[feature] = entry
    elif op == "SUPERSEDE":
        if feature in stable:
            historical.append({"feature": feature, "prior": stable[feature], "supersededAt": at})
        stable[feature] = {
            "value": value,
            "validFrom": at,
            "recordedAt": at,
            "scope": proposed.get("scope") or "GENERAL",
            "sourceProposalId": proposal["proposalId"],
            "supersedes": proposed.get("supersedes"),
        }
    elif op == "RETRACT":
        if feature in stable:
            historical.append({"feature": feature, "prior": stable[feature], "retractedAt": at})
            del stable[feature]
        else:
            audit["reasonCodes"].append("NOTHING_TO_RETRACT")
            return with_gate_flags(audit)

    new_version = int(snapshot["knowledgeVersion"]) + 1
    content["stable"] = stable
    content["historicalPreferences"] = historical
    new_snap = build_knowledge_snapshot(
        owner_id=snapshot["ownerId"],
        version=new_version,
        as_of=at,
        semantic=content,
        hard_boundaries=list(snapshot.get("hardBoundaries") or []),
        current_intent=snapshot.get("currentIntent"),
        short_term_state=snapshot.get("shortTermState"),
    )
    revision = with_gate_flags(
        {
            "revisionId": f"krev__{snapshot['ownerId']}__v{new_version}",
            "ownerId": snapshot["ownerId"],
            "operation": op,
            "priorKnowledgeVersion": snapshot["knowledgeVersion"],
            "newKnowledgeVersion": new_version,
            "proposalId": proposal["proposalId"],
            "confirmationEventId": confirmation.get("confirmationEventId") or confirmation.get("eventId"),
            "learningConsentRef": proposal.get("learningConsentRef"),
            "contentDigest": new_snap["contentDigest"],
            "revisedAt": at,
            "source": proposal.get("source"),
        }
    )
    audit["applied"] = True
    audit["newSnapshot"] = new_snap
    audit["revision"] = revision
    return with_gate_flags(audit)


def build_confirmation_event(
    *,
    confirmation_event_id: str,
    owner_id: str,
    actor_type: str,
    hypothesis_id: str | None,
    proposal_id: str,
    decision: str,
    at: str,
    consent_ref: str,
) -> dict:
    if actor_type == "AI_MODEL":
        raise ValueError("MODEL_CANNOT_EMIT_CONFIRMATION")
    body = {
        "confirmationEventId": confirmation_event_id,
        "ownerId": owner_id,
        "actorId": owner_id,
        "actorType": actor_type,
        "hypothesisId": hypothesis_id,
        "proposalId": proposal_id,
        "decision": decision,
        "occurredAt": at,
        "learningConsentRef": consent_ref,
    }
    row = with_gate_flags(body)
    row["contentDigest"] = digest({k: row[k] for k in row if k != "contentDigest"})
    return row
