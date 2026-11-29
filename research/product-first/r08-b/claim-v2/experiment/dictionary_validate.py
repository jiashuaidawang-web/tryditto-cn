"""Predicate checks. Undefined business combinations stay NEEDS_CONFIRMATION."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT = Path(__file__).resolve().parent
VALUE_STATES = {"KNOWN", "UNKNOWN", "UNDETERMINED", "NO_PREFERENCE", "WITHHELD", "NOT_APPLICABLE"}


def load_dictionary() -> dict:
    return json.loads((ROOT / "predicate-dictionary.json").read_text(encoding="utf-8"))


def load_constraints() -> dict:
    return json.loads((EXPERIMENT / "operator-constraints.json").read_text(encoding="utf-8"))


def _json_type(value) -> str:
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
    return "null"


def validate_claim(claim: dict, dictionary: dict | None = None, constraints: dict | None = None) -> dict:
    dictionary = dictionary or load_dictionary()
    constraints = constraints or load_constraints()
    predicates = {item["code"]: item for item in dictionary["predicates"]}
    rules = {item["predicate"]: item for item in dictionary.get("rules") or []}
    issues = []
    code = claim.get("predicateCode")
    predicate = predicates.get(code)
    if predicate is None:
        return {"status": "REJECT", "issues": [{"code": "UNKNOWN_PREDICATE", "detail": code}]}
    domains = predicate["domains"]
    if domains != ["ANY"] and claim.get("dimension") not in domains:
        issues.append({"code": "DIMENSION", "decision": "REJECT", "detail": claim.get("dimension")})
    actors = predicate["actors"]
    if actors != ["ANY"] and claim.get("actor") not in actors:
        issues.append({"code": "ACTOR", "decision": "REJECT", "detail": claim.get("actor")})
    operator = claim.get("operator")
    rule = rules.get(code)
    if rule and operator not in rule["operators"]:
        issues.append({"code": "OPERATOR", "decision": "REJECT", "detail": operator})
    elif rule is None:
        issues.append({"code": "OPERATOR", "decision": "NEEDS_CONFIRMATION", "detail": operator})
    value_state = claim.get("valueState")
    if value_state not in VALUE_STATES:
        issues.append({"code": "VALUE_STATE", "decision": "REJECT", "detail": value_state})
    value = claim.get("value")
    if value_state == "KNOWN":
        if value is None:
            issues.append({"code": "VALUE", "decision": "REJECT", "detail": "KNOWN requires a value"})
        else:
            spec = constraints["valueTypes"].get(predicate["valueType"])
            if spec is None:
                issues.append({"code": "VALUE_TYPE", "decision": "NEEDS_CONFIRMATION", "detail": predicate["valueType"]})
            elif _json_type(value) not in spec["jsonTypes"]:
                issues.append({"code": "VALUE_TYPE", "decision": "REJECT", "detail": _json_type(value)})
            elif not spec["closed"]:
                issues.append({"code": "VALUE_TYPE", "decision": "NEEDS_CONFIRMATION", "detail": "closed enum is not defined"})
    elif value is not None:
        issues.append({"code": "VALUE", "decision": "REJECT", "detail": "non-KNOWN value must be null"})
    for constraint in constraints["hardOperatorConstraints"]:
        if operator == constraint["operator"] and value is not None and _json_type(value) == constraint["valueJsonType"]:
            issues.append({"code": "DOUBLE_NEGATION", "decision": "REJECT", "detail": constraint["reason"]})
    if code == "UNMAPPED" and claim.get("mappingState") != "UNMAPPED":
        issues.append({"code": "MAPPING", "decision": "REJECT", "detail": "UNMAPPED predicate requires mappingState UNMAPPED"})
    if not isinstance(claim.get("conditions"), list):
        issues.append({"code": "CONDITION", "decision": "REJECT", "detail": "conditions must be a list"})
    issues.append({"code": "MODALITY", "decision": "NEEDS_CONFIRMATION", "detail": claim.get("modality")})
    status = "REJECT" if any(item["decision"] == "REJECT" for item in issues) else "NEEDS_CONFIRMATION"
    return {"status": status, "issues": issues}


def dictionary_report() -> dict:
    dictionary = load_dictionary()
    constraints = load_constraints()
    rules = {item["predicate"] for item in dictionary["rules"]}
    missing = [item["code"] for item in dictionary["predicates"] if item["code"] not in rules]
    open_types = sorted(key for key, spec in constraints["valueTypes"].items() if not spec["closed"])
    return {
        "status": constraints["status"],
        "predicateCount": len(dictionary["predicates"]),
        "predicatesWithOperatorRules": sorted(rules),
        "predicatesWithoutOperatorRules": missing,
        "openValueTypes": open_types,
        "modalityMatrix": "NEEDS_CONFIRMATION",
    }
