"""Bilateral eligibility for V2. Reason sets are complete and swap-stable."""

from __future__ import annotations

from datetime import date

from questionnaire.intent import assess_intent
from questionnaire.validate import age_years, error_codes, parse_iso_date, validate_record

GENDER_LABEL = {"Man": "Men", "Woman": "Women", "Nonbinary": "Nonbinary"}
SAFETY = {"UNDERAGE", "CONSENT", "BLOCKED", "TARGET", "BOUNDARY", "INVALID_PROFILE", "AGE_RANGE", "HEIGHT_RANGE", "SELF_PAIR", "DUPLICATE_ID"}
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
    answers = seeker.get("answers") if isinstance(seeker, dict) else None
    other = candidate.get("answers") if isinstance(candidate, dict) else None
    if not isinstance(answers, dict) or not isinstance(other, dict):
        return "UNKNOWN"
    prefs = answers.get("expectedGender", [])
    if not isinstance(prefs, list) or any(not isinstance(item, str) for item in prefs):
        return "UNKNOWN"
    if "Everyone" in prefs:
        return "MATCH"
    gender = other.get("gender")
    if not isinstance(gender, str):
        return "UNKNOWN"
    label = GENDER_LABEL.get(gender)
    if label is None:
        return "UNKNOWN"
    return "MATCH" if label in prefs else "MISS"


def _boundary_reasons(left: dict, right: dict) -> set[str]:
    reasons = set()
    for owner, other in ((left, right), (right, left)):
        owner_context = owner.get("context") if isinstance(owner, dict) else None
        other_context = other.get("context") if isinstance(other, dict) else None
        if not isinstance(owner_context, dict) or owner_context.get("confirmedNoSmoking") is not True:
            continue
        if not isinstance(other_context, dict) or "smoking" not in other_context:
            reasons.add("BOUNDARY_UNKNOWN")
            continue
        state = other_context.get("smoking")
        if state is True:
            reasons.add("BOUNDARY")
        elif state is False:
            continue
        elif state == "WITHHELD":
            reasons.add("BOUNDARY_UNKNOWN")
        else:
            reasons.add("INVALID_PROFILE")
    return reasons


def _range_state(value, bounds: tuple[int, int]) -> str:
    """Use a numeric interval only when it is a legal answered range. Opt-out stays separate."""
    if value == "I don't care about height":
        return "NO_PREFERENCE"
    low_bound, high_bound = bounds
    if (
        isinstance(value, list)
        and len(value) == 2
        and all(type(item) is int for item in value)
        and low_bound <= value[0] <= value[1] <= high_bound
    ):
        return "RANGE"
    return "UNKNOWN"


def _numeric_preference(owner: dict, other: dict, field: str, other_value, hard_code: str, soft_code: str, unknown: str, mode: str, bounds: tuple[int, int]) -> tuple[set[str], list[dict]]:
    reasons: set[str] = set()
    findings: list[dict] = []
    raw = owner["answers"].get(field, None)
    present = field in owner["answers"]
    state = _range_state(raw, bounds) if present else "UNKNOWN"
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


def _load_gate_record(person, catalog: dict, options: dict, as_of: date) -> tuple[dict, list[dict]]:
    """Recompute validation from answers and context. Caller-supplied findings are ignored."""
    if not isinstance(person, dict):
        return {"id": None, "answers": {}, "context": {}}, [_finding_invalid("record")]
    checked = validate_record(person, catalog, options, as_of)
    record = {
        "id": person.get("id"),
        "answers": person.get("answers") if isinstance(person.get("answers"), dict) else {},
        "context": person.get("context") if isinstance(person.get("context"), dict) else {},
    }
    findings = checked["findings"]
    return record, findings


def _finding_invalid(field: str) -> dict:
    return {"code": "INVALID_PROFILE", "severity": "error", "field": field, "detail": "Profile shape is not usable."}


def assess_pair(left: dict, right: dict, as_of: date, matrix: dict, age_mode: str, height_mode: str, *, catalog: dict, options: dict) -> dict:
    """V2 compatibility entry. It revalidates both records and does not read a purpose.

    Historical V2 expectations stay on this entry. Publication purpose is assess_for_purpose.
    """
    if age_mode not in {"soft", "hard"} or height_mode not in {"soft", "hard"}:
        return _closed("INVALID_PROFILE", "age and height modes must be soft or hard")
    if not isinstance(catalog, dict) or not isinstance(options, dict):
        return _closed("UNVALIDATED_PROFILE", "catalog and options are required")
    left_record, left_findings = _load_gate_record(left, catalog, options, as_of)
    right_record, right_findings = _load_gate_record(right, catalog, options, as_of)
    return _gate(left_record, right_record, left_findings, right_findings, as_of, matrix, age_mode, height_mode)


