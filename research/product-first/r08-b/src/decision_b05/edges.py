"""Decision Candidate Edge builder for B05-02 handoff."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone

from decision_b05.aggregation import aggregate_pair
from decision_b05.constants import (
    DEFAULT_ARM_CANDIDATE,
    DIRECTION_UTILITY_MIN,
    PAIR_UTILITY_MIN,
)


def _digest(payload: dict) -> str:
    blob = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def build_decision_edge(
    *,
    fixture: dict,
    eligibility: dict,
    utility_a: dict,
    utility_b: dict,
    feature_snapshot_a: dict,
    feature_snapshot_b: dict,
    aggregation_arm: str = DEFAULT_ARM_CANDIDATE,
    apply_thresholds: bool = True,
    direction_min: float = DIRECTION_UTILITY_MIN,
    pair_min: float = PAIR_UTILITY_MIN,
    computed_at: str | None = None,
) -> dict:
    computed_at = computed_at or datetime(2026, 12, 2, 12, 0, 0, tzinfo=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    u = utility_a.get("finalUtility")
    v = utility_b.get("finalUtility")
    agg = aggregate_pair(u, v, aggregation_arm)
    reason_codes = list(eligibility.get("reasonCodes") or [])
    critical_unknowns = sorted(
        set(utility_a.get("criticalUnknowns") or []) | set(utility_b.get("criticalUnknowns") or []) | set(fixture.get("criticalUnknowns") or [])
    )

    status = "RESEARCH_ELIGIBLE"
    if not eligibility.get("selectable"):
        if eligibility.get("status") == "NEEDS_CLARIFICATION" or critical_unknowns:
            status = "NEEDS_CLARIFICATION"
        elif eligibility.get("status") == "INVALID_INPUT":
            status = "INVALID_INPUT"
        else:
            status = "INELIGIBLE"
        reason_codes.extend(eligibility.get("reasonCodes") or [])
    elif utility_a.get("utilityStatus") in {"PARTIAL_UNKNOWN", "NEEDS_CLARIFICATION", "UNDEFINED", "BLOCKED"} or utility_b.get(
        "utilityStatus"
    ) in {"PARTIAL_UNKNOWN", "NEEDS_CLARIFICATION", "UNDEFINED", "BLOCKED"}:
        if critical_unknowns or "CRITICAL_UNKNOWN" in (utility_a.get("reasonCodes") or []) or "CRITICAL_UNKNOWN" in (
            utility_b.get("reasonCodes") or []
        ):
            status = "NEEDS_CLARIFICATION"
        else:
            status = "INSUFFICIENT_EVIDENCE"
        reason_codes.extend(["UTILITY_NOT_FULLY_KNOWN"])
    elif apply_thresholds:
        if u is None or v is None or agg.get("pairUtility") is None:
            status = "INSUFFICIENT_EVIDENCE"
        elif u < direction_min or v < direction_min or agg["pairUtility"] < pair_min:
            status = "BELOW_UTILITY_THRESHOLD"
            reason_codes.append("BELOW_SYNTHETIC_THRESHOLD")
    else:
        # Eligibility-only arm: still require fully known utilities for selectable research edges.
        if u is None or v is None or agg.get("pairUtility") is None:
            status = "INSUFFICIENT_EVIDENCE"
            reason_codes.append("UTILITY_NOT_FULLY_KNOWN")

    body = {
        "edgeId": f"edge__{fixture['pairId']}__{aggregation_arm}__{'thr' if apply_thresholds else 'nothr'}",
        "pairId": fixture["pairId"],
        "ownerId": fixture["ownerId"],
        "candidateId": fixture["candidateId"],
        "purpose": fixture["purpose"],
        "assessmentDigest": fixture.get("assessmentDigest"),
        "featureSnapshotIdA": feature_snapshot_a["featureSnapshotId"],
        "featureSnapshotIdB": feature_snapshot_b["featureSnapshotId"],
        "policyVersionA": utility_a.get("policyVersion"),
        "policyVersionB": utility_b.get("policyVersion"),
        "utilityA": u,
        "utilityB": v,
        "utilityCoverageA": utility_a.get("knownWeightCoverage"),
        "utilityCoverageB": utility_b.get("knownWeightCoverage"),
        "utilityBoundsA": {
            "lower": utility_a.get("utilityLowerBound"),
            "upper": utility_a.get("utilityUpperBound"),
        },
        "utilityBoundsB": {
            "lower": utility_b.get("utilityLowerBound"),
            "upper": utility_b.get("utilityUpperBound"),
        },
        "aggregationArm": aggregation_arm,
        "pairUtility": agg.get("pairUtility"),
        "aggregationStatus": agg.get("status"),
        "eligibilityReceiptRefs": [eligibility.get("receiptId")],
        "decisionCandidateStatus": status,
        "reasonCodes": sorted(set(reason_codes)),
        "criticalUnknowns": critical_unknowns,
        "computedAt": computed_at,
        "expiresAt": fixture.get("eligibilityReceipt", {}).get("validTo"),
        "synthetic": True,
        "researchProvenance": "B05-01",
        "usableAsTrainingData": False,
        "thresholdArm": "SYNTHETIC_THRESHOLDS" if apply_thresholds else "ELIGIBILITY_ONLY",
        "directionMin": direction_min if apply_thresholds else None,
        "pairMin": pair_min if apply_thresholds else None,
        "publishesMatch": False,
        "finalRecommendation": False,
    }
    body["sourceDigest"] = _digest({k: body[k] for k in body if k != "sourceDigest"})
    return body
