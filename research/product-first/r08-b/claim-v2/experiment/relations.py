"""Relation references must already exist. Models cannot supersede knowledge."""

from __future__ import annotations

SERVER_TYPES = {
    "SUPPORTS",
    "REFINES",
    "POTENTIAL_CONFLICT",
    "CONTRADICTS",
    "DEPENDS_ON",
    "SUPERSEDES",
    "COEXISTS",
    "EXCEPTION_TO",
}
MODEL_TYPES = SERVER_TYPES - {"SUPERSEDES"}


def validate_relation(relation: dict, local_ids: set[str], *, model_output: bool) -> dict:
    issues = []
    kind = relation.get("type")
    if kind not in SERVER_TYPES:
        issues.append({"code": "UNKNOWN_RELATION", "detail": kind})
    if model_output and kind == "SUPERSEDES":
        issues.append({"code": "MODEL_SUPERSEDES_FORBIDDEN", "detail": "server revision and user confirmation are required"})
    if model_output and kind not in MODEL_TYPES and kind in SERVER_TYPES:
        issues.append({"code": "MODEL_RELATION_FORBIDDEN", "detail": kind})
    for side in ("fromLocalId", "toLocalId"):
        target = relation.get(side)
        if target not in local_ids:
            issues.append({"code": "DANGLING_RELATION", "detail": target})
        if isinstance(target, str) and (target.startswith("evidence-") or target.startswith("claim-")):
            issues.append({"code": "REAL_ID_FORBIDDEN", "detail": target})
    if kind == "POTENTIAL_CONFLICT":
        issues.append({"code": "NOT_STRICT_CONTRADICTION", "detail": "potential tension is not CONTRADICTS"})
    return {"valid": not any(item["code"] not in {"NOT_STRICT_CONTRADICTION"} for item in issues), "issues": issues}
