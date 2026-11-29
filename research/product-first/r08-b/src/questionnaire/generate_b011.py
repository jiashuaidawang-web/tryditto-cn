"""Explicit B01.1 dataset builder.

Ordinary experiment runs load the frozen JSON. They do not call this module to write files.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path


def reference_projection(document: dict) -> dict:
    return {
        "version": "r08b-fixtures-v2-references",
        "datasetVersion": document["version"],
        "note": "Reference answers extracted from the frozen V2 fixture. This file does not replace that fixture.",
        "users": [
            {"id": user["id"], "expectFlags": user["expectFlags"], "expectInfo": user["expectInfo"]}
            for user in document["users"]
        ],
        "invalidCases": [
            {"id": case["id"], "expectErrors": case["expectErrors"], "expectInfo": case["expectInfo"]}
            for case in document["invalidCases"]
        ],
        "eligibilityCases": [
            {
                "id": case["id"],
                "expectDecision": case["expectDecision"],
                "expectReasons": case["expectReasons"],
                "expectPreferences": case["expectPreferences"],
                "expectIntent": case["expectIntent"],
                "expectDomain": case["expectDomain"],
            }
            for case in document["eligibilityCases"]
        ],
    }


def _clone(user: dict, label: str, record_id: str | None = None, answers: dict | None = None, context: dict | None = None) -> dict:
    record = {
        "id": record_id or label,
        "answers": copy.deepcopy(user["answers"]),
        "context": copy.deepcopy(user["context"]),
    }
    record["answers"]["name"] = f"Synthetic {label}"
    if answers:
        record["answers"].update(copy.deepcopy(answers))
    if context:
        record["context"].update(copy.deepcopy(context))
    return {"label": label, "record": record}


def build_supplement(document: dict) -> dict:
    by_id = {user["id"]: user for user in document["users"]}
    users = [
        _clone(by_id["A"], "MIX_A", answers={"relationshipLooking": ["Life partner", "New friends"]}),
        _clone(by_id["B"], "MIX_B", answers={"relationshipLooking": ["Life partner", "New friends"]}),
        _clone(by_id["A"], "DIR_L"),
        _clone(by_id["B"], "DIR_R", answers={"gender": "Other", "expectedGender": ["Women"]}),
        _clone(by_id["A"], "DUP_A", record_id="DUP"),
        _clone(by_id["A"], "DUP_B", record_id="DUP", answers={"name": "Synthetic DUP other"}),
        _clone(by_id["A"], "WITHHELD_POS", answers={"expectedPosition": ["Prefer not to say"]}),
        _clone(by_id["A"], "WITHHELD_SINGLE", answers={"position": "Prefer not to say"}),
        _clone(by_id["A"], "WITHHELD_MIXED", answers={"expectedPosition": ["Prefer not to say", "They're flexible"]}),
        _clone(by_id["A"], "NO_PREF_ETH", answers={"expectedEthnicity": ["No Preference"]}),
        _clone(by_id["C"], "NESTED_HOBBY", answers={"hobbies": ["Travel", ["Art"]]}),
        _clone(by_id["A"], "BLANK_HOBBY", answers={"hobbies": ["Cooking", "Music", ""]}),
        _clone(by_id["A"], "SPACE_HOBBY", answers={"hobbies": ["Cooking", "Music", "   "]}),
    ]
    closed = {"publishable": False, "formalInvitation": False, "qualityPassed": False}
    return {
        "version": "r08b-b01.1-supplement-v1",
        "asOf": "2026-11-29",
        "replacesFrozenV2": False,
        "parentFixture": "research/product-first/r08-b/datasets/fixtures-v2.json",
        "parentVersion": document["version"],
        "note": "Supplemental regression records for B01.1. V1 and V2 files stay untouched.",
        "users": users,
        "malformedCases": [
            {"id": "expected-gender-dict", "base": {"source": "v2", "id": "A"}, "answerPatch": {"expectedGender": ["Women", {"label": "Women"}]}, "field": "expectedGender", "expectEpistemic": "INVALID", "expectError": "ILLEGAL_TYPE"},
            {"id": "hobbies-nested", "base": {"source": "supplement", "label": "NESTED_HOBBY"}, "field": "hobbies", "expectEpistemic": "INVALID", "expectError": "ILLEGAL_TYPE"},
            {"id": "relationship-non-string", "base": {"source": "v2", "id": "A"}, "answerPatch": {"relationshipLooking": ["Serious relationship", 1]}, "field": "relationshipLooking", "expectEpistemic": "INVALID", "expectError": "ILLEGAL_TYPE"},
            {"id": "consent-array", "base": {"source": "v2", "id": "A"}, "contextPatch": {"consent": ["GRANTED"]}, "expectError": "ILLEGAL_TYPE"},
            {"id": "consent-object", "base": {"source": "v2", "id": "A"}, "contextPatch": {"consent": {"state": "GRANTED"}}, "expectError": "ILLEGAL_TYPE"},
            {"id": "smoking-array", "base": {"source": "v2", "id": "A"}, "contextPatch": {"smoking": ["no"]}, "expectError": "ILLEGAL_TYPE", "expectContext": "INVALID"},
            {"id": "smoking-object", "base": {"source": "v2", "id": "A"}, "contextPatch": {"smoking": {"value": False}}, "expectError": "ILLEGAL_TYPE", "expectContext": "INVALID"},
            {"id": "smoking-zero", "base": {"source": "v2", "id": "A"}, "contextPatch": {"smoking": 0}, "expectError": "ILLEGAL_TYPE", "expectContext": "INVALID"},
            {"id": "smoking-one", "base": {"source": "v2", "id": "A"}, "contextPatch": {"smoking": 1}, "expectError": "ILLEGAL_TYPE", "expectContext": "INVALID"},
            {"id": "blocked-object", "base": {"source": "v2", "id": "A"}, "contextPatch": {"blocked": {"A": True}}, "expectError": "ILLEGAL_TYPE"},
            {"id": "blocked-integer", "base": {"source": "v2", "id": "A"}, "contextPatch": {"blocked": 7}, "expectError": "ILLEGAL_TYPE"},
            {"id": "answers-null", "base": {"source": "v2", "id": "A"}, "replaceAnswers": True, "answersValue": None, "expectError": "ILLEGAL_TYPE"},
            {"id": "context-null", "base": {"source": "v2", "id": "A"}, "replaceContext": True, "contextValue": None, "expectError": "ILLEGAL_TYPE", "expectContext": "INVALID"},
            {"id": "root-list", "root": ["not", "a", "record"], "expectError": "ILLEGAL_TYPE"},
            {"id": "blank-custom-hobby", "base": {"source": "supplement", "label": "BLANK_HOBBY"}, "field": "hobbies", "expectEpistemic": "INVALID", "expectError": "BLANK_CUSTOM", "forbidInfo": ["CUSTOM_HOBBY"]},
            {"id": "whitespace-custom-hobby", "base": {"source": "supplement", "label": "SPACE_HOBBY"}, "field": "hobbies", "expectEpistemic": "INVALID", "expectError": "BLANK_CUSTOM", "forbidInfo": ["CUSTOM_HOBBY"]},
            {"id": "classify-unhashable-goal", "direct": {"field": "relationshipLooking", "value": ["Serious relationship", {"x": 1}]}, "expectEpistemic": "INVALID"},
            {"id": "classify-nested-hobby", "direct": {"field": "hobbies", "value": [["Art"]]}, "expectEpistemic": "INVALID"},
        ],
        "semanticCases": [
            {"id": "multi-withheld", "base": {"source": "supplement", "label": "WITHHELD_POS"}, "field": "expectedPosition", "expectEpistemic": "WITHHELD", "expectInfo": ["PRIVATE_ROLE_ISOLATED"], "expectErrors": []},
            {"id": "single-withheld", "base": {"source": "supplement", "label": "WITHHELD_SINGLE"}, "field": "position", "expectEpistemic": "WITHHELD", "expectInfo": ["PRIVATE_ROLE_ISOLATED"], "expectErrors": []},
            {"id": "v2-single-withheld", "base": {"source": "v2", "id": "Q"}, "field": "educationLevel", "expectEpistemic": "WITHHELD"},
            {"id": "mixed-withheld", "base": {"source": "supplement", "label": "WITHHELD_MIXED"}, "field": "expectedPosition", "expectEpistemic": "INVALID", "expectError": "EXCLUSIVE_VIOLATION", "forbidEpistemic": ["WITHHELD"]},
            {"id": "no-preference", "base": {"source": "supplement", "label": "NO_PREF_ETH"}, "field": "expectedEthnicity", "expectEpistemic": "NO_PREFERENCE", "expectInfo": ["SENSITIVE_ISOLATED"]},
            {"id": "unknown-optional", "base": {"source": "v2", "id": "A"}, "field": "expectedPosition", "expectEpistemic": "UNKNOWN"},
            {"id": "not-applicable", "base": {"source": "v2", "id": "C"}, "field": "musicTime", "expectEpistemic": "NOT_APPLICABLE"},
            {"id": "illegal-position", "base": {"source": "v2", "id": "A"}, "answerPatch": {"expectedPosition": ["nope"]}, "field": "expectedPosition", "expectEpistemic": "INVALID", "expectError": "ILLEGAL_OPTION"},
            {"id": "withheld-stays-out-of-match", "left": {"source": "supplement", "label": "WITHHELD_POS"}, "right": {"source": "v2", "id": "B"}, "purpose": "ROMANTIC_MATCH", "expectIsolated": "PRIVATE_ROLE_ISOLATED", "forbidGateReasons": ["PRIVATE_ROLE_ISOLATED", "SENSITIVE_ISOLATED"], "purposeFit": "PROCEED_TO_EVALUATION", "publishable": False, "qualityPassed": False},
        ],
        "purposeCases": [
            {"id": "friends-romantic", "left": {"source": "v2", "id": "D"}, "right": {"source": "v2", "id": "T"}, "purpose": "ROMANTIC_MATCH", "adapterDecision": "ELIGIBLE", **closed, "purposeFit": "BLOCKED", "purposeReasons": ["FRIENDSHIP_ONLY_NOT_ROMANTIC"], "mayEnterFurtherEvaluation": False},
            {"id": "friends-friendship", "left": {"source": "v2", "id": "D"}, "right": {"source": "v2", "id": "T"}, "purpose": "FRIENDSHIP_MATCH", "adapterDecision": "ELIGIBLE", **closed, "purposeFit": "PROCEED_TO_EVALUATION", "purposeReasons": [], "mayEnterFurtherEvaluation": True},
            {"id": "romantic-romantic", "left": {"source": "v2", "id": "A"}, "right": {"source": "v2", "id": "B"}, "purpose": "ROMANTIC_MATCH", "adapterDecision": "ELIGIBLE", **closed, "purposeFit": "PROCEED_TO_EVALUATION", "purposeReasons": [], "applicableGoals": ["Serious relationship"], "mayEnterFurtherEvaluation": True},
            {"id": "romantic-friendship", "left": {"source": "v2", "id": "A"}, "right": {"source": "v2", "id": "B"}, "purpose": "FRIENDSHIP_MATCH", "adapterDecision": "ELIGIBLE", **closed, "purposeFit": "BLOCKED", "purposeReasons": ["ROMANTIC_ONLY_NOT_FRIENDSHIP"], "mayEnterFurtherEvaluation": False},
            {"id": "romantic-exploration", "left": {"source": "v2", "id": "A"}, "right": {"source": "v2", "id": "B"}, "purpose": "RELATIONSHIP_EXPLORATION", "adapterDecision": "ELIGIBLE", **closed, "purposeFit": "EXPLORATION_ONLY", "purposeReasons": ["EXPLORATION_DOES_NOT_INVITE"], "mayEnterFurtherEvaluation": False},
            {"id": "hypothesis-romantic", "left": {"source": "v2", "id": "A"}, "right": {"source": "v2", "id": "M"}, "purpose": "ROMANTIC_MATCH", "adapterDecision": "NEED_CLARIFICATION", **closed, "purposeFit": "NEED_CLARIFICATION", "purposeReasons": ["INTENT_HYPOTHESIS_UNCONFIRMED"], "mayEnterFurtherEvaluation": False},
            {"id": "unsure-romantic", "left": {"source": "v2", "id": "K"}, "right": {"source": "v2", "id": "K2"}, "purpose": "ROMANTIC_MATCH", **closed, "purposeFit": "NEED_CLARIFICATION", "purposeReasons": ["INTENT_UNCERTAIN"], "mayEnterFurtherEvaluation": False},
            {"id": "unsure-friendship", "left": {"source": "v2", "id": "K"}, "right": {"source": "v2", "id": "K2"}, "purpose": "FRIENDSHIP_MATCH", **closed, "purposeFit": "NEED_CLARIFICATION", "purposeReasons": ["INTENT_UNCERTAIN"], "mayEnterFurtherEvaluation": False},
            {"id": "unsure-exploration", "left": {"source": "v2", "id": "K"}, "right": {"source": "v2", "id": "K2"}, "purpose": "RELATIONSHIP_EXPLORATION", **closed, "purposeFit": "EXPLORATION_ONLY", "purposeReasons": ["EXPLORATION_DOES_NOT_INVITE", "INTENT_UNCERTAIN"], "mayEnterFurtherEvaluation": False},
            {"id": "mixed-romantic", "left": {"source": "supplement", "label": "MIX_A"}, "right": {"source": "supplement", "label": "MIX_B"}, "purpose": "ROMANTIC_MATCH", **closed, "purposeFit": "PROCEED_TO_EVALUATION", "purposeReasons": [], "applicableGoals": ["Life partner"], "mayEnterFurtherEvaluation": True},
            {"id": "mixed-friendship", "left": {"source": "supplement", "label": "MIX_A"}, "right": {"source": "supplement", "label": "MIX_B"}, "purpose": "FRIENDSHIP_MATCH", **closed, "purposeFit": "PROCEED_TO_EVALUATION", "purposeReasons": [], "applicableGoals": ["New friends"], "mayEnterFurtherEvaluation": True},
            {"id": "mixed-exploration", "left": {"source": "supplement", "label": "MIX_A"}, "right": {"source": "supplement", "label": "MIX_B"}, "purpose": "RELATIONSHIP_EXPLORATION", **closed, "purposeFit": "EXPLORATION_ONLY", "purposeReasons": ["EXPLORATION_DOES_NOT_INVITE"], "mayEnterFurtherEvaluation": False},
        ],
        "directionCases": [
            {"id": "miss-plus-unknown", "left": {"source": "supplement", "label": "DIR_L"}, "right": {"source": "supplement", "label": "DIR_R"}, "expectDecision": "INELIGIBLE", "expectReasons": ["TARGET", "TARGET_UNKNOWN"], "expectStates": ["MISS", "UNKNOWN"]},
        ],
        "trustCases": [
            {"id": "forged-empty-findings", "kind": "forged", "payload": {"id": "A", "findings": [], "validated": True, "inputValid": True}, "expectReason": "UNVALIDATED_PROFILE"},
            {"id": "forged-boolean", "kind": "forged", "payload": {"id": "A", "validated": True}, "expectReason": "UNVALIDATED_PROFILE"},
            {"id": "raw-record", "kind": "raw", "user": "A", "other": "B", "expectReason": "UNVALIDATED_PROFILE"},
            {"id": "stale-catalog", "kind": "stale-catalog", "user": "A", "other": "B", "catalogVersion": "r08b-field-catalog-v0", "expectReason": "STALE_VALIDATION"},
            {"id": "stale-config", "kind": "stale-config", "user": "A", "other": "B", "expectReason": "STALE_VALIDATION"},
            {"id": "consent-changed", "kind": "mutate-context", "user": "A", "other": "B", "contextPatch": {"consent": "REVOKED", "revision": 2}, "expectReason": "STALE_VALIDATION"},
            {"id": "reissue-after-consent", "kind": "reissue", "user": "A", "other": "B", "contextPatch": {"consent": "REVOKED", "revision": 2}, "expectDecision": "INELIGIBLE", "expectReason": "CONSENT"},
            {"id": "self-pair", "kind": "self", "user": "A", "expectDecision": "INELIGIBLE", "expectReason": "SELF_PAIR"},
            {"id": "duplicate-id", "kind": "duplicate", "left": "DUP_A", "right": "DUP_B", "expectReason": "DUPLICATE_ID"},
            {"id": "adapter-ignores-fake-findings", "kind": "adapter-fake-findings", "user": "A", "other": "B", "expectDecision": "ELIGIBLE"},
            {"id": "adapter-ignores-empty-findings", "kind": "adapter-empty-findings", "user": "X", "other": "Y", "expectReason": "UNDERAGE"},
        ],
    }


def _write(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    """Explicit generate step. Ordinary runs must not call this."""
    from questionnaire.paths import DATASETS

    document = json.loads((DATASETS / "fixtures-v2.json").read_text(encoding="utf-8"))
    _write(DATASETS / "fixtures-b01.1.json", build_supplement(document))
    _write(DATASETS / "reference-answers-v2.json", reference_projection(document))


if __name__ == "__main__":
    main()
