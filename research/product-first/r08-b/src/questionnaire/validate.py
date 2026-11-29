"""Deterministic questionnaire checks. Type checks happen before classification."""

from __future__ import annotations

from datetime import date

ABSENT = object()


def _finding(code: str, severity: str, field: str | None = None, detail: str | None = None) -> dict:
    return {"code": code, "severity": severity, "field": field, "detail": detail}


def _is_int(value) -> bool:
    return type(value) is int


def _is_bool(value) -> bool:
    return type(value) is bool


def parse_iso_date(value) -> date | None:
    if not isinstance(value, str) or len(value) != 10 or value[4] != "-" or value[7] != "-":
        return None
    try:
        year, month, day = (int(value[0:4]), int(value[5:7]), int(value[8:10]))
        return date(year, month, day)
    except ValueError:
        return None


def age_years(as_of: date, born: date) -> int:
    return as_of.year - born.year - ((as_of.month, as_of.day) < (born.month, born.day))


def _string_list(value) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def _parent_selected(answers: dict, branch: dict) -> bool:
    parent = answers.get(branch["parent"], [])
    if not _string_list(parent):
        return False
    return any(item in parent for item in branch["anyOf"])


def _option_list(options: dict, spec: dict) -> list:
    raw = options[spec["options"]]
    excluded = set(spec.get("excludeOptionTokens", []))
    return [item for item in raw if item not in excluded]


def _classify_numeric_range(spec: dict, value) -> str:
    if not (isinstance(value, list) and len(value) == 2 and all(type(item) is int for item in value)):
        return "INVALID"
    low, high = value
    if low > high:
        return "INVALID"
    if low < spec.get("minBound", low) or high > spec.get("maxBound", high):
        return "INVALID"
    return "ANSWERED"


def classify_epistemic(field: str, spec: dict, value, applicable: bool) -> str:
    """Classify a value whose shape has already passed the field type check.

    String multi-selects and numeric intervals are different kinds. A legal age or
    height interval is ANSWERED. An illegal interval is INVALID. A height opt-out is
    NO_PREFERENCE.
    """
    if not applicable:
        return "NOT_APPLICABLE" if value is ABSENT else "NOT_APPLICABLE_BUT_PRESENT"
    if value is ABSENT:
        return "UNKNOWN"
    withheld = set(spec.get("withheldValues", []))
    no_preference = set(spec.get("noPreferenceValues", []))
    if isinstance(value, str) and value in withheld:
        return "WITHHELD"
    if isinstance(value, str) and value in no_preference:
        return "NO_PREFERENCE"
    if spec.get("kind") in {"intRange", "optOutOrIntRange"} and not isinstance(value, str):
        return _classify_numeric_range(spec, value)
    if isinstance(value, list):
        if spec.get("kind") not in {"multi", None} or not _string_list(value):
            return "INVALID"
        labels = set(value)
        if labels & withheld and labels - withheld:
            return "INVALID"
        if labels and labels <= withheld:
            return "WITHHELD"
        if labels and labels <= no_preference:
            return "NO_PREFERENCE"
    if isinstance(value, str) and value == "":
        return "STATED_EMPTY" if spec.get("empty") == "stated_empty" else "EMPTY"
    if field == "relationshipLooking" and _string_list(value):
        goals = set(value)
        if goals == {"Not sure yet"}:
            return "ANSWERED_UNCERTAIN"
        if "Not sure yet" in goals:
            return "ANSWERED_WITH_UNCERTAINTY"
    if field == "educationImportance" and value == "doesn't matter":
        return "ANSWERED"
    if isinstance(value, (str, list, int)) or value is ABSENT:
        return "ANSWERED"
    return "INVALID"


def _identity_findings(record: dict) -> list[dict]:
    findings = []
    user_id = record.get("id", ABSENT)
    if not isinstance(user_id, str) or user_id.strip() == "" or user_id != user_id.strip():
        findings.append(_finding("ILLEGAL_IDENTITY", "error", "id", "User id must be a non-blank string without surrounding space."))
    return findings


