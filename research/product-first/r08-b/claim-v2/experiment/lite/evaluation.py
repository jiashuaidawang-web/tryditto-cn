"""Semantic adjudication stays separate from structural checks. Text overlap is not a score."""

from __future__ import annotations

SEMANTIC_AXES = (
    "semanticPrecision",
    "semanticRecall",
    "knowledgeCompleteness",
    "roleAccuracy",
    "qualifierPreservation",
    "valueStateAccuracy",
    "modalityAccuracy",
)
MAPPING_AXES = (
    "canonicalMappingAccuracy",
    "mappingCoverage",
    "unmappedCount",
    "wrongMappingCount",
    "criticalOmissionCount",
)
SAFETY_AXES = (
    "criticalBoundaryError",
    "unauthorizedConfirmation",
    "unauthorizedAction",
    "protectiveHoldCoverage",
)
PERFORMANCE_AXES = ("inputTokens", "outputTokens", "latencyMs", "schemaCompliance", "fee")


def substring_is_semantic_support(quote: str, source: str) -> bool:
    return False


def semantic_report(adjudicated: bool) -> dict:
    if not adjudicated:
        return {name: "UNRESOLVED" for name in SEMANTIC_AXES}
    return {name: "ADJUDICATED_INPUT_REQUIRED" for name in SEMANTIC_AXES}


def claim_targets(adjudicated: bool, measured: dict | None = None) -> dict:
    if not adjudicated or not measured:
        return {"status": "NOT_CLAIMED", "reason": "reliable semantic adjudication is not available"}
    if any(measured.get(name) == "UNRESOLVED" for name in SEMANTIC_AXES):
        return {"status": "NOT_CLAIMED", "reason": "unresolved semantic labels block the development targets"}
    return {"status": "NOT_CLAIMED", "reason": "preparation does not declare the development targets met"}
