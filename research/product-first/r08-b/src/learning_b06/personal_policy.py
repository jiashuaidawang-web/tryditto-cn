"""Bounded personal policy proposals (research only).

Reuses B05-01 P1–P4 templates without labeling users permanently.
Formal activation of a new personal policy requires independent confirmation.
"""

from __future__ import annotations

from decision_b05.policies import normalize_weights, resolve_policy, validate_policy_weights
from learning_b06.constants import (
    POLICY_DIMENSIONS,
    POLICY_L1_TOTAL_CHANGE_MAX_PP,
    POLICY_SINGLE_DIM_CHANGE_MAX_PP,
    POLICY_WEIGHT_SUM,
)
from learning_b06.versioning import digest, with_gate_flags


def propose_weight_adjustment(
    *,
    owner_id: str,
    old_policy_id: str,
    old_weights: dict,
    deltas: dict,
    change_reason: str,
    source_confirmation_refs: list[str],
    at: str,
    approval_status: str = "PROPOSED",
) -> dict:
    """Deterministic bounded weight proposal. Rejects illegal deltas."""
    old = normalize_weights(old_weights)
    proposed = dict(old)
    reasons = []
    for dim, delta in deltas.items():
        if dim not in POLICY_DIMENSIONS:
            reasons.append(f"UNKNOWN_DIMENSION:{dim}")
            continue
        if abs(float(delta)) > POLICY_SINGLE_DIM_CHANGE_MAX_PP + 1e-9:
            reasons.append(f"SINGLE_DIM_CHANGE_EXCEEDED:{dim}:{delta}")
        proposed[dim] = float(old[dim]) + float(delta)

    total_l1 = sum(abs(float(deltas.get(dim, 0))) for dim in POLICY_DIMENSIONS)
    if total_l1 > POLICY_L1_TOTAL_CHANGE_MAX_PP + 1e-9:
        reasons.append(f"L1_TOTAL_CHANGE_EXCEEDED:{total_l1}")

    # Keep sum=100 by compensating SHARED_POSSIBILITY last if needed and not explicitly set.
    weight_sum = sum(proposed.values())
    if abs(weight_sum - POLICY_WEIGHT_SUM) > 1e-9:
        # Do not silently repair beyond research rule — reject.
        reasons.append(f"WEIGHT_SUM_INVALID:{weight_sum}")

    try:
        validate_policy_weights(proposed)
    except Exception as exc:  # noqa: BLE001 — research boundary
        reasons.append(str(exc))

    ok = not reasons
    body = {
        "policyProposalId": f"pp__{owner_id}__{old_policy_id}__{digest(proposed)[:10]}",
        "ownerId": owner_id,
        "oldPolicyVersion": f"{old_policy_id}-illustrative-0.1",
        "proposedPolicyVersion": f"{old_policy_id}-personal-proposal-0.1",
        "basePolicyId": old_policy_id,
        "oldWeights": old,
        "proposedWeights": proposed if ok else old,
        "deltas": deltas,
        "changeReason": change_reason,
        "sourceConfirmationRefs": list(source_confirmation_refs),
        "approvalStatus": approval_status if ok else "REJECTED_CONSTRAINT",
        "constraintViolations": reasons,
        "mayOverrideHardBoundary": False,
        "mayWriteProduction": False,
        "createdAt": at,
        "layer": "PERSONAL_MATCHING_POLICY",
    }
    row = with_gate_flags(body)
    row["replayDigest"] = digest({k: row[k] for k in row if k != "replayDigest"})
    return row


def policy_from_template(policy_id: str) -> dict:
    return resolve_policy(policy_id)


def synthetic_approve(proposal: dict, *, at: str, confirmation_ref: str) -> dict:
    if proposal.get("constraintViolations"):
        out = dict(proposal)
        out["approvalStatus"] = "REJECTED_CONSTRAINT"
        return with_gate_flags(out)
    out = dict(proposal)
    out["approvalStatus"] = "SYNTHETIC_APPROVED_RESEARCH_ONLY"
    out["approvedAt"] = at
    out["approvalConfirmationRef"] = confirmation_ref
    out["replayDigest"] = digest({k: out[k] for k in out if k != "replayDigest"})
    return with_gate_flags(out)
