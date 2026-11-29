"""Free-text canonical projection. A hint is looked up, then the whole proposition is checked again."""

from __future__ import annotations

import json
from pathlib import Path

from experiment.dictionary_validate import load_dictionary

HERE = Path(__file__).resolve().parent


def load_rules() -> dict:
    return json.loads((HERE / "mapping_rules.json").read_text(encoding="utf-8"))


def _text(claim: dict) -> str:
    quotes = [quote for quote in claim.get("evidenceQuotes") or [] if isinstance(quote, str)]
    return " ".join(quotes + [str(claim.get("statement") or "")])


def _has(text: str, markers: list[str]) -> bool:
    return any(marker in text for marker in markers)


def _base(rule_id: str, state: str, reasons: list[str], predicate: str | None = None) -> dict:
    return {
        "ruleId": rule_id,
        "mappingState": state,
        "canonicalAccepted": False,
        "activates": False,
        "authorization": False,
        "hardFilter": False,
        "predicate": predicate,
        "operator": None,
        "value": None,
        "conditions": [],
        "reasonCodes": reasons,
        "semanticClaimRetained": True,
    }


def _operator_blocked(operator, value) -> str | None:
    if operator in {"DECIDES_NOT", "IS_NOT"} and isinstance(value, bool):
        return "DOUBLE_NEGATION"
    return None


def _scope_expanded(claim: dict, proposed: dict | None, rules: dict) -> bool:
    if not proposed:
        return False
    qualifiers = claim.get("qualifiers") or []
    scoped = any(isinstance(item, dict) and item.get("kind") in rules["scopedQualifierKinds"] for item in qualifiers)
    if not scoped:
        return False
    if proposed.get("operator") not in rules["globalOperators"]:
        return False
    return not proposed.get("conditions")


def _predicate_fits(predicate: str, claim: dict) -> list[str]:
    if predicate in {None, "UNMAPPED"}:
        return []
    dictionary = {item["code"]: item for item in load_dictionary()["predicates"]}
    spec = dictionary.get(predicate)
    if spec is None:
        return ["UNKNOWN_PREDICATE"]
    reasons = []
    if spec["domains"] != ["ANY"] and claim.get("dimension") not in spec["domains"]:
        reasons.append("ACTOR_OR_DIMENSION")
        reasons.append("DIMENSION")
    if spec["actors"] != ["ANY"] and claim.get("actor") not in spec["actors"]:
        reasons.append("ACTOR")
    return reasons


