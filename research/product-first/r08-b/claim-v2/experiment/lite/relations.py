"""Relation hints stay untrusted. An exception that the text denies is rejected."""

from __future__ import annotations

from experiment.lite.mapping import load_rules


def assess_relation(relation: dict, source_text: str, rules: dict | None = None) -> dict:
    rules = rules or load_rules()
    quotes = [quote for quote in relation.get("evidenceQuotes") or [] if isinstance(quote, str)]
    missing = [quote for quote in quotes if quote not in source_text]
    reasons = []
    if relation.get("type") not in rules["relationTypes"]:
        reasons.append("RELATION_TYPE")
    if not quotes or missing:
        reasons.append("EVIDENCE")
    if relation.get("type") == "EXCEPTION_TO":
        if not any(marker in source_text for marker in ("例外",)):
            reasons.append("UNSUPPORTED_EXCEPTION")
        if any(marker in source_text for marker in rules["exceptionDenialMarkers"]):
            reasons.append("EXCEPTION_DENIED")
    if relation.get("type") == "DEPENDS_ON" and "EVIDENCE" not in reasons:
        reasons.append("DEPENDENCY_NOT_VERIFIED")
    if relation.get("type") == "REFINES" and "EVIDENCE" not in reasons:
        reasons.append("REFINEMENT_NOT_VERIFIED")
    return {
        "accepted": False,
        "relaxesBoundary": False,
        "authorization": False,
        "reasonCodes": reasons or ["RELATION_HINT_ONLY"],
        "missingEvidence": missing,
    }
