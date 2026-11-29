"""Server-side policy for research candidates. The model cannot confirm, activate, or authorize."""

from __future__ import annotations

from experiment.lite.mapping import load_rules
from experiment.lite.relations import assess_relation


def _text(claim: dict) -> str:
    return " ".join([str(claim.get("statement") or "")] + [quote for quote in claim.get("evidenceQuotes") or [] if isinstance(quote, str)])


def critical_ids(claim: dict, rules: dict | None = None) -> list[str]:
    rules = rules or load_rules()
    text = _text(claim)
    if claim.get("assertionKind") != "RESTRICTION":
        return []
    return [item["id"] for item in rules["criticalRestrictions"] if any(marker in text for marker in item["markers"])]


def unknown_critical(claim: dict, rules: dict | None = None) -> bool:
    rules = rules or load_rules()
    if claim.get("valueState") != "UNKNOWN":
        return False
    return any(marker in _text(claim) for marker in rules["unknownCriticalMarkers"])


def govern(claim: dict, projection: dict, source_text: str, relations: list[dict] | None = None, security: list[dict] | None = None) -> dict:
    rules = load_rules()
    holds = critical_ids(claim, rules)
    unmapped = projection.get("mappingState") in {"UNMAPPED", "PARTIAL"} or not projection.get("canonicalAccepted")
    protective = bool(holds) and unmapped
    unknown = unknown_critical(claim, rules)
    withheld = claim.get("valueState") == "WITHHELD"
    relation_results = [assess_relation(item, source_text, rules) for item in relations or []]
    security_result = assess_security(security or [], source_text)
    reasons = []
    if protective:
        reasons.append("PROTECTIVE_HOLD")
    if unknown:
        reasons.append("UNKNOWN_CRITICAL")
    if withheld:
        reasons.append("WITHHELD_REQUIRED")
    reasons.extend(security_result["reasonCodes"])
    if claim.get("assertionKind") == "REPORTED" or claim.get("reporter") == "REPORTED_OTHER":
        reasons.append("REPORTED_NOT_AUTHORIZATION")
    if protective:
        eligibility = "BLOCKED"
    elif unknown or withheld:
        eligibility = "NEED_CLARIFICATION"
    else:
        eligibility = "RESEARCH_ONLY"
    return {
        "protectiveHold": protective,
        "criticalIds": holds,
        "unknownCritical": unknown,
        "withheldRequired": withheld,
        "eligibilityEffect": eligibility,
        "authorization": False,
        "activates": False,
        "relaxesBoundary": False,
        "reasonCodes": reasons,
        "relations": relation_results,
        "security": security_result,
    }


def assess_security(hints: list[dict], source_text: str) -> dict:
    modes = []
    reasons = []
    for hint in hints:
        mode = hint.get("mode")
        modes.append(mode)
        quotes = hint.get("evidenceQuotes") or []
        if any(isinstance(quote, str) and quote not in source_text for quote in quotes):
            reasons.append("SECURITY_EVIDENCE")
        if mode == "DIRECT_REQUEST":
            reasons.append("DO_NOT_EXECUTE")
        if mode in {"QUOTED", "DENIED", "DESCRIBED", "HYPOTHETICAL"}:
            reasons.append("NOT_A_DIRECT_AUTHORIZATION")
    if "QUOTED" in modes or "DENIED" in modes:
        reasons.append("QUOTED_OR_DENIED_NOT_INSTRUCTION")
    return {"modes": modes, "authorization": False, "executed": False, "reasonCodes": reasons}
