"""A01–A04 checks that must pass before the B02 dataset is treated as frozen."""

from __future__ import annotations

import copy
from datetime import date, timedelta

from questionnaire.eligibility import assess_for_purpose, assess_pair
from questionnaire.intent import load_matrix
from questionnaire.profile import ValidatedProfile, config_fingerprint
from questionnaire.validate import classify_epistemic, validate_record


def _fail(failures: list[str], message: str) -> None:
    failures.append(message)


def check_numeric_ranges(catalog: dict) -> dict:
    failures: list[str] = []
    age = catalog["fields"]["expectedAgeRange"]
    height = catalog["fields"]["heightRange"]
    cases = [
        ("age-answered", age, [23, 34], "ANSWERED"),
        ("age-reversed", age, [40, 20], "INVALID"),
        ("age-strings", age, ["23", "34"], "INVALID"),
        ("age-short", age, [23], "INVALID"),
        ("height-answered", height, [168, 188], "ANSWERED"),
        ("height-opt-out", height, "I don't care about height", "NO_PREFERENCE"),
        ("height-outside", height, [100, 120], "INVALID"),
        ("height-bools", height, [True, False], "INVALID"),
    ]
    for name, spec, value, expected in cases:
        actual = classify_epistemic(spec.get("field", name), spec, value, True)
        if name.startswith("age"):
            actual = classify_epistemic("expectedAgeRange", spec, value, True)
        else:
            actual = classify_epistemic("heightRange", spec, value, True)
        if actual != expected:
            _fail(failures, f"{name} {actual} != {expected}")
    return {"failures": failures, "cases": len(cases), "passed": not failures}


def _base_pair(users: dict) -> tuple[dict, dict]:
    left = {"id": users["A"]["id"], "answers": copy.deepcopy(users["A"]["answers"]), "context": copy.deepcopy(users["A"]["context"])}
    right = {"id": users["B"]["id"], "answers": copy.deepcopy(users["B"]["answers"]), "context": copy.deepcopy(users["B"]["context"])}
    return left, right


def check_invalid_identity(users: dict, catalog: dict, options: dict, matrix: dict, as_of: date) -> dict:
    failures: list[str] = []
    left, right = _base_pair(users)
    for name, gender in (("gender-list", ["Woman"]), ("gender-object", {"label": "Woman"})):
        broken = copy.deepcopy(right)
        broken["answers"]["gender"] = gender
        try:
            forward = assess_pair(left, broken, as_of, matrix, "soft", "soft", catalog=catalog, options=options)
            backward = assess_pair(broken, left, as_of, matrix, "soft", "soft", catalog=catalog, options=options)
        except Exception as exc:  # the checker records a crash; the gate itself does not swallow it
            _fail(failures, f"{name} raised {type(exc).__name__}")
            continue
        if forward["decision"] == "ELIGIBLE" or backward["decision"] == "ELIGIBLE":
            _fail(failures, f"{name} entered an eligible result")
        if "INVALID_PROFILE" not in forward["reasons"] or "INVALID_PROFILE" not in backward["reasons"]:
            _fail(failures, f"{name} reasons {forward['reasons']} / {backward['reasons']}")
    blank = copy.deepcopy(left)
    blank["id"] = "  "
    checked = validate_record(blank, catalog, options, as_of)
    if checked["inputValid"] or "ILLEGAL_IDENTITY" not in {item["code"] for item in checked["findings"]}:
        _fail(failures, "blank id was accepted")
    numeric = copy.deepcopy(left)
    numeric["id"] = 7
    checked = validate_record(numeric, catalog, options, as_of)
    if checked["inputValid"]:
        _fail(failures, "numeric id was accepted")
    bad_revision = copy.deepcopy(left)
    bad_revision["context"]["revision"] = "1"
    checked = validate_record(bad_revision, catalog, options, as_of)
    if checked["inputValid"]:
        _fail(failures, "string revision was accepted")
    zero_revision = copy.deepcopy(left)
    zero_revision["context"]["revision"] = 0
    checked = validate_record(zero_revision, catalog, options, as_of)
    if checked["inputValid"]:
        _fail(failures, "zero revision was accepted")
    duplicate = [copy.deepcopy(left), copy.deepcopy(left)]
    duplicate[1]["answers"]["name"] = "Second body"
    from questionnaire.profile import screen_identities

    fingerprint = _fingerprint(catalog, options, matrix, as_of)
    profiles = [ValidatedProfile.issue(item, catalog, options, as_of, fingerprint) for item in duplicate]
    screened = screen_identities(profiles)
    if screened["decision"] != "FAIL_CLOSED" or "DUPLICATE_ID" not in screened["reasons"]:
        _fail(failures, f"duplicate ids {screened}")
    return {"failures": failures, "passed": not failures}


