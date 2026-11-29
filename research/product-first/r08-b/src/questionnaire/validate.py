"""Deterministic questionnaire checks for R08-B V2 fixtures."""

from __future__ import annotations

from datetime import date

ABSENT = object()


def _finding(code: str, severity: str, field: str | None = None, detail: str | None = None) -> dict:
    return {"code": code, "severity": severity, "field": field, "detail": detail}


def _is_int(value) -> bool:
    return type(value) is int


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


def _parent_selected(answers: dict, branch: dict) -> bool:
    parent = answers.get(branch["parent"], [])
    if not isinstance(parent, list):
        return False
    return any(item in parent for item in branch["anyOf"])


def _option_list(options: dict, spec: dict) -> list:
    raw = options[spec["options"]]
    excluded = set(spec.get("excludeOptionTokens", []))
    return [item for item in raw if item not in excluded]


def classify_epistemic(field: str, spec: dict, value, applicable: bool) -> str:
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
    if isinstance(value, list) and value and set(value) <= no_preference and set(value) & no_preference:
        return "NO_PREFERENCE"
    if isinstance(value, str) and value == "":
        return "STATED_EMPTY" if spec.get("empty") == "stated_empty" else "EMPTY"
    if field == "relationshipLooking" and isinstance(value, list):
        goals = set(value)
        if goals == {"Not sure yet"}:
            return "ANSWERED_UNCERTAIN"
        if "Not sure yet" in goals:
            return "ANSWERED_WITH_UNCERTAINTY"
    if field == "educationImportance" and value == "doesn't matter":
        return "ANSWERED"
    return "ANSWERED"


def validate_answers(answers: dict, catalog: dict, options: dict, as_of: date) -> dict:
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
        epistemic[name] = classify_epistemic(name, spec, value, applicable)
        if name in unverified:
            continue
        if not applicable:
            if value is not ABSENT:
                findings.append(_finding("BRANCH_FOLLOWUP_WITHOUT_PARENT", "error", name, "Follow-up is present while its parent hobby is absent."))
            continue
        if value is ABSENT:
            if branch is not None:
                findings.append(_finding("BRANCH_FOLLOWUP_MISSING", "error", name, "Selected parent hobby has no follow-up answer."))
            elif spec.get("required"):
                findings.append(_finding("REQUIRED_MISSING", "error", name, "Observed advance required this answer."))
            continue
        if spec.get("isolated") and name in answers:
            findings.append(_finding(spec["isolated"], "info", name, "Collected value stays out of the eligibility decision."))
        findings.extend(_check_value(name, spec, value, options, as_of))

    return {"findings": findings, "epistemic": epistemic}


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
    if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
        return [_finding("ILLEGAL_TYPE", "error", name, "Multi selection must be a list of strings.")]
    found = []
    if len(value) != len(set(value)):
        found.append(_finding("DUPLICATE_OPTION", "error", name, "Repeated option."))
    legal = set(_option_list(options, spec))
    allow_custom = spec.get("allowCustom", False)
    for item in value:
        if item in spec.get("excludeOptionTokens", []):
            found.append(_finding("ILLEGAL_OPTION", "error", name, "Placeholder token is not a selectable hobby label."))
        elif item not in legal:
            if allow_custom:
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


def validate_context(context: dict, catalog: dict) -> list[dict]:
    findings = []
    allowed = set(catalog["contextKeys"])
    for key in context:
        if key not in allowed:
            findings.append(_finding("UNKNOWN_CONTEXT", "error", key, "Context key is not in the synthetic context contract."))
    consent = context.get("consent", ABSENT)
    if consent not in {"GRANTED", "REVOKED", "UNKNOWN"}:
        findings.append(_finding("ILLEGAL_OPTION", "error", "consent", "Consent must be GRANTED, REVOKED, or UNKNOWN."))
    if type(context.get("active")) is not bool:
        findings.append(_finding("ILLEGAL_TYPE", "error", "active", "Active must be a boolean."))
    blocked = context.get("blocked", ABSENT)
    if not isinstance(blocked, list) or any(not isinstance(item, str) for item in blocked):
        findings.append(_finding("ILLEGAL_TYPE", "error", "blocked", "Blocklist must be a list of ids."))
    if not _is_int(context.get("revision")):
        findings.append(_finding("ILLEGAL_TYPE", "error", "revision", "Revision must be an integer."))
    if "smoking" in context and context["smoking"] not in {True, False, "WITHHELD"}:
        findings.append(_finding("ILLEGAL_OPTION", "error", "smoking", "Synthetic smoking state must be true, false, or WITHHELD."))
    if "confirmedNoSmoking" in context and type(context["confirmedNoSmoking"]) is not bool:
        findings.append(_finding("ILLEGAL_TYPE", "error", "confirmedNoSmoking", "Confirmed boundary flag must be a boolean."))
    return findings


def context_epistemic(context: dict) -> dict:
    if "smoking" not in context:
        smoking = "UNKNOWN"
    elif context["smoking"] is True:
        smoking = "SMOKES"
    elif context["smoking"] is False:
        smoking = "DOES_NOT_SMOKE"
    elif context["smoking"] == "WITHHELD":
        smoking = "WITHHELD"
    else:
        smoking = "INVALID"
    boundary = "CONFIRMED_PRESENT" if context.get("confirmedNoSmoking") is True else "ABSENT"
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
