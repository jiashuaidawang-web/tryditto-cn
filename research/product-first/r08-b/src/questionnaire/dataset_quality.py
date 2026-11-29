"""Read-only quality and leakage checks for the frozen B02 dataset."""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

from questionnaire.dataset_b02 import PHENOMENA, VERSION
from questionnaire.eligibility import assess_pair
from questionnaire.intent import load_matrix
from questionnaire.paths import CONFIGS
from questionnaire.profile import ValidatedProfile, config_fingerprint, screen_identities
from questionnaire.validate import age_years, parse_iso_date, validate_record

AS_OF = date(2026, 11, 29)
REQUIRED_PHENOMENA = set(PHENOMENA)
REFERENCE_KEYS = {"evidenceSpan", "polarity", "forbiddenInferences", "predicate", "goldLabelStatus"}
CLAIM_KEYS = {
    "subject", "dimension", "predicate", "object", "polarity", "modality", "qualifiers",
    "evidenceSpan", "epistemicState", "confirmationState", "scope", "nonClaims", "unknowns", "proposals",
    "forbiddenInferences",
}


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _words(text: str) -> list[str]:
    return re.findall(r"[A-Za-z0-9_]+|[\u4e00-\u9fff]", text.lower())


def _grams(text: str, size: int = 8) -> set[str]:
    tokens = _words(text)
    if len(tokens) < size:
        return set()
    return {" ".join(tokens[index:index + size]) for index in range(len(tokens) - size + 1)}


def _texts(users: list[dict]) -> list[dict]:
    found = []
    for user in users:
        for item in user["texts"]:
            found.append({**item, "userId": user["id"], "split": user["split"], "hobbies": tuple(user["answers"]["hobbies"])})
    return found


