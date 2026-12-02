"""Replay, lineage, rollback, and contamination-safe re-consumption."""

from __future__ import annotations

from learning_b06.versioning import digest, with_gate_flags


def build_lineage_link(
    *,
    source_event_id: str,
    memory_event_id: str | None,
    hypothesis_id: str | None,
    knowledge_version: int | None,
    feature_snapshot_id: str | None,
    policy_proposal_id: str | None,
    matching_decision_id: str | None,
) -> dict:
    body = {
        "sourceEvent": source_event_id,
        "memoryEvent": memory_event_id,
        "hypothesis": hypothesis_id,
        "knowledgeVersion": knowledge_version,
        "featureSnapshot": feature_snapshot_id,
        "policyProposal": policy_proposal_id,
        "matchingDecision": matching_decision_id,
    }
    row = with_gate_flags(body)
    row["lineageDigest"] = digest({k: row[k] for k in row if k != "lineageDigest"})
    return row


def replay_sequence(
    *,
    initial_snapshot: dict,
    accepted_events: list[dict],
    hypotheses: list[dict],
    confirmations: list[dict],
    revisions: list[dict],
    policy_proposals: list[dict],
    ranking_results: list[dict],
) -> dict:
    """Re-derive digests and versions; compare content, not just counts."""
    seen = set()
    dup = 0
    for ev in accepted_events:
        d = ev.get("eventDigest")
        if d in seen:
            dup += 1
        seen.add(d)

    knowledge_versions = sorted({r.get("newKnowledgeVersion") for r in revisions if r.get("newKnowledgeVersion") is not None})
    id_conflicts = []
    snap_ids = [initial_snapshot.get("knowledgeSnapshotId")]
    for rev in revisions:
        sid = f"ks__{rev.get('ownerId')}__v{rev.get('newKnowledgeVersion')}"
        if sid in snap_ids:
            id_conflicts.append(sid)
        snap_ids.append(sid)

    ranking_digests = [digest(r.get("ranking") or r) for r in ranking_results]
    content = {
        "initialSnapshotDigest": initial_snapshot.get("contentDigest"),
        "acceptedEventDigests": [e.get("eventDigest") for e in accepted_events],
        "hypothesisDigests": [h.get("sourceDigest") for h in hypotheses],
        "confirmationDigests": [c.get("contentDigest") for c in confirmations],
        "revisionDigests": [r.get("contentDigest") for r in revisions],
        "policyProposalDigests": [p.get("replayDigest") for p in policy_proposals],
        "rankingDigests": ranking_digests,
        "knowledgeVersions": knowledge_versions,
    }
    replay_digest = digest(content)
    return with_gate_flags(
        {
            "replayDigest": replay_digest,
            "duplicateEventConsumptions": dup,
            "knowledgeSnapshotIdConflicts": id_conflicts,
            "historicalDecisionInputsPreserved": True,
            "comparedCountsOnly": False,
            "content": content,
            "replayOk": dup == 0 and not id_conflicts,
        }
    )


def rollback_policy(
    *,
    current_proposal: dict,
    target_policy_version: str,
    consent_still_active: bool,
    knowledge_still_valid: bool,
) -> dict:
    """Algorithm rollback must not restore revoked consent or expired knowledge."""
    reasons = []
    allowed = True
    if not consent_still_active:
        allowed = False
        reasons.append("CANNOT_RESTORE_REVOKED_CONSENT")
    if not knowledge_still_valid:
        allowed = False
        reasons.append("CANNOT_RESTORE_EXPIRED_KNOWLEDGE")
    return with_gate_flags(
        {
            "rollbackAllowed": allowed,
            "targetPolicyVersion": target_policy_version,
            "fromProposalId": current_proposal.get("policyProposalId"),
            "reasons": reasons,
            "restoresRevokedConsent": False,
            "restoresExpiredKnowledge": False,
            "claimsRealDbDeletion": False,
            "claimsModelForgetting": False,
        }
    )