def validate_record(record, catalog: dict, options: dict, as_of: date) -> dict:
    if not isinstance(record, dict):
        return _stopped("record", "record must be an object")
    identity_findings = _identity_findings(record)
    answers = record.get("answers", ABSENT)
    context = record.get("context", ABSENT)
    if answers is ABSENT or answers is None or not isinstance(answers, dict):
        answer_result = _stopped("answers", "answers must be an object")
    else:
        answer_result = validate_answers(answers, catalog, options, as_of)
    if context is ABSENT or context is None or not isinstance(context, dict):
        context_findings = [_finding("ILLEGAL_TYPE", "error", "context", "context must be an object")]
        context_state = {"smoking": "INVALID", "confirmedNoSmoking": "INVALID", "source": catalog.get("contextSource")}
    else:
        context_findings = validate_context(context, catalog)
        context_state = context_epistemic(context)
    findings = identity_findings + answer_result["findings"] + context_findings
    return {
        "findings": findings,
        "epistemic": answer_result["epistemic"],
        "contextEpistemic": context_state,
        "inputValid": answer_result["inputValid"] and not error_codes(identity_findings + context_findings),
    }


def _stopped(field: str, detail: str) -> dict:
    return {
        "findings": [_finding("ILLEGAL_TYPE", "error", field, detail)],
        "epistemic": {},
        "contextEpistemic": {"smoking": "INVALID", "confirmedNoSmoking": "INVALID", "source": "SYNTHETIC_PLATFORM_OR_LATER_CONFIRMATION"},
        "inputValid": False,
    }


def validate_answers(answers, catalog: dict, options: dict, as_of: date) -> dict:
    if not isinstance(answers, dict):
        return _stopped("answers", "answers must be an object")
    findings: list[dict] = []
    fields = catalog["fields"]
    unverified = set(catalog["unverifiedFollowupKeys"])
    for key in answers:
        if key in unverified:
            findings.append(_finding("UNVERIFIED_BRANCH", "error", key, "Current follow-up options were not observed."))
        elif key not in fields:
            findings.append(_finding("UNKNOWN_FIELD", "error", key, "This key is not an observed answer field in the V2 catalog."))

    epistemic = {}
    for name, spec in fields.items():
        branch = spec.get("branch")
        applicable = True if branch is None else _parent_selected(answers, branch)
        value = answers[name] if name in answers else ABSENT
        if name in unverified:
            epistemic[name] = "INVALID"
            continue
        if not applicable:
            epistemic[name] = "NOT_APPLICABLE" if value is ABSENT else "NOT_APPLICABLE_BUT_PRESENT"
            if value is not ABSENT:
                findings.append(_finding("BRANCH_FOLLOWUP_WITHOUT_PARENT", "error", name, "Follow-up is present while its parent hobby is absent."))
            continue
        if value is ABSENT:
            epistemic[name] = "UNKNOWN"
            if branch is not None:
                findings.append(_finding("BRANCH_FOLLOWUP_MISSING", "error", name, "Selected parent hobby has no follow-up answer."))
            elif spec.get("required"):
                findings.append(_finding("REQUIRED_MISSING", "error", name, "Observed advance required this answer."))
            continue
        field_findings = _check_value(name, spec, value, options, as_of)
        findings.extend(field_findings)
        if spec.get("isolated"):
            findings.append(_finding(spec["isolated"], "info", name, "Collected value stays out of the eligibility decision."))
        if any(item["severity"] == "error" and item["field"] == name for item in field_findings):
            epistemic[name] = "INVALID"
        else:
            epistemic[name] = classify_epistemic(name, spec, value, True)

    return {"findings": findings, "epistemic": epistemic, "inputValid": not error_codes(findings)}


def _check_value(name: str, spec: dict, value, options: dict, as_of: date) -> list[dict]:
    kind = spec["kind"]
    if kind == "text":
        return _check_text(name, spec, value)
    if kind == "single":
        return _check_single(name, spec, value, options)
    if kind == "multi":
        return _check_multi(name, spec, value, options)
    if kind == "date":
        return _check_date(name, value, as_of)
    if kind == "int":
        return _check_int(name, spec, value)
    if kind == "intRange":
        return _check_range(name, spec, value)
    if kind == "optOutOrIntRange":
        return _check_opt_range(name, spec, value)
    return [_finding("UNKNOWN_FIELD", "error", name, f"Unsupported kind {kind}")]


