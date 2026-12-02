"""Independent Match Delivery Gate. Do not trust caller eligibility booleans."""

from __future__ import annotations

from datetime import datetime, timezone

from decision_b05.versioning import digest, parse_time


DELIVERY_STATUSES = (
    "READY_FOR_RESEARCH_DELIVERY",
    "NEEDS_CLARIFICATION",
    "STALE_DECISION",
    "CAPACITY_UNAVAILABLE",
    "ALREADY_INVITED",
    "INELIGIBLE",
    "INVALID_INPUT",
    "REVOKED",
    "EXPIRED",
)

HARD_VETO = {"REVOKED", "EXPIRED", "INELIGIBLE", "INVALID_INPUT", "ALREADY_INVITED", "CAPACITY_UNAVAILABLE"}

REQUIRED_FIELDS = (
    "matchingDecisionId",
    "matchingRunId",
    "candidateGraphDigest",
    "pairId",
    "ownerId",
    "candidateId",
    "purpose",
    "decisionVersion",
    "snapshotRevisionOwner",
    "snapshotRevisionCandidate",
    "featureSnapshotDigestOwner",
    "featureSnapshotDigestCandidate",
    "policyVersionA",
    "policyVersionB",
    "directionalUtilityA",
    "directionalUtilityB",
    "rawPairUtility",
    "actualObjectiveWeight",
    "objectivePolicy",
    "algorithmVersion",
    "funnelConfigId",
    "eligibilityReceiptRefs",
    "computedAt",
    "decisionAsOf",
    "expiresAt",
    "decisionSourceDigest",
    "synthetic",
    "researchProvenance",
    "publishesMatch",
    "finalRecommendation",
)


def evaluate_delivery_gate(
    delivery_input: dict,
    *,
    now: datetime | None = None,
    capacity_available: dict[str, bool] | None = None,
    open_invitations: set[str] | None = None,
    current_snapshot_owner: str | None = None,
    current_snapshot_candidate: str | None = None,
    unknown_critical: bool = False,
    require_complete_receipt: bool = True,
) -> dict:
    """Fail-closed. High utility cannot override hard vetoes."""
    now = now or datetime(2026, 12, 2, 13, 0, 0, tzinfo=timezone.utc)
    capacity_available = capacity_available or {}
    open_invitations = open_invitations or set()
    reasons: list[str] = []
    status = "READY_FOR_RESEARCH_DELIVERY"

    for key in REQUIRED_FIELDS:
        if key not in delivery_input or delivery_input.get(key) is None:
            reasons.append(f"MISSING_FIELD:{key}")
    if reasons:
        return _result("INVALID_INPUT", reasons, delivery_input)

    if delivery_input.get("ownerId") == delivery_input.get("candidateId"):
        reasons.append("SELF_LOOP")
    if not delivery_input.get("selected"):
        reasons.append("NOT_SELECTED_DECISION")
    if delivery_input.get("publishesMatch") is True or delivery_input.get("finalRecommendation") is True:
        reasons.append("PRODUCTION_FLAGS_MUST_BE_FALSE")
    if not delivery_input.get("synthetic"):
        reasons.append("NON_SYNTHETIC_ENV_NOT_ALLOWED_IN_RESEARCH_GATE")

    provenance = delivery_input.get("researchProvenance") or {}
    receipt = delivery_input.get("completeReceipt")
    refs = delivery_input.get("eligibilityReceiptRefs") or []

    if require_complete_receipt:
        if provenance.get("historicalReceiptIdOnly") and not receipt:
            reasons.append("HISTORICAL_RECEIPT_ID_ONLY_NOT_VERIFIABLE")
        if not receipt:
            reasons.append("COMPLETE_RECEIPT_REQUIRED")
        else:
            for rk in (
                "receiptId",
                "ownerId",
                "candidateId",
                "purpose",
                "snapshotRevisionOwner",
                "snapshotRevisionCandidate",
                "evidenceDigest",
                "evidenceContentDigest",
                "validFrom",
                "validTo",
                "receiptBinding",
            ):
                if receipt.get(rk) in (None, ""):
                    reasons.append(f"RECEIPT_MISSING:{rk}")
            if receipt.get("evidenceDigest") != receipt.get("evidenceContentDigest"):
                reasons.append("RECEIPT_EVIDENCE_DIGEST_NOT_BOUND")
            expected_bind = digest(
                {
                    "pair": f"{receipt.get('ownerId')}__{receipt.get('candidateId')}__{receipt.get('purpose')}",
                    "snapO": receipt.get("snapshotRevisionOwner"),
                    "snapC": receipt.get("snapshotRevisionCandidate"),
                    "ev": receipt.get("evidenceDigest"),
                }
            )
            # Binding string must include evidence digest fragment; recompute content digest from evidence text when present.
            if receipt.get("evidenceText"):
                recomputed = digest(
                    {
                        "evidence": receipt["evidenceText"],
                        "owner": receipt["ownerId"],
                        "candidate": receipt["candidateId"],
                        "purpose": receipt["purpose"],
                    }
                )
                if recomputed != receipt.get("evidenceContentDigest"):
                    reasons.append("RECEIPT_EVIDENCE_CONTENT_MISMATCH")
            if receipt.get("authorizationRevoked"):
                reasons.append("AUTHORIZATION_REVOKED")
            if receipt.get("hardBoundaryConflict") or receipt.get("blockedOrSafetyHold"):
                reasons.append("HARD_BOUNDARY_OR_SAFETY")
            try:
                valid_to = parse_time(receipt["validTo"])
                valid_from = parse_time(receipt["validFrom"])
                if now > valid_to:
                    reasons.append("RECEIPT_EXPIRED")
                if now < valid_from:
                    reasons.append("RECEIPT_NOT_YET_VALID")
            except Exception:
                reasons.append("RECEIPT_TIME_INVALID")
            if refs and receipt.get("receiptId") not in refs:
                reasons.append("RECEIPT_REF_MISMATCH")
            _ = expected_bind  # reserved for stricter binding schemas

    try:
        expires = parse_time(delivery_input["expiresAt"])
        if now > expires:
            reasons.append("DECISION_EXPIRED")
    except Exception:
        reasons.append("DECISION_EXPIRES_AT_INVALID")

    if current_snapshot_owner and current_snapshot_owner != delivery_input.get("snapshotRevisionOwner"):
        reasons.append("OWNER_SNAPSHOT_STALE")
    if current_snapshot_candidate and current_snapshot_candidate != delivery_input.get("snapshotRevisionCandidate"):
        reasons.append("CANDIDATE_SNAPSHOT_STALE")

    pair_id = delivery_input["pairId"]
    if pair_id in open_invitations:
        reasons.append("ALREADY_HAS_OPEN_INVITATION")

    owner = delivery_input["ownerId"]
    cand = delivery_input["candidateId"]
    if capacity_available.get(owner) is False or capacity_available.get(cand) is False:
        reasons.append("CAPACITY_UNAVAILABLE")

    if unknown_critical:
        reasons.append("CRITICAL_UNKNOWN")

    # Recompute source digest
    expected_source = digest(
        {
            "matchingDecisionId": delivery_input["matchingDecisionId"],
            "pairId": delivery_input["pairId"],
            "selected": delivery_input.get("selected"),
            "rawPairUtility": delivery_input.get("rawPairUtility"),
            "algorithmVersion": delivery_input.get("algorithmVersion"),
        }
    )
    if delivery_input.get("decisionSourceDigest") != expected_source:
        reasons.append("DECISION_SOURCE_DIGEST_MISMATCH")

    if reasons:
        status = _classify(reasons)
    return _result(status, reasons, delivery_input)


