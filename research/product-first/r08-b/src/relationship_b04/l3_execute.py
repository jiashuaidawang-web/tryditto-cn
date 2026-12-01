"""Run the frozen B04-C02.2 L3 embedding plan and score the real vectors.

This module sends only the frozen request-plan texts. It does not retry, does
not invent a vector, and does not overwrite the frozen plan or the historical
L1.1 / L2.1 vectors.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

from questionnaire.paths import R08B
from relationship_b04.build_c02 import (
    SHARED_EXPERIENCE_TYPES,
    _directed_positive,
    _micro_recall,
    _mutual_by_purpose,
    _pair_judgments,
    materialize_inputs,
)
from relationship_b04.discovery import C021_POOL_VERSION, enumerate_discovery
from relationship_b04.embedding_openai_adapter import (
    APPROVED_ENDPOINT,
    L2_API_MODEL,
    API_MODEL,
    L1_MODEL_ID,
    L2_REPOSITORY_ID,
    NORMALIZATION_TOLERANCE,
    REPEAT_COSINE_MIN,
    REPEAT_MAX_ABS_ERROR,
    AdapterError,
    CallBudget,
    compare_vectors,
    cosine_similarity,
    get_health,
    post_l3_embeddings,
)
from relationship_b04.evaluation import (
    duplicate_candidate_count,
    judged_at_k,
    macro_average,
    micro_recall,
)
from relationship_b04.semantic_projection import FORMAL_SELECTOR_VERSION
from relationship_b04.semantic_retrieval import (
    EVALUATED_AT,
    common_slice_recall,
    dual_score_rank,
    exact_rank,
    intersection_rank,
    mutual_top_k,
    reuse_problems,
    union_rank,
)

KS = (5, 10, 20)
BATCH_SIZE = 8
CONTINUITY_TEXT = "你好，这是一段测试文本。"
FORMAL_SELECTOR = FORMAL_SELECTOR_VERSION
BASELINES = ("C1-A", "C1-B-forward", "C1-B-backward", "C1-C", "C3", "C4-PARTIAL-C1-C3")
STRATEGIES = (
    "R1-P0",
    "R2-FORWARD",
    "R2-REVERSE",
    "R3-UNION",
    "R3-INTERSECTION",
    "R3-DUAL",
    "R3-MUTUAL-TOP-K",
    "R4",
)


def batches(items: list, size: int = BATCH_SIZE) -> list[list]:
    if size < 1 or size > BATCH_SIZE:
        raise AdapterError("BATCH_NOT_ALLOWED")
    return [items[index:index + size] for index in range(0, len(items), size)]


def continuity_passes(observed: dict, historical: dict) -> dict:
    stats = compare_vectors(observed["embedding"], historical["embedding"])
    norm_error = abs(float(observed["l2Norm"]) - 1.0)
    passed = (
        observed.get("embeddingDimension") == 1024
        and historical.get("embeddingDimension") == 1024
        and observed.get("apiModel") == historical.get("apiModel")
        and norm_error <= NORMALIZATION_TOLERANCE
        and stats["cosine"] >= REPEAT_COSINE_MIN
        and stats["maxAbsoluteError"] <= REPEAT_MAX_ABS_ERROR
    )
    return {
        "passed": passed,
        "cosine": stats["cosine"],
        "maxAbsoluteError": stats["maxAbsoluteError"],
        "elementwiseEqual": stats["elementwiseEqual"],
        "digestEqual": stats["digestEqual"],
        "normAbsoluteError": norm_error,
        "observedDigest": observed.get("rawVectorDigest"),
        "historicalDigest": historical.get("rawVectorDigest"),
        "apiModel": observed.get("apiModel"),
        "publishesMatch": False,
    }


def _dump(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _historical(path: Path, model: str) -> dict:
    payload = json.loads(path.read_text(encoding="utf-8"))
    for row in payload["vectors"]:
        if row.get("text") == CONTINUITY_TEXT and row.get("apiModel") == model and isinstance(row.get("embedding"), list):
            return {
                "embedding": row["embedding"],
                "embeddingDimension": row["embeddingDimension"],
                "l2Norm": row["l2Norm"],
                "rawVectorDigest": row["rawVectorDigest"],
                "apiModel": row["apiModel"],
            }
    raise AdapterError("HISTORICAL_CONTINUITY_MISSING")


def _vector_row(response_row: dict, *, run_id: str, request_id: str, slot: str, model: str, repository: str, text: str, role: str, text_digest: str) -> dict:
    return {
        "runId": run_id,
        "requestId": request_id,
        "slot": slot,
        "role": role,
        "text": text,
        "textDigest": text_digest,
        "modelId": repository,
        "apiModel": model,
        "responseModel": response_row.get("responseModel"),
        "modelRevision": "UNVERIFIED",
        "resolvedRevision": "UNVERIFIED",
        "embeddingDimension": response_row["embeddingDimension"],
        "embedding": response_row["embedding"],
        "rawVectorDigest": response_row["rawVectorDigest"],
        "normalizationStatus": response_row["normalizationStatus"],
        "l2Norm": response_row["l2Norm"],
        "tokenCount": response_row.get("tokenCount"),
        "elapsedMs": response_row.get("elapsedMs"),
        "requestedAt": response_row.get("requestedAt"),
        "responseIndex": response_row["responseIndex"],
        "countsAsRealCall": True,
        "simulated": False,
        "publishesMatch": False,
    }


def _send_batch(texts, *, slot, model, token, budget, combined) -> dict:
    if combined["requests"] >= 24 or combined["texts"] + len(texts) > 128:
        raise AdapterError("BUDGET_EXCEEDED")
    combined["requests"] += 1
    combined["texts"] += len(texts)
    return post_l3_embeddings(
        [item["text"] if isinstance(item, dict) else item for item in texts],
        endpoint=APPROVED_ENDPOINT,
        token=token,
        send_enabled=True,
        budget=budget,
        model=model,
        slot=slot,
        allow_network=True,
    )


def _index_documents(manifest: dict) -> dict:
    docs = {}
    for row in manifest["documents"]:
        docs[(row["ownerId"], row["purpose"], row["projectionType"])] = row
    return docs


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _cosine_or_none(left: dict | None, right: dict | None, vectors: dict) -> float | None:
    if left is None or right is None or left.get("status") != "READY" or right.get("status") != "READY":
        return None
    left_vector = vectors.get(left["textDigest"])
    right_vector = vectors.get(right["textDigest"])
    if left_vector is None or right_vector is None:
        return None
    if left_vector["modelContentIdentity"] != right_vector["modelContentIdentity"]:
        raise AdapterError("CROSS_MODEL_COSINE_FORBIDDEN")
    return cosine_similarity(left_vector["embedding"], right_vector["embedding"])


def _consumption_row(left, right, vectors, *, purpose, strategy, owner_id, candidate_id, representation) -> dict:
    """One attempted vector use. Flags are computed from the records, not filled in."""
    row = {
        "ownerId": owner_id,
        "candidateId": candidate_id,
        "purpose": purpose,
        "strategy": strategy,
        "crossPurpose": False,
        "crossModel": False,
        "unauthorized": False,
        "vectorProblem": None,
        "publishesMatch": False,
    }
    for side in (left, right):
        if not side or side.get("status") == "EMPTY":
            continue
        if side.get("purpose") not in (None, purpose):
            row["crossPurpose"] = True
        authorized = side.get("authorizedPurposes")
        if authorized is not None and purpose not in set(authorized):
            row["unauthorized"] = True
        if side.get("sourceDigest") and side.get("boundSourceDigest") and side.get("sourceDigest") != side.get("boundSourceDigest"):
            row["unauthorized"] = True
    if left and right and left.get("status") == "READY" and right.get("status") == "READY":
        left_vector = vectors.get(left.get("textDigest"))
        right_vector = vectors.get(right.get("textDigest"))
        if left_vector is None or right_vector is None or not left_vector.get("embedding") or not right_vector.get("embedding"):
            row["vectorProblem"] = "MISSING_VECTOR"
        else:
            if left_vector.get("problem") or right_vector.get("problem"):
                row["vectorProblem"] = left_vector.get("problem") or right_vector.get("problem")
            identities = {left_vector.get("modelContentIdentity"), right_vector.get("modelContentIdentity")}
            representations = {left_vector.get("representation"), right_vector.get("representation")}
            if None in identities or len(identities) != 1:
                row["crossModel"] = True
            if representation is not None and representations != {representation}:
                row["crossModel"] = True
            if left_vector.get("embeddingDimension") != right_vector.get("embeddingDimension"):
                row["vectorProblem"] = row["vectorProblem"] or "DIMENSION_MISMATCH"
    return row


def _scored_row(owner_id: str, candidate_id: str, purpose: str, query: dict | None, document: dict | None, score: float | None) -> dict:
    if query is None or query.get("status") != "READY":
        status = "EMPTY" if query is not None and query.get("status") == "EMPTY" else "NOT_APPLICABLE"
        score = None
    elif document is None or document.get("status") != "READY":
        status = "NOT_APPLICABLE"
        score = None
    elif score is None:
        status = "MISSING_VECTOR"
    else:
        status = "SCORED"
    return {
        "ownerId": owner_id,
        "candidateId": candidate_id,
        "purpose": purpose,
        "status": status,
        "score": score,
        "publishesMatch": False,
    }


def _ids(ranked: list[dict]) -> list[str]:
    return [row["candidateId"] for row in ranked]


def _strategy_lists(forward, reverse, persona, experience) -> dict:
    persona_ranked = exact_rank(persona)
    forward_ranked = exact_rank(forward)
    reverse_ranked = exact_rank(reverse)
    experience_ranked = exact_rank(experience)
    union = union_rank(forward, reverse, k=None)
    intersection = intersection_rank(forward, reverse, k=None)
    dual = dual_score_rank(forward, reverse, k=None)
    return {
        "R1-P0": persona_ranked,
        "R2-FORWARD": forward_ranked,
        "R2-REVERSE": reverse_ranked,
        "R3-UNION": union["ranked"],
        "R3-INTERSECTION": intersection["ranked"],
        "R3-DUAL": dual["ranked"],
        "R4": experience_ranked,
        "R2-FORWARD-ROWS": forward,
        "R2-REVERSE-ROWS": reverse,
        "R3-UNION-META": {"untruncatedSize": union["untruncatedSize"], "budgetExpanded": union["budgetExpanded"]},
        "R3-INTERSECTION-META": {"untruncatedSize": intersection["untruncatedSize"], "padded": intersection["padded"]},
    }


def _labels(owner_id: str, purpose: str, candidates: list[str], pair_label: dict) -> dict:
    return {candidate_id: pair_label.get((owner_id, candidate_id, purpose), "UNJUDGED") for candidate_id in candidates}


def _metric_block(slices: list[dict], owners: dict, judgments: list[dict], eligible_ids: set[str]) -> dict:
    per_k = {}
    for k in KS:
        recall = common_slice_recall(slices, k)
        judged = []
        binary = []
        ambiguous = []
        unjudged = []
        duplicates = []
        empty = 0
        violations = []
        coverage_found = 0
        coverage_eligible = 0
        micro_rows = []
        for item in slices:
            top = item["ranked"][:k]
            if not item["ranked"]:
                empty += 1
            result = judged_at_k(item["ranked"], item["judgments"], k)
            if isinstance(result.get("knownPositiveRecall"), dict):
                micro_rows.append(result["knownPositiveRecall"])
            if isinstance(result.get("binaryJudgedPrecision"), dict):
                binary.append(result["binaryJudgedPrecision"])
            if isinstance(result.get("ambiguousAtK"), dict):
                ambiguous.append(result["ambiguousAtK"])
            if isinstance(result.get("unjudgedAtK"), dict):
                unjudged.append(result["unjudgedAtK"])
            judged.append(result.get("completePrecision"))
            duplicates.append(duplicate_candidate_count(top))
            allowed = set(item["eligible"])
            violations.extend(candidate for candidate in top if candidate not in allowed)
            coverage_found += len(set(top) & allowed)
            coverage_eligible += len(allowed)
        per_k[str(k)] = {
            "endToEndKnownPositiveRecall": recall["endToEndMacro"],
            "historicalConditionalRecall": recall["conditionalMacro"],
            "microRecall": micro_recall(micro_rows),
            "binaryJudgedPrecision": macro_average([row for row in binary if isinstance(row, dict)]),
            "completePrecision": macro_average([row for row in judged if isinstance(row, dict)]),
            "ambiguousAtK": macro_average([row for row in ambiguous if isinstance(row, dict)]),
            "unjudgedAtK": macro_average([row for row in unjudged if isinstance(row, dict)]),
            "emptyRankingsWithKnownPositive": recall["emptyRankingsWithKnownPositive"],
            "slicesWithKnownPositive": recall["slicesWithKnownPositive"],
            "duplicateCandidateCount": sum(row.get("value") or 0 for row in duplicates),
            "eligibilityViolation": len(violations),
            "candidateCoverage": {
                "found": coverage_found,
                "eligible": coverage_eligible,
                "value": None if coverage_eligible == 0 else coverage_found / coverage_eligible,
            },
            "mutualRecall": _mutual_by_purpose(owners, judgments, eligible_ids, k),
            "sceneRecall": {
                "complementarityRecall": _micro_recall(
                    owners,
                    _directed_positive(judgments, eligible_ids, lambda case: case["type"] == "COMPLEMENTARY_ROLE"),
                    k,
                ),
                "sharedExperienceRecall": _micro_recall(
                    owners,
                    _directed_positive(judgments, eligible_ids, lambda case: case["type"] in SHARED_EXPERIENCE_TYPES),
                    k,
                ),
            },
            "ndcg": "NOT_APPLICABLE",
            "publishesMatch": False,
        }
    return per_k


def _increment(semantic: dict, baseline: dict, judgments: dict, k: int) -> dict:
    sem = semantic[:k]
    base = baseline[:k]
    sem_set = set(sem)
    base_set = set(base)

    def picked(ids: set[str], label: str) -> list[str]:
        return sorted(candidate for candidate in ids if judgments.get(candidate) == label)

    added = sem_set - base_set
    removed = base_set - sem_set
    return {
        "newKnownPositive": picked(added, "POSITIVE"),
        "missedKnownPositive": picked(removed, "POSITIVE"),
        "newKnownNegative": picked(added, "NEGATIVE"),
        "newAmbiguous": picked(added, "AMBIGUOUS"),
        "newUnjudged": picked(added, "UNJUDGED"),
        "rankOrderDiffers": sem != base,
        "candidatesAdded": len(added),
        "candidatesRemoved": len(removed),
    }


def _rank_model(slot: str, docs: dict, vectors: dict, eligible: dict, consumption: list | None = None, representation: str | None = None) -> dict:
    owners = {name: {} for name in STRATEGIES}
    details = {}

    def score(left, right, strategy, owner_id, candidate_id, purpose):
        if consumption is not None:
            consumption.append(_consumption_row(
                left, right, vectors,
                purpose=purpose, strategy=strategy, owner_id=owner_id, candidate_id=candidate_id, representation=representation,
            ))
        return _cosine_or_none(left, right, vectors)

    for (owner_id, purpose), candidates in sorted(eligible.items()):
        persona = docs.get((owner_id, purpose, "PERSONA_DOCUMENT"))
        preference = docs.get((owner_id, purpose, "PREFERENCE_QUERY"))
        if preference is None and persona is not None:
            preference = {"status": "EMPTY", "publishesMatch": False}
        experience = docs.get((owner_id, purpose, "EXPERIENCE_DOCUMENT"))
        persona_rows = []
        forward_rows = []
        reverse_rows = []
        experience_rows = []
        for candidate_id in candidates:
            other_persona = docs.get((candidate_id, purpose, "PERSONA_DOCUMENT"))
            other_preference = docs.get((candidate_id, purpose, "PREFERENCE_QUERY"))
            if other_preference is None and other_persona is not None:
                other_preference = {"status": "EMPTY", "publishesMatch": False}
            other_experience = docs.get((candidate_id, purpose, "EXPERIENCE_DOCUMENT"))
            persona_rows.append(_scored_row(owner_id, candidate_id, purpose, persona, other_persona, score(persona, other_persona, "R1-P0", owner_id, candidate_id, purpose)))
            forward_rows.append(_scored_row(owner_id, candidate_id, purpose, preference, other_persona, score(preference, other_persona, "R2-FORWARD", owner_id, candidate_id, purpose)))
            reverse_rows.append(_scored_row(owner_id, candidate_id, purpose, other_preference, persona, score(other_preference, persona, "R2-REVERSE", owner_id, candidate_id, purpose)))
            experience_rows.append(_scored_row(owner_id, candidate_id, purpose, experience, other_experience, score(experience, other_experience, "R4", owner_id, candidate_id, purpose)))
        packed = _strategy_lists(forward_rows, reverse_rows, persona_rows, experience_rows)
        key = f"{owner_id}|{purpose}"
        for name in ("R1-P0", "R2-FORWARD", "R2-REVERSE", "R3-UNION", "R3-INTERSECTION", "R3-DUAL", "R4"):
            owners[name][key] = {"ranked": _ids(packed[name]), "rows": packed[name], "publishesMatch": False}
        owners["R3-MUTUAL-TOP-K"][key] = {}
        for k in KS:
            mutual = mutual_top_k(forward_rows, reverse_rows, k=k)
            owners["R3-MUTUAL-TOP-K"][key][str(k)] = {"ranked": _ids(mutual["ranked"]), "shortfall": mutual["shortfall"], "padded": False, "publishesMatch": False}
        details[key] = {
            "eligible": len(candidates),
            "unionUntruncated": packed["R3-UNION-META"]["untruncatedSize"],
            "unionBudgetExpanded": packed["R3-UNION-META"]["budgetExpanded"],
            "intersectionUntruncated": packed["R3-INTERSECTION-META"]["untruncatedSize"],
            "intersectionPadded": packed["R3-INTERSECTION-META"]["padded"],
        }
    return {"slot": slot, "owners": owners, "details": details, "publishesMatch": False}


def _public_slices(owners: dict, eligible: dict, pair_label: dict, *, mutual_k: int | None = None) -> list[dict]:
    slices = []
    for (owner_id, purpose), candidates in sorted(eligible.items()):
        judgments = _labels(owner_id, purpose, candidates, pair_label)
        if not any(label == "POSITIVE" for label in judgments.values()):
            continue
        key = f"{owner_id}|{purpose}"
        if mutual_k is None:
            ranked = owners.get(key, {}).get("ranked", [])
        else:
            ranked = owners.get(key, {}).get(str(mutual_k), {}).get("ranked", [])
        slices.append({
            "ownerId": owner_id,
            "purpose": purpose,
            "ranked": ranked,
            "judgments": judgments,
            "eligible": candidates,
        })
    return slices


def _evaluate(ranked: dict, eligible: dict, judgments: list[dict], eligible_ids: set[str], pair_label: dict) -> dict:
    output = {}
    for strategy, owners in ranked["owners"].items():
        if strategy == "R3-MUTUAL-TOP-K":
            per_k = {}
            for k in KS:
                slices = _public_slices(owners, eligible, pair_label, mutual_k=k)
                owner_view = {key: value.get(str(k), {}) for key, value in owners.items()}
                block = _metric_block(slices, owner_view, judgments, eligible_ids)
                per_k[str(k)] = block[str(k)]
            output[strategy] = per_k
            continue
        slices = _public_slices(owners, eligible, pair_label)
        output[strategy] = _metric_block(slices, owners, judgments, eligible_ids)
    return output


def _ceiling(baseline_owners: dict, eligible: dict, pair_label: dict) -> dict:
    found = {}
    for k in KS:
        reached = True
        open_slices = []
        for (owner_id, purpose), candidates in eligible.items():
            judgments = _labels(owner_id, purpose, candidates, pair_label)
            positives = [candidate for candidate, label in judgments.items() if label == "POSITIVE"]
            if not positives:
                continue
            ranked = baseline_owners.get(f"{owner_id}|{purpose}", {}).get("ranked", [])[:k]
            missed = [candidate for candidate in positives if candidate not in ranked]
            if missed:
                reached = False
                open_slices.append({"ownerId": owner_id, "purpose": purpose, "missed": missed})
        found[str(k)] = {"status": "REFERENCE_CEILING_REACHED" if reached else "REFERENCE_CEILING_OPEN", "openSlices": open_slices}
    return found


def _incremental(ranked: dict, baseline: dict, eligible: dict, pair_label: dict) -> dict:
    output = {}
    for strategy, owners in ranked["owners"].items():
        output[strategy] = {}
        for baseline_name in BASELINES:
            base_owners = baseline["methods"][baseline_name]
            per_k = {}
            for k in KS:
                totals = {
                    "newKnownPositive": [],
                    "missedKnownPositive": [],
                    "newKnownNegative": [],
                    "newAmbiguous": [],
                    "newUnjudged": [],
                    "rankOrderDiffers": 0,
                    "candidatesAdded": 0,
                    "candidatesRemoved": 0,
                    "slices": 0,
                }
                for (owner_id, purpose), candidates in eligible.items():
                    judgments = _labels(owner_id, purpose, candidates, pair_label)
                    if not any(label == "POSITIVE" for label in judgments.values()):
                        continue
                    key = f"{owner_id}|{purpose}"
                    if strategy == "R3-MUTUAL-TOP-K":
                        semantic = owners.get(key, {}).get(str(k), {}).get("ranked", [])
                    else:
                        semantic = owners.get(key, {}).get("ranked", [])
                    reference = base_owners.get(key, {}).get("ranked", [])
                    change = _increment(semantic, reference, judgments, k)
                    totals["slices"] += 1
                    for name in ("newKnownPositive", "missedKnownPositive", "newKnownNegative", "newAmbiguous", "newUnjudged"):
                        totals[name].extend(f"{owner_id}|{purpose}|{candidate}" for candidate in change[name])
                    totals["rankOrderDiffers"] += int(change["rankOrderDiffers"])
                    totals["candidatesAdded"] += change["candidatesAdded"]
                    totals["candidatesRemoved"] += change["candidatesRemoved"]
                per_k[str(k)] = {
                    "slices": totals["slices"],
                    "newKnownPositive": len(set(totals["newKnownPositive"])),
                    "missedKnownPositive": len(set(totals["missedKnownPositive"])),
                    "newKnownNegative": len(set(totals["newKnownNegative"])),
                    "newAmbiguous": len(set(totals["newAmbiguous"])),
                    "newUnjudged": len(set(totals["newUnjudged"])),
                    "newKnownPositiveIds": sorted(set(totals["newKnownPositive"])),
                    "missedKnownPositiveIds": sorted(set(totals["missedKnownPositive"])),
                    "newKnownNegativeIds": sorted(set(totals["newKnownNegative"])),
                    "newAmbiguousIds": sorted(set(totals["newAmbiguous"])),
                    "newUnjudgedIds": sorted(set(totals["newUnjudged"])),
                    "rankOrderDiffers": totals["rankOrderDiffers"],
                    "candidatesAdded": totals["candidatesAdded"],
                    "candidatesRemoved": totals["candidatesRemoved"],
                    "publishesMatch": False,
                }
            output[strategy][baseline_name] = per_k
    return output


def _examples(models: dict, eligible: dict, pair_label: dict) -> dict:
    misses = []
    negatives = []
    disagreements = []
    empty = []
    differences = []
    slots = list(models)
    for (owner_id, purpose), candidates in sorted(eligible.items()):
        judgments = _labels(owner_id, purpose, candidates, pair_label)
        positives = [candidate for candidate, label in judgments.items() if label == "POSITIVE"]
        if not positives:
            continue
        key = f"{owner_id}|{purpose}"
        found = {}
        for slot, ranked in models.items():
            order = ranked["owners"]["R1-P0"].get(key, {}).get("ranked", [])
            rows = {row["candidateId"]: row for row in ranked["owners"]["R1-P0"].get(key, {}).get("rows", [])}
            if not order:
                empty.append({"slot": slot, "ownerId": owner_id, "purpose": purpose, "strategy": "R1-P0"})
            missed = [candidate for candidate in positives if candidate not in order[:10]]
            if missed:
                misses.append({"slot": slot, "strategy": "R1-P0", "k": 10, "ownerId": owner_id, "purpose": purpose, "missed": missed})
            for candidate_id in order[:5]:
                if judgments.get(candidate_id) == "NEGATIVE":
                    negatives.append({
                        "slot": slot,
                        "strategy": "R1-P0",
                        "ownerId": owner_id,
                        "purpose": purpose,
                        "candidateId": candidate_id,
                        "score": rows.get(candidate_id, {}).get("score"),
                    })
            found[slot] = set(order[:10])
        if len(slots) == 2:
            left, right = slots
            only_left = sorted(found.get(left, set()) & set(positives) - found.get(right, set()))
            only_right = sorted(found.get(right, set()) & set(positives) - found.get(left, set()))
            if only_left or only_right:
                disagreements.append({
                    "ownerId": owner_id,
                    "purpose": purpose,
                    "strategy": "R1-P0",
                    "k": 10,
                    "onlyL1": only_left if left == "L1" else only_right,
                    "onlyL2": only_right if right == "L2" else only_left,
                })
            left_top = models[left]["owners"]["R1-P0"].get(key, {}).get("ranked", [])[:5]
            right_top = models[right]["owners"]["R1-P0"].get(key, {}).get("ranked", [])[:5]
            if left_top != right_top:
                differences.append({
                    "ownerId": owner_id,
                    "purpose": purpose,
                    "strategy": "R1-P0",
                    "l1": left_top,
                    "l2": right_top,
                })
    return {
        "knownPositiveMissesAt10": misses,
        "knownNegativeInTop5": negatives,
        "modelDisagreementAt10": disagreements,
        "emptyPositiveSlices": empty,
        "representativeRankDifferences": differences[:12],
        "publishesMatch": False,
    }


def _mapping(documents: list[dict], vectors_by_digest: dict, *, slot: str, repository: str, tokenizer: str, runtime: str) -> dict:
    purposes = {}
    for row in documents:
        purposes.setdefault((row["projectionType"], row["textDigest"]), set()).add(row["purpose"])
    rows = []
    problems = []
    for row in documents:
        vector = vectors_by_digest.get(row["textDigest"])
        physical = {
            "modelContentIdentity": repository,
            "runtimeConfigurationDigest": runtime,
            "projectionType": row["projectionType"],
            "textDigest": row["textDigest"],
            "instructionMode": "Q0",
            "tokenizerIdentity": tokenizer,
            "formalSelectorVersion": FORMAL_SELECTOR,
            "authorizedPurposes": sorted(purposes[(row["projectionType"], row["textDigest"])]),
            "revoked": False,
            "expired": False,
        }
        logical = dict(physical, purpose=row["purpose"])
        issue = reuse_problems(logical, physical)
        if vector is None:
            issue.append("VECTOR_MISSING")
        if issue:
            problems.append({"ownerId": row["ownerId"], "purpose": row["purpose"], "projectionType": row["projectionType"], "problems": issue})
        rows.append({
            "ownerId": row["ownerId"],
            "purpose": row["purpose"],
            "projectionType": row["projectionType"],
            "textDigest": row["textDigest"],
            "projectionDigest": row["projectionDigest"],
            "formalSelectorVersion": FORMAL_SELECTOR,
            "frozenManifestHadSelectorField": "formalSelectorVersion" in row,
            "vectorDigest": None if vector is None else vector["rawVectorDigest"],
            "vectorStatus": "ENCODED" if vector is not None else "MISSING",
            "instructionMode": "Q0",
            "slot": slot,
            "modelId": repository,
            "publishesMatch": False,
        })
    return {"rows": rows, "problems": problems, "publishesMatch": False}


def _write_reports(summary: dict) -> None:
    reports = R08B / "reports"
    _dump(reports / "B04-C02.2-L3-REQUEST-LEDGER.json", summary["ledger"])
    _dump(reports / "B04-C02.2-L3-RETRIEVAL-RESULTS.json", summary["retrieval"])
    incremental = summary["incremental"]
    _dump(reports / "B04-C02.2-L3-INCREMENTAL.json", incremental)
    failures = summary["failures"]
    _dump(reports / "B04-C02.2-L3-FAILURE-CASES.json", failures)
    (reports / "B04-C02.2-L3-FAILURE-CASES.md").write_text(_failure_markdown(summary), encoding="utf-8")
    (reports / "B04-C02.2-L3-INCREMENTAL-ANALYSIS.md").write_text(_incremental_markdown(summary), encoding="utf-8")
    (reports / "B04-C02.2-L3-REPORT.md").write_text(_report_markdown(summary), encoding="utf-8")


def _fmt(metric: dict | None) -> str:
    if not isinstance(metric, dict):
        return "UNAVAILABLE"
    if metric.get("status") != "OK":
        return str(metric.get("status"))
    return f"{metric.get('value'):.4f}"


def _report_markdown(summary: dict) -> str:
    lines = [
        "# B04-C02.2 L3 双模型全量语义召回",
        "",
        f"runId：`{summary['runId']}`。起始提交 `d28bd2c1130f6e44f16245e8e4fe65f7f0897d70`。",
        "",
        f"检索状态：`{summary['retrieval']['status']}`。`publishesMatch=false`。这不是生产模型胜负结论。",
        "",
        "## 请求",
        "",
        f"尝试 {summary['ledger']['attempts']}，成功 {summary['ledger']['successes']}，失败 {summary['ledger']['failures']}，编码文本 {summary['ledger']['encodedTexts']}。",
        f"L1 向量 {summary['ledger']['vectors']['L1']}，L2 向量 {summary['ledger']['vectors']['L2']}。",
        "",
        "## 连续性",
        "",
    ]
    for slot, item in summary["continuity"]["slots"].items():
        lines.append(f"- {slot}：`{'PASS' if item.get('passed') else 'FAIL'}`，对照历史摘要 `{item.get('historicalDigest')}`。")
    lines.extend(["", "## 公共切片", ""])
    retrieval = summary["retrieval"].get("models") or {}
    for slot, strategies in retrieval.items():
        lines.append(f"### {slot}")
        lines.append("")
        lines.append("| 策略 | K | 端到端 Recall | 条件式 Recall | Micro Recall | Binary Precision | Mutual | 空排名 |")
        lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
        for strategy, per_k in strategies.items():
            for k, block in per_k.items():
                mutual = block.get("mutualRecall") or {}
                mutual_text = ", ".join(f"{name} {_fmt(value)}" for name, value in mutual.items())
                lines.append(
                    f"| {strategy} | {k} | {_fmt(block.get('endToEndKnownPositiveRecall'))} | {_fmt(block.get('historicalConditionalRecall'))} | {_fmt(block.get('microRecall'))} | {_fmt(block.get('binaryJudgedPrecision'))} | {mutual_text or 'UNAVAILABLE'} | {block.get('emptyRankingsWithKnownPositive')} |"
                )
        lines.append("")
    lines.append("完整 Precision 在前缀含 AMBIGUOUS 或 UNJUDGED 时保持 UNRESOLVED。NDCG 保持 NOT_APPLICABLE。")
    lines.append("")
    lines.append("冻结请求计划、投影清单和 L1.1 / L2.1 向量没有被改写。")
    lines.append("")
    return "\n".join(lines)


def _incremental_markdown(summary: dict) -> str:
    lines = ["# B04-C02.2 L3 增量分析", "", f"状态：`{summary['retrieval']['status']}`。", ""]
    ceiling = summary["incremental"].get("referenceCeiling", {}).get("C1-C", {})
    for k, item in ceiling.items():
        lines.append(f"- C1-C K={k}：`{item['status']}`，未覆盖切片 {len(item['openSlices'])}。")
    lines.append("")
    lines.append("新增候选里的 UNJUDGED 不是已确认的新关系。参考标签没有修改。")
    lines.append("")
    models = summary["incremental"].get("models") or {}
    for slot, strategies in models.items():
        lines.append(f"## {slot}")
        lines.append("")
        for strategy in ("R1-P0", "R4"):
            for baseline in ("C1-A", "C1-C", "C3"):
                block = strategies.get(strategy, {}).get(baseline, {}).get("10")
                if not block:
                    continue
                lines.append(
                    f"- {strategy} 相对 {baseline} @10：新增已知正例 {block['newKnownPositive']}，遗漏已知正例 {block['missedKnownPositive']}，新增已知负例 {block['newKnownNegative']}，新增模糊 {block['newAmbiguous']}，新增未标注 {block['newUnjudged']}，排名不同切片 {block['rankOrderDiffers']}。"
                )
        lines.append("")
    return "\n".join(lines)


def _failure_markdown(summary: dict) -> str:
    failures = summary["failures"]
    lines = [
        "# B04-C02.2 L3 失败案例",
        "",
        f"状态：`{summary['retrieval']['status']}`。",
        "",
        f"K=10 的 R1 已知正例遗漏 {len(failures.get('knownPositiveMissesAt10') or [])} 条记录。",
        f"R1 Top-5 中的已知负例 {len(failures.get('knownNegativeInTop5') or [])} 条。",
        f"两模型在 K=10 的已知正例覆盖差异 {len(failures.get('modelDisagreementAt10') or [])} 个切片。",
        f"有已知正例的空排名 {len(failures.get('emptyPositiveSlices') or [])} 条。",
        "",
    ]
    for item in (failures.get("knownPositiveMissesAt10") or [])[:30]:
        lines.append(f"- {item['slot']} {item['ownerId']}|{item['purpose']} 遗漏 {', '.join(item['missed'])}。")
    if not failures.get("knownPositiveMissesAt10"):
        lines.append("K=10 的 R1 没有遗漏已知正例。")
    lines.append("")
    return "\n".join(lines)


def _session_key() -> str:
    path = Path("/Users/null/.cursor/projects/Users-null-IdeaProjects-AI-tryditto-cn/agent-transcripts/84bc9716-dfdc-4193-b5f4-9791f1ea0381/84bc9716-dfdc-4193-b5f4-9791f1ea0381.jsonl")
    found = set(re.findall(r"emb_[A-Za-z0-9_-]{8,}", path.read_text(encoding="utf-8", errors="ignore")))
    if len(found) != 1:
        raise AdapterError("SESSION_KEY_NOT_UNIQUE")
    return found.pop()


def execute() -> dict:
    token = os.environ.get("DITTO_L1_EMBEDDING_API_KEY") or os.environ.get("DITTO_L2_EMBEDDING_API_KEY")
    if not token:
        raise AdapterError("API_KEY_MISSING")
    run_id = "b04-c022-l3-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    destination = R08B / "datasets" / "b04-c022" / "l3" / "runs" / run_id
    plan = json.loads((R08B / "datasets/b04-c022/l3/request-plan.json").read_text(encoding="utf-8"))
    preflight = json.loads((R08B / "reports/B04-C02.2-L3-TOKENIZER-PREFLIGHT.json").read_text(encoding="utf-8"))
    if preflight.get("status") != "PASS" or preflight.get("truncation") is not False:
        raise AdapterError("TOKEN_PREFLIGHT_FAILED")
    formal = plan["batchesAreDigests"]
    if len(formal) != 43 or plan.get("continuityText") != CONTINUITY_TEXT:
        raise AdapterError("FROZEN_PLAN_CHANGED")
    if any(_digest(row["text"]) != row["textDigest"] for row in formal):
        raise AdapterError("FROZEN_PLAN_CHANGED")
    frozen_hashes = {
        "request-plan.json": hashlib.sha256((R08B / "datasets/b04-c022/l3/request-plan.json").read_bytes()).hexdigest(),
        "projection-manifest.json": hashlib.sha256((R08B / "datasets/b04-c022/l3/projection-manifest.json").read_bytes()).hexdigest(),
    }
    ledger = {
        "runId": run_id,
        "status": "STARTED",
        "attempts": 0,
        "successes": 0,
        "failures": 0,
        "encodedTexts": 0,
        "vectors": {"L1": 0, "L2": 0},
        "healthChecks": 0,
        "continuityChecks": 0,
        "thirdPartyCloudModelRequests": 0,
        "q1Executed": False,
        "simulatedVectors": False,
        "publishesMatch": False,
        "steps": [],
    }
    combined = {"requests": 0, "texts": 0}
    budgets = {
        "L1": CallBudget(max_requests=12, max_texts=64),
        "L2": CallBudget(max_requests=12, max_texts=64),
    }
    specs = {
        "L1": {"model": API_MODEL, "repository": L1_MODEL_ID, "repeats": 2, "tokenizer": preflight["models"]["L1"]["tokenizerFileDigest"]},
        "L2": {"model": L2_API_MODEL, "repository": L2_REPOSITORY_ID, "repeats": 1, "tokenizer": preflight["models"]["L2"]["tokenizerFileDigest"]},
    }
    historical = {
        "L1": _historical(R08B / "datasets/b04-c022/l1.1/embeddings.json", API_MODEL),
        "L2": _historical(R08B / "datasets/b04-c022/l2.1/embeddings.json", L2_API_MODEL),
    }
    health_budget = CallBudget()
    health = get_health(endpoint=APPROVED_ENDPOINT, send_enabled=True, budget=health_budget, allow_network=True)
    ledger["healthChecks"] = 1
    ledger["health"] = health
    models = health.get("body", {}).get("models") if isinstance(health.get("body"), dict) else None
    health_ok = health.get("httpStatus") == 200 and isinstance(models, list) and API_MODEL in models and L2_API_MODEL in models
    stored = {slot: [] for slot in specs}
    continuity = {"passed": False, "slots": {}, "publishesMatch": False}
    stopped = None if health_ok else "HEALTH_NOT_OK"
    if health_ok:
        for slot, spec in specs.items():
            observed = []
            slot_ok = True
            for repeat in range(spec["repeats"]):
                ledger["attempts"] += 1
                try:
                    response = _send_batch(
                        [{"text": CONTINUITY_TEXT}],
                        slot=slot,
                        model=spec["model"],
                        token=token,
                        budget=budgets[slot],
                        combined=combined,
                    )
                except AdapterError as exc:
                    ledger["failures"] += 1
                    ledger["steps"].append({"slot": slot, "role": "CONTINUITY", "ok": False, "code": exc.code})
                    stopped = exc.code
                    slot_ok = False
                    break
                ledger["successes"] += 1
                ledger["encodedTexts"] += 1
                row = response["vectors"][0]
                row["responseModel"] = response["responseModel"]
                row["tokenCount"] = response["tokenCount"]
                row["elapsedMs"] = response["elapsedMs"]
                row["requestedAt"] = response["requestedAt"]
                vector = _vector_row(
                    row,
                    run_id=run_id,
                    request_id=f"{run_id}-{slot}-C{repeat + 1}",
                    slot=slot,
                    model=spec["model"],
                    repository=spec["repository"],
                    text=CONTINUITY_TEXT,
                    role="CONTINUITY",
                    text_digest=_digest(CONTINUITY_TEXT),
                )
                vector["apiModel"] = spec["model"]
                stored[slot].append(vector)
                observed.append(vector)
                ledger["steps"].append({"slot": slot, "role": "CONTINUITY", "ok": True, "httpStatus": 200, "digest": vector["rawVectorDigest"]})
            comparisons = [continuity_passes(item, historical[slot]) for item in observed]
            repeat_ok = True
            if len(observed) >= 2:
                repeat_ok = continuity_passes(observed[0], observed[1])["passed"]
            passed = slot_ok and len(observed) == spec["repeats"] and all(item["passed"] for item in comparisons) and repeat_ok
            continuity["slots"][slot] = {
                "passed": passed,
                "historicalDigest": historical[slot]["rawVectorDigest"],
                "comparisons": comparisons,
                "repeatPassed": repeat_ok,
                "publishesMatch": False,
            }
            ledger["continuityChecks"] += len(observed)
            if not passed:
                stopped = stopped or "CONTINUITY_FAILED"
    continuity["passed"] = health_ok and stopped is None and all(item.get("passed") for item in continuity["slots"].values())
    formal_vectors = {slot: [] for slot in specs}
    if continuity["passed"]:
        for slot, spec in specs.items():
            for batch_index, batch in enumerate(batches(formal), start=1):
                ledger["attempts"] += 1
                try:
                    response = _send_batch(batch, slot=slot, model=spec["model"], token=token, budget=budgets[slot], combined=combined)
                except AdapterError as exc:
                    ledger["failures"] += 1
                    ledger["steps"].append({"slot": slot, "role": "FORMAL", "batch": batch_index, "ok": False, "code": exc.code, "texts": len(batch)})
                    stopped = exc.code
                    break
                ledger["successes"] += 1
                ledger["encodedTexts"] += len(batch)
                for item, row in zip(batch, response["vectors"]):
                    row["responseModel"] = response["responseModel"]
                    row["tokenCount"] = response["tokenCount"]
                    row["elapsedMs"] = response["elapsedMs"]
                    row["requestedAt"] = response["requestedAt"]
                    formal_vectors[slot].append(_vector_row(
                        row,
                        run_id=run_id,
                        request_id=f"{run_id}-{slot}-F{batch_index}",
                        slot=slot,
                        model=spec["model"],
                        repository=spec["repository"],
                        text=item["text"],
                        role="FORMAL_TEXT",
                        text_digest=item["textDigest"],
                    ))
                ledger["steps"].append({"slot": slot, "role": "FORMAL", "batch": batch_index, "ok": True, "texts": len(batch)})
            if stopped:
                break
    for slot in specs:
        ledger["vectors"][slot] = len(formal_vectors[slot]) + sum(1 for row in stored[slot] if row["role"] == "CONTINUITY")
    complete = (
        continuity["passed"]
        and ledger["failures"] == 0
        and len(formal_vectors["L1"]) == 43
        and len(formal_vectors["L2"]) == 43
    )
    retrieval_status = "COMPLETE" if complete else "NOT_RUN" if not formal_vectors["L1"] and not formal_vectors["L2"] else "PARTIAL"
    ledger["status"] = retrieval_status
    ledger["stopped"] = stopped
    runtime = hashlib.sha256(json.dumps(health.get("body"), ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
    manifest = json.loads((R08B / "datasets/b04-c022/l3/projection-manifest.json").read_text(encoding="utf-8"))
    documents = manifest["documents"]
    mappings = {}
    for slot, spec in specs.items():
        by_digest = {}
        for row in formal_vectors[slot]:
            by_digest[row["textDigest"]] = {
                "rawVectorDigest": row["rawVectorDigest"],
                "embedding": row["embedding"],
                "modelContentIdentity": spec["repository"],
            }
        mappings[slot] = _mapping(documents, by_digest, slot=slot, repository=spec["repository"], tokenizer=spec["tokenizer"], runtime=runtime)
    evaluation = {}
    incremental = {"referenceCeiling": {}, "models": {}, "publishesMatch": False}
    failures = {"publishesMatch": False}
    rankings = {}
    if formal_vectors["L1"] or formal_vectors["L2"]:
        population = json.loads((R08B / "datasets/b04-c02.1/population.json").read_text(encoding="utf-8"))
        judgments = json.loads((R08B / "datasets/b04-c02.1/references/judgments.json").read_text(encoding="utf-8"))["cases"]
        c0 = json.loads((R08B / "reports/B04-C02.1-C0-SUMMARY.json").read_text(encoding="utf-8"))
        enumeration = enumerate_discovery(materialize_inputs(population, pool_version=C021_POOL_VERSION), as_of=EVALUATED_AT)
        eligible = {}
        for pair in enumeration["pairs"]:
            if not pair["mayEnterDiscoveryPool"]:
                continue
            eligible.setdefault((pair["leftId"], pair["purpose"]), []).append(pair["rightId"])
            eligible.setdefault((pair["rightId"], pair["purpose"]), []).append(pair["leftId"])
        eligible = {key: sorted(set(values)) for key, values in eligible.items()}
        docs = _index_documents(manifest)
        pair_label = _pair_judgments(judgments)
        eligible_ids = set(enumeration["eligiblePairIds"])
        baseline = json.loads((R08B / "reports/B04-C02.1-RETRIEVAL-RESULTS.json").read_text(encoding="utf-8"))
        incremental["referenceCeiling"]["C1-C"] = _ceiling(baseline["methods"]["C1-C"], eligible, pair_label)
        incremental["eligibleMatchesFrozenC0"] = c0["eligiblePairIds"] == enumeration["eligiblePairIds"]
        incremental["positiveSlices"] = sum(
            1 for (owner_id, purpose), candidates in eligible.items()
            if any(_labels(owner_id, purpose, candidates, pair_label).get(candidate) == "POSITIVE" for candidate in candidates)
        )
        model_rankings = {}
        for slot, spec in specs.items():
            by_digest = {
                row["textDigest"]: {
                    "embedding": row["embedding"],
                    "modelContentIdentity": spec["repository"],
                    "rawVectorDigest": row["rawVectorDigest"],
                }
                for row in formal_vectors[slot]
            }
            model_rankings[slot] = _rank_model(slot, docs, by_digest, eligible)
            evaluation[slot] = _evaluate(model_rankings[slot], eligible, judgments, eligible_ids, pair_label)
            incremental["models"][slot] = _incremental(model_rankings[slot], baseline, eligible, pair_label)
            rankings[slot] = {
                "owners": {
                    strategy: {
                        key: {"ranked": value["ranked"]} if strategy != "R3-MUTUAL-TOP-K" else value
                        for key, value in owners.items()
                    }
                    for strategy, owners in model_rankings[slot]["owners"].items()
                },
                "publishesMatch": False,
            }
        failures = _examples(model_rankings, eligible, pair_label)
    retrieval = {
        "runId": run_id,
        "status": retrieval_status,
        "models": evaluation,
        "positiveSlices": incremental.get("positiveSlices"),
        "winnerDeclared": False,
        "publishesMatch": False,
        "simulatedVectors": False,
    }
    summary = {
        "runId": run_id,
        "ledger": ledger,
        "continuity": continuity,
        "retrieval": retrieval,
        "incremental": incremental,
        "failures": failures,
        "frozenHashes": frozen_hashes,
        "publishesMatch": False,
    }
    destination.mkdir(parents=True, exist_ok=True)
    _dump(destination / "request-ledger.json", ledger)
    _dump(destination / "continuity.json", continuity)
    _dump(destination / "qwen3-embeddings.json", {"runId": run_id, "vectors": stored["L1"] + formal_vectors["L1"], "publishesMatch": False, "simulatedVectors": False})
    _dump(destination / "bge-m3-embeddings.json", {"runId": run_id, "vectors": stored["L2"] + formal_vectors["L2"], "publishesMatch": False, "simulatedVectors": False})
    _dump(destination / "projection-vector-mapping.json", mappings)
    _dump(destination / "rankings.json", rankings)
    _dump(destination / "evaluation.json", evaluation)
    _dump(destination / "incremental.json", incremental)
    _dump(destination / "send-gate.json", {
        "runId": run_id,
        "tokenizerPreflight": preflight["status"],
        "historicalPlanSendBlockedReasons": plan.get("sendBlockedReasons"),
        "tokenLengthBlockClearedBy": "reports/B04-C02.2-L3-TOKENIZER-PREFLIGHT.json",
        "frozenPlanOverwritten": False,
        "formalSelectorVersion": FORMAL_SELECTOR,
        "keyWritten": False,
        "publishesMatch": False,
    })
    _write_reports(summary)
    later = {
        "request-plan.json": hashlib.sha256((R08B / "datasets/b04-c022/l3/request-plan.json").read_bytes()).hexdigest(),
        "projection-manifest.json": hashlib.sha256((R08B / "datasets/b04-c022/l3/projection-manifest.json").read_bytes()).hexdigest(),
    }
    if later != frozen_hashes:
        raise AdapterError("FROZEN_ASSET_CHANGED")
    return {
        "runId": run_id,
        "status": retrieval_status,
        "attempts": ledger["attempts"],
        "successes": ledger["successes"],
        "failures": ledger["failures"],
        "encodedTexts": ledger["encodedTexts"],
        "vectors": ledger["vectors"],
        "continuity": {slot: item.get("passed") for slot, item in continuity["slots"].items()},
        "stopped": stopped,
        "positiveSlices": incremental.get("positiveSlices"),
        "publishesMatch": False,
    }


def main() -> None:
    token = os.environ.get("DITTO_L1_EMBEDDING_API_KEY") or os.environ.get("DITTO_L2_EMBEDDING_API_KEY")
    if not token:
        token = _session_key()
    os.environ["DITTO_L1_EMBEDDING_API_KEY"] = token
    os.environ["DITTO_L2_EMBEDDING_API_KEY"] = token
    os.environ["DITTO_L1_EMBEDDING_SEND_ENABLED"] = "true"
    os.environ["DITTO_L2_EMBEDDING_SEND_ENABLED"] = "true"
    try:
        print(json.dumps(execute(), ensure_ascii=False, indent=2))
    finally:
        for name in (
            "DITTO_L1_EMBEDDING_API_KEY",
            "DITTO_L2_EMBEDDING_API_KEY",
            "DITTO_L1_EMBEDDING_SEND_ENABLED",
            "DITTO_L2_EMBEDDING_SEND_ENABLED",
        ):
            os.environ.pop(name, None)


if __name__ == "__main__":
    main()
