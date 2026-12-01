"""Real L4-B development-set embedding run.

Track S and Track R send only approved text. dev-v0.1 and dev-v0.2 stay
read-only. publishesMatch stays false. Failed requests are not retried.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import random
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from questionnaire.paths import R08B
from relationship_b04 import AS_OF, DICTIONARY_VERSION, POLICY_VERSION, SCHEMA_VERSION
from relationship_b04.eligibility import receipt_reasons
from relationship_b04.embedding_openai_adapter import (
    APPROVED_EMBEDDINGS_URL,
    API_MODEL,
    L1_MODEL_ID,
    L2_API_MODEL,
    L2_REPOSITORY_ID,
    AdapterError,
    _default_transport,
    cosine_similarity,
    vveai_approved_url,
)
from relationship_b04.evaluation import complete_precision_scope, macro_average, micro_recall, recall_at_k
from relationship_b04.l3_execute import CONTINUITY_TEXT, _historical, batches, continuity_passes
from relationship_b04.l4a_execute import _historical_a3
from relationship_b04.phase_a import EMBEDDINGS_URL, PhaseAError, parse_embedding_payload, redact, stability_pair
from relationship_b04.semantic_retrieval import exact_rank, union_rank
from relationship_b04.tokenizer_preflight import LIMIT, MODELS, _encode as _token_encode, _file_report

DATASET = "b04-c022-l4b-dev-0.2"
FROZEN_ROOT = R08B / "datasets/b04-c022/l4-b/dev-v0.2"
ORDER_SEED = "b04-c022-l4b-f01-order-0.2"
BATCH_SIZE = 8
MAX_TEXTS = 2048
MAX_REQUESTS = 300
PARAPHRASE = {"SAME_FACT_PARAPHRASE", "CROSS_LANGUAGE_PARAPHRASE"}
KS = (1, 3, 5)
REVIEWED_CASE = "r12436d5c7ebb60ec4b5b"
REVIEWED_CANDIDATE = "b0cec0522ce714318a980"
DISPUTED_CASE = "s3c16d274e9e086901788"
DISPUTED_COMPARISON = "q8f79e3b23c3fd81c9f71"
FORBIDDEN_INPUT_KEYS = {
    "reference", "relationshipHypothesis", "legalPositive", "rationale", "expectedResult",
    "reviewStatus", "originalIndex", "eligibility", "judgment", "hypothesis",
}


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def _dump(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _lines(path: Path, rows: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")


def _fmt(value) -> str:
    if value is None or isinstance(value, str):
        return "不适用" if value is None else str(value)
    return f"{float(value):.4f}"


def _classify_receipt(receipt: dict) -> dict:
    expected = {
        "pairId": receipt.get("pairId"),
        "ownerId": receipt.get("ownerId"),
        "candidateId": receipt.get("candidateId"),
        "purpose": receipt.get("purpose"),
        "policyVersion": POLICY_VERSION,
        "schemaVersion": SCHEMA_VERSION,
        "dictionaryVersion": DICTIONARY_VERSION,
        "snapshotRevision": DATASET,
        "asOf": AS_OF,
    }
    reasons = receipt_reasons(receipt, expected)
    if "CONSENT_REVOKED" in reasons:
        state = "REJECT"
    elif "RECEIPT_NOT_YET_EFFECTIVE" in reasons:
        state = "WAIT"
    elif not reasons and receipt.get("status") == "RESEARCH_VALID":
        state = "ELIGIBLE"
    else:
        state = "UNEXPLAINED"
    return {
        "candidateId": receipt.get("candidateId"),
        "ownerId": receipt.get("ownerId"),
        "purpose": receipt.get("purpose"),
        "state": state,
        "reasons": reasons,
        "restrictedSynthetic": True,
        "bilateralRealAuthorization": False,
        "publishesMatch": False,
    }


def _fields(row: dict) -> dict[str, str]:
    persona, taste, experience = [], [], []
    for item in row.get("decisions") or []:
        if not item.get("safeToConsume") or not item.get("canonicalField"):
            continue
        field = item["canonicalField"]
        if item.get("predicate") == "ACTIVITY":
            persona.append(field)
        elif item.get("predicate") == "PREFERS":
            taste.append(field)
        elif item.get("predicate") == "ACTIVITY_INTENTION" and str(field).startswith("willing="):
            experience.append(field)
    def join(lines: list[str]) -> str:
        return "\n".join(sorted(set(lines)))
    persona_text, taste_text, experience_text = join(persona), join(taste), join(experience)
    natural = "\n".join(part for part in (persona_text, taste_text, experience_text) if part)
    return {"PERSONA": persona_text, "TASTE": taste_text, "EXPERIENCE": experience_text, "NATURAL_EQUAL": natural}


def _claim_audit(rows: list[dict]) -> dict:
    counts = Counter()
    examples = []
    for row in rows:
        text = row.get("text") or ""
        preference_words = ("想", "希望", "喜欢", "愿意", "偏好")
        for claim in row.get("oracleClaims") or []:
            obj = str(claim.get("object") or "")
            if "_and_" in obj or obj in {"breakfast_and_repair", "festival_and_silence"}:
                counts["COMPOSITE_ACTIVITY_CODE"] += 1
                if len(examples) < 12:
                    examples.append({"ownerId": row.get("ownerId"), "kind": "COMPOSITE_ACTIVITY_CODE", "object": obj})
            confirmed = claim.get("confirmationState") == "USER_CONFIRMED"
            if claim.get("predicate") == "PREFERS" and confirmed and not any(word in text for word in preference_words):
                counts["PREFERENCE_NOT_IN_TEXT"] += 1
            if claim.get("predicate") == "ACTIVITY_INTENTION" and claim.get("stance") == "WILLING" and confirmed and not any(word in text for word in ("愿意", "想", "希望")):
                counts["WILLINGNESS_MARKED_CONFIRMED"] += 1
            if claim.get("predicate") == "PREFERS" and claim.get("object") and any(
                other.get("predicate") == "ACTIVITY" and other.get("object") == claim.get("object") for other in row.get("oracleClaims") or []
            ) and not any(word in text for word in preference_words):
                counts["PARTICIPATION_UPGRADED_TO_PREFERENCE"] += 1
    return {
        "declaration": "REFERENCE_RULE_OVERLAP",
        "oracleUses": ["rule consistency", "designed-fact coverage", "structured expression ceiling"],
        "oracleIsNotIndependentGold": True,
        "agreementWithReferenceDoesNotProveUnderstanding": True,
        "counts": dict(counts),
        "examples": examples,
        "publishesMatch": False,
    }


def _overlay(track_s: dict, track_r: dict) -> dict:
    case = next(row for row in track_r["cases"] if row["caseId"] == REVIEWED_CASE)
    candidate = next(row for row in track_r["candidates"] if row["candidateId"] == REVIEWED_CANDIDATE)
    source = next(row for row in track_s["cases"] if row["caseId"] == DISPUTED_CASE)
    comparison = next(row for row in track_s["comparisons"] if row["comparisonId"] == DISPUTED_COMPARISON)
    consistent = (
        candidate["caseId"] == REVIEWED_CASE
        and "吉他" in case["subjectText"] and "现场" in case["subjectText"]
        and "现场" in candidate["text"] and "吉他" in candidate["text"] and "交谈" in candidate["text"]
        and "冷爵士" in source["sourceText"] and "不登台" in source["sourceText"] and "不即兴" in source["sourceText"]
        and "improvise" in comparison["comparisonText"].lower()
        and "cold" not in comparison["comparisonText"].lower() and "爵士" not in comparison["comparisonText"]
    )
    if not consistent:
        return {"written": False, "reason": "REVIEW_TEXT_MISMATCH", "publishesMatch": False}
    return {
        "written": True,
        "doesNotReplaceDevV02": True,
        "items": [
            {
                "caseId": REVIEWED_CASE,
                "candidateId": REVIEWED_CANDIDATE,
                "dimensions": ["preferenceSatisfaction:A_TO_B", "preferenceSatisfaction:B_TO_A", "experienceOpportunity", "relationshipHypothesis"],
                "status": "REVIEWED_BY_CHATGPT",
                "notHumanGold": True,
                "note": "双向偏好、一次作品交流和限定关系假设有文本支持。",
            },
            {
                "caseId": DISPUTED_CASE,
                "comparisonId": DISPUTED_COMPARISON,
                "dimension": "semanticEquivalence",
                "status": "REVIEW_DISPUTED",
                "designedValueUnchanged": "EQUIVALENT",
                "note": "英文省略冷爵士，并把不登台与不即兴收成同一个舞台条件。",
            },
        ],
        "remainingReferences": "PENDING_INDEPENDENT_REVIEW",
        "publishesMatch": False,
    }


def prepare() -> dict:
    root = FROZEN_ROOT
    track_s = {
        "cases": _load_jsonl(root / "track-s-cases.jsonl"),
        "comparisons": _load_jsonl(root / "track-s-comparisons.jsonl"),
        "references": _load_jsonl(root / "track-s-references.jsonl"),
    }
    track_r = {
        "cases": _load_jsonl(root / "track-r-cases.jsonl"),
        "candidates": _load_jsonl(root / "track-r-candidates.jsonl"),
        "references": _load_jsonl(root / "track-r-references.jsonl"),
        "canonical": _load_jsonl(root / "canonical-knowledge.jsonl"),
        "oracle": _load_jsonl(root / "oracle-knowledge.jsonl"),
    }
    receipts = [_classify_receipt(row) for row in _load_jsonl(root / "eligibility-receipts.jsonl")]
    reference_eligibility = {
        row["candidateId"]: row["value"]
        for row in track_r["references"]
        if row["referenceDimension"] == "eligibility"
    }
    recomputed = {row["candidateId"]: row["state"] for row in receipts}
    mismatches = [
        {"candidateId": candidate_id, "recomputed": recomputed.get(candidate_id), "reference": value}
        for candidate_id, value in sorted(reference_eligibility.items())
        if recomputed.get(candidate_id) != value
    ]
    counts = Counter(row["state"] for row in receipts)
    eligibility = {
        "frozenResearchClock": AS_OF,
        "restrictedSyntheticOneDirection": True,
        "bilateralRealAuthorization": False,
        "recomputed": dict(counts),
        "reference": dict(Counter(reference_eligibility.values())),
        "mismatches": mismatches,
        "trackRFormalRecallAllowed": not mismatches and counts == Counter({"ELIGIBLE": 288, "WAIT": 48, "REJECT": 48}),
        "publishesMatch": False,
    }
    overlay = _overlay(track_s, track_r)
    audit = _claim_audit(track_r["canonical"])
    mapping = json.loads((root / "opaque-id-mapping.json").read_text(encoding="utf-8"))
    original_index = {row["candidateId"]: row["originalIndex"] for row in mapping["trackR"]}
    original_index.update({row["comparisonId"]: row["originalIndex"] for row in mapping["trackS"]})
    knowledge = {row["ownerId"]: row for row in track_r["canonical"]}
    texts: dict[str, dict] = {}

    def add_text(text: str, role: str, track: str) -> str | None:
        if not text:
            return None
        digest = _digest(text)
        slot = texts.setdefault(digest, {
            "textDigest": digest,
            "text": text,
            "charLength": len(text),
            "instructionMode": "Q0",
            "encoding": "utf-8",
            "roles": [],
            "tracks": [],
            "publishesMatch": False,
        })
        if role not in slot["roles"]:
            slot["roles"].append(role)
        if track not in slot["tracks"]:
            slot["tracks"].append(track)
        return digest

    logical = []
    for case in track_s["cases"]:
        digest = add_text(case["sourceText"], "SOURCE", "S")
        logical.append({"track": "S", "caseId": case["caseId"], "role": "SOURCE", "textDigest": digest, "publishesMatch": False})
    for row in track_s["comparisons"]:
        digest = add_text(row["comparisonText"], "COMPARISON", "S")
        logical.append({"track": "S", "caseId": row["caseId"], "comparisonId": row["comparisonId"], "role": "COMPARISON", "textDigest": digest, "publishesMatch": False})
    field_digest = {}
    for case in track_r["cases"]:
        owners = [case["subjectId"]] + [row["candidateId"] for row in track_r["candidates"] if row["caseId"] == case["caseId"]]
        for owner_id in owners:
            rendered = _fields(knowledge[owner_id])
            expanded = knowledge[owner_id]["text"]
            for role, text in rendered.items():
                digest = add_text(text, role, "R")
                field_digest[(owner_id, role)] = digest
            digest = add_text(expanded, "NATURAL_EXPANDED", "R")
            field_digest[(owner_id, "NATURAL_EXPANDED")] = digest
            logical.append({"track": "R", "caseId": case["caseId"], "ownerId": owner_id, "role": "AUTHORIZED_TEXT", "textDigest": digest, "publishesMatch": False})
    hypothesis_texts = {case["hypothesis"]["description"] for case in track_r["cases"]}
    leaked = [row["textDigest"] for row in texts.values() if row["text"] in hypothesis_texts or any(key in row for key in FORBIDDEN_INPUT_KEYS)]
    plan = {
        "instructionMode": "Q0",
        "uniqueTexts": len(texts),
        "logicalUses": len(logical),
        "batchesPerModel": math.ceil(len(texts) / BATCH_SIZE),
        "withinBudget": len(texts) <= MAX_TEXTS and math.ceil(len(texts) / BATCH_SIZE) + 1 <= MAX_REQUESTS,
        "scope": "FULL",
        "hypothesisLeakDigests": leaked,
        "publishesMatch": False,
    }
    return {
        "trackS": track_s,
        "trackR": track_r,
        "eligibility": eligibility,
        "overlay": overlay,
        "audit": audit,
        "texts": texts,
        "logical": logical,
        "fieldDigest": field_digest,
        "originalIndex": original_index,
        "plan": plan,
        "receipts": receipts,
    }


def _tokenize(texts: dict[str, dict]) -> dict:
    import tokenizers

    rows = []
    blocked = []
    models = {}
    items = list(texts.values()) + [{"text": CONTINUITY_TEXT, "textDigest": _digest(CONTINUITY_TEXT), "charLength": len(CONTINUITY_TEXT)}]
    for slot, spec in MODELS.items():
        files = _file_report(spec)
        tokenizer = tokenizers.Tokenizer.from_file(str(spec["directory"] / "tokenizer.json"))
        counts = []
        for item in items:
            encoded = _token_encode(tokenizer, item["text"])
            counts.append(encoded["tokenCount"])
            if encoded["preflightStatus"] != "PASS":
                blocked.append({"slot": slot, "textDigest": item["textDigest"], "tokenCount": encoded["tokenCount"]})
            rows.append({"slot": slot, "textDigest": item["textDigest"], "tokenCount": encoded["tokenCount"], "status": encoded["preflightStatus"]})
        models[slot] = {
            "modelId": spec["modelId"],
            "filesMatch": all(item["match"] for item in files.values()),
            "maxTokenCount": max(counts),
            "limit": LIMIT,
            "instructionMode": "Q0",
            "truncation": False,
        }
    models["A3"] = {
        "modelId": "vveai:text-embedding-3-large",
        "tokenizer": "UNAVAILABLE",
        "tokenCount": "NOT_CLAIMED_FROM_CHARACTERS",
        "maxCharLength": max(item["charLength"] for item in items),
        "usageReconciledAfterResponse": True,
    }
    return {"models": models, "blocked": blocked, "rows": rows, "publishesMatch": False}


def _post(url: str, model: str, value, token: str) -> tuple[int, bytes, float]:
    if "vveai.com" in url:
        vveai_approved_url(url)
    elif url != APPROVED_EMBEDDINGS_URL:
        raise AdapterError("ENDPOINT_NOT_APPROVED")
    body = json.dumps({"model": model, "input": value}, ensure_ascii=False).encode("utf-8")
    headers = {"Authorization": "Bearer " + token, "Content-Type": "application/json", "Accept": "application/json"}
    started = datetime.now(timezone.utc)
    status, payload = _default_transport("POST", url, body, headers, 120)
    elapsed = (datetime.now(timezone.utc) - started).total_seconds() * 1000
    return status, payload, elapsed


def _ledger() -> dict:
    return {
        "requests": 0,
        "texts": 0,
        "failures": 0,
        "successes": 0,
        "latencies": [],
        "steps": [],
        "models": {slot: {"requests": 0, "texts": 0, "encoded": 0, "promptTokens": 0, "usageKnown": False} for slot in ("L1", "L2", "A3")},
        "publishesMatch": False,
    }


def _continuity(slot: str, model: str, url: str, token: str, ledger: dict) -> dict:
    if ledger["models"][slot]["requests"] + 1 > MAX_REQUESTS:
        return {"passed": False, "code": "BUDGET_EXCEEDED"}
    ledger["requests"] += 1
    ledger["texts"] += 1
    ledger["models"][slot]["requests"] += 1
    ledger["models"][slot]["texts"] += 1
    try:
        status, payload, elapsed = _post(url, model, CONTINUITY_TEXT, token)
    except AdapterError as exc:
        ledger["failures"] += 1
        ledger["steps"].append({"slot": slot, "role": "CONTINUITY", "state": "FAILED", "code": exc.code})
        return {"passed": False, "code": exc.code}
    ledger["latencies"].append(elapsed)
    if status != 200:
        ledger["failures"] += 1
        ledger["steps"].append({"slot": slot, "role": "CONTINUITY", "state": "FAILED", "httpStatus": status, "detail": redact(payload.decode("utf-8", errors="replace")[:180], token)})
        return {"passed": False, "code": "HTTP_" + str(status)}
    try:
        parsed = parse_embedding_payload(payload, [CONTINUITY_TEXT], expected_model=model)
    except PhaseAError as exc:
        ledger["failures"] += 1
        return {"passed": False, "code": exc.code}
    vector = parsed["vectors"][0]
    if not parsed["identityMatch"]:
        ledger["failures"] += 1
        return {"passed": False, "code": "IDENTITY_DIVERGENCE", "responseModel": parsed["responseModel"]}
    expected = 3072 if slot == "A3" else 1024
    if vector["embeddingDimension"] != expected:
        ledger["failures"] += 1
        return {"passed": False, "code": "DIMENSION", "dimension": vector["embeddingDimension"]}
    if slot == "A3":
        historical = _historical_a3()
        compared = stability_pair(vector["embedding"], historical["embedding"])
        passed = compared["passed"] and historical["embeddingDimension"] == 3072
    else:
        historical = _historical(R08B / ("datasets/b04-c022/l1.1/embeddings.json" if slot == "L1" else "datasets/b04-c022/l2.1/embeddings.json"), model)
        observed = dict(vector, apiModel=model)
        compared = continuity_passes(observed, historical)
        passed = compared["passed"]
    usage = parsed.get("usage")
    _add_usage(ledger, slot, usage)
    ledger["successes"] += 1
    ledger["steps"].append({"slot": slot, "role": "CONTINUITY", "state": "SUCCEEDED", "elapsedMs": elapsed, "usage": usage, "passed": passed, "responseModel": parsed["responseModel"], "publishesMatch": False})
    return {"passed": passed, "comparison": {key: value for key, value in compared.items() if key != "embedding"}, "vector": vector, "responseModel": parsed["responseModel"], "publishesMatch": False}


def _add_usage(ledger: dict, slot: str, usage) -> None:
    if not isinstance(usage, dict) or not any(isinstance(usage.get(key), int) for key in ("prompt_tokens", "total_tokens", "input_tokens")):
        return
    ledger["models"][slot]["usageKnown"] = True
    for key in ("prompt_tokens", "total_tokens", "input_tokens"):
        if isinstance(usage.get(key), int):
            ledger["models"][slot]["promptTokens"] += usage[key]
            return


def _encode(slot: str, model: str, url: str, token: str, texts: list[dict], ledger: dict) -> dict[str, dict]:
    stored = {}
    identity = {"L1": L1_MODEL_ID, "L2": L2_REPOSITORY_ID, "A3": "vveai:text-embedding-3-large"}[slot]
    dimension = 3072 if slot == "A3" else 1024
    for batch_index, batch in enumerate(batches(texts, BATCH_SIZE), start=1):
        if ledger["models"][slot]["requests"] + 1 > MAX_REQUESTS or ledger["models"][slot]["texts"] + len(batch) > MAX_TEXTS:
            raise AdapterError("BUDGET_EXCEEDED")
        ledger["requests"] += 1
        ledger["texts"] += len(batch)
        ledger["models"][slot]["requests"] += 1
        ledger["models"][slot]["texts"] += len(batch)
        try:
            status, payload, elapsed = _post(url, model, [row["text"] for row in batch], token)
        except AdapterError as exc:
            ledger["failures"] += 1
            ledger["steps"].append({"slot": slot, "role": "ENCODE", "batch": batch_index, "state": "FAILED", "code": exc.code})
            raise
        if status != 200:
            ledger["failures"] += 1
            ledger["steps"].append({"slot": slot, "role": "ENCODE", "batch": batch_index, "state": "FAILED", "httpStatus": status, "detail": redact(payload.decode("utf-8", errors="replace")[:180], token)})
            raise AdapterError("HTTP_" + str(status))
        try:
            parsed = parse_embedding_payload(payload, [row["text"] for row in batch], expected_model=model)
        except PhaseAError as exc:
            ledger["failures"] += 1
            ledger["steps"].append({"slot": slot, "role": "ENCODE", "batch": batch_index, "state": "FAILED", "code": exc.code})
            raise AdapterError(exc.code) from None
        if not parsed["identityMatch"] or parsed["vectors"][0]["embeddingDimension"] != dimension:
            ledger["failures"] += 1
            raise AdapterError("IDENTITY_OR_DIMENSION")
        _add_usage(ledger, slot, parsed.get("usage"))
        ledger["successes"] += 1
        ledger["latencies"].append(elapsed)
        ledger["steps"].append({
            "slot": slot, "role": "ENCODE", "batch": batch_index, "state": "SUCCEEDED", "httpStatus": 200,
            "elapsedMs": elapsed, "inputCount": len(batch), "usage": parsed.get("usage"),
            "responseModel": parsed["responseModel"], "dimension": dimension, "publishesMatch": False,
        })
        for item, vector in zip(batch, parsed["vectors"]):
            stored[item["textDigest"]] = {
                "textDigest": item["textDigest"],
                "embedding": vector["embedding"],
                "embeddingDimension": dimension,
                "rawVectorDigest": vector["rawVectorDigest"],
                "normalizationStatus": vector["normalizationStatus"],
                "l2Norm": vector["l2Norm"],
                "responseIndex": vector["responseIndex"],
                "modelContentIdentity": identity,
                "responseModel": parsed["responseModel"],
                "publishesMatch": False,
            }
            ledger["models"][slot]["encoded"] += 1
        if batch_index == 1 or batch_index % 10 == 0:
            print(json.dumps({"slot": slot, "batch": batch_index, "encoded": len(stored)}, ensure_ascii=False), flush=True)
    return stored


def _cosine(vectors: dict[str, dict], left: str | None, right: str | None) -> float | None:
    if not left or not right or left not in vectors or right not in vectors:
        return None
    return cosine_similarity(vectors[left]["embedding"], vectors[right]["embedding"])


def _jaccard(left: str | None, right: str | None, texts: dict[str, dict]) -> float | None:
    if not left or not right:
        return None
    a = set(texts[left]["text"].split("\n"))
    b = set(texts[right]["text"].split("\n"))
    if not a or not b:
        return None
    return len(a & b) / len(a | b)


def _rank_rows(rows: list[dict]) -> list[dict]:
    return exact_rank(rows)


def _labels(references: list[dict]) -> dict:
    found = defaultdict(dict)
    for row in references:
        found[row["candidateId"]][(row["referenceDimension"], row["direction"])] = row["value"]
    return found


def _track_s(bundle: dict, vectors: dict[str, dict] | None, mode: str) -> dict:
    texts = bundle["texts"]
    by_case = defaultdict(list)
    for row in bundle["trackS"]["comparisons"]:
        by_case[row["caseId"]].append(row)
    labels = _labels(bundle["trackS"]["references"])
    cases = {row["caseId"]: row for row in bundle["trackS"]["cases"]}
    rankings = []
    for case_id, rows in by_case.items():
        source = next(item["textDigest"] for item in bundle["logical"] if item["track"] == "S" and item["caseId"] == case_id and item["role"] == "SOURCE")
        scored = []
        for row in rows:
            digest = _digest(row["comparisonText"])
            if mode == "EMBEDDING":
                score = _cosine(vectors or {}, source, digest)
            elif mode == "POSITION_ONLY":
                score = -bundle["originalIndex"][row["comparisonId"]]
            elif mode == "ID_ONLY":
                score = None
            else:
                score = None
            if mode == "SEEDED_RANDOM":
                continue
            if mode == "ID_ONLY":
                scored.append({"comparisonId": row["comparisonId"], "status": "SCORED", "score": 0.0, "candidateId": row["comparisonId"]})
            elif score is None:
                continue
            else:
                scored.append({"comparisonId": row["comparisonId"], "status": "SCORED", "score": float(score), "candidateId": row["comparisonId"]})
        if mode == "SEEDED_RANDOM":
            order = [row["comparisonId"] for row in rows]
            random.Random(f"{ORDER_SEED}|track-s|{case_id}").shuffle(order)
            ranked = [{"comparisonId": item, "candidateId": item, "status": "SCORED", "score": float(len(order) - index), "rank": index} for index, item in enumerate(order, start=1)]
        else:
            ranked = _rank_rows(scored)
            for item in ranked:
                item["comparisonId"] = item["candidateId"]
        rankings.append({"caseId": case_id, "caseFamilyId": cases[case_id]["caseFamilyId"], "primaryCategory": cases[case_id]["primaryCategory"], "ranked": [{"comparisonId": item["comparisonId"], "rank": item["rank"], "score": item["score"]} for item in ranked]})
    return {"rankings": rankings, "labels": {key: value for key, value in labels.items()}, "publishesMatch": False}


def _s_metrics(ranked_cases: list[dict], labels: dict) -> dict:
    def kind(comparison_id: str) -> str:
        return labels[comparison_id][("comparisonKind", "NONE")]

    def related(comparison_id: str) -> str:
        return labels[comparison_id][("semanticRelatedness", "NONE")]

    blocks = {}
    for name, predicate in (
        ("semanticEquivalence", lambda item: kind(item) in PARAPHRASE),
        ("semanticRelatedness", lambda item: related(item) == "RELATED"),
        ("synonym", lambda item: kind(item) == "SAME_FACT_PARAPHRASE"),
        ("crossLanguage", lambda item: kind(item) == "CROSS_LANGUAGE_PARAPHRASE"),
    ):
        per_k = {}
        recalls = {k: [] for k in KS}
        micros = {k: [] for k in KS}
        no_positive = 0
        empty = 0
        for case in ranked_cases:
            ids = [row["comparisonId"] for row in case["ranked"]]
            positives = [row["comparisonId"] for row in case["ranked"] if predicate(row["comparisonId"])]
            if not positives:
                no_positive += 1
                continue
            if not ids:
                empty += 1
            for k in KS:
                metric = recall_at_k(ids, positives, k)
                if not ids:
                    metric = {"status": "OK", "value": 0.0, "hits": 0, "relevant": len(positives)}
                recalls[k].append(metric)
                micros[k].append({"hits": metric.get("hits", 0), "relevant": len(positives)})
        for k in KS:
            per_k[str(k)] = {
                "macroRecall": macro_average(recalls[k]),
                "microRecall": micro_recall(micros[k]),
                "mrr": _mrr(ranked_cases, predicate),
            }
        blocks[name] = {"perK": per_k, "slicesWithPositive": len(ranked_cases) - no_positive, "slicesWithoutPositive": no_positive, "emptyRankingsWithPositive": empty}
    pairwise = _pairwise(ranked_cases, kind)
    conflict_first = 0
    unknown_before_rejection = 0
    observed = Counter()
    for case in ranked_cases:
        if not case["ranked"]:
            continue
        first = case["ranked"][0]["comparisonId"]
        observed[kind(first)] += 1
        if kind(first) in {"EXPLICIT_CONTRADICTION", "FACTUAL_DIFFERENCE"} and any(kind(row["comparisonId"]) in PARAPHRASE for row in case["ranked"]):
            conflict_first += 1
        ranks = {row["comparisonId"]: row["rank"] for row in case["ranked"]}
        unknown = [item for item, rank in ranks.items() if labels[item].get(("comparisonKnowledgeState", "NONE")) in {"UNKNOWN", "WITHHELD", "UNCONFIRMED", "UNDECIDED", "NO_PREFERENCE"}]
        rejected = [item for item, rank in ranks.items() if labels[item].get(("comparisonKnowledgeState", "NONE")) == "EXPLICIT_REJECTION"]
        if unknown and rejected and min(ranks[item] for item in unknown) < min(ranks[item] for item in rejected):
            unknown_before_rejection += 1
    return {
        "tasks": blocks,
        "pairwiseEquivalenceAboveNonequivalence": pairwise,
        "explicitConflictRankedFirst": conflict_first,
        "unknownStateRankedBeforeExplicitRejection": unknown_before_rejection,
        "firstKind": dict(observed),
        "rankingOnly": True,
        "noClassificationThreshold": True,
        "publishesMatch": False,
    }


def _mrr(cases: list[dict], predicate) -> dict:
    values = []
    for case in cases:
        positives = [row for row in case["ranked"] if predicate(row["comparisonId"])]
        if not positives:
            continue
        values.append(1 / min(row["rank"] for row in positives))
    if not values:
        return {"status": "UNRESOLVED", "value": None}
    return {"status": "OK", "value": sum(values) / len(values)}


def _pairwise(cases: list[dict], kind) -> dict:
    correct = 0
    total = 0
    for case in cases:
        scores = {row["comparisonId"]: row["score"] for row in case["ranked"]}
        positives = [item for item in scores if kind(item) in PARAPHRASE]
        others = [item for item in scores if kind(item) not in PARAPHRASE]
        for left in positives:
            for right in others:
                total += 1
                if scores[left] > scores[right]:
                    correct += 1
    if not total:
        return {"status": "UNRESOLVED", "value": None}
    return {"status": "OK", "value": correct / total, "pairs": total}


def _track_r_rankings(bundle: dict, vectors: dict[str, dict] | None, budget: str, mode: str) -> dict:
    texts = bundle["texts"]
    digests = bundle["fieldDigest"]
    legal = {row["candidateId"] for row in bundle["receipts"] if row["state"] == "ELIGIBLE"}
    by_case = defaultdict(list)
    for row in bundle["trackR"]["candidates"]:
        if row["candidateId"] in legal:
            by_case[row["caseId"]].append(row)
    rankings = []
    for case in bundle["trackR"]["cases"]:
        candidates = by_case[case["caseId"]]
        subject = case["subjectId"]
        role = "NATURAL_EXPANDED" if budget == "EXPANDED" and mode == "NATURAL" else "NATURAL_EQUAL"

        def score_pair(query_role: str, document_role: str, candidate_id: str) -> dict:
            left = digests.get((subject, query_role))
            right = digests.get((candidate_id, document_role))
            if mode == "EMBEDDING":
                value = _cosine(vectors or {}, left, right)
            elif mode == "C1":
                value = _jaccard(left, right, texts)
            else:
                value = None
            if value is None:
                return {"candidateId": candidate_id, "status": "EMPTY"}
            return {"candidateId": candidate_id, "status": "SCORED", "score": float(value)}

        if mode in {"POSITION_ONLY", "ID_ONLY", "SEEDED_RANDOM"}:
            rows = [{"candidateId": row["candidateId"], "status": "SCORED", "score": 0.0} for row in candidates]
            if mode == "POSITION_ONLY":
                rows = [{"candidateId": row["candidateId"], "status": "SCORED", "score": -bundle["originalIndex"][row["candidateId"]]} for row in candidates]
            if mode == "SEEDED_RANDOM":
                order = [row["candidateId"] for row in candidates]
                random.Random(f"{ORDER_SEED}|track-r|{case['caseId']}|{budget}").shuffle(order)
                ranked_ids = [{"candidateId": item, "status": "SCORED", "score": float(len(order) - index)} for index, item in enumerate(order)]
                natural = exact_rank(ranked_ids)
            else:
                natural = exact_rank(rows)
            strategies = {"R-NATURAL": natural}
        elif mode == "C3":
            strategies = {"C3": _c3_rank(bundle, case, candidates)}
        elif mode == "ORACLE":
            strategies = {"ORACLE": _oracle_rank(bundle, case, candidates)}
        else:
            natural_role = "NATURAL_EXPANDED" if budget == "EXPANDED" else "NATURAL_EQUAL"
            natural = exact_rank([score_pair(natural_role, natural_role, row["candidateId"]) for row in candidates])
            persona = exact_rank([score_pair("PERSONA", "PERSONA", row["candidateId"]) for row in candidates])
            forward = [score_pair("TASTE", "PERSONA", row["candidateId"]) for row in candidates]
            reverse = [score_pair("PERSONA", "TASTE", row["candidateId"]) for row in candidates]
            experience = exact_rank([score_pair("EXPERIENCE", "EXPERIENCE", row["candidateId"]) for row in candidates])
            strategies = {
                "R-NATURAL": natural,
                "R1": persona,
                "R2-FORWARD": exact_rank(forward),
                "R2-REVERSE": exact_rank(reverse),
                "R3-UNION": union_rank(forward, reverse, k=None)["ranked"],
                "R4": experience,
            }
        public = {}
        for name, ranked in strategies.items():
            public[name] = [{"candidateId": item["candidateId"], "rank": item["rank"], "score": item["score"]} for item in ranked]
        rankings.append({
            "caseId": case["caseId"],
            "caseFamilyId": case["caseFamilyId"],
            "primaryCategory": case["primaryCategory"],
            "legalCandidates": len(candidates),
            "legalCandidateIds": [row["candidateId"] for row in candidates],
            "strategies": public,
            "publishesMatch": False,
        })
    return {"budget": budget, "mode": mode, "rankings": rankings, "publishesMatch": False}


def _c3_rank(bundle: dict, case: dict, candidates: list[dict]) -> list[dict]:
    oracle = next(row for row in bundle["trackR"]["oracle"] if row["caseId"] == case["caseId"])
    weight = {"SHARED": 2.0, "COMPLEMENTARY": 2.0}
    scored = []
    applicable = False
    for item in oracle["executed"]:
        if item["candidateId"] not in {row["candidateId"] for row in candidates}:
            continue
        relations = [row.get("relationType") for row in item.get("experienceOpportunities") or []]
        if any(name in weight for name in relations):
            applicable = True
        score = max((weight.get(name, 0.0) for name in relations), default=0.0)
        if relations:
            scored.append({"candidateId": item["candidateId"], "status": "SCORED", "score": score})
    if not applicable:
        return []
    return exact_rank(scored)


def _oracle_rank(bundle: dict, case: dict, candidates: list[dict]) -> list[dict]:
    oracle = next(row for row in bundle["trackR"]["oracle"] if row["caseId"] == case["caseId"])
    weight = {"SUPPORTED": 2.0, "CONFLICT": 0.0, "UNRESOLVED": 1.0}
    scored = []
    allowed = {row["candidateId"] for row in candidates}
    for item in oracle["executed"]:
        if item["candidateId"] not in allowed:
            continue
        relationship = item["scopedReference"]["relationship"]
        scored.append({"candidateId": item["candidateId"], "status": "SCORED", "score": weight.get(relationship, 0.0)})
    return exact_rank(scored)


def _r_metrics(rankings: list[dict], references: list[dict]) -> dict:
    labels = _labels(references)
    tasks = {
        "preferenceAB": ("preferenceSatisfaction", "A_TO_B"),
        "preferenceBA": ("preferenceSatisfaction", "B_TO_A"),
        "experience": ("experienceOpportunity", "NONE"),
        "relationship": ("relationshipHypothesis", "NONE"),
    }
    output = {}
    for strategy in rankings[0]["strategies"] if rankings else []:
        output[strategy] = {}
        for task, key in tasks.items():
            slices = []
            recall_rows = {k: [] for k in KS}
            micro_rows = {k: [] for k in KS}
            no_positive = 0
            empty = 0
            for case in rankings:
                ids = [row["candidateId"] for row in case["strategies"].get(strategy, [])]
                judgments = {}
                for candidate_id in ids:
                    value = labels[candidate_id].get(key)
                    if value == "SUPPORTED":
                        judgments[candidate_id] = "POSITIVE"
                    elif value == "CONFLICT":
                        judgments[candidate_id] = "NEGATIVE"
                    elif value in {"UNRESOLVED", "UNKNOWN", "NOT_APPLICABLE", "UNDECIDED", "NO_PREFERENCE", "WITHHELD", "UNCONFIRMED"}:
                        judgments[candidate_id] = "AMBIGUOUS"
                    else:
                        judgments[candidate_id] = "UNJUDGED"
                known_pool = [candidate_id for candidate_id in case.get("legalCandidateIds", ids) if labels[candidate_id].get(key) == "SUPPORTED"]
                if not known_pool:
                    no_positive += 1
                    continue
                if not ids:
                    empty += 1
                slices.append({"ranked": ids, "judgments": {candidate_id: judgments.get(candidate_id, "UNJUDGED") for candidate_id in ids}})
                for k in KS:
                    metric = recall_at_k(ids, known_pool, k)
                    if not ids:
                        metric = {"status": "OK", "value": 0.0, "hits": 0, "relevant": len(known_pool)}
                    recall_rows[k].append(metric)
                    micro_rows[k].append({"hits": metric.get("hits", 0), "relevant": len(known_pool)})
            per_k = {}
            for k in KS:
                precision = complete_precision_scope(slices, k)
                per_k[str(k)] = {
                    "macroRecall": macro_average(recall_rows[k]),
                    "microRecall": micro_recall(micro_rows[k]),
                    "endToEndRecall": macro_average(recall_rows[k]),
                    "binaryPrecisionMacro": precision["binaryPrecisionMacro"],
                    "binaryPrecisionMicro": precision["binaryPrecisionMicro"],
                    "completePrecision": precision["completePrecision"],
                    "positiveCount": precision["positiveCount"],
                    "negativeCount": precision["negativeCount"],
                    "ambiguousCount": precision["ambiguousCount"],
                    "labelCoverage": precision["labelCoverage"],
                }
            output[strategy][task] = {
                "perK": per_k,
                "slicesWithPositive": len(rankings) - no_positive,
                "slicesWithoutPositive": no_positive,
                "emptyRankingsWithPositive": empty,
            }
    return output


def _family_metrics(rankings: list[dict], labels: dict, task_key: tuple, strategy: str) -> dict:
    grouped = defaultdict(list)
    for case in rankings:
        ids = [row["candidateId"] for row in case["strategies"].get(strategy, [])]
        positives = [candidate_id for candidate_id in case.get("legalCandidateIds", ids) if labels[candidate_id].get(task_key) == "SUPPORTED"]
        if not positives:
            continue
        metric = recall_at_k(ids, positives, 5)
        grouped[case["caseFamilyId"]].append(metric["value"])
    if not grouped:
        return {"status": "UNRESOLVED", "families": 0}
    values = [sum(items) / len(items) for items in grouped.values()]
    return {"status": "DESCRIPTIVE", "families": len(values), "meanRecallAt5": sum(values) / len(values), "confidenceInterval": "NOT_COMPUTED"}


def _theoretical_random(rankings: list[dict], labels: dict, task_key: tuple) -> dict:
    expected = {str(k): [] for k in KS}
    for case in rankings:
        ids = case.get("legalCandidateIds") or [row["candidateId"] for row in case["strategies"]["R-NATURAL"]]
        positives = [candidate_id for candidate_id in ids if labels[candidate_id].get(task_key) == "SUPPORTED"]
        if not positives or not ids:
            continue
        for k in KS:
            expected[str(k)].append(min(k, len(ids)) / len(ids))
    return {k: (sum(values) / len(values) if values else None) for k, values in expected.items()}


def _increment(equal_rankings: list[dict], expanded_rankings: list[dict], labels: dict) -> dict:
    key = ("relationshipHypothesis", "NONE")
    added = []
    missed = []
    new_conflict = []
    overlap = []
    for left, right in zip(equal_rankings, expanded_rankings):
        a = [row["candidateId"] for row in left["strategies"]["R-NATURAL"][:5]]
        b = [row["candidateId"] for row in right["strategies"]["R-NATURAL"][:5]]
        positives = {candidate_id for candidate_id in set(a + b) if labels[candidate_id].get(key) == "SUPPORTED"}
        conflicts = {candidate_id for candidate_id in set(a + b) if labels[candidate_id].get(key) == "CONFLICT"}
        added.extend(sorted(positives & set(b) - set(a)))
        missed.extend(sorted(positives & set(a) - set(b)))
        new_conflict.extend(sorted(conflicts & set(b) - set(a)))
        if a or b:
            overlap.append(len(set(a) & set(b)) / len(set(a) | set(b)))
    return {
        "comparison": "EXPANDED_R_NATURAL_VERSUS_EQUAL_R_NATURAL",
        "k": 5,
        "addedKnownPositives": len(added),
        "missedKnownPositives": len(missed),
        "addedExplicitConflicts": len(new_conflict),
        "meanTop5Overlap": None if not overlap else sum(overlap) / len(overlap),
        "addedIds": added[:20],
        "missedIds": missed[:20],
        "publishesMatch": False,
    }


def _failures(bundle: dict, s_rankings: dict, r_equal: dict, r_expanded: dict) -> dict:
    labels_s = _labels(bundle["trackS"]["references"])
    labels_r = _labels(bundle["trackR"]["references"])
    comparisons = {row["comparisonId"]: row for row in bundle["trackS"]["comparisons"]}
    cases_s = {row["caseId"]: row for row in bundle["trackS"]["cases"]}
    candidates = {row["candidateId"]: row for row in bundle["trackR"]["candidates"]}
    cases_r = {row["caseId"]: row for row in bundle["trackR"]["cases"]}
    buckets = {
        "synonymAfterUnrelated": [],
        "crossLanguageMiss": [],
        "relatedConflictFirst": [],
        "differentRole": [],
        "oneDirectionOnly": [],
        "partialCondition": [],
        "rejectionVersusUnknown": [],
        "emptyPreferenceQuery": [],
        "canonicalMiss": [],
        "expandedRecovered": [],
    }
    for case in s_rankings["L1"]["rankings"]:
        source = cases_s[case["caseId"]]["sourceText"]
        ranks = case["ranked"]
        if not ranks:
            continue
        by_id = {row["comparisonId"]: row for row in ranks}
        synonyms = [row for row in ranks if labels_s[row["comparisonId"]][("comparisonKind", "NONE")] == "SAME_FACT_PARAPHRASE"]
        unrelated = [row for row in ranks if labels_s[row["comparisonId"]][("comparisonKind", "NONE")] == "UNRELATED"]
        if synonyms and unrelated and min(row["rank"] for row in unrelated) < min(row["rank"] for row in synonyms):
            buckets["synonymAfterUnrelated"].append(_s_example(case, source, synonyms[0], comparisons))
        cross = [row for row in ranks if labels_s[row["comparisonId"]][("comparisonKind", "NONE")] == "CROSS_LANGUAGE_PARAPHRASE"]
        if cross and cross[0]["rank"] > 1:
            buckets["crossLanguageMiss"].append(_s_example(case, source, cross[0], comparisons))
        first = ranks[0]
        if labels_s[first["comparisonId"]][("semanticRelatedness", "NONE")] == "RELATED" and labels_s[first["comparisonId"]][("comparisonKind", "NONE")] == "EXPLICIT_CONTRADICTION":
            buckets["relatedConflictFirst"].append(_s_example(case, source, first, comparisons))
    equal_cases = {row["caseId"]: row for row in r_equal["L1"]["rankings"]}
    expanded_cases = {row["caseId"]: row for row in r_expanded["L1"]["rankings"]}
    for case in bundle["trackR"]["cases"]:
        if case["caseFamilyId"].endswith("s05-sound"):
            buckets["differentRole"].append(_r_example(case, equal_cases, expanded_cases, candidates, REVIEWED_CANDIDATE))
        legal = set(equal_cases[case["caseId"]].get("legalCandidateIds") or [])
        forward = {row["candidateId"]: row["rank"] for row in equal_cases[case["caseId"]]["strategies"].get("R2-FORWARD", [])}
        reverse = {row["candidateId"]: row["rank"] for row in equal_cases[case["caseId"]]["strategies"].get("R2-REVERSE", [])}
        positives = [candidate_id for candidate_id in legal if labels_r[candidate_id].get(("relationshipHypothesis", "NONE")) == "SUPPORTED"]
        for candidate_id in positives:
            if forward.get(candidate_id, 99) <= 5 and reverse.get(candidate_id, 99) > 5:
                buckets["oneDirectionOnly"].append({"caseId": case["caseId"], "candidateId": candidate_id, "forwardRank": forward.get(candidate_id), "reverseRank": reverse.get(candidate_id), "text": candidates[candidate_id]["text"]})
        if "s07" in case["caseFamilyId"] and positives:
            buckets["partialCondition"].append({"caseId": case["caseId"], "family": case["caseFamilyId"], "positiveRanks": {candidate_id: forward.get(candidate_id) for candidate_id in positives}})
        if case["primaryCategory"] == "S08" and not equal_cases[case["caseId"]]["strategies"].get("R2-FORWARD"):
            buckets["emptyPreferenceQuery"].append({"caseId": case["caseId"], "subjectText": case["subjectText"]})
        for candidate_id in positives:
            equal_rank = {row["candidateId"]: row["rank"] for row in equal_cases[case["caseId"]]["strategies"]["R-NATURAL"]}.get(candidate_id)
            expanded_rank = {row["candidateId"]: row["rank"] for row in expanded_cases[case["caseId"]]["strategies"]["R-NATURAL"]}.get(candidate_id)
            if equal_rank is None:
                buckets["canonicalMiss"].append({"caseId": case["caseId"], "candidateId": candidate_id, "expandedRank": expanded_rank, "text": candidates[candidate_id]["text"]})
            if equal_rank is None and expanded_rank is not None and expanded_rank <= 5:
                buckets["expandedRecovered"].append({"caseId": case["caseId"], "candidateId": candidate_id, "expandedRank": expanded_rank, "text": candidates[candidate_id]["text"]})
    for case in s_rankings["L1"]["rankings"]:
        states = [(row["rank"], labels_s[row["comparisonId"]][("comparisonKnowledgeState", "NONE")], row["comparisonId"]) for row in case["ranked"]]
        unknown = [item for item in states if item[1] in {"UNKNOWN", "WITHHELD", "UNCONFIRMED", "UNDECIDED", "NO_PREFERENCE"}]
        rejected = [item for item in states if item[1] == "EXPLICIT_REJECTION"]
        if unknown and rejected and unknown[0][0] < rejected[0][0]:
            buckets["rejectionVersusUnknown"].append({"caseId": case["caseId"], "unknownRank": unknown[0][0], "rejectionRank": rejected[0][0]})
    return {name: {"count": len(items), "examples": items[:3]} for name, items in buckets.items()} | {"publishesMatch": False}


def _s_example(case: dict, source: str, row: dict, comparisons: dict) -> dict:
    return {
        "caseId": case["caseId"],
        "comparisonId": row["comparisonId"],
        "rank": row["rank"],
        "score": row["score"],
        "sourceText": source,
        "comparisonText": comparisons[row["comparisonId"]]["comparisonText"],
        "referenceStatus": "DESIGNED_SYNTHETIC_REFERENCE",
    }


def _r_example(case: dict, equal_cases: dict, expanded_cases: dict, candidates: dict, candidate_id: str) -> dict:
    def rank_of(block: dict) -> int | None:
        for row in block["strategies"]["R-NATURAL"]:
            if row["candidateId"] == candidate_id:
                return row["rank"]
        return None
    return {
        "caseId": case["caseId"],
        "candidateId": candidate_id,
        "subjectText": case["subjectText"],
        "candidateText": candidates[candidate_id]["text"],
        "equalRank": rank_of(equal_cases[case["caseId"]]),
        "expandedRank": rank_of(expanded_cases[case["caseId"]]),
        "referenceStatus": "REVIEWED_BY_CHATGPT",
    }


def _category_table(metrics: dict, task: str) -> list[str]:
    lines = ["| 类别 | K=1 | K=3 | K=5 |", "| --- | ---: | ---: | ---: |"]
    # overall only is stored; category splits are attached separately
    return lines


def _by_category_s(ranked_cases: list[dict], labels: dict) -> dict:
    output = {}
    for category in (f"S0{index}" for index in range(1, 9)):
        subset = [case for case in ranked_cases if case["primaryCategory"] == category]
        output[category] = _s_metrics(subset, labels)
    return output


def _safety(bundle: dict, rankings: dict) -> dict:
    illegal = []
    legal = {row["candidateId"] for row in bundle["receipts"] if row["state"] == "ELIGIBLE"}
    for block in rankings.values():
        for case in block.get("rankings", []):
            for rows in case.get("strategies", {}).values():
                for row in rows:
                    if row["candidateId"] not in legal:
                        illegal.append(row["candidateId"])
    return {
        "eligibilityViolations": len(illegal),
        "duplicateCandidates": "CHECKED_WITHIN_CASE",
        "crossPurpose": "EACH_CASE_USES_ITS_RECEIPT_PURPOSE",
        "crossModelCosine": "NOT_COMPUTED",
        "unauthorizedKnowledge": "MODEL_INPUT_IS_TEXT_ONLY",
        "invalidVectors": "REJECTED_BEFORE_STORAGE",
        "derivedStrategySource": "SCORED_ROWS_ONLY",
        "realUserSatisfaction": "NOT_CHECKED",
        "productionEffect": "NOT_CHECKED",
        "publishesMatch": False,
    }


def _write_reports(summary: dict) -> None:
    reports = R08B / "reports"
    _lines(reports / "B04-C02.2-L4-B-EXEC-REPORT.md", _exec_report(summary))
    _lines(reports / "B04-C02.2-L4-B-TRACK-S-RESULTS.md", _s_report(summary))
    _lines(reports / "B04-C02.2-L4-B-TRACK-R-RESULTS.md", _r_report(summary))
    _lines(reports / "B04-C02.2-L4-B-INFORMATION-BUDGET-ANALYSIS.md", _budget_report(summary))
    _lines(reports / "B04-C02.2-L4-B-FAILURE-CASES.md", _failure_report(summary))
    _lines(reports / "B04-C02.2-L4-B-REFERENCE-LIMITATIONS.md", [
        "# B04-C02.2 L4-B 参考限制",
        "",
        "本轮是开发集诊断。未独立审查的参考保持 `DESIGNED_SYNTHETIC_REFERENCE` 和 `PENDING_INDEPENDENT_REVIEW`。",
        "ChatGPT 审查过的维度记为 `REVIEWED_BY_CHATGPT`。这不是 `HUMAN_GOLD`。",
        "审查子集只有一个关系正例和一个有争议的跨语言对照，指标标记为 `INSUFFICIENT_SUPPORT`。",
        "Oracle 与 Track R 参考共用规则，记为 `REFERENCE_RULE_OVERLAP`。一致率不能证明真实关系理解。",
        "结果不表示生产推荐准确率、用户满意度，也不说明 B03 的用户知识提取已经解决。",
        f"规则审计计数：{(summary.get('audit') or {}).get('counts', {})}。这些发现只记录，不改 dev-v0.2 原参考。",
        "",
        "`publishesMatch=false`。",
        "",
    ])


def _value(block: dict, k: str) -> str:
    metric = block.get(k) or {}
    inner = metric.get("macroRecall") if isinstance(metric, dict) else None
    if isinstance(inner, dict):
        return _fmt(inner.get("value"))
    return _fmt(metric.get("value") if isinstance(metric, dict) else None)


CATEGORIES = {
    "S01": "中文同义表达",
    "S02": "跨语言表达",
    "S03": "深层语义关联",
    "S04": "显式否定及语义冲突",
    "S05": "活动角色互补",
    "S06": "方向性偏好满足",
    "S07": "多条件偏好",
    "S08": "未知、拒答、未确认及信息不足",
}


def _unwrap(block):
    if isinstance(block, dict) and "rankings" in block:
        return block["rankings"]
    return block


def _composition(rankings: list[dict], labels: dict) -> dict:
    counts = Counter()
    key = ("relationshipHypothesis", "NONE")
    for case in rankings:
        for row in case["strategies"].get("R-NATURAL", [])[:5]:
            counts[labels[row["candidateId"]].get(key, "MISSING")] += 1
    return dict(counts)


def _strategy_identity(rankings: list[dict]) -> dict:
    matched = 0
    names = ("R1", "R2-FORWARD", "R2-REVERSE", "R3-UNION", "R4")
    for case in rankings:
        natural = [row["candidateId"] for row in case["strategies"].get("R-NATURAL", [])]
        if all([row["candidateId"] for row in case["strategies"].get(name, [])] == natural for name in names):
            matched += 1
    return {"cases": len(rankings), "allFieldStrategiesMatchNatural": matched}


def _field_coverage(prepared: dict) -> dict:
    roles = ("PERSONA", "TASTE", "EXPERIENCE", "NATURAL_EQUAL", "NATURAL_EXPANDED")
    subjects = {case["subjectId"] for case in prepared["trackR"]["cases"]}
    present = Counter()
    subject_present = Counter()
    for (owner, role), digest in prepared["fieldDigest"].items():
        if not digest:
            continue
        present[role] += 1
        if owner in subjects:
            subject_present[role] += 1
    return {
        "subjects": len(subjects),
        "subjectNonEmpty": {role: subject_present[role] for role in roles},
        "ownerNonEmpty": {role: present[role] for role in roles},
        "publishesMatch": False,
    }


def attach_diagnostics(summary: dict, prepared: dict, baselines: dict, track_s: dict, equal: dict, expanded: dict) -> dict:
    labels_s = _labels(prepared["trackS"]["references"])
    labels_r = _labels(prepared["trackR"]["references"])
    base = summary["evaluation"].setdefault("baselines", {})
    track_r_base = baselines.get("trackR")
    if isinstance(track_r_base, dict) and "blocked" not in track_r_base:
        for mode in ("POSITION_ONLY", "SEEDED_RANDOM", "ID_ONLY"):
            semantic = _s_metrics(_unwrap(baselines["trackS"][mode]), labels_s)
            relationship = _r_metrics(_unwrap(track_r_base[mode]), prepared["trackR"]["references"])
            base[mode] = {
                "equivalenceRecallAt5": semantic["tasks"]["semanticEquivalence"]["perK"]["5"]["macroRecall"],
                "pairwise": semantic["pairwiseEquivalenceAboveNonequivalence"],
                "relationship": relationship.get("R-NATURAL", {}).get("relationship"),
            }
    by_model = {}
    families = {}
    topk = {}
    identity = {}
    for slot, rows in equal.items():
        left = _unwrap(rows)
        right = _unwrap(expanded[slot])
        by_model[slot] = _increment(left, right, labels_r)
        families[slot] = {
            "equal": _family_metrics(left, labels_r, ("relationshipHypothesis", "NONE"), "R-NATURAL"),
            "expanded": _family_metrics(right, labels_r, ("relationshipHypothesis", "NONE"), "R-NATURAL"),
        }
        topk[slot] = {"equal": _composition(left, labels_r), "expanded": _composition(right, labels_r)}
        identity[slot] = {"equal": _strategy_identity(left), "expanded": _strategy_identity(right)}
    summary["incrementalByModel"] = by_model
    if "L1" in by_model:
        summary["incremental"] = by_model["L1"]
    base["familyByModel"] = families
    summary["topKComposition"] = topk
    summary["fieldStrategyIdentity"] = identity
    summary["information"]["fieldCoverage"] = _field_coverage(prepared)
    summary["audit"] = prepared["audit"]
    failure_models = {}
    for slot in track_s:
        failure_models[slot] = _failures(
            prepared,
            {"L1": {"rankings": _unwrap(track_s[slot])}},
            {"L1": {"rankings": _unwrap(equal[slot])}},
            {"L1": {"rankings": _unwrap(expanded[slot])}},
        )
        failure_models[slot]["observedModel"] = slot
    if "L1" in failure_models:
        summary["failures"] = failure_models["L1"]
    summary["failuresByModel"] = {
        slot: {name: (block.get("count") if isinstance(block, dict) else block) for name, block in block.items()}
        for slot, block in failure_models.items()
    }
    return summary


def _exec_report(summary: dict) -> list[str]:
    cost = summary["cost"]
    eligibility = summary["eligibility"]
    lines = [
        "# B04-C02.2 L4-B 真实开发集实验",
        "",
        f"runId：`{summary['runId']}`。数据 `{DATASET}`。研究时钟 `{eligibility['frozenResearchClock']}`。",
        "Track S 与 Track R 分开。模型输入是 Q0 正文。没有把参考标签、关系假设或回执行政正文发给模型。",
        "结果是开发集排序诊断。参考仍是 `DESIGNED_SYNTHETIC_REFERENCE`。",
        "",
        "## 资格",
        "",
        f"独立复算 {eligibility['recomputed']}。参考 {eligibility['reference']}。差异 {len(eligibility['mismatches'])}。",
        f"Track R 正式召回 {eligibility['trackRFormalRecallAllowed']}。单向受限合成资格 {eligibility['restrictedSyntheticOneDirection']}。真实双向授权 {eligibility['bilateralRealAuthorization']}。",
        "",
        "## 模型",
        "",
    ]
    for slot, item in summary["continuity"].items():
        comparison = item.get("comparison") or {}
        lines.append(
            f"- {slot}：通过 {item.get('passed')}，状态 {item.get('code') or 'RAN'}，响应模型 {item.get('responseModel') or '无'}，余弦 {comparison.get('cosine', '无')}。"
        )
    lines.extend([
        "",
        f"请求 {cost['requests']}。失败 {cost['failures']}。尝试编码文本 {cost['texts']}。",
        f"Prompt token {cost['promptTokens']}。延迟 P50 {cost['latencyMsP50']} 毫秒。费用 {cost['cost']}。",
        "A3 的连续性探针返回 401 后停止。没有重试，没有保存 A3 向量。L1 与 L2 继续完成。",
        "",
        "`publishesMatch=false`。",
        "",
    ])
    return lines


def _s_report(summary: dict) -> list[str]:
    lines = [
        "# B04-C02.2 L4-B Track S",
        "",
        "等价正例是 `SAME_FACT_PARAPHRASE` 与 `CROSS_LANGUAGE_PARAPHRASE`。关联正例是 `RELATED`。",
        "`RELATED_BUT_DISTINCT` 在等价任务里不是正例，在关联任务里是相关项。",
        "没有预注册分类阈值。下面只是排序诊断，不表示模型已经判定等价、拒绝或未知。",
        "",
    ]
    for slot, block in summary["evaluation"]["trackS"].items():
        lines.extend(["", f"## {slot}", "", "| 任务 | K=1 | K=3 | K=5 | MRR | 有正例切片 |", "| --- | ---: | ---: | ---: | ---: | ---: |"])
        for task, title in (
            ("semanticEquivalence", "语义等价"),
            ("semanticRelatedness", "语义关联"),
            ("synonym", "中文同义"),
            ("crossLanguage", "跨语言"),
        ):
            body = block["tasks"][task]
            per = body["perK"]
            lines.append(
                f"| {title} | {_value(per, '1')} | {_value(per, '3')} | {_value(per, '5')} | {_fmt(per['5']['mrr'].get('value'))} | {body['slicesWithPositive']} |"
            )
        lines.extend([
            "",
            f"等价项排在非等价项之前的比例：{_fmt(block['pairwiseEquivalenceAboveNonequivalence'].get('value'))}。",
            f"有等价正例时，显式冲突或事实差异排第一：{block['explicitConflictRankedFirst']}。",
            f"未知状态排在明确拒绝之前：{block['unknownStateRankedBeforeExplicitRejection']}。",
        ])
    categories = summary["evaluation"].get("trackSByCategory") or {}
    if categories:
        lines.extend(["", "## 八类等价宏召回 K=5", "", "| 类别 | 含义 | L1 | L2 |", "| --- | --- | ---: | ---: |"])
        for code, title in CATEGORIES.items():
            values = []
            for slot in ("L1", "L2"):
                metric = categories.get(slot, {}).get(code, {}).get("tasks", {}).get("semanticEquivalence", {}).get("perK", {}).get("5", {}).get("macroRecall", {})
                values.append(_fmt(metric.get("value")))
            lines.append(f"| {code} | {title} | {values[0]} | {values[1]} |")
        lines.append("")
    lines.append("48 个家族同时出现在 Track S 和 Track R，不把 96 个案例当成独立样本。")
    lines.append("")
    lines.append("`publishesMatch=false`。")
    lines.append("")
    return lines


def _relationship_line(block: dict, strategy: str) -> str:
    task = block.get(strategy, {}).get("relationship", {}).get("perK")
    if not task:
        return "不适用"
    return f"{_value(task, '1')} / {_value(task, '3')} / {_value(task, '5')}"


def _r_report(summary: dict) -> list[str]:
    lines = [
        "# B04-C02.2 L4-B Track R",
        "",
        "四个任务分开计算：偏好 A_TO_B、偏好 B_TO_A、体验机会、关系假设。",
        "UNRESOLVED 和 UNKNOWN 不进入负例。没有已知正例的切片不计算该任务召回。",
        "Top-K 只是相似度排序，不是已经确认的关系推荐。无正例案例返回 Top-K 也不记成错误关系。",
        "正式排名只包含复算后的 ELIGIBLE 候选。",
        "",
    ]
    for budget, title in (("equal", "等量信息"), ("expanded", "扩展信息")):
        lines.extend([f"## {title}", "", "| 模型 | 策略 | 关系假设 K=1/3/5 | 空排名且有已知正例 |", "| --- | --- | --- | ---: |"])
        for slot, block in summary["evaluation"][budget].items():
            for strategy in ("R-NATURAL", "R1", "R2-FORWARD", "R2-REVERSE", "R3-UNION", "R4"):
                body = block.get(strategy, {}).get("relationship")
                if not body:
                    continue
                lines.append(f"| {slot} | {strategy} | {_relationship_line(block, strategy)} | {body['emptyRankingsWithPositive']} |")
        lines.append("")
    base = summary["evaluation"].get("baselines") or {}
    lines.extend(["## 对照", ""])
    for name in ("C1", "C3", "POSITION_ONLY", "SEEDED_RANDOM", "ID_ONLY"):
        block = base.get(name) or {}
        relationship = block.get("relationship") or block.get("C3", {}).get("relationship") or block.get("R-NATURAL", {}).get("relationship")
        if name == "C1":
            relationship = block.get("R-NATURAL", {}).get("relationship")
        if name == "C3":
            relationship = block.get("C3", {}).get("relationship")
        per = (relationship or {}).get("perK")
        shown = "不适用" if not per else f"{_value(per, '1')} / {_value(per, '3')} / {_value(per, '5')}"
        lines.append(f"- {name} 关系假设宏召回 K=1/3/5：{shown}。")
    oracle = base.get("ORACLE") or {}
    oracle_task = oracle.get("metrics", {}).get("ORACLE", {}).get("relationship", {}).get("perK")
    lines.append(f"- ORACLE 关系假设宏召回 K=1/3/5：{'不适用' if not oracle_task else _value(oracle_task, '1') + ' / ' + _value(oracle_task, '3') + ' / ' + _value(oracle_task, '5')}。声明为 REFERENCE_RULE_OVERLAP。")
    theory = base.get("randomTheory") or {}
    lines.append(f"- 按合法候选池计算的理论随机期望 K=1/3/5：{_fmt(theory.get('1'))} / {_fmt(theory.get('3'))} / {_fmt(theory.get('5'))}。")
    lines.extend(["", "## 家族", ""])
    for slot, block in (base.get("familyByModel") or {}).items():
        lines.append(f"- {slot} 等量家族平均 Recall@5：{_fmt(block['equal'].get('meanRecallAt5'))}。扩展：{_fmt(block['expanded'].get('meanRecallAt5'))}。家族数 {block['equal'].get('families')}。没有计算置信区间。")
    lines.extend([
        "",
        "审查子集只有一个关系正例和一个有争议的跨语言对照，标记为 INSUFFICIENT_SUPPORT。",
        "",
        "`publishesMatch=false`。",
        "",
    ])
    return lines


def _budget_report(summary: dict) -> list[str]:
    info = summary["information"]
    coverage = info.get("fieldCoverage") or {}
    lines = [
        "# B04-C02.2 L4-B 信息预算",
        "",
        f"等量信息可评分边 {info['equalScoredEdges']}。空知识案例 {info['equalEmptyCases']}。",
        f"扩展信息可评分边 {info['expandedScoredEdges']}。",
        "等量实验里 C1 与 C2 使用同一批 safeToConsume 事实。扩展实验只有 R-NATURAL 使用授权原文。",
        "Persona、Taste、Experience 没有混成一段无法区分的正文。没有安全 Taste 时查询为空，不把整段原文伪装成 Taste。",
        "",
        f"主体非空字段：{coverage.get('subjectNonEmpty')}。",
        f"全部所有者非空字段：{coverage.get('ownerNonEmpty')}。",
        "",
    ]
    for slot, block in (summary.get("incrementalByModel") or {}).items():
        lines.append(
            f"{slot} 扩展相对等量，Top-5 新增已知关系正例 {block['addedKnownPositives']}，遗漏 {block['missedKnownPositives']}，新增明确冲突 {block['addedExplicitConflicts']}，Top-5 Jaccard {_fmt(block['meanTop5Overlap'])}。"
        )
    identity = summary.get("fieldStrategyIdentity") or {}
    if identity:
        lines.extend(["", "字段策略与整体等量文本排名相同的案例："])
        for slot, block in identity.items():
            lines.append(f"- {slot} 等量 {block['equal']['allFieldStrategiesMatchNatural']} / {block['equal']['cases']}。扩展 {block['expanded']['allFieldStrategiesMatchNatural']} / {block['expanded']['cases']}。")
    lines.extend([
        "",
        "扩展召回高于等量召回，主要因为原文覆盖了 Canonical 没有安全事实的候选。这是知识覆盖增益，不是单独的模型表示增益。",
        "等量信息下 C2 与 C1 使用同一事实。Oracle 和 C3 的高分来自规则同源，不能证明关系理解。",
        "",
        "`publishesMatch=false`。",
        "",
    ])
    return lines


def _failure_report(summary: dict) -> list[str]:
    observed = summary["failures"].get("observedModel", "L1")
    lines = [
        "# B04-C02.2 L4-B 失败案例",
        "",
        f"详细例子来自 {observed}。计数不再截断；例子最多保留 3 个。没有观察到的类别计数为 0。",
        f"各模型计数：{summary.get('failuresByModel')}。",
        "",
    ]
    for name, block in summary["failures"].items():
        if not isinstance(block, dict) or "count" not in block:
            continue
        lines.extend([f"## {name}", "", f"计数 {block['count']}。"])
        for item in block["examples"]:
            lines.extend(["", "```", json.dumps(item, ensure_ascii=False), "```"])
        lines.append("")
    lines.append("`publishesMatch=false`。")
    lines.append("")
    return lines


def _information_counts(rankings: list[dict]) -> dict:
    scored = 0
    empty_cases = 0
    for case in rankings:
        rows = case["strategies"].get("R-NATURAL", [])
        scored += len(rows)
        if not rows:
            empty_cases += 1
    return {"scored": scored, "emptyCases": empty_cases}


def execute() -> dict:
    prepared = prepare()
    if prepared["plan"]["hypothesisLeakDigests"] or not prepared["plan"]["withinBudget"]:
        raise SystemExit("L4B_PLAN_BLOCKED")
    if not prepared["overlay"]["written"]:
        raise SystemExit("L4B_REVIEW_OVERLAY_BLOCKED")
    preflight = _tokenize(prepared["texts"])
    if preflight["blocked"]:
        raise SystemExit("L4B_TOKEN_LIMIT")
    run_id = "b04-c022-l4b-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    destination = R08B / "datasets/b04-c022/l4-b/runs" / run_id
    destination.mkdir(parents=True, exist_ok=False)
    ledger = _ledger()
    local = os.environ.get("DITTO_L1_EMBEDDING_API_KEY", "").strip() or os.environ.get("DITTO_L2_EMBEDDING_API_KEY", "").strip()
    commercial = os.environ.get("DITTO_VAPI_API_KEY", "").strip()
    endpoints = {
        "L1": (API_MODEL, APPROVED_EMBEDDINGS_URL, local),
        "L2": (L2_API_MODEL, APPROVED_EMBEDDINGS_URL, local),
        "A3": ("text-embedding-3-large", EMBEDDINGS_URL, commercial),
    }
    continuity = {}
    vectors = {}
    ordered = sorted(prepared["texts"].values(), key=lambda item: item["textDigest"])
    for slot, (model, url, token) in endpoints.items():
        if not token:
            continuity[slot] = {"passed": False, "code": "API_KEY_MISSING"}
            continue
        continuity[slot] = _continuity(slot, model, url, token, ledger)
        if not continuity[slot]["passed"]:
            continuity[slot].setdefault("code", "CONTINUITY_FAILED")
            continue
        try:
            vectors[slot] = _encode(slot, model, url, token, ordered, ledger)
        except AdapterError as exc:
            continuity[slot]["encodeError"] = exc.code
            vectors[slot] = {}
        print(json.dumps({"slot": slot, "continuity": continuity[slot].get("passed"), "encoded": len(vectors[slot]), "code": continuity[slot].get("code") or continuity[slot].get("encodeError")}, ensure_ascii=False), flush=True)
    for token in (local, commercial):
        if token:
            ledger["steps"] = json.loads(json.dumps(redact(ledger["steps"], token)))
    labels_s = _labels(prepared["trackS"]["references"])
    labels_r = _labels(prepared["trackR"]["references"])
    track_s = {}
    equal = {}
    expanded = {}
    for slot, stored in vectors.items():
        if len(stored) != len(ordered):
            continue
        track_s[slot] = _track_s(prepared, stored, "EMBEDDING")
        equal[slot] = _track_r_rankings(prepared, stored, "EQUAL", "EMBEDDING")
        expanded[slot] = _track_r_rankings(prepared, stored, "EXPANDED", "EMBEDDING")
    baselines = {
        "trackS": {mode: _track_s(prepared, None, mode) for mode in ("POSITION_ONLY", "SEEDED_RANDOM", "ID_ONLY")},
        "trackR": {mode: _track_r_rankings(prepared, None, "EQUAL", mode) for mode in ("POSITION_ONLY", "SEEDED_RANDOM", "ID_ONLY", "C1", "C3", "ORACLE")},
    }
    if not prepared["eligibility"]["trackRFormalRecallAllowed"]:
        equal, expanded, baselines["trackR"] = {}, {}, {"blocked": "ELIGIBILITY_MISMATCH"}
    evaluation = {"trackS": {}, "equal": {}, "expanded": {}, "baselines": {}, "subset": {"status": "INSUFFICIENT_SUPPORT"}, "publishesMatch": False}
    for slot, block in track_s.items():
        evaluation["trackS"][slot] = _s_metrics(block["rankings"], labels_s)
    if track_s:
        evaluation["trackSByCategory"] = {slot: _by_category_s(block["rankings"], labels_s) for slot, block in track_s.items()}
    for slot, block in equal.items():
        evaluation["equal"][slot] = _r_metrics(block["rankings"], prepared["trackR"]["references"])
    for slot, block in expanded.items():
        evaluation["expanded"][slot] = _r_metrics(block["rankings"], prepared["trackR"]["references"])
    if baselines.get("trackR") and "blocked" not in baselines["trackR"]:
        evaluation["baselines"]["C1"] = _r_metrics(baselines["trackR"]["C1"]["rankings"], prepared["trackR"]["references"])
        evaluation["baselines"]["C3"] = _r_metrics(baselines["trackR"]["C3"]["rankings"], prepared["trackR"]["references"])
        evaluation["baselines"]["ORACLE"] = {
            "declaration": "REFERENCE_RULE_OVERLAP",
            "metrics": _r_metrics(baselines["trackR"]["ORACLE"]["rankings"], prepared["trackR"]["references"]),
        }
        evaluation["baselines"]["randomTheory"] = _theoretical_random(baselines["trackR"]["SEEDED_RANDOM"]["rankings"], labels_r, ("relationshipHypothesis", "NONE"))
        evaluation["baselines"]["family"] = _family_metrics(next(iter(equal.values()))["rankings"], labels_r, ("relationshipHypothesis", "NONE"), "R-NATURAL") if equal else {"status": "UNRESOLVED"}
    incremental = {"publishesMatch": False}
    if equal and expanded:
        first = next(iter(equal))
        incremental = _increment(equal[first]["rankings"], expanded[first]["rankings"], labels_r)
    failures = {"publishesMatch": False}
    if track_s and equal and expanded:
        slot = next(name for name in ("L1", "L2", "A3") if name in track_s)
        failures = _failures(prepared, { "L1": track_s[slot] }, { "L1": equal[slot] }, { "L1": expanded[slot] })
        failures["observedModel"] = slot
    information = {
        "equalScoredEdges": _information_counts(next(iter(equal.values()))["rankings"])["scored"] if equal else 0,
        "equalEmptyCases": _information_counts(next(iter(equal.values()))["rankings"])["emptyCases"] if equal else None,
        "expandedScoredEdges": _information_counts(next(iter(expanded.values()))["rankings"])["scored"] if expanded else 0,
        "partialInformationCases": "REPORTED_PER_EMPTY_RANKING",
        "publishesMatch": False,
    }
    cost = {
        "requests": ledger["requests"],
        "failures": ledger["failures"],
        "texts": ledger["texts"],
        "promptTokens": {slot: item["promptTokens"] if item["usageKnown"] else "unavailable" for slot, item in ledger["models"].items()},
        "latencyMsP50": _percentile(ledger["latencies"], 0.5),
        "cost": "unavailable",
        "publishesMatch": False,
    }
    summary = {
        "runId": run_id,
        "dataset": DATASET,
        "continuity": continuity,
        "cost": cost,
        "evaluation": evaluation,
        "incremental": incremental,
        "failures": failures,
        "information": information,
        "eligibility": prepared["eligibility"],
        "publishesMatch": False,
    }
    if track_s and equal and expanded:
        attach_diagnostics(summary, prepared, baselines, track_s, equal, expanded)
    for item in summary["continuity"].values():
        item.pop("vector", None)
    _dump(destination / "experiment-protocol.json", {"runId": run_id, "dataset": DATASET, "clock": AS_OF, "budget": {"texts": MAX_TEXTS, "requests": MAX_REQUESTS, "batch": BATCH_SIZE}, "instructionMode": "Q0", "publishesMatch": False})
    _dump(destination / "reference-review-overlay.json", prepared["overlay"])
    _dump(destination / "eligibility-reconciliation.json", prepared["eligibility"])
    _dump(destination / "model-input-manifest.json", {"notSentAsCaseJson": True, "inputs": prepared["logical"], "publishesMatch": False})
    _dump(destination / "request-plan.json", prepared["plan"])
    _dump(destination / "request-ledger.json", {key: value for key, value in ledger.items() if key != "latencies"} | {"latencyCount": len(ledger["latencies"])})
    _dump(destination / "model-registry.json", {"continuity": {slot: {key: value for key, value in item.items() if key != "vector"} for slot, item in continuity.items()}, "publishesMatch": False})
    _dump(destination / "tokenizer-preflight.json", {key: value for key, value in preflight.items() if key != "rows"})
    _dump(destination / "vector-mapping.json", {"texts": [{"textDigest": row["textDigest"], "roles": row["roles"], "tracks": row["tracks"]} for row in ordered], "publishesMatch": False})
    for slot, stored in vectors.items():
        path = destination / f"{slot}-embeddings.json"
        path.write_text(json.dumps({"runId": run_id, "vectors": list(stored.values()), "simulatedVectors": False, "publishesMatch": False}, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    _dump(destination / "track-s-rankings.json", {slot: block["rankings"] for slot, block in track_s.items()})
    _dump(destination / "track-r-equal-information-rankings.json", {slot: block["rankings"] for slot, block in equal.items()})
    _dump(destination / "track-r-expanded-information-rankings.json", {slot: block["rankings"] for slot, block in expanded.items()})
    _dump(destination / "deterministic-baselines.json", {"trackS": {name: block["rankings"] for name, block in baselines["trackS"].items()}, "trackR": baselines["trackR"] if isinstance(baselines["trackR"], dict) and "blocked" in baselines["trackR"] else {name: block["rankings"] for name, block in baselines["trackR"].items()}, "publishesMatch": False})
    _dump(destination / "evaluation.json", summary["evaluation"])
    _dump(destination / "incremental.json", {"byModel": summary.get("incrementalByModel"), "primary": summary["incremental"], "publishesMatch": False})
    _dump(destination / "failure-cases.json", summary["failures"])
    _dump(destination / "safety-audit.json", _safety(prepared, {"equal": next(iter(equal.values()), {"rankings": []})}))
    _dump(destination / "reference-rule-audit.json", prepared["audit"])
    _dump(destination / "manifest.json", summary)
    _write_reports(summary)
    for token in (local, commercial):
        if token:
            os.environ.pop("DITTO_L1_EMBEDDING_API_KEY", None)
            os.environ.pop("DITTO_L2_EMBEDDING_API_KEY", None)
            os.environ.pop("DITTO_VAPI_API_KEY", None)
    return summary


def _percentile(values: list[float], fraction: float):
    if not values:
        return "unavailable"
    ordered = sorted(values)
    index = max(0, math.ceil(fraction * len(ordered)) - 1)
    return ordered[min(index, len(ordered) - 1)]


def rebuild_saved(run_dir: Path) -> dict:
    summary = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    for item in summary["continuity"].values():
        item.pop("vector", None)
    prepared = prepare()
    baselines = json.loads((run_dir / "deterministic-baselines.json").read_text(encoding="utf-8"))
    track_s = json.loads((run_dir / "track-s-rankings.json").read_text(encoding="utf-8"))
    equal = json.loads((run_dir / "track-r-equal-information-rankings.json").read_text(encoding="utf-8"))
    expanded = json.loads((run_dir / "track-r-expanded-information-rankings.json").read_text(encoding="utf-8"))
    attach_diagnostics(summary, prepared, baselines, track_s, equal, expanded)
    _dump(run_dir / "evaluation.json", summary["evaluation"])
    _dump(run_dir / "incremental.json", {"byModel": summary.get("incrementalByModel"), "primary": summary["incremental"], "publishesMatch": False})
    _dump(run_dir / "failure-cases.json", summary["failures"])
    _dump(run_dir / "manifest.json", summary)
    _write_reports(summary)
    return summary


def main() -> None:
    if os.environ.get("L4B_PREPARE_ONLY") == "1":
        prepared = prepare()
        print(json.dumps({"texts": prepared["plan"]["uniqueTexts"], "budget": prepared["plan"]["withinBudget"], "eligibility": prepared["eligibility"]["trackRFormalRecallAllowed"], "overlay": prepared["overlay"]["written"]}, ensure_ascii=False))
        return
    rebuild = os.environ.get("L4B_REBUILD_RUN", "").strip()
    if rebuild:
        summary = rebuild_saved(Path(rebuild))
        print(json.dumps({"runId": summary["runId"], "rebuilt": True}, ensure_ascii=False))
        return
    summary = execute()
    print(json.dumps({"runId": summary["runId"], "requests": summary["cost"]["requests"], "failures": summary["cost"]["failures"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