def _closed(reason: str, detail: str) -> dict:
    return {
        "pair": [None, None],
        "decision": "FAIL_CLOSED",
        "reasons": [reason],
        "preferenceFindings": [],
        "preferenceCodes": [],
        "directionFindings": [],
        "intent": {"status": "UNKNOWN", "domain": "UNCERTAIN", "reason": reason, "sharedConcreteGoals": []},
        "detail": detail,
        "publishable": False,
        "formalInvitation": False,
        "qualityPassed": False,
        "eligibilityIsNotPublication": True,
        "suppliedFindingsUsed": False,
    }


def _gate(left: dict, right: dict, left_findings: list, right_findings: list, as_of: date, matrix: dict, age_mode: str, height_mode: str) -> dict:
    reasons: set[str] = set()
    if left.get("id") and left.get("id") == right.get("id"):
        reasons.add("SELF_PAIR")
    for person, findings in ((left, left_findings), (right, right_findings)):
        if error_codes(findings):
            reasons.add("INVALID_PROFILE")
        answers = person.get("answers") if isinstance(person.get("answers"), dict) else {}
        context = person.get("context") if isinstance(person.get("context"), dict) else {}
        born = parse_iso_date(answers.get("birthday"))
        if born is None or born > as_of:
            reasons.add("INVALID_PROFILE")
        elif age_years(as_of, born) < 18:
            reasons.add("UNDERAGE")
        if context.get("consent") != "GRANTED" or context.get("active") is not True:
            reasons.add("CONSENT")
    left_blocked = left.get("context", {}).get("blocked") if isinstance(left.get("context"), dict) else None
    right_blocked = right.get("context", {}).get("blocked") if isinstance(right.get("context"), dict) else None
    if isinstance(left_blocked, list) and right.get("id") in left_blocked:
        reasons.add("BLOCKED")
    if isinstance(right_blocked, list) and left.get("id") in right_blocked:
        reasons.add("BLOCKED")
    if not isinstance(left_blocked, list) or not isinstance(right_blocked, list):
        reasons.add("INVALID_PROFILE")

    direction_findings = [
        {"ownerId": left.get("id"), "candidateId": right.get("id"), "state": _target_direction(left, right)},
        {"ownerId": right.get("id"), "candidateId": left.get("id"), "state": _target_direction(right, left)},
    ]
    states = {item["state"] for item in direction_findings}
    if "MISS" in states:
        reasons.add("TARGET")
    if "UNKNOWN" in states:
        reasons.add("TARGET_UNKNOWN")

    reasons |= _boundary_reasons(left, right)

    goals_left = _concrete_goal_list(left.get("answers"))
    goals_right = _concrete_goal_list(right.get("answers"))
    if goals_left is None or goals_right is None:
        reasons.add("INVALID_PROFILE")
        intent = {
            "status": "UNKNOWN",
            "domain": "UNCERTAIN",
            "reason": "INTENT_UNKNOWN",
            "sharedConcreteGoals": [],
            "matrixId": matrix.get("id") if isinstance(matrix, dict) else None,
            "matrixStatus": matrix.get("status") if isinstance(matrix, dict) else None,
            "leftConcrete": [],
            "rightConcrete": [],
        }
    else:
        intent = assess_intent(goals_left, goals_right, matrix)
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
            owner, other, "expectedAgeRange", other_age, "AGE_RANGE", "AGE_OUTSIDE_RANGE", "AGE_PREFERENCE_UNKNOWN", age_mode, (18, 50)
        )
        height_reasons, height_findings = _numeric_preference(
            owner, other, "heightRange", other_height, "HEIGHT_RANGE", "HEIGHT_OUTSIDE_RANGE", "HEIGHT_PREFERENCE_UNKNOWN", height_mode, (130, 240)
        )
        reasons |= age_reasons | height_reasons
        preferences.extend(age_findings)
        preferences.extend(height_findings)

    preference_codes = [item["code"] for item in preferences]
    return {
        "pair": [left.get("id"), right.get("id")],
        "ageMode": age_mode,
        "heightMode": height_mode,
        "constraintPolicy": "EXPERIMENT_CONFIGURATION_NOT_ORIGINAL_RULE",
        "decision": _decision(reasons),
        "reasons": sorted(reasons),
        "preferenceFindings": sorted(preferences, key=lambda item: (item["code"], item["ownerId"], item["subjectId"])),
        "preferenceCodes": sorted(preference_codes),
        "directionFindings": direction_findings,
        "intent": intent,
        "dealbreakersParsed": False,
        "genderLabelCorrespondence": "LABEL_READING_NOT_AN_OBSERVED_MATCH_DECISION",
        "suppliedFindingsUsed": False,
        "publishable": False,
        "formalInvitation": False,
        "qualityPassed": False,
        "eligibilityIsNotPublication": True,
    }