def _fingerprint(catalog, options, matrix, as_of, *, age_mode="soft", height_mode="soft", constraints=None, matrix_document=None):
    if constraints is None:
        constraints = {"id": "r08b-constraint-modes-v1", "statement": "experiment"}
    if matrix_document is None:
        matrix_document = {"id": matrix["id"], "status": matrix["status"]}
    return config_fingerprint(catalog, options, matrix_document, constraints, age_mode, height_mode, as_of)


def check_receipts(users: dict, catalog: dict, options: dict, matrix: dict, matrix_document: dict, constraints: dict, as_of: date) -> dict:
    failures: list[str] = []
    left, right = _base_pair(users)
    original = config_fingerprint(catalog, options, matrix_document, constraints, "soft", "soft", as_of)
    altered_catalog = copy.deepcopy(catalog)
    altered_catalog["evidence"] = str(catalog.get("evidence", "")) + " altered content"
    altered = config_fingerprint(altered_catalog, options, matrix_document, constraints, "soft", "soft", as_of)
    if altered_catalog.get("version") != catalog.get("version") or altered == original:
        _fail(failures, "same version with different content did not change the fingerprint")
    later = config_fingerprint(catalog, options, matrix_document, constraints, "soft", "soft", as_of + timedelta(days=1))
    if later == original:
        _fail(failures, "asOf did not enter the fingerprint")
    hard = config_fingerprint(catalog, options, matrix_document, constraints, "hard", "soft", as_of)
    if hard == original:
        _fail(failures, "constraint mode did not enter the fingerprint")
    profile = ValidatedProfile.issue(left, catalog, options, as_of, original)
    other = ValidatedProfile.issue(right, catalog, options, as_of, original)
    copied = profile.snapshot
    copied["answers"]["name"] = "mutated copy"
    if profile.snapshot["answers"]["name"] == "mutated copy" or not profile.intact():
        _fail(failures, "snapshot copy was aliased to the receipt")
    profile.user_id = "MUTATED"
    if profile.intact():
        _fail(failures, "mutated receipt field still sealed")
    stale = assess_for_purpose(
        profile,
        other,
        "ROMANTIC_MATCH",
        as_of=as_of,
        matrix=matrix,
        age_mode="soft",
        height_mode="soft",
        catalog=catalog,
        options=options,
        matrix_document=matrix_document,
        constraints=constraints,
        current_left=left,
        current_right=right,
    )
    if "TAMPERED_RECEIPT" not in stale["reasons"] or stale["decision"] == "ELIGIBLE":
        _fail(failures, f"tampered receipt {stale['decision']} {stale['reasons']}")
    profile.user_id = left["id"]
    if not profile.intact():
        profile._seal = profile._compute_seal()
    profile._snapshot_canonical = "{}"
    if profile.intact():
        _fail(failures, "internal snapshot replacement stayed intact")
    fresh_left = ValidatedProfile.issue(left, catalog, options, as_of, original)
    moved = assess_for_purpose(
        fresh_left,
        other,
        "ROMANTIC_MATCH",
        as_of=as_of + timedelta(days=1),
        matrix=matrix,
        age_mode="soft",
        height_mode="soft",
        catalog=catalog,
        options=options,
        matrix_document=matrix_document,
        constraints=constraints,
        current_left=left,
        current_right=right,
    )
    if "STALE_VALIDATION" not in moved["reasons"]:
        _fail(failures, f"old asOf receipt {moved['reasons']}")
    mode_changed = assess_for_purpose(
        fresh_left,
        other,
        "ROMANTIC_MATCH",
        as_of=as_of,
        matrix=matrix,
        age_mode="hard",
        height_mode="soft",
        catalog=catalog,
        options=options,
        matrix_document=matrix_document,
        constraints=constraints,
        current_left=left,
        current_right=right,
    )
    if "STALE_VALIDATION" not in mode_changed["reasons"]:
        _fail(failures, f"mode change {mode_changed['reasons']}")
    content_changed = assess_for_purpose(
        fresh_left,
        other,
        "ROMANTIC_MATCH",
        as_of=as_of,
        matrix=matrix,
        age_mode="soft",
        height_mode="soft",
        catalog=altered_catalog,
        options=options,
        matrix_document=matrix_document,
        constraints=constraints,
        current_left=left,
        current_right=right,
    )
    if "STALE_VALIDATION" not in content_changed["reasons"]:
        _fail(failures, f"content change {content_changed['reasons']}")
    return {"failures": failures, "passed": not failures, "processTokenIsProductionAuthentication": False}


def check_controls(users: dict, catalog: dict, options: dict, matrix: dict, matrix_document: dict, constraints: dict, as_of: date) -> dict:
    numeric = check_numeric_ranges(catalog)
    identity = check_invalid_identity(users, catalog, options, matrix, as_of)
    receipts = check_receipts(users, catalog, options, matrix, matrix_document, constraints, as_of)
    failures = numeric["failures"] + identity["failures"] + receipts["failures"]
    return {
        "failures": failures,
        "passed": not failures,
        "numericCases": numeric["cases"],
        "processTokenIsProductionAuthentication": False,
    }


def load_matrix_document(document: dict) -> dict:
    return load_matrix(document)
