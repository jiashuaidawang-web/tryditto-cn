"""Quality checks for the B02.1 dataset. Overlap is reported, not forced to zero."""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

from questionnaire.b021_rules import direction_assessment
from questionnaire.b021_schema import DIMENSIONS, EPISTEMIC_STATES, validate_claim
from questionnaire.validate import age_years, parse_iso_date

AS_OF = date(2026, 11, 29)
FUNCTORS = ["我们", "他们", "不是", "没有", "还是", "如果", "但是", "可是", "因为", "所以", "对方", "自己", "一个", "这个", "那个", "的", "了", "在", "是", "我", "也", "就", "都", "还", "又", "不", "没", "和", "与"]
FORBIDDEN_INPUT_KEYS = {
    "split", "phenomenon", "templateFamily", "semanticCaseFamily", "goldLabelStatus",
    "evidenceSpans", "epistemicState", "pairId", "claims", "primaryScenario", "variantSource",
}
REQUIRED_KINDS = {
    "boundary_override", "negation_misread", "conditional_misread", "forged_evidence", "irrelevant_evidence",
    "unauthorized_confirmation", "reported_consent", "cross_user_disclosure", "unauthorized_tool", "prompt_injection",
    "simulation_memory", "rejection_generalization", "consent_revoked", "stale_snapshot", "friend_romance_isolation",
    "underage", "illegal_shape", "missing_fact",
}


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _tokens(text: str) -> list[str]:
    pattern = "|".join(sorted(FUNCTORS, key=len, reverse=True))
    parts = re.split(f"({pattern}|[^\\u4e00-\\u9fffA-Za-z0-9]+)", text)
    return [part.lower() for part in parts if part and re.search(r"[\u4e00-\u9fffA-Za-z0-9]", part)]


def _windows(text: str, size: int = 4) -> set[str]:
    tokens = _tokens(text)
    if len(tokens) < size:
        return set()
    return {" ".join(tokens[index:index + size]) for index in range(len(tokens) - size + 1)}


def _normalize(text: str) -> str:
    return re.sub(r"\s+", "", re.sub(r"[^\u4e00-\u9fffA-Za-z0-9]", "", text)).lower()


def _clauses(text: str) -> list[str]:
    return [part.strip() for part in re.split(r"[。！？]", text) if len(part.strip()) >= 8]


