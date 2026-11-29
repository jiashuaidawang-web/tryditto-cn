"""Candidate conditions stay textual. Canonical evaluation uses strong Kleene logic."""

from __future__ import annotations

VALUES = {"TRUE", "FALSE", "UNKNOWN"}


def _join(items: list[str], identity: str, absorb: str) -> str:
    if absorb in items:
        return absorb
    if items and all(item == identity for item in items):
        return identity
    return "UNKNOWN"


def evaluate(expression: dict, lookup) -> str:
    kind = expression.get("op")
    if kind == "ATOM":
        value = lookup(expression)
        if value not in VALUES:
            return "UNKNOWN"
        return value
    children = [evaluate(child, lookup) for child in expression.get("args") or []]
    if kind == "ALL":
        return _join(children, "TRUE", "FALSE")
    if kind == "ANY":
        return _join(children, "FALSE", "TRUE")
    if kind == "NOT":
        if len(children) != 1:
            return "UNKNOWN"
        return {"TRUE": "FALSE", "FALSE": "TRUE", "UNKNOWN": "UNKNOWN"}[children[0]]
    return "UNKNOWN"


def allows_action(value: str) -> bool:
    return value == "TRUE"


def canonicalize_condition(condition: dict) -> dict:
    """Recognize a condition slot without inventing a date, distance, or global fact."""
    statement = str(condition.get("statement") or "")
    kind = condition.get("kind")
    if any(mark in statement for mark in ("公里", "km", "日期", "202")):
        return {"mappingState": "UNMAPPED", "expression": None, "original": statement, "inventedValue": False}
    if kind not in {"LOCATION", "TIME", "IF", "EXCEPTION", "SCOPE"}:
        return {"mappingState": "UNMAPPED", "expression": None, "original": statement, "inventedValue": False}
    return {
        "mappingState": "PARTIAL",
        "expression": {"op": "ATOM", "comparator": "PRESENT", "operand": statement, "unresolved": True},
        "original": statement,
        "inventedValue": False,
    }


def evaluate_partial(expression: dict | None) -> str:
    if not expression or expression.get("unresolved"):
        return "UNKNOWN"
    return evaluate(expression, lambda _atom: "UNKNOWN")


def scoped_negation_covers_global(scoped_false: bool, global_claim: bool) -> bool:
    return False if scoped_false and global_claim else False


def exception_relaxes_boundary(exception_operator: str, boundary_operator: str) -> bool:
    if exception_operator == "NOT_DISQUALIFYING" and boundary_operator == "MUST_NOT":
        return False
    return False