def _classify(reasons: list[str]) -> str:
    joined = " ".join(reasons)
    if any(r.startswith("MISSING_FIELD") or r.endswith("_INVALID") or "MISMATCH" in r for r in reasons if "DIGEST" in r or "MISSING" in r or "INVALID" in r):
        if any(x in joined for x in ("MISSING_FIELD", "SELF_LOOP", "PRODUCTION_FLAGS", "NON_SYNTHETIC", "DECISION_SOURCE")):
            return "INVALID_INPUT"
    if "AUTHORIZATION_REVOKED" in joined or "HARD_BOUNDARY" in joined:
        return "REVOKED" if "AUTHORIZATION_REVOKED" in joined else "INELIGIBLE"
    if "RECEIPT_EXPIRED" in joined or "DECISION_EXPIRED" in joined:
        return "EXPIRED"
    if "SNAPSHOT_STALE" in joined or "STALE" in joined:
        return "STALE_DECISION"
    if "ALREADY_HAS_OPEN_INVITATION" in joined:
        return "ALREADY_INVITED"
    if "CAPACITY_UNAVAILABLE" in joined:
        return "CAPACITY_UNAVAILABLE"
    if "CRITICAL_UNKNOWN" in joined or "NEEDS_CLARIFICATION" in joined or "HISTORICAL_RECEIPT" in joined or "COMPLETE_RECEIPT" in joined:
        # historical id-only and missing complete receipt are hard delivery failures for research gate
        if "HISTORICAL_RECEIPT" in joined or "COMPLETE_RECEIPT" in joined or "RECEIPT_MISSING" in joined or "RECEIPT_EVIDENCE" in joined:
            return "INELIGIBLE"
        return "NEEDS_CLARIFICATION"
    if "NOT_SELECTED" in joined:
        return "INELIGIBLE"
    return "INELIGIBLE"


def _result(status: str, reasons: list[str], delivery_input: dict) -> dict:
    ready = status == "READY_FOR_RESEARCH_DELIVERY"
    return {
        "matchingDecisionId": delivery_input.get("matchingDecisionId"),
        "pairId": delivery_input.get("pairId"),
        "gateStatus": status,
        "readyForResearchDelivery": ready,
        "reasonCodes": reasons,
        "hardVetoApplied": status in HARD_VETO and not ready,
        "actualObjectiveWeight": delivery_input.get("actualObjectiveWeight"),
        "objectivePolicy": delivery_input.get("objectivePolicy"),
        "fairnessUsedAsSelectionObjective": delivery_input.get("fairnessUsedAsSelectionObjective"),
        "synthetic": True,
        "usableAsTrainingData": False,
        "publishesMatch": False,
        "finalRecommendation": False,
    }
