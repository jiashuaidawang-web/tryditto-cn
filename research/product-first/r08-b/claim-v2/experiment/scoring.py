"""Shared semantic axes. Unresolved output is not forced to a point score."""

from __future__ import annotations

V2_ONLY = {
    "canonicalAccuracy",
    "claimV2Conformance",
    "valueStateAccuracy",
    "operatorAccuracy",
}


def metric_status(arm: str, name: str, adjudicated: bool) -> str:
    if arm == "P0" and name in V2_ONLY:
        return "NOT_APPLICABLE"
    if not adjudicated:
        return "UNRESOLVED"
    return "ADJUDICATED"


def substring_is_semantic_support(quote: str, source: str) -> bool:
    return False
