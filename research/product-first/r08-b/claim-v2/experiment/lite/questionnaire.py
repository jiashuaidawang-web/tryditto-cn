"""Deterministic questionnaire bridge. Exact catalog options only; unknown branches stay unmapped."""

from __future__ import annotations

import json
from pathlib import Path

from experiment.lite.mapping import load_rules

REPO = Path(__file__).resolve().parents[6]
OPTIONS_PATH = REPO / "research/tryditto-original/reports/02-all-options.json"
CATALOG_PATH = REPO / "research/product-first/r08-b/configs/field-catalog.json"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _decision(**overrides) -> dict:
    record = {
        "ruleId": "R-STRUCT-UNKNOWN",
        "sourceClass": "DETERMINISTIC",
        "field": None,
        "option": None,
        "mappingState": "UNMAPPED",
        "canonicalAccepted": False,
        "reliableValueState": False,
        "activates": False,
        "authorization": False,
        "hardFilter": False,
        "authorizedForProjection": False,
        "sensitiveIsolated": False,
        "dimension": None,
        "reporter": "SELF",
        "actor": None,
        "assertionKind": None,
        "valueState": None,
        "predicate": None,
        "operator": None,
        "value": None,
        "statement": None,
        "evidence": None,
        "reasonCodes": [],
    }
    record.update(overrides)
    return record


def map_selection(field: str, options: list[str], rules: dict | None = None) -> list[dict]:
    rules = rules or load_rules()
    catalog = _load(CATALOG_PATH)
    option_lists = _load(OPTIONS_PATH)["cards"]
    if catalog.get("version") != rules["catalogVersion"]:
        raise ValueError("field catalog version does not match the mapping rules")
    if field in set(catalog.get("unverifiedFollowupKeys") or []):
        return [_decision(ruleId="R-STRUCT-UNVERIFIED-BRANCH", field=field, reasonCodes=["UNVERIFIED_BRANCH"])]
    field_spec = (catalog.get("fields") or {}).get(field) or {}
    if field_spec.get("kind") == "text":
        return [_decision(ruleId="R-STRUCT-TEXT-FIELD", field=field, reasonCodes=["TEXT_USES_SEMANTIC_PATH"])]
    if field_spec.get("kind") == "optOutOrIntRange":
        return [_range_option(field, option, field_spec, rules) for option in options]
    options_key = field_spec.get("options") or field
    choices = option_lists.get(options_key)
    if not isinstance(choices, list):
        return [_decision(ruleId="R-STRUCT-NOT-A-CHOICE", field=field, reasonCodes=["NOT_A_CHOICE_FIELD"])]
    isolated = field_spec.get("isolated") in {"SENSITIVE_ISOLATED", "PRIVATE_ROLE_ISOLATED"}
    specials = {item["option"]: item for item in rules["specialOptions"]}
    return [_one(field, option, choices, specials, rules, field_spec, isolated) for option in options]


def map_text_field(field: str, text: str) -> dict:
    catalog = _load(CATALOG_PATH)
    spec = (catalog.get("fields") or {}).get(field) or {}
    if spec.get("empty") == "stated_empty" and text == "":
        return _decision(ruleId="R-STRUCT-EMPTY-NOT-BOUNDARY", field=field, option="", reasonCodes=["STATED_EMPTY_NOT_BOUNDARY"])
    return _decision(ruleId="R-STRUCT-TEXT-FIELD", field=field, option=text, statement=text, reasonCodes=["TEXT_USES_SEMANTIC_PATH"])


def _range_option(field: str, option: str, field_spec: dict, rules: dict) -> dict:
    base = {"field": field, "option": option, "statement": option, "evidence": option}
    specials = {item["option"]: item for item in rules["specialOptions"]}
    if option in set(field_spec.get("noPreferenceValues") or []) and option in specials:
        special = specials[option]
        return _decision(
            ruleId="R-STRUCT-SPECIAL-STATE",
            mappingState="PARTIAL",
            reliableValueState=True,
            actor="POTENTIAL_PARTNER",
            dimension="TASTE",
            assertionKind=special["assertionKind"],
            valueState=special["valueState"],
            predicate="HEIGHT_RANGE",
            value=None,
            reasonCodes=[special["reason"]],
            **base,
        )
    return _decision(ruleId="R-STRUCT-RANGE-UNVERIFIED", reasonCodes=["RANGE_ENCODING_NOT_VERIFIED"], **base)


def _one(field: str, option: str, choices: list, specials: dict, rules: dict, field_spec: dict, isolated: bool) -> dict:
    base = {"field": field, "option": option, "statement": option, "evidence": option}
    known = option in choices
    if option == "custom" or (not known and field_spec.get("allowCustom")):
        return _decision(ruleId="R-STRUCT-CUSTOM", reasonCodes=["CUSTOM_NOT_CANONICAL"], **base)
    if not known:
        return _decision(ruleId="R-STRUCT-UNKNOWN-OPTION", reasonCodes=["NOT_IN_CATALOG"], **base)
    if isolated:
        return _decision(ruleId="R-STRUCT-SENSITIVE", sensitiveIsolated=True, mappingState="PARTIAL", reasonCodes=["SENSITIVE_ISOLATED"], **base)
    if option == rules["openOption"]:
        return _decision(ruleId="R-STRUCT-OTHER", reasonCodes=["NEEDS_FREE_TEXT"], **base)
    if option == rules["dateWillingnessOption"]:
        return _decision(
            ruleId="R-STRUCT-DATE-WILLINGNESS",
            mappingState="PARTIAL",
            actor="SELF",
            dimension="INTENT",
            assertionKind="WILLINGNESS",
            valueState="KNOWN",
            reliableValueState=True,
            predicate="UNMAPPED",
            reasonCodes=["DATE_WILLINGNESS_NOT_CONSENT"],
            **base,
        )
    if option == rules["exploringOption"]:
        return _decision(
            ruleId="R-STRUCT-EXPLORING",
            mappingState="PARTIAL",
            actor="SELF",
            dimension="PERSONA",
            assertionKind="UNCERTAINTY",
            valueState="UNDETERMINED",
            reliableValueState=True,
            predicate="UNMAPPED",
            reasonCodes=["EXPLORING_NOT_REQUIREMENT"],
            **base,
        )
    special = specials.get(option)
    spec = rules["structuredFields"].get(field, {})
    if special:
        return _decision(
            ruleId="R-STRUCT-SPECIAL-STATE",
            mappingState="PARTIAL",
            canonicalAccepted=False,
            reliableValueState=True,
            dimension=spec.get("dimension"),
            actor=spec.get("actor"),
            assertionKind=special["assertionKind"],
            valueState=special["valueState"],
            predicate=spec.get("predicate"),
            operator=special.get("operator"),
            value=None,
            reasonCodes=[special["reason"]],
            **base,
        )
    return _decision(
        ruleId="R-STRUCT-EXACT-PARTIAL",
        mappingState="PARTIAL",
        dimension=spec.get("dimension"),
        actor=spec.get("actor"),
        assertionKind=spec.get("assertionKind"),
        valueState="KNOWN",
        predicate=spec.get("predicate"),
        operator=None,
        value=option,
        reasonCodes=["OPERATOR_RULE_MISSING"],
        **base,
    )
