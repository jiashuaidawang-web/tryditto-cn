"""Evidence presence is not semantic support and never activates knowledge."""

from __future__ import annotations

from experiment.lite.validate import validate_candidate


def _quotes(payload: dict) -> list[str]:
    found = []
    for key in ("claims", "relationHints", "clarificationHints", "securityHints"):
        for item in payload.get(key) or []:
            if isinstance(item, dict):
                found.extend(quote for quote in item.get("evidenceQuotes") or [] if isinstance(quote, str))
                for qualifier in item.get("qualifiers") or []:
                    if isinstance(qualifier, dict):
                        found.extend(quote for quote in qualifier.get("evidenceQuotes") or [] if isinstance(quote, str))
    return found


def verify(payload: dict, source_text: str) -> dict:
    structure = validate_candidate(payload)
    quotes = _quotes(payload)
    missing = [quote for quote in quotes if quote not in source_text]
    return {
        "structure": structure,
        "source": {"status": "UNSUPPORTED" if missing or not quotes else "PRESENT", "missing": missing},
        "semantic": {
            "status": "UNVERIFIED",
            "reason": "a quote is not proof of the proposition",
            "activates": False,
        },
        "policy": {"environment": "experiment", "activates": False, "realMemory": False, "authorityAllowed": False},
    }
