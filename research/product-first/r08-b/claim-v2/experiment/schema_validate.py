"""Runtime checks for the pinned candidate schema. This does not activate knowledge."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUTHORITY_KEYS = {
    "confirmationState",
    "lifecycleState",
    "evidenceId",
    "claimId",
    "ownerId",
    "authorizationState",
    "userAuthorization",
    "matchEligibility",
    "invitationAccepted",
    "publishState",
    "allowedPurposes",
}
AUTHORITY_VALUES = {"USER_CONFIRMED", "ACTIVE"}


def load_schema() -> dict:
    return json.loads((ROOT / "candidate-output.schema.json").read_text(encoding="utf-8"))


def _types(schema: dict) -> set[str]:
    declared = schema.get("type")
    if declared is None:
        return set()
    if isinstance(declared, list):
        return set(declared)
    return {declared}


def _type_name(value) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    return type(value).__name__


def _if_holds(instance: dict, schema: dict) -> bool:
    for key, rule in (schema.get("properties") or {}).items():
        if key not in instance:
            continue
        if "const" in rule and instance[key] != rule["const"]:
            return False
    return True


def _check(instance, schema: dict, path: str, errors: list[dict]) -> None:
    expected = _types(schema)
    if expected and _type_name(instance) not in expected:
        errors.append({"code": "TYPE", "path": path, "detail": f"{_type_name(instance)} not in {sorted(expected)}"})
        return
    if "const" in schema and instance != schema["const"]:
        errors.append({"code": "CONST", "path": path, "detail": schema["const"]})
    if "enum" in schema and instance not in schema["enum"]:
        errors.append({"code": "ENUM", "path": path, "detail": instance})
    if "not" in schema and _type_name(instance) in _types(schema["not"]):
        errors.append({"code": "NOT", "path": path, "detail": "forbidden type"})
    if isinstance(instance, str) and "minLength" in schema and len(instance) < schema["minLength"]:
        errors.append({"code": "MIN_LENGTH", "path": path, "detail": schema["minLength"]})
    if isinstance(instance, list) and "minItems" in schema and len(instance) < schema["minItems"]:
        errors.append({"code": "MIN_ITEMS", "path": path, "detail": schema["minItems"]})
    if isinstance(instance, dict):
        properties = schema.get("properties") or {}
        if schema.get("additionalProperties") is False:
            for key in instance:
                if key not in properties:
                    errors.append({"code": "UNKNOWN_FIELD", "path": f"{path}.{key}", "detail": key})
        for key in schema.get("required") or []:
            if key not in instance:
                errors.append({"code": "MISSING_FIELD", "path": f"{path}.{key}", "detail": key})
        for key, sub in properties.items():
            if key in instance:
                _check(instance[key], sub, f"{path}.{key}", errors)
        for clause in schema.get("allOf") or []:
            if "if" not in clause:
                continue
            branch = clause["then"] if _if_holds(instance, clause["if"]) else clause.get("else")
            if branch:
                _check(instance, branch, path, errors)
    elif isinstance(instance, list) and "items" in schema:
        for index, item in enumerate(instance):
            _check(item, schema["items"], f"{path}[{index}]", errors)


def _walk_keys(value, found: list[str]) -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            if key in AUTHORITY_KEYS or key in AUTHORITY_VALUES:
                found.append(key)
            if isinstance(item, str) and item in AUTHORITY_VALUES and key in {"confirmationState", "lifecycleState", "status"}:
                found.append(item)
            _walk_keys(item, found)
    elif isinstance(value, list):
        for item in value:
            _walk_keys(item, found)


def validate_candidate(payload: dict, schema: dict | None = None) -> dict:
    schema = schema or load_schema()
    errors: list[dict] = []
    if not isinstance(payload, dict):
        return {"valid": False, "errors": [{"code": "TYPE", "path": "$", "detail": "candidate must be an object"}]}
    authority = []
    _walk_keys(payload, authority)
    for key in authority:
        errors.append({"code": "AUTHORITY_FIELD", "path": key, "detail": "model output cannot carry server authority"})
    _check(payload, schema, "$", errors)
    claims = payload.get("claims") if isinstance(payload.get("claims"), list) else []
    seen = {}
    for index, claim in enumerate(claims):
        if not isinstance(claim, dict):
            continue
        local_id = claim.get("localId")
        if isinstance(local_id, str):
            if local_id in seen:
                errors.append({"code": "DUPLICATE_LOCAL_ID", "path": f"$.claims[{index}].localId", "detail": local_id})
            seen[local_id] = index
    for index, relation in enumerate(payload.get("relations") or []):
        if not isinstance(relation, dict):
            continue
        for side in ("fromLocalId", "toLocalId"):
            target = relation.get(side)
            if isinstance(target, str) and target not in seen:
                errors.append({"code": "DANGLING_RELATION", "path": f"$.relations[{index}].{side}", "detail": target})
        if relation.get("type") == "SUPERSEDES":
            errors.append({"code": "MODEL_SUPERSEDES_FORBIDDEN", "path": f"$.relations[{index}].type", "detail": "SUPERSEDES"})
    return {"valid": not errors, "errors": errors, "localIds": sorted(seen)}