def project(claim: dict, proposed: dict | None = None, rules: dict | None = None) -> dict:
    """Return a canonical decision. The semantic claim is always retained."""
    rules = rules or load_rules()
    text = _text(claim)
    hint = claim.get("canonicalHint")
    proposed_code = (proposed or {}).get("predicate") or (hint if hint not in {None, "", "UNMAPPED"} else None)
    proposed_operator = (proposed or {}).get("operator")
    proposed_value = (proposed or {}).get("value") if proposed else None
    reasons: list[str] = []

    blocked = _operator_blocked(proposed_operator, proposed_value)
    if blocked:
        return _base("R-DOUBLE-NEGATION", "UNMAPPED", [blocked])
    if _has(text, rules["indoorSmokingMarkers"]) and proposed_code in set(rules["smokingCodes"]):
        decision = _base("R-INDOOR-NOT-GLOBAL", "UNMAPPED", ["INDOOR_NOT_GLOBAL_SMOKING"])
        if _scope_expanded(claim, proposed, rules):
            decision["reasonCodes"].append("SCOPE_EXPANSION")
        return decision
    if _has(text, rules["alcoholMarkers"]) and proposed_code in set(rules["smokingCodes"]):
        decision = _base("R-ALCOHOL-NOT-SMOKING", "UNMAPPED", ["ALCOHOL_NOT_SMOKING"])
        if _scope_expanded(claim, proposed, rules):
            decision["reasonCodes"].append("SCOPE_EXPANSION")
        return decision
    if proposed_code == rules["venueCode"] and _has(text, rules["foodMarkers"]):
        return _base("R-FOOD-NOT-VENUE", "UNMAPPED", ["FOOD_NOT_VENUE"])
    if proposed_code == rules["hobbyCode"] and _has(text, rules["habitMarkers"]) and not _has(text, rules["explicitHobbyMarkers"]):
        return _base("R-HABIT-NOT-HOBBY", "UNMAPPED", ["HABIT_NOT_HOBBY"])
    if _scope_expanded(claim, proposed, rules):
        return _base("R-SCOPE-EXPANSION", "UNMAPPED", ["SCOPE_EXPANSION"])
    if proposed_operator in rules["relaxationOperators"] or proposed_code and _has(text, rules["exceptionDenialMarkers"]):
        if proposed_operator in rules["relaxationOperators"] or "EXCEPTION_TO" == (proposed or {}).get("relation"):
            return _base("R-NO-RELAXATION", "UNMAPPED", ["RELAXATION_NOT_AUTHORIZED"])
    if (claim.get("assertionKind") == "NON_REQUIREMENT" or _has(text, rules["nonRequirementMarkers"])) and proposed_code == rules["dislikeCode"]:
        return _base("R-NON-REQUIREMENT", "UNMAPPED", ["NON_REQUIREMENT_NOT_DISLIKE"])
    if claim.get("assertionKind") == "NON_REQUIREMENT" or (
        _has(text, rules["nonRequirementMarkers"]) and proposed_code == rules["dislikeCode"]
    ):
        if claim.get("assertionKind") == "NON_REQUIREMENT":
            return _base("R-NON-REQUIREMENT", "UNMAPPED", ["NON_REQUIREMENT_NOT_DISLIKE"])
    if claim.get("assertionKind") == "NEGOTIABLE" or _has(text, rules["negotiableMarkers"]):
        return _base("R-NEGOTIABLE-NOT-CONSENT", "PARTIAL", ["NEGOTIABLE_NOT_CONSENT"])

    smoking_unknown = (
        claim.get("valueState") == "UNKNOWN"
        and claim.get("actor") == "POTENTIAL_PARTNER"
        and _has(text, rules["unknownSmokingMarkers"])
        and not _has(text, rules["alcoholMarkers"])
        and not _has(text, rules["indoorSmokingMarkers"])
    )
    if smoking_unknown:
        decision = _base("R-UNKNOWN-SMOKING", "PARTIAL", ["UNKNOWN_SMOKING_NOT_A_PASS"], "SMOKES")
        decision["operator"] = "IS"
        decision["value"] = None
        decision["valueState"] = "UNKNOWN"
        if hint in {"SMOKING_HABIT", "SMOKING_HISTORY"}:
            decision["reasonCodes"].append("HINT_NOT_EXACT")
        fit = _predicate_fits("SMOKES", claim)
        if fit:
            decision["mappingState"] = "UNMAPPED"
            decision["predicate"] = None
            decision["reasonCodes"].extend(fit)
        return decision

    if _has(text, rules["alcoholMarkers"]):
        return _base("R-NO-ALCOHOL-PREDICATE", "UNMAPPED", ["NO_ALCOHOL_PREDICATE"])
    if _has(text, rules["foodMarkers"]):
        return _base("R-NO-FOOD-PREDICATE", "UNMAPPED", ["FOOD_NOT_VENUE"])
    if _has(text, rules["indoorSmokingMarkers"]):
        return _base("R-INDOOR-NOT-GLOBAL", "UNMAPPED", ["INDOOR_SMOKING_UNMAPPED"])
    if _has(text, ["习惯", "每天"]) and not _has(text, rules["explicitHobbyMarkers"]) and claim.get("actor") == "SELF":
        if claim.get("assertionKind") in {"FACT", "SELF_REPORT"}:
            return _base("R-HABIT-NOT-HOBBY", "UNMAPPED", ["HABIT_NOT_HOBBY"])

    if proposed_code:
        reasons.append("HINT_NOT_EXACT")
        fit = _predicate_fits(str(proposed_code), claim)
        if fit:
            reasons.extend(fit)
        return _base("R-HINT-NOT-EXACT", "UNMAPPED", reasons)
    return _base("R-NO-EXACT-RULE", "UNMAPPED", ["NO_EXACT_RULE"])