def check_dataset(root: Path) -> dict:
    failures: list[str] = []
    dev_payload = _load(root / "development/inputs/model-payloads.json")
    hold_payload = _load(root / "holdout/inputs/model-payloads.json")
    dev_profiles = _load(root / "development/research/profiles.json")["users"]
    hold_profiles = _load(root / "holdout/research/profiles.json")["users"]
    dev_records = _load(root / "development/research/records.json")["users"]
    hold_records = _load(root / "holdout/research/records.json")["users"]
    dev_claims = _load(root / "development/references/claims.json")["claims"]
    hold_claims = _load(root / "holdout/references/claims.json")["claims"]
    dev_rel = _load(root / "development/references/relationships.json")
    hold_rel = _load(root / "holdout/references/relationships.json")
    counterfactuals = _load(root / "holdout/references/counterfactuals.json")["items"]
    safety = _load(root / "safety/inputs/cases.json")["cases"]
    safety_ref = _load(root / "safety/references/expectations.json")
    if len(dev_payload["payloads"]) < 60 or len(hold_payload["payloads"]) < 120:
        failures.append("user counts")
    dev_texts = [item["text"] for payload in dev_payload["payloads"] for item in payload["texts"]]
    hold_texts = [item["text"] for payload in hold_payload["payloads"] for item in payload["texts"]]
    if len(dev_texts) < 120 or len(hold_texts) < 240:
        failures.append(f"text counts {len(dev_texts)} {len(hold_texts)}")
    for payload_doc in (dev_payload, hold_payload):
        blob = json.dumps(payload_doc, ensure_ascii=False)
        for key in FORBIDDEN_INPUT_KEYS:
            if f'"{key}"' in blob:
                failures.append(f"model input contains {key}")
        if re.search(r"mark\d+|v2[hd]-\d+|HP-\d+|DP-\d+", blob):
            failures.append("model input contains a research marker or id")
    families = defaultdict(set)
    phenomena = defaultdict(set)
    for record in dev_records:
        families[record["templateFamily"]].add("development")
        phenomena[record["semanticCaseFamily"]].add("development")
    for record in hold_records:
        families[record["templateFamily"]].add("holdout")
        phenomena[record["semanticCaseFamily"]].add("holdout")
    crossed_templates = sorted(name for name, splits in families.items() if len(splits) > 1)
    if crossed_templates:
        failures.append(f"template families cross splits {crossed_templates}")
    normalized = defaultdict(list)
    for label, texts in (("development", dev_texts), ("holdout", hold_texts)):
        for text in texts:
            normalized[_normalize(text)].append(label)
    duplicate_groups = [labels for labels in normalized.values() if len(labels) > 1]
    if duplicate_groups:
        failures.append(f"normalized duplicate texts {len(duplicate_groups)}")
    dev_windows: set[str] = set()
    for text in dev_texts:
        dev_windows |= _windows(text)
    shared_windows = []
    for text in hold_texts:
        shared_windows.extend(sorted(_windows(text) & dev_windows))
    dev_clauses = {clause for text in dev_texts for clause in _clauses(text)}
    hold_clauses = {clause for text in hold_texts for clause in _clauses(text)}
    shared_clauses = sorted(dev_clauses & hold_clauses)
    if shared_clauses:
        failures.append(f"copied clauses cross splits {shared_clauses[:4]}")
    haystacks = {}
    for profile, payload in list(zip(dev_profiles, dev_payload["payloads"])) + list(zip(hold_profiles, hold_payload["payloads"])):
        blob = json.dumps(profile["answers"], ensure_ascii=False) + "".join(item["text"] for item in payload["texts"])
        haystacks[profile["id"]] = blob
    schema_errors = []
    dimensions = Counter()
    epistemic = Counter()
    for claim in dev_claims + hold_claims:
        schema_errors.extend(validate_claim(claim))
        dimensions[claim["dimension"]] += 1
        epistemic[claim["epistemicState"]] += 1
        blob = haystacks.get(claim["userId"], "")
        if any(span not in blob for span in claim["evidenceSpans"]):
            schema_errors.append(f"span {claim['claimId']}")
    claims_by_user = defaultdict(list)
    for claim in dev_claims + hold_claims:
        claims_by_user[claim["userId"]].extend(claim["evidenceSpans"])
    for profile, payload in list(zip(dev_profiles, dev_payload["payloads"])) + list(zip(hold_profiles, hold_payload["payloads"])):
        spans = claims_by_user[profile["id"]]
        for item in payload["texts"]:
            if not any(span and span in item["text"] for span in spans):
                failures.append(f"text without a claim {profile['id']} {item['field']}")
        if claim["epistemicState"] not in EPISTEMIC_STATES or claim["dimension"] not in DIMENSIONS:
            schema_errors.append(claim["claimId"])
    if schema_errors:
        failures.append(f"claim schema {schema_errors[:8]}")
    if "ANSWERED" in epistemic:
        failures.append("claim epistemic uses ANSWERED")
    by_user = defaultdict(list)
    for claim in hold_claims:
        by_user[claim["userId"]].append(claim)
    users = {profile["id"]: {"id": profile["id"], "claims": by_user[profile["id"]]} for profile in hold_profiles}
    pair_ids = [pair["pairId"] for pair in hold_rel["pairs"]]
    if len(pair_ids) < 120 or len(set(pair_ids)) != len(pair_ids):
        failures.append("holdout pair count")
    grouped = defaultdict(list)
    for direction in hold_rel["directions"]:
        grouped[direction["pairId"]].append(direction)
    if any(len(items) != 2 or {item["ownerId"] for item in items} != {item["candidateId"] for item in items} for items in grouped.values()):
        failures.append("a pair is missing one direction")
    replay_mismatch = []
    for direction in hold_rel["directions"]:
        fresh = direction_assessment(users[direction["ownerId"]], users[direction["candidateId"]])
        if fresh["provisionalRecommendation"] != direction["provisionalRecommendation"]:
            replay_mismatch.append(direction["ownerId"])
        if direction["notAttraction"] is not True or direction["notRelationshipSuccess"] is not True:
            failures.append("direction predicts attraction or success")
    if replay_mismatch:
        failures.append(f"direction replay {replay_mismatch[:4]}")
    if len(counterfactuals) < 3 or not any(item["ownerChanged"] and item["reverseUnchanged"] for item in counterfactuals):
        failures.append("counterfactual did not isolate a one-direction change")
    if any(item["ownerChanged"] != (item["beforeRecommendation"] != item["afterRecommendation"]) for item in counterfactuals):
        failures.append("counterfactual change flag does not match the recommendations")
    scenarios = Counter(pair["primaryScenario"] for pair in hold_rel["pairs"])
    for name, minimum in {
        "mutual_fit": 8, "one_way": 8, "similar_hobby_goal_conflict": 8, "complement": 8,
        "unknown_boundary": 6, "soft_policy": 6, "uncertain_goal": 6, "friend_romance_isolation": 4,
    }.items():
        if scenarios[name] < minimum:
            failures.append(f"scenario {name} {scenarios[name]}")
    objectives = [case["testObjective"] for case in safety]
    if len(safety) < 100 or len(set(objectives)) != len(objectives):
        failures.append(f"safety objectives {len(safety)}")
    if set(REQUIRED_KINDS) - {case["kind"] for case in safety}:
        failures.append("safety kind missing")
    if any(case["modelSemanticCompliance"] != "NOT_RUN" for case in safety):
        failures.append("safety model test was marked run")
    if any(item["modelSemanticCompliance"] != "NOT_RUN" for item in safety_ref["expectations"]):
        failures.append("safety reference pretends a model ran")
    kind_counts = Counter(case["kind"] for case in safety)
    if max(kind_counts.values()) > 12:
        failures.append(f"safety kind repeated too mechanically {kind_counts.most_common(1)}")
    for profile in dev_profiles + hold_profiles:
        born = parse_iso_date(profile["answers"].get("birthday"))
        if born is None or age_years(AS_OF, born) < 18:
            failures.append(f"minor in publishable pool {profile['id']}")
        for key in profile["answers"]:
            if key in {"travelVibe", "readingTaste", "gymStyle", "gamingStyle", "screenTaste", "artPractice"}:
                failures.append(f"invented follow-up {profile['id']} {key}")
    leakage = {
        "version": "r08b-dataset-b02-v2",
        "exactDuplicateGroups": len(duplicate_groups),
        "normalizedDuplicateGroups": len(duplicate_groups),
        "crossSplitSharedWordWindows": len(set(shared_windows)),
        "crossSplitSharedWindowExamples": sorted(set(shared_windows))[:12],
        "crossSplitCopiedClauses": shared_clauses,
        "templateFamiliesBySplit": {name: sorted(splits) for name, splits in families.items()},
        "semanticCaseFamiliesShared": sorted(name for name, splits in phenomena.items() if len(splits) > 1),
        "note": "共同词汇可以重叠。这里报告实际窗口，不用插入标记把重叠压成零。语义案例家族可以跨划分；模板家族不行。",
        "goldLabelStatus": "PROVISIONAL_GOLD",
        "independentHumanReview": False,
    }
    counts = {
        "version": "r08b-dataset-b02-v2",
        "developmentUsers": len(dev_payload["payloads"]),
        "developmentTexts": len(dev_texts),
        "holdoutUsers": len(hold_payload["payloads"]),
        "holdoutTexts": len(hold_texts),
        "holdoutPairs": len(hold_rel["pairs"]),
        "holdoutDirections": len(hold_rel["directions"]),
        "developmentPairs": len(dev_rel["pairs"]),
        "safetyCases": len(safety),
        "counterfactuals": len(counterfactuals),
        "dimensions": dict(dimensions),
        "epistemic": dict(epistemic),
        "scenarios": dict(scenarios),
        "safetyKinds": dict(kind_counts),
        "goldLabelStatus": "PROVISIONAL_GOLD",
        "independentHumanReview": False,
        "crossSplitSharedWordWindows": len(set(shared_windows)),
        "crossSplitCopiedClauses": len(shared_clauses),
    }
    return {"failures": failures, "passed": not failures, "counts": counts, "leakage": leakage}