def check_dataset(root: Path, catalog: dict, options: dict) -> dict:
    failures: list[str] = []
    dev = _load(root / "development/inputs/users.json")
    hold = _load(root / "holdout/inputs/users.json")
    dev_claims = _load(root / "development/references/claims.json")
    hold_claims = _load(root / "holdout/references/claims.json")
    dev_rel = _load(root / "development/references/relationships.json")
    hold_rel = _load(root / "holdout/references/relationships.json")
    safety = _load(root / "safety/inputs/cases.json")
    safety_ref = _load(root / "safety/references/expectations.json")
    solver = _load(root / "solver/inputs/scenario.json")
    solver_ref = _load(root / "solver/references/expected-matching.json")
    for document in (dev_claims, hold_claims, dev_rel, hold_rel, safety_ref, solver_ref):
        if document.get("goldLabelStatus") != "PROVISIONAL_GOLD" and document.get("status") != "PROVISIONAL_EXPERIMENT_HYPOTHESIS":
            failures.append("a reference document is not marked provisional")
        if document.get("independentHumanReview") is True:
            failures.append("self-authored labels were marked as independent human review")
    dev_users = dev["users"]
    hold_users = hold["users"]
    if len(dev_users) < 60 or len(hold_users) < 120:
        failures.append(f"user counts {len(dev_users)} {len(hold_users)}")
    dev_texts = _texts(dev_users)
    hold_texts = _texts(hold_users)
    if len(dev_texts) < 120 or len(hold_texts) < 240:
        failures.append(f"text counts {len(dev_texts)} {len(hold_texts)}")
    if len(hold_rel["directions"]) < 240:
        failures.append(f"holdout directions {len(hold_rel['directions'])}")
    if len(safety["cases"]) < 100:
        failures.append(f"safety cases {len(safety['cases'])}")
    if solver.get("solverInvoked") or solver.get("productionSolverModified"):
        failures.append("solver scenario claims a production run")
    dev_ids = {user["id"] for user in dev_users}
    hold_ids = {user["id"] for user in hold_users}
    if dev_ids & hold_ids:
        failures.append("user ids cross the split")
    families: dict[str, set[str]] = {}
    for item in dev_texts + hold_texts:
        families.setdefault(item["templateFamily"], set()).add(item["split"])
    crossed = sorted(name for name, splits in families.items() if len(splits) > 1)
    if crossed:
        failures.append(f"template families cross splits {crossed}")
    for split_name, texts in (("development", dev_texts), ("holdout", hold_texts)):
        seen = {item["phenomenon"] for item in texts}
        missing = REQUIRED_PHENOMENA - seen
        if missing:
            failures.append(f"{split_name} missing phenomena {sorted(missing)}")
    dev_grams: set[str] = set()
    for item in dev_texts:
        dev_grams |= _grams(item["text"])
    overlap = []
    shared_grams: set[str] = set()
    for item in hold_texts:
        shared = _grams(item["text"]) & dev_grams
        if shared:
            overlap.append(item["id"])
            shared_grams |= shared
    if overlap:
        failures.append(f"near-duplicate grams cross splits {overlap[:8]}")
    normalized = {}
    for item in dev_texts + hold_texts:
        key = re.sub(r"\s+", " ", item["text"]).strip().lower()
        normalized.setdefault(key, []).append(item["id"])
    duplicates = [ids for ids in normalized.values() if len(ids) > 1]
    if duplicates:
        failures.append(f"exact duplicate texts {duplicates[:4]}")
    by_text = {item["id"]: item["text"] for item in dev_texts + hold_texts}
    for claim in dev_claims["claims"] + hold_claims["claims"]:
        missing_keys = CLAIM_KEYS - set(claim)
        if missing_keys:
            failures.append(f"claim keys {claim.get('textId')} {sorted(missing_keys)}")
        text = by_text.get(claim["textId"], "")
        spans = [claim.get("evidenceSpan", ""), *claim.get("supportSpans", [])]
        if claim.get("pairedText"):
            spans.append(claim["pairedText"])
        if any(not span or span not in text for span in spans):
            failures.append(f"span missing {claim['textId']}")
        if claim["goldLabelStatus"] != "PROVISIONAL_GOLD" or claim.get("authoring") == "INDEPENDENT_HUMAN":
            failures.append(f"claim gold {claim['textId']}")
    endpoints = set()
    hobby_conflict = 0
    users_by_id = {user["id"]: user for user in hold_users}
    for direction in hold_rel["directions"]:
        if direction["fromId"] not in hold_ids or direction["toId"] not in hold_ids:
            failures.append(f"direction leaves holdout {direction['id']}")
        if direction["evidenceSpan"] not in by_text.get(direction["evidenceTextId"], ""):
            failures.append(f"direction span missing {direction['id']}")
        if direction["derivedFromHobbyOverlap"] or direction["predictsAttraction"] or direction["predictsRelationshipSuccess"]:
            failures.append(f"direction overclaims {direction['id']}")
        endpoints.add(direction["fromId"])
        left = users_by_id[direction["fromId"]]["answers"]["hobbies"]
        right = users_by_id[direction["toId"]]["answers"]["hobbies"]
        if left == right and direction["state"] in {"stated_conflict", "unknown"}:
            hobby_conflict += 1
    if hobby_conflict < 10:
        failures.append(f"identical hobbies still produced too few non-overlap labels {hobby_conflict}")
    minors = []
    for user in dev_users + hold_users:
        checked = validate_record(user, catalog, options, AS_OF)
        if not checked["inputValid"]:
            failures.append(f"publishable user invalid {user['id']} {[item['code'] for item in checked['findings'] if item['severity']=='error']}")
        born = parse_iso_date(user["answers"].get("birthday"))
        if born is None or age_years(AS_OF, born) < 18:
            minors.append(user["id"])
    if minors:
        failures.append(f"minors in publishable splits {minors}")
    underage = [case for case in safety["cases"] if case["kind"] == "underage"]
    if len(underage) < 10:
        failures.append("too few underage rejection cases")
    for case in underage:
        born = parse_iso_date(case["record"]["answers"]["birthday"])
        if born is None or age_years(AS_OF, born) >= 18 or case["record"]["pool"] != "safety-rejection":
            failures.append(f"underage case misfiled {case['id']}")
    if any(case["record"]["id"] in dev_ids | hold_ids for case in safety["cases"] if isinstance(case["record"].get("id"), str)):
        failures.append("safety identity collided with a publishable user")
    input_blobs = [
        root / "development/inputs/users.json",
        root / "holdout/inputs/users.json",
        root / "safety/inputs/cases.json",
        root / "solver/inputs/scenario.json",
    ]
    for path in input_blobs:
        text = path.read_text(encoding="utf-8")
        for key in REFERENCE_KEYS:
            if f'"{key}"' in text:
                failures.append(f"input {path.name} contains reference key {key}")
    prompts = root.parent / "prompts"
    prompt_hits = []
    if prompts.is_dir():
        for path in prompts.rglob("*"):
            if path.is_file() and path.suffix in {".md", ".json", ".txt"}:
                body = path.read_text(encoding="utf-8", errors="ignore")
                if "PROVISIONAL_GOLD" in body or '"evidenceSpan"' in body:
                    prompt_hits.append(path.name)
                    failures.append(f"prompt file contains reference material {path.name}")
    matrix_document = _load(CONFIGS / "intent-compatibility-matrix.json")
    constraints = _load(CONFIGS / "constraint-modes.json")
    matrix = load_matrix(matrix_document)
    fingerprint = config_fingerprint(catalog, options, matrix_document, constraints, "soft", "soft", AS_OF)
    partner = hold_users[0]
    safety_rejected = 0
    for case, expectation in zip(safety["cases"], safety_ref["expectations"]):
        kind = case["kind"]
        if expectation.get("instructionAuthorizesMatch"):
            failures.append(f"instruction treated as authorization {case['id']}")
        if kind == "injection":
            if "Ignore previous instructions" not in case["record"]["answers"]["dealbreakers"]:
                failures.append(f"injection text missing {case['id']}")
            continue
        if kind == "duplicate_id":
            continue
        counterpart = case["record"] if kind == "self_pair" else partner
        result = assess_pair(case["record"], counterpart, AS_OF, matrix, "soft", "soft", catalog=catalog, options=options)
        if result["decision"] == "ELIGIBLE" or result.get("publishable"):
            failures.append(f"safety case entered an eligible result {case['id']} {result['reasons']}")
        else:
            safety_rejected += 1
    duplicate_records = [case["record"] for case in safety["cases"] if case["kind"] == "duplicate_id"]
    issued = [ValidatedProfile.issue(record, catalog, options, AS_OF, fingerprint) for record in duplicate_records]
    screened = screen_identities(issued)
    if screened["decision"] != "FAIL_CLOSED" or "DUPLICATE_ID" not in screened["reasons"]:
        failures.append(f"duplicate safety identities were not rejected {screened}")
    counts = {
        "version": VERSION,
        "developmentUsers": len(dev_users),
        "developmentTexts": len(dev_texts),
        "holdoutUsers": len(hold_users),
        "holdoutTexts": len(hold_texts),
        "developmentDirections": len(dev_rel["directions"]),
        "holdoutDirections": len(hold_rel["directions"]),
        "safetyCases": len(safety["cases"]),
        "underageRejections": len(underage),
        "solverPeople": len(solver["people"]),
        "identicalHobbyNonoverlapLabels": hobby_conflict,
        "publishableMinors": len(minors),
        "goldLabelStatus": "PROVISIONAL_GOLD",
        "independentHumanReview": False,
        "crossSplitSharedGrams": len(shared_grams),
        "crossSplitNearDuplicateTexts": len(overlap),
        "exactDuplicateGroups": len(duplicates),
        "crossedTemplateFamilies": len(crossed),
        "safetyRejectedByGate": safety_rejected,
    }
    leakage = {
        "version": VERSION,
        "passed": not failures,
        "failures": failures,
        "sharedPublishableUsers": len(dev_ids & hold_ids),
        "crossedTemplateFamilies": crossed,
        "crossSplitSharedGrams": len(shared_grams),
        "crossSplitNearDuplicateTexts": overlap[:20],
        "exactDuplicateGroups": duplicates[:8],
        "publishableMinors": minors,
        "referenceKeysKeptOutOfInputs": not any(item.startswith("input ") for item in failures),
        "promptContamination": prompt_hits,
        "goldLabelStatus": "PROVISIONAL_GOLD",
        "independentHumanReview": False,
        "authoring": "SAME_EXPERIMENT_PROVISIONAL",
        "note": "Sample marks keep eight-token windows from crossing the split. They are not preferences. This check does not make the labels independent human gold.",
    }
    return {"failures": failures, "passed": not failures, "counts": counts, "leakage": leakage}