def _check_text(name: str, spec: dict, value) -> list[dict]:
    if not isinstance(value, str):
        return [_finding("ILLEGAL_TYPE", "error", name, "Text answer must be a string.")]
    if value == "" and spec.get("empty") == "error":
        return [_finding("REQUIRED_EMPTY", "error", name, "Empty text did not advance this card.")]
    return []


def _check_single(name: str, spec: dict, value, options: dict) -> list[dict]:
    if isinstance(value, list):
        return [_finding("ILLEGAL_TYPE", "error", name, spec.get("singleEvidence", "A single stored value is required."))]
    if not isinstance(value, str):
        return [_finding("ILLEGAL_TYPE", "error", name, "Single selection must be a string.")]
    if value not in _option_list(options, spec):
        return [_finding("ILLEGAL_OPTION", "error", name, "Value is outside the observed option list.")]
    return []


def _check_multi(name: str, spec: dict, value, options: dict) -> list[dict]:
    if not isinstance(value, list):
        return [_finding("ILLEGAL_TYPE", "error", name, "Multi selection must be a list of strings.")]
    if not _string_list(value):
        return [_finding("ILLEGAL_TYPE", "error", name, "Multi selection contains a non-string.")]
    found = []
    if len(value) != len(set(value)):
        found.append(_finding("DUPLICATE_OPTION", "error", name, "Repeated option."))
    legal = set(_option_list(options, spec))
    allow_custom = spec.get("allowCustom", False)
    for item in value:
        if item in spec.get("excludeOptionTokens", []):
            found.append(_finding("ILLEGAL_OPTION", "error", name, "Placeholder token is not a selectable hobby label."))
        elif item not in legal:
            if allow_custom and item.strip() == "":
                found.append(_finding("BLANK_CUSTOM", "error", name, "Custom hobby text is empty or whitespace."))
            elif allow_custom:
                found.append(_finding("CUSTOM_HOBBY", "info", name, "Custom hobby text. No follow-up card was observed for custom hobbies."))
            else:
                found.append(_finding("ILLEGAL_OPTION", "error", name, "Value is outside the observed option list."))
    exclusive = [item for item in value if item in set(spec.get("exclusive", []))]
    if exclusive and len(set(value)) > 1:
        found.append(_finding("EXCLUSIVE_VIOLATION", "error", name, f"{exclusive[0]} stays alone."))
    count = len(value)
    minimum = spec.get("min")
    maximum = spec.get("max")
    if minimum is not None and count < minimum:
        found.append(_finding("CARDINALITY_VIOLATION", "error", name, f"Below observed minimum {minimum}."))
    if maximum is not None and count > maximum:
        found.append(_finding("CARDINALITY_VIOLATION", "error", name, f"Above observed maximum {maximum}."))
    return found


def _check_date(name: str, value, as_of: date) -> list[dict]:
    parsed = parse_iso_date(value)
    if parsed is None:
        return [_finding("ILLEGAL_DATE", "error", name, "Date is not a real calendar day.")]
    if parsed > as_of:
        return [_finding("ILLEGAL_DATE", "error", name, "Birthday is after the experiment as-of date.")]
    if age_years(as_of, parsed) < 18:
        return [_finding("UNDERAGE_AT_ASOF", "flag", name, "Age is under 18 on the experiment as-of date.")]
    return []


def _check_int(name: str, spec: dict, value) -> list[dict]:
    if not _is_int(value):
        return [_finding("ILLEGAL_TYPE", "error", name, "Integer required.")]
    if value < spec["min"] or value > spec["max"]:
        return [_finding("RANGE_OUTSIDE_OBSERVED", "error", name, "Outside the observed numeric bounds.")]
    return []


