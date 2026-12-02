"""Independent research-edge consumption gate for B05-02 optimizers."""

from __future__ import annotations

import math
from datetime import datetime, timezone

from decision_b05.versioning import digest, evidence_content_digest, parse_time


REQUIRED_EDGE_FIELDS = (
    "edgeId",
    "pairId",
    "ownerId",
    "candidateId",
    "purpose",
    "utilityA",
    "utilityB",
    "pairUtility",
    "aggregationArm",
    "policyVersionA",
    "policyVersionB",
    "featureSnapshotIdA",
    "featureSnapshotIdB",
    "eligibilityReceiptRefs",
    "decisionCandidateStatus",
    "computedAt",
    "expiresAt",
    "sourceDigest",
    "synthetic",
)


def validate_consumable_edge(
    edge: dict,
    *,
    receipt: dict | None = None,
    features_a: list[dict] | None = None,
    features_b: list[dict] | None = None,
    now: datetime | None = None,
    require_evidence_binding: bool = True,
) -> dict:
    """Do not trust decisionCandidateStatus alone."""
    now = now or datetime(2026, 12, 2, 12, 0, 0, tzinfo=timezone.utc)
    reasons = []

    for key in REQUIRED_EDGE_FIELDS:
        if key not in edge or edge.get(key) is None and key not in {"utilityA", "utilityB", "pairUtility", "expiresAt"}:
            # utilities may be null for non-eligible diagnostics but then not consumable
            if key not in edge:
                reasons.append(f"MISSING_FIELD:{key}")

    if edge.get("ownerId") == edge.get("candidateId"):
        reasons.append("SELF_LOOP")
    if not edge.get("ownerId") or not edge.get("candidateId"):
        reasons.append("IDENTITY_MISSING")
    if edge.get("purpose") not in {"ROMANTIC_MATCH", "FRIENDSHIP_MATCH"}:
        reasons.append("PURPOSE_INVALID")

    for field in ("utilityA", "utilityB", "pairUtility"):
        value = edge.get(field)
        if value is None:
            reasons.append(f"UTILITY_NULL:{field}")
        elif not isinstance(value, (int, float)) or not math.isfinite(float(value)):
            reasons.append(f"NON_FINITE:{field}")
        elif float(value) < 0 or float(value) > 100:
            reasons.append(f"UTILITY_OUT_OF_RANGE:{field}")

    if edge.get("aggregationArm") != "HARMONIC":
        reasons.append("ARM_NOT_HARMONIC")

    # Recompute source digest excluding itself.
    recomputed = {k: edge[k] for k in edge if k != "sourceDigest"}
    if edge.get("sourceDigest") and digest(recomputed) != edge.get("sourceDigest"):
        # Historical edges may have been built with different key sets; keep as soft unless exact match expected.
        reasons.append("SOURCE_DIGEST_MISMATCH")

    expires = parse_time(edge.get("expiresAt"))
    if edge.get("expiresAt") and expires is None:
        reasons.append("EXPIRES_AT_NOT_TIMESTAMP")
    if expires and now > expires:
        reasons.append("EDGE_EXPIRED")

    computed = parse_time(edge.get("computedAt"))
    if edge.get("computedAt") and computed is None:
        reasons.append("COMPUTED_AT_NOT_TIMESTAMP")

    receipt = receipt or {}
    if not receipt:
        reasons.append("RECEIPT_MISSING")
    else:
        for key in (
            "receiptId",
            "ownerId",
            "candidateId",
            "purpose",
            "snapshotRevisionOwner",
            "snapshotRevisionCandidate",
            "evidenceDigest",
            "validFrom",
            "validTo",
            "hardBoundaryConflict",
            "authorizationRevoked",
            "receiptBinding",
            "researchSource",
        ):
            if key not in receipt:
                reasons.append(f"RECEIPT_FIELD_MISSING:{key}")
            elif receipt.get(key) is None and key not in {"hardBoundaryConflict", "authorizationRevoked"}:
                reasons.append(f"RECEIPT_FIELD_NULL:{key}")
        if receipt.get("ownerId") != edge.get("ownerId") or receipt.get("candidateId") != edge.get("candidateId"):
            reasons.append("RECEIPT_IDENTITY_MISMATCH")
        if receipt.get("purpose") != edge.get("purpose"):
            reasons.append("RECEIPT_PURPOSE_MISMATCH")
        expected_binding = f"{edge.get('pairId')}::{receipt.get('snapshotRevisionOwner')}::{receipt.get('snapshotRevisionCandidate')}"
        if receipt.get("receiptBinding") != expected_binding:
            reasons.append("RECEIPT_BINDING_MISMATCH")
        if receipt.get("authorizationRevoked") is True:
            reasons.append("AUTHORIZATION_REVOKED")
        if receipt.get("hardBoundaryConflict") is True:
            reasons.append("HARD_BOUNDARY")
        if receipt.get("purposeCompatible") is False:
            reasons.append("PURPOSE_INCOMPATIBLE")
        valid_to = parse_time(receipt.get("validTo"))
        valid_from = parse_time(receipt.get("validFrom"))
        if valid_from and now < valid_from:
            reasons.append("RECEIPT_NOT_YET_VALID")
        if valid_to and now > valid_to:
            reasons.append("RECEIPT_EXPIRED")
        if require_evidence_binding:
            # evidenceDigest must bind actual feature evidence content, not a decorative string.
            if features_a is None or features_b is None:
                reasons.append("EVIDENCE_CONTENT_UNAVAILABLE")
            else:
                expected = digest(
                    {
                        "A": evidence_content_digest(features_a),
                        "B": evidence_content_digest(features_b),
                    }
                )
                if receipt.get("evidenceDigest") != expected and receipt.get("evidenceContentDigest") != expected:
                    reasons.append("EVIDENCE_DIGEST_NOT_BOUND_TO_CONTENT")

    # Multi-scope conflict isolation signal from upstream
    if edge.get("multiScopeConflict"):
        reasons.append("MULTI_SCOPE_FEATURE_CONFLICT")

    # Hard boundary outranks critical unknown in classification.
    hard = "HARD_BOUNDARY" in reasons or "AUTHORIZATION_REVOKED" in reasons
    critical_unknown = bool(edge.get("criticalUnknowns")) or "CRITICAL_UNKNOWN" in (edge.get("reasonCodes") or [])

    consumable = not reasons
    if hard:
        status = "INELIGIBLE"
    elif "EVIDENCE_DIGEST_NOT_BOUND_TO_CONTENT" in reasons or "EVIDENCE_CONTENT_UNAVAILABLE" in reasons:
        status = "INELIGIBLE"
    elif critical_unknown or "MULTI_SCOPE_FEATURE_CONFLICT" in reasons:
        status = "NEEDS_CLARIFICATION"
    elif reasons:
        status = "REJECTED_BY_GATE"
    else:
        status = "CONSUMABLE"

    # Caller RESEARCH_ELIGIBLE is informational only.
    return {
        "edgeId": edge.get("edgeId"),
        "pairId": edge.get("pairId"),
        "callerStatus": edge.get("decisionCandidateStatus"),
        "gateStatus": status,
        "consumable": consumable,
        "reasonCodes": sorted(set(reasons)),
        "hardBoundaryPriorityApplied": hard and critical_unknown,
        "publishesMatch": False,
        "finalRecommendation": False,
    }
