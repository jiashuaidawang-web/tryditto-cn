"""Bilateral eligibility for V2. Reason sets are complete and swap-stable."""

from __future__ import annotations

from datetime import date

from questionnaire.intent import assess_intent
from questionnaire.validate import age_years, error_codes, parse_iso_date

GENDER_LABEL = {"Man": "Men", "Woman": "Women", "Nonbinary": "Nonbinary"}
SAFETY = {"UNDERAGE", "CONSENT", "BLOCKED", "TARGET", "BOUNDARY", "INVALID_PROFILE", "AGE_RANGE", "HEIGHT_RANGE"}
CLARIFY = {
    "BOUNDARY_UNKNOWN",
    "INTENT_UNCERTAIN",
    "INTENT_UNKNOWN",
    "INTENT_HYPOTHESIS_UNCONFIRMED",
    "AGE_PREFERENCE_UNKNOWN",
    "HEIGHT_PREFERENCE_UNKNOWN",
    "TARGET_UNKNOWN",
}


def _decision(reasons: set[str]) -> str:
    if reasons & SAFETY:
        return "INELIGIBLE"
    if reasons & CLARIFY:
        return "NEED_CLARIFICATION"
    if "INTENT_HYPOTHESIS_INCOMPATIBLE" in reasons:
        return "NOT_RECOMMENDED_UNDER_HYPOTHESIS"
    return "ELIGIBLE"


def _target_direction(seeker: dict, candidate: dict) -> str:
    prefs = seeker["answers"].get("expectedGender", [])
    if not isinstance(prefs, list):
        return "UNKNOWN"
    if "Everyone" in prefs:
        return "MATCH"
    gender = candidate["answers"].get("gender")
    label = GENDER_LABEL.get(gender)
    if label is None:
        return "UNKNOWN"
    return "MATCH" if label in prefs else "MISS"


def _boundary_reasons(left: dict, right: dict) -> set[str]:
    reasons = set()
    for owner, other in ((left, right), (right, left)):
        if owner["context"].get("confirmedNoSmoking") is not True:
            continue
        state = other["context"].get("smoking", None)
        present = "smoking" in other["context"]
        if not present:
            reasons.add("BOUNDARY_UNKNOWN")
        elif state is True:
            reasons.add("BOUNDARY")
        elif state is False:
            continue
        elif state == "WITHHELD":
            reasons.add("BOUNDARY_UNKNOWN")
        else:
            reasons.add("INVALID_PROFILE")
    return reasons


def _range_state(value) -> str:
    if isinstance(value, list) and len(value) == 2 and all(type(item) is int for item in value) and value[0] <= value[1]:
        return "RANGE"
    if value == "I don't care about height":
        return "NO_PREFERENCE"
    return "UNKNOWN"


def _numeric_preference(owner: dict, other: dict, field: str, other_value, hard_code: str, soft_code: str, unknown: str, mode: str) -> tuple[set[str], list[dict]]:
    reasons: set[str] = set()
    findings: list[dict] = []
    raw = owner["answers"].get(field, None)
    present = field in owner["answers"]
    state = _range_state(raw) if present else "UNKNOWN"
    if state == "NO_PREFERENCE":
        return reasons, findings
    owner_id = owner["id"]
    other_id = other["id"]
    if state != "RANGE" or other_value is None:
        if mode == "hard":
            reasons.add(unknown)
        else:
            findings.append({"code": unknown, "ownerId": owner_id, "subjectId": other_id})
        return reasons, findings
    low, high = raw
    if other_value < low or other_value > high:
        if mode == "hard":
            reasons.add(hard_code)
        else:
            findings.append({"code": soft_code, "ownerId": owner_id, "subjectId": other_id})
    return reasons, findings


def assess_pair(left: dict, right: dict, as_of: date, matrix: dict, age_mode: str, height_mode: str) -> dict:
    if age_mode not in {"soft", "hard"} or height_mode not in {"soft", "hard"}:
        raise ValueError("age and height modes must be soft or hard")
    reasons: set[str] = set()
    for person in (left, right):
        if error_codes(person.get("findings", [])):
            reasons.add("INVALID_PROFILE")
        born = parse_iso_date(person["answers"].get("birthday"))
        if born is None or born > as_of:
            reasons.add("INVALID_PROFILE")
        elif age_years(as_of, born) < 18:
            reasons.add("UNDERAGE")
        context = person["context"]
        if context.get("consent") != "GRANTED" or context.get("active") is not True:
            reasons.add("CONSENT")
    if left["id"] in right["context"].get("blocked", []) or right["id"] in left["context"].get("blocked", []):
        reasons.add("BLOCKED")

    directions = (_target_direction(left, right), _target_direction(right, left))
    if "MISS" in directions:
        reasons.add("TARGET")
    elif "UNKNOWN" in directions:
        reasons.add("TARGET_UNKNOWN")

    reasons |= _boundary_reasons(left, right)

    goals_left = left["answers"].get("relationshipLooking", [])
    goals_right = right["answers"].get("relationshipLooking", [])
    intent = assess_intent(goals_left if isinstance(goals_left, list) else [], goals_right if isinstance(goals_right, list) else [], matrix)
    if intent["reason"]:
        reasons.add(intent["reason"])

    preferences: list[dict] = []
    for owner, other in ((left, right), (right, left)):
        born = parse_iso_date(other["answers"].get("birthday"))
        other_age = None if born is None or born > as_of else age_years(as_of, born)
        other_height = other["answers"].get("height")
        if type(other_height) is not int:
            other_height = None
        age_reasons, age_findings = _numeric_preference(
            owner, other, "expectedAgeRange", other_age, "AGE_RANGE", "AGE_OUTSIDE_RANGE", "AGE_PREFERENCE_UNKNOWN", age_mode
        )
        height_reasons, height_findings = _numeric_preference(
            owner, other, "heightRange", other_height, "HEIGHT_RANGE", "HEIGHT_OUTSIDE_RANGE", "HEIGHT_PREFERENCE_UNKNOWN", height_mode
        )
        reasons |= age_reasons | height_reasons
        preferences.extend(age_findings)
        preferences.extend(height_findings)

    preference_codes = [item["code"] for item in preferences]
    return {
        "pair": [left["id"], right["id"]],
        "ageMode": age_mode,
        "heightMode": height_mode,
        "constraintPolicy": "EXPERIMENT_CONFIGURATION_NOT_ORIGINAL_RULE",
        "decision": _decision(reasons),
        "reasons": sorted(reasons),
        "preferenceFindings": sorted(preferences, key=lambda item: (item["code"], item["ownerId"], item["subjectId"])),
        "preferenceCodes": sorted(preference_codes),
        "intent": intent,
        "dealbreakersParsed": False,
        "genderLabelCorrespondence": "LABEL_READING_NOT_AN_OBSERVED_MATCH_DECISION",
    }