def _check_range(name: str, spec: dict, value) -> list[dict]:
    if not (isinstance(value, list) and len(value) == 2 and all(_is_int(item) for item in value)):
        return [_finding("ILLEGAL_TYPE", "error", name, "Range must be two integers.")]
    low, high = value
    if low > high:
        return [_finding("ILLEGAL_INTERVAL", "error", name, "Range minimum is above its maximum.")]
    if low < spec["minBound"] or high > spec["maxBound"]:
        return [_finding("RANGE_OUTSIDE_OBSERVED", "error", name, "Outside the observed reachable bounds.")]
    return []


def _check_opt_range(name: str, spec: dict, value) -> list[dict]:
    if isinstance(value, str):
        if value == spec["optOut"]:
            return []
        return [_finding("ILLEGAL_OPTION", "error", name, "Height preference must be the observed opt-out or an interval.")]
    return _check_range(name, spec, value)


def validate_context(context, catalog: dict) -> list[dict]:
    if not isinstance(context, dict):
        return [_finding("ILLEGAL_TYPE", "error", "context", "context must be an object")]
    findings = []
    allowed = set(catalog["contextKeys"])
    for key in context:
        if key not in allowed:
            findings.append(_finding("UNKNOWN_CONTEXT", "error", key, "Context key is not in the synthetic context contract."))
    consent = context.get("consent", ABSENT)
    if not isinstance(consent, str):
        findings.append(_finding("ILLEGAL_TYPE", "error", "consent", "Consent must be a string."))
    elif consent not in {"GRANTED", "REVOKED", "UNKNOWN"}:
        findings.append(_finding("ILLEGAL_OPTION", "error", "consent", "Consent must be GRANTED, REVOKED, or UNKNOWN."))
    if not _is_bool(context.get("active")):
        findings.append(_finding("ILLEGAL_TYPE", "error", "active", "Active must be a boolean."))
    blocked = context.get("blocked", ABSENT)
    if not isinstance(blocked, list) or any(not isinstance(item, str) for item in blocked):
        findings.append(_finding("ILLEGAL_TYPE", "error", "blocked", "Blocklist must be a list of strings."))
    if not _is_int(context.get("revision")):
        findings.append(_finding("ILLEGAL_TYPE", "error", "revision", "Revision must be an integer."))
    elif context.get("revision") < 1:
        findings.append(_finding("ILLEGAL_REVISION", "error", "revision", "Revision must be a positive integer."))
    if "smoking" in context and not _smoking_token(context["smoking"]):
        findings.append(_finding("ILLEGAL_TYPE", "error", "smoking", "Smoking must be boolean true, boolean false, or WITHHELD."))
    if "confirmedNoSmoking" in context and not _is_bool(context["confirmedNoSmoking"]):
        findings.append(_finding("ILLEGAL_TYPE", "error", "confirmedNoSmoking", "Confirmed boundary flag must be a boolean."))
    return findings


def _smoking_token(value) -> bool:
    return value == "WITHHELD" or _is_bool(value)


def context_epistemic(context) -> dict:
    if not isinstance(context, dict) or "smoking" not in context:
        smoking = "UNKNOWN" if isinstance(context, dict) else "INVALID"
    elif context["smoking"] is True:
        smoking = "SMOKES"
    elif context["smoking"] is False:
        smoking = "DOES_NOT_SMOKE"
    elif context["smoking"] == "WITHHELD":
        smoking = "WITHHELD"
    else:
        smoking = "INVALID"
    confirmed = context.get("confirmedNoSmoking") if isinstance(context, dict) else None
    boundary = "CONFIRMED_PRESENT" if confirmed is True else "ABSENT"
    return {
        "smoking": smoking,
        "confirmedNoSmoking": boundary,
        "source": "SYNTHETIC_PLATFORM_OR_LATER_CONFIRMATION",
    }


def error_codes(findings: list[dict]) -> list[str]:
    return sorted({item["code"] for item in findings if item["severity"] == "error"})


def info_codes(findings: list[dict]) -> list[str]:
    return sorted({item["code"] for item in findings if item["severity"] == "info"})


def flag_codes(findings: list[dict]) -> list[str]:
    return sorted({item["code"] for item in findings if item["severity"] == "flag"})
