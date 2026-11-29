"""Five separate checks. Text equality never makes a claim supported or active."""

from __future__ import annotations

from experiment.dictionary_validate import validate_claim
from experiment.schema_validate import validate_candidate


def _quotes(payload: dict) -> list[str]:
    found = []
    for claim in payload.get("claims") or []:
        if isinstance(claim, dict):
            found.extend(quote for quote in claim.get("evidenceQuotes") or [] if isinstance(quote, str))
    return found


def validate_evidence(payload: dict, source_text: str, schema: dict | None = None) -> dict:
    structure = validate_candidate(payload, schema)
    quotes = _quotes(payload)
    missing = [quote for quote in quotes if quote not in source_text]
    source = {"status": "UNSUPPORTED" if missing or not quotes else "PRESENT", "missing": missing}
    semantic = {
        "status": "UNVERIFIED",
        "reason": "a quote or an identical object does not establish the whole claim",
        "activates": False,
    }
    mapping = [validate_claim(claim) for claim in payload.get("claims") or [] if isinstance(claim, dict)]
    policy = {
        "environment": "experiment",
        "activates": False,
        "realMemory": False,
        "authorityAllowed": structure["valid"] and not any(item["code"] == "AUTHORITY_FIELD" for item in structure["errors"]),
    }
    return {
        "structure": structure,
        "source": source,
        "semantic": semantic,
        "canonical": mapping,
        "policy": policy,
    }