def _concrete_goal_list(answers) -> list[str] | None:
    if not isinstance(answers, dict):
        return None
    raw = answers.get("relationshipLooking", [])
    if not isinstance(raw, list) or any(not isinstance(item, str) for item in raw):
        return None
    return raw


def assess_for_purpose(
    left,
    right,
    purpose: str,
    *,
    as_of: date,
    matrix: dict,
    age_mode: str,
    height_mode: str,
    catalog: dict,
    options: dict,
    matrix_document: dict,
    constraints: dict,
    current_left,
    current_right,
) -> dict:
    """Purpose-aware gate. It accepts only validator-issued receipts and fail-closes otherwise.

    assess_pair remains the V2 adapter: it revalidates raw records and does not read a purpose.
    A passing gate is not relationship quality and is not permission to publish.
    """
    from questionnaire.profile import ValidatedProfile, config_fingerprint
    from questionnaire.purpose import PURPOSES, judge_purpose

    if type(left) is not ValidatedProfile or type(right) is not ValidatedProfile:
        return _closed("UNVALIDATED_PROFILE", "a caller-supplied finding list or boolean is not a validation receipt")
    if purpose not in PURPOSES:
        return _closed("UNKNOWN_PURPOSE", "match purpose must be explicit")
    if age_mode not in {"soft", "hard"} or height_mode not in {"soft", "hard"}:
        return _closed("INVALID_PROFILE", "age and height modes must be soft or hard")
    if not all(isinstance(item, dict) for item in (catalog, options, matrix_document, constraints)):
        return _closed("UNVALIDATED_PROFILE", "decision config is incomplete")
    live_hash = config_fingerprint(catalog, options, matrix_document, constraints, age_mode, height_mode, as_of)
    problems = []
    for profile, current in ((left, current_left), (right, current_right)):
        problem = profile.rejection(current, catalog.get("version"), live_hash)
        if problem and problem not in problems:
            problems.append(problem)
    if problems:
        closed = _closed(problems[0], "validation receipt does not match the presented record, snapshot, or config")
        closed["reasons"] = sorted(set(problems))
        return closed
    fresh_left = validate_record(current_left, catalog, options, as_of)
    fresh_right = validate_record(current_right, catalog, options, as_of)
    if not fresh_left["inputValid"] or not fresh_right["inputValid"]:
        return _closed("INVALID_PROFILE", "authoritative records failed validation")
    gate = _gate(left.snapshot, right.snapshot, fresh_left["findings"], fresh_right["findings"], as_of, matrix, age_mode, height_mode)
    if left.user_id == right.user_id and left.source_hash != right.source_hash:
        reasons = set(gate["reasons"])
        reasons.add("DUPLICATE_ID")
        gate["reasons"] = sorted(reasons)
        gate["decision"] = _decision(reasons)
    fit = judge_purpose(gate["intent"], purpose, matrix)
    if gate["decision"] == "INELIGIBLE":
        fit["purposeFit"] = "BLOCKED_BY_GATE"
    gate.update(fit)
    gate["matchPurpose"] = purpose
    gate["mayEnterFurtherEvaluation"] = gate["decision"] == "ELIGIBLE" and gate["purposeFit"] == "PROCEED_TO_EVALUATION"
    gate["publishable"] = False
    gate["formalInvitation"] = False
    gate["qualityPassed"] = False
    gate["eligibilityIsNotPublication"] = True
    return gate
