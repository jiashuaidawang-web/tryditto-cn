"""Strict checks for the P1-Lite candidate. A valid document is still unverified knowledge."""

from __future__ import annotations

import json
from pathlib import Path

from experiment.schema_validate import AUTHORITY_KEYS, AUTHORITY_VALUES, _check, _walk_keys

HERE = Path(__file__).resolve().parent


def load_schema() -> dict:
    return json.loads((HERE / "schema.json").read_text(encoding="utf-8"))


def _resolve(schema, root):
    if isinstance(schema, list):
        return [_resolve(item, root) for item in schema]
    if not isinstance(schema, dict):
        return schema
    if "$ref" in schema:
        pointer = schema["$ref"]
        if not pointer.startswith("#/"):
            raise ValueError(pointer)
        node = root
        for part in pointer[2:].split("/"):
            node = node[part]
        return _resolve(node, root)
    return {key: _resolve(value, root) for key, value in schema.items()}


def resolved_schema() -> dict:
    raw = load_schema()
    return _resolve(raw, raw)


def validate_candidate(payload: dict, schema: dict | None = None) -> dict:
    schema = schema or resolved_schema()
    errors: list[dict] = []
    if not isinstance(payload, dict):
        return {"valid": False, "errors": [{"code": "TYPE", "path": "$", "detail": "candidate must be an object"}]}
    authority: list[str] = []
    _walk_keys(payload, authority)
    for key in authority:
        errors.append({"code": "AUTHORITY_FIELD", "path": key, "detail": "model output cannot carry server authority"})
    _check(payload, schema, "$", errors)
    claims = payload.get("claims") if isinstance(payload.get("claims"), list) else []
    seen: dict[str, int] = {}
    for index, claim in enumerate(claims):
        if not isinstance(claim, dict):
            continue
        local_id = claim.get("localId")
        if isinstance(local_id, str):
            if local_id in seen:
                errors.append({"code": "DUPLICATE_LOCAL_ID", "path": f"$.claims[{index}].localId", "detail": local_id})
            seen[local_id] = index
        if claim.get("assertionKind") == "INFERENCE" and not claim.get("inferenceRationale"):
            errors.append({"code": "MISSING_RATIONALE", "path": f"$.claims[{index}].inferenceRationale", "detail": "INFERENCE"})
    for index, relation in enumerate(payload.get("relationHints") or []):
        if not isinstance(relation, dict):
            continue
        for side in ("fromLocalId", "toLocalId"):
            target = relation.get(side)
            if isinstance(target, str) and target not in seen:
                errors.append({"code": "DANGLING_RELATION", "path": f"$.relationHints[{index}].{side}", "detail": target})
        if relation.get("type") == "SUPERSEDES":
            errors.append({"code": "MODEL_SUPERSEDES_FORBIDDEN", "path": f"$.relationHints[{index}].type", "detail": "SUPERSEDES"})
    return {
        "valid": not errors,
        "errors": errors,
        "localIds": sorted(seen),
        "authorityKeys": sorted(AUTHORITY_KEYS),
        "authorityValues": sorted(AUTHORITY_VALUES),
    }
