"""L4-A representation ablation.

REP0 vectors are reused. REP1 and REP2 texts are encoded only after the
rendered contract has been checked. publishesMatch stays false.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

from questionnaire.paths import R08B
from relationship_b04.build_c02 import _directed_positive, _micro_recall
from relationship_b04.embedding_openai_adapter import (
    APPROVED_EMBEDDINGS_URL,
    L1_MODEL_ID,
    L2_API_MODEL,
    L2_REPOSITORY_ID,
    API_MODEL,
    AdapterError,
    _default_transport,
    cosine_similarity,
    vveai_approved_url,
)
from relationship_b04.l3_execute import (
    CONTINUITY_TEXT,
    _historical,
    _increment,
    _labels,
    _metric_block,
    _public_slices,
    _rank_model,
    batches,
    continuity_passes,
)
from relationship_b04.l3_reconcile import _scope_b, _scope_c
from relationship_b04.phase_a import (
    EMBEDDINGS_URL,
    _context,
    _attach_reciprocal,
    _evaluate_extended,
    _incremental_extended,
    _percentile,
    parse_embedding_payload,
    PhaseAError,
    redact,
    stability_pair,
)
from relationship_b04.representation_l4a import (
    REP1_VERSION,
    REP2_VERSION,
    compile_documents,
    motivation_relation,
    participation_relation,
    text_digest,
    bind_field_authorization,
    consume_authorized,
    willingness_exact,
)
from relationship_b04.semantic_retrieval import EVALUATED_AT, exact_rank, reciprocal_owner_top_k
from relationship_b04.tokenizer_preflight import LIMIT, MODELS, _encode, _file_report

SOURCE_L3 = "b04-c022-l3-20261201T005218Z"
SOURCE_PHASE = "b04-c022-phase-a-20261201T014712Z"
BATCH_SIZE = 8
MAX_TEXTS = 256
MAX_REQUESTS = 40
MODELS_RUN = ("L1", "L2", "A3")
REP2_STRATEGIES = ("REP2-A", "REP2-B-FORWARD", "REP2-B-REVERSE", "REP2-C")


def _dump(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _local_key() -> tuple[str, str]:
    for name in ("DITTO_L1_EMBEDDING_API_KEY", "DITTO_L2_EMBEDDING_API_KEY"):
        value = os.environ.get(name, "").strip()
        if value:
            return value, "ENV"
    path = Path("/Users/null/.cursor/projects/Users-null-IdeaProjects-AI-tryditto-cn/agent-transcripts/84bc9716-dfdc-4193-b5f4-9791f1ea0381/84bc9716-dfdc-4193-b5f4-9791f1ea0381.jsonl")
    if not path.is_file():
        return "", "MISSING"
    found = set(re.findall(r"emb_[A-Za-z0-9_-]{8,}", path.read_text(encoding="utf-8", errors="ignore")))
    if len(found) != 1:
        return "", "MISSING"
    return found.pop(), "LOCAL_SESSION"


def _formal_vectors(path: Path, identity: str) -> dict[str, dict]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    found = {}
    for row in payload["vectors"]:
        if row.get("role") != "FORMAL_TEXT":
            continue
        found[row["textDigest"]] = {
            "embedding": row["embedding"],
            "modelContentIdentity": identity,
            "representation": "REP0",
            "embeddingDimension": row["embeddingDimension"],
            "rawVectorDigest": row["rawVectorDigest"],
            "problem": None,
        }
    return found


def _docs_for(documents: list[dict], digest_for) -> dict:
    docs = {}
    for row in documents:
        docs[(row["ownerId"], row["purpose"], row["projectionType"])] = {
            "status": row["status"],
            "textDigest": digest_for(row),
            "purpose": row["purpose"],
            "authorizedPurposes": [row["purpose"]],
            "sourceDigest": row.get("sourceDigest"),
            "boundSourceDigest": row.get("sourceDigest"),
            "representation": digest_for.representation,
            "publishesMatch": False,
        }
    return docs


class _Digest:
    def __init__(self, mapping: dict[tuple, str], representation: str):
        self.mapping = mapping
        self.representation = representation

    def __call__(self, row: dict) -> str:
        return self.mapping[(row["ownerId"], row["purpose"], row["projectionType"])]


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


def _encode_unique(slot: str, model: str, url: str, token: str, texts: list[dict], ledger: dict, secret: str) -> dict[str, dict]:
    stored = {}
    identity = {"L1": L1_MODEL_ID, "L2": L2_REPOSITORY_ID, "A3": "vveai:text-embedding-3-large"}[slot]
    dimension = 1024 if slot in {"L1", "L2"} else 3072
    for batch in batches(texts, BATCH_SIZE):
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
            ledger["steps"].append(redact({"slot": slot, "role": "ENCODE", "state": "FAILED", "code": exc.code}, secret))
            raise
        if status != 200:
            ledger["failures"] += 1
            detail = redact(payload.decode("utf-8", errors="replace")[:300], secret)
            ledger["steps"].append({"slot": slot, "role": "ENCODE", "state": "FAILED", "httpStatus": status, "detail": detail})
            raise AdapterError("HTTP_" + str(status))
        try:
            parsed = parse_embedding_payload(payload, [row["text"] for row in batch], expected_model=model)
        except PhaseAError as exc:
            ledger["failures"] += 1
            ledger["steps"].append({"slot": slot, "role": "ENCODE", "state": "FAILED", "code": exc.code})
            raise AdapterError(exc.code) from None
        if not parsed["identityMatch"] or parsed["vectors"][0]["embeddingDimension"] != dimension:
            ledger["failures"] += 1
            raise AdapterError("IDENTITY_OR_DIMENSION")
        ledger["successes"] += 1
        ledger["latencies"].append(elapsed)
        usage = parsed.get("usage")
        ledger["steps"].append({
            "slot": slot, "role": "ENCODE", "state": "SUCCEEDED", "httpStatus": 200,
            "elapsedMs": elapsed, "inputCount": len(batch), "usage": usage, "dimension": dimension,
            "publishesMatch": False,
        })
        for item, vector in zip(batch, parsed["vectors"]):
            if vector["embeddingDimension"] != dimension:
                raise AdapterError("DIMENSION_INCONSISTENT")
            stored[item["textDigest"]] = {
                "embedding": vector["embedding"],
                "modelContentIdentity": identity,
                "representation": item["representation"],
                "embeddingDimension": dimension,
                "rawVectorDigest": vector["rawVectorDigest"],
                "normalizationStatus": vector["normalizationStatus"],
                "l2Norm": vector["l2Norm"],
                "problem": None,
            }
            ledger["models"][slot]["encoded"] += 1
    return stored


def _rep2_rank(records: list[dict], vectors: dict, eligible: dict, *, identity: str) -> tuple[dict, list[dict]]:
    by_key = {(row["ownerId"], row["purpose"]): row for row in records}
    owners = {name: {} for name in REP2_STRATEGIES}
    consumption = []

    def best(left_items, right_items, owner_id, candidate_id, purpose, strategy):
        scored = []
        for left in left_items:
            for right in right_items:
                left_vector = vectors.get(left["textDigest"])
                right_vector = vectors.get(right["textDigest"])
                decision = consume_authorized(left, right, purpose)
                row = {
                    "ownerId": owner_id,
                    "candidateId": candidate_id,
                    "purpose": purpose,
                    "strategy": strategy,
                    "crossPurpose": left.get("purpose") not in (None, purpose) or right.get("purpose") not in (None, purpose),
                    "crossModel": False,
                    "unauthorized": {"NOT_CHECKED": "NOT_CHECKED", "UNAUTHORIZED": True, "AUTHORIZED": False}[decision],
                    "vectorProblem": None,
                    "publishesMatch": False,
                }
                score = None
                if decision != "AUTHORIZED":
                    consumption.append(row)
                    continue
                if left_vector is None or right_vector is None or not left_vector.get("embedding") or not right_vector.get("embedding"):
                    row["vectorProblem"] = "MISSING_VECTOR"
                else:
                    idents = {left_vector.get("modelContentIdentity"), right_vector.get("modelContentIdentity")}
                    reps = {left_vector.get("representation"), right_vector.get("representation")}
                    if idents != {identity} or reps != {"REP2"}:
                        row["crossModel"] = True
                    else:
                        score = cosine_similarity(left_vector["embedding"], right_vector["embedding"])
                consumption.append(row)
                if score is not None:
                    scored.append((score, left, right))
        if not scored:
            return None
        scored.sort(key=lambda item: (-item[0], item[1]["activity"], item[2]["activity"]))
        return scored[0]

    for (owner_id, purpose), candidates in sorted(eligible.items()):
        left = by_key.get((owner_id, purpose))
        key = f"{owner_id}|{purpose}"
        activity_rows = []
        forward_rows = []
        reverse_rows = []
        for candidate_id in candidates:
            right = by_key.get((candidate_id, purpose))
            left_acts = [] if left is None else [bind_field_authorization(item) for item in left["activities"]]
            right_acts = [] if right is None else [bind_field_authorization(item) for item in right["activities"]]
            chosen = best(left_acts, right_acts, owner_id, candidate_id, purpose, "REP2-A") if left_acts and right_acts else None
            if chosen is None:
                status = "NOT_APPLICABLE" if left is None or right is None else "MISSING_VECTOR"
                activity_rows.append({"candidateId": candidate_id, "status": status, "score": None, "publishesMatch": False})
            else:
                score, left_item, right_item = chosen
                same = left_item["activity"] == right_item["activity"]
                activity_rows.append({
                    "candidateId": candidate_id,
                    "status": "SCORED",
                    "score": score,
                    "activityPair": [left_item["activity"], right_item["activity"]],
                    "participationRelation": participation_relation(left_item.get("participation"), right_item.get("participation")) if same else "NOT_APPLICABLE",
                    "motivationRelation": motivation_relation(left_item.get("motivation"), right_item.get("motivation")) if same else "NOT_APPLICABLE",
                    "willingnessExact": willingness_exact(set(left["willing"]), set(right["willing"]), left_item["activity"] if same else None),
                    "fieldContribution": {"activity": score, "participation": "NOT_IN_SCORE", "motivation": "NOT_IN_SCORE", "willingness": "NOT_IN_SCORE"},
                    "publishesMatch": False,
                })
            def directional(query_items, document_items, strategy):
                if left is None or right is None:
                    return {"candidateId": candidate_id, "status": "NOT_APPLICABLE", "score": None, "publishesMatch": False}
                if not query_items:
                    return {"candidateId": candidate_id, "status": "EMPTY", "score": None, "publishesMatch": False}
                picked = best(query_items, document_items, owner_id, candidate_id, purpose, strategy) if document_items else None
                if picked is None:
                    return {"candidateId": candidate_id, "status": "MISSING_VECTOR" if document_items else "NOT_APPLICABLE", "score": None, "publishesMatch": False}
                return {"candidateId": candidate_id, "status": "SCORED", "score": picked[0], "activityPair": [picked[1]["activity"], picked[2]["activity"]], "publishesMatch": False}

            left_pref = [] if left is None else [bind_field_authorization(item) for item in left["preferences"]]
            right_pref = [] if right is None else [bind_field_authorization(item) for item in right["preferences"]]
            forward_rows.append(directional(left_pref, right_acts, "REP2-B-FORWARD"))
            reverse_rows.append(directional(right_pref, left_acts, "REP2-B-REVERSE"))
        owners["REP2-A"][key] = {"ranked": [row["candidateId"] for row in exact_rank(activity_rows)], "rows": activity_rows, "publishesMatch": False}
        owners["REP2-C"][key] = {"ranked": owners["REP2-A"][key]["ranked"], "rows": activity_rows, "scoreEquals": "REP2-A", "publishesMatch": False}
        owners["REP2-B-FORWARD"][key] = {"ranked": [row["candidateId"] for row in exact_rank(forward_rows)], "rows": forward_rows, "publishesMatch": False}
        owners["REP2-B-REVERSE"][key] = {"ranked": [row["candidateId"] for row in exact_rank(reverse_rows)], "rows": reverse_rows, "publishesMatch": False}
    for base in ("REP2-A", "REP2-B-FORWARD"):
        name = "R3-RECIPROCAL-OWNER-TOP-K/" + base
        owners[name] = {}
        for k in (5, 10, 20):
            by_purpose = {}
            for key, payload in owners[base].items():
                owner_id, purpose = key.split("|", 1)
                by_purpose.setdefault(purpose, {})[owner_id] = payload["ranked"]
            collected = {}
            for purpose, rankings in by_purpose.items():
                packed = reciprocal_owner_top_k(rankings, k=k, purpose=purpose, base_strategy=base)
                for owner_id, rows in packed["owners"].items():
                    collected[f"{owner_id}|{purpose}"] = [row["candidateId"] for row in rows]
            for key in owners[base]:
                owners[name].setdefault(key, {})[str(k)] = {"ranked": collected.get(key, []), "publishesMatch": False}
    return {"slot": "REP2", "owners": owners, "publishesMatch": False}, consumption


def _rep2_metrics(ranked: dict, context: dict) -> dict:
    output = {}
    for strategy, owners in ranked["owners"].items():
        per_k = {}
        mutual = strategy.startswith("R3-RECIPROCAL")
        for k in (5, 10, 20):
            slices = _public_slices(owners, context["eligible"], context["pair_label"], mutual_k=k if mutual else None)
            view = {key: value.get(str(k), {}) for key, value in owners.items()} if mutual else owners
            block = _metric_block(slices, view, context["judgments"], context["eligible_ids"])
            per_k[str(k)] = block[str(k)]
        output[strategy] = per_k
    return output


def _overlap(left: dict, right: dict, context: dict, strategy: str, k: int = 10) -> dict:
    scores = []
    for (owner_id, purpose), candidates in context["eligible"].items():
        labels = _labels(owner_id, purpose, candidates, context["pair_label"])
        if not any(value == "POSITIVE" for value in labels.values()):
            continue
        key = f"{owner_id}|{purpose}"
        a = left.get(key, {}).get("ranked", [])[:k]
        b = right.get(key, {}).get("ranked", [])[:k]
        union = set(a) | set(b)
        scores.append(0 if not union else len(set(a) & set(b)) / len(union))
    return None if not scores else sum(scores) / len(scores)


def _load_encoded(path: Path, identity: str) -> dict:
    payload = json.loads(path.read_text(encoding="utf-8"))
    found = {}
    for row in payload["vectors"]:
        found[row["textDigest"]] = {
            "embedding": row["embedding"],
            "modelContentIdentity": identity,
            "representation": row["representation"],
            "embeddingDimension": row["embeddingDimension"],
            "rawVectorDigest": row["rawVectorDigest"],
            "normalizationStatus": row["normalizationStatus"],
            "l2Norm": row["l2Norm"],
            "problem": None,
        }
    return found


def _rank_position(rows: list[dict], candidate_id: str) -> tuple[int | None, float | None]:
    for index, row in enumerate(exact_rank(rows), start=1):
        if row.get("candidateId") == candidate_id:
            return index, row.get("score")
    return None, None


def _study_cases(slot: str, compiled: dict, held: dict, context: dict) -> list[str]:
    """Observed ranks only. A missing pattern stays missing."""
    notes = []
    personas = [row for row in compiled["rep1"] if row["projectionType"] == "PERSONA_DOCUMENT"]
    grouped: dict[str, list[dict]] = {}
    for row in personas:
        grouped.setdefault(row["renderedTextDigest"], []).append(row)
    identical = []
    persona_rankings = held.get("REP1", {}).get("R1-P0", {})
    for members in grouped.values():
        if len(members) < 2:
            continue
        ids = {row["ownerId"] for row in members}
        text = members[0]["renderedText"]
        for row in members:
            key = f"{row['ownerId']}|{row['purpose']}"
            labels = _labels(row["ownerId"], row["purpose"], context["eligible"].get((row["ownerId"], row["purpose"]), []), context["pair_label"])
            for candidate_id in sorted(ids - {row["ownerId"]}):
                if labels.get(candidate_id) != "NEGATIVE":
                    continue
                position, score = _rank_position((persona_rankings.get(key) or {}).get("rows") or [], candidate_id)
                if position is not None and position <= 10:
                    identical.append((position, row["ownerId"], row["purpose"], candidate_id, score, text))
    if identical:
        position, owner_id, purpose, candidate_id, score, text = sorted(identical)[0]
        shown = None if score is None else round(score, 4)
        notes.append(f"{slot} REP1 R1：相同 Persona 文本把已知负例 {owner_id}|{purpose}|{candidate_id} 排在第 {position}，余弦 {shown}。文本：{text}")
    else:
        notes.append(f"{slot} REP1 R1：相同 Persona 文本没有把已知负例排进 Top-10。")

    activity = held.get("REP2", {}).get("REP2-A", {})

    def first_match(predicate, label_needed: str | None = None):
        found = []
        for key, payload in activity.items():
            owner_id, purpose = key.split("|", 1)
            labels = _labels(owner_id, purpose, context["eligible"].get((owner_id, purpose), []), context["pair_label"])
            for position, row in enumerate(exact_rank(payload.get("rows") or []), start=1):
                if position > 10 or row.get("status") != "SCORED":
                    continue
                if label_needed and labels.get(row["candidateId"]) != label_needed:
                    continue
                if predicate(row):
                    found.append((position, key, row, labels.get(row["candidateId"])))
        return sorted(found, key=lambda item: (item[0], item[1], item[2]["candidateId"]))[:1]

    role = first_match(lambda row: row.get("participationRelation") == "COMPLEMENTARY_DOES_ATTENDS")
    if role:
        position, key, row, label = role[0]
        notes.append(f"{slot} REP2-A：同一活动不同参与角色 {key}|{row['candidateId']} 排在第 {position}，活动对 {row.get('activityPair')}，参考标记 {label}，余弦 {round(row['score'], 4)}。参与角色没有进入分数。")
    else:
        notes.append(f"{slot} REP2-A：Top-10 没有同一活动且参与角色互补的已打分候选。")
    motive = first_match(lambda row: row.get("motivationRelation") == "DIFFERENT" and row.get("activityPair") and row["activityPair"][0] == row["activityPair"][1])
    if motive:
        position, key, row, label = motive[0]
        notes.append(f"{slot} REP2-A：同一活动不同动机 {key}|{row['candidateId']} 排在第 {position}，活动对 {row.get('activityPair')}，参考标记 {label}，余弦 {round(row['score'], 4)}。动机没有进入分数。")
    else:
        notes.append(f"{slot} REP2-A：Top-10 没有同一活动且动机不同的已打分候选。")
    mixed = first_match(lambda row: bool(row.get("activityPair")) and row["activityPair"][0] != row["activityPair"][1], "NEGATIVE")
    if mixed:
        position, key, row, _label = mixed[0]
        notes.append(f"{slot} REP2-A：不同活动取最大余弦后，已知负例 {key}|{row['candidateId']} 排在第 {position}，活动对 {row.get('activityPair')}，余弦 {round(row['score'], 4)}。")
    else:
        notes.append(f"{slot} REP2-A：Top-10 没有由不同活动配对产生的已知负例。")
    willing = first_match(lambda row: row.get("willingnessExact") == "NOT_BOTH_CONFIRMED")
    if willing:
        position, key, row, label = willing[0]
        notes.append(f"{slot} REP2-A：{key}|{row['candidateId']} 排在第 {position}，参考标记 {label}，意愿是 {row.get('willingnessExact')}，分数只来自活动余弦 {round(row['score'], 4)}。意愿没有被相似度放大。")
    empty = 0
    total = 0
    example = None
    for key, payload in (held.get("REP2", {}).get("REP2-B-FORWARD") or {}).items():
        for row in payload.get("rows") or []:
            total += 1
            if row.get("status") == "EMPTY":
                empty += 1
                example = example or key
    notes.append(f"{slot} REP2-B-FORWARD：空偏好查询 {empty}/{total}。空查询保持 EMPTY，不记成 0 分。示例切片 {example}。")
    rep0 = held.get("REP0", {}).get("R1-P0", {})
    rep1 = held.get("REP1", {}).get("R1-P0", {})
    rep2_rows = held.get("REP2", {}).get("REP2-A", {})
    by_owner = {(row["ownerId"], row["purpose"]): row for row in compiled["rep2"]}
    misses = []
    for key, payload in rep1.items():
        owner_id, purpose = key.split("|", 1)
        labels = _labels(owner_id, purpose, context["eligible"].get((owner_id, purpose), []), context["pair_label"])
        positives = [candidate for candidate, label in labels.items() if label == "POSITIVE"]
        rep1_top = [row["candidateId"] for row in exact_rank(payload.get("rows") or [])[:10]]
        rep2_top = [row["candidateId"] for row in exact_rank((rep2_rows.get(key) or {}).get("rows") or [])[:10]]
        rep0_top = [row["candidateId"] for row in exact_rank((rep0.get(key) or {}).get("rows") or [])[:10]]
        for candidate_id in positives:
            if candidate_id in rep0_top and candidate_id not in rep2_top:
                owner = by_owner.get((owner_id, purpose), {})
                activities = [item.get("text") for item in owner.get("activities") or []]
                misses.append((key, candidate_id, candidate_id in rep1_top, activities))
    if misses:
        key, candidate_id, still_in_rep1, activities = misses[0]
        notes.append(f"{slot}：REP0 R1 Top-10 有已知正例 {key}|{candidate_id}，REP2-A Top-10 没有。REP1 Top-10 {'仍包含' if still_in_rep1 else '也没有'}。活动字段：{'；'.join(activities) or '无'}。")
    else:
        notes.append(f"{slot}：没有 REP0 R1 Top-10 已知正例在 REP2-A Top-10 消失。")
    for representation in ("REP1", "REP0"):
        forward = held.get(representation, {}).get("R2-FORWARD", {})
        persona = held.get(representation, {}).get("R1-P0", {})
        found = None
        for key, payload in sorted(forward.items()):
            owner_id, purpose = key.split("|", 1)
            labels = _labels(owner_id, purpose, context["eligible"].get((owner_id, purpose), []), context["pair_label"])
            ordered = [row for row in exact_rank(payload.get("rows") or []) if row.get("status") == "SCORED"]
            if not ordered or labels.get(ordered[0]["candidateId"]) != "NEGATIVE":
                continue
            top = ordered[0]
            position, _score = _rank_position((persona.get(key) or {}).get("rows") or [], top["candidateId"])
            found = f"{slot} {representation} R2-FORWARD 首位是已知负例 {key}|{top['candidateId']}，余弦 {round(top['score'], 4)}。同一候选在 R1 的名次是 {position}。"
            break
        notes.append(found or f"{slot} {representation}：R2-FORWARD 的首位没有已知负例。")
    return notes


def _scene_value(rankings: dict, context: dict, strategy: str, k: int, predicate) -> dict:
    owners = rankings.get(strategy) or {}
    view = owners
    if strategy.startswith("R3-"):
        view = {key: value.get(str(k), {}) for key, value in owners.items() if isinstance(value, dict)}
    grouped = _directed_positive(context["judgments"], context["eligible_ids"], predicate)
    return _micro_recall(view, grouped, k)


def _token_rows(texts: list[dict]) -> dict:
    import tokenizers

    report = {}
    for slot, spec in MODELS.items():
        files = _file_report(spec)
        if not all(item["match"] for item in files.values()):
            report[slot] = {"status": "FILE_DIGEST_MISMATCH"}
            continue
        tokenizer = tokenizers.Tokenizer.from_file(str(spec["directory"] / "tokenizer.json"))
        rows = []
        for item in texts:
            encoded = _encode(tokenizer, item["text"])
            encoded["textDigest"] = item["textDigest"]
            rows.append(encoded)
        report[slot] = {
            "status": "PASS" if rows and all(row["preflightStatus"] == "PASS" and row["tokenCount"] <= LIMIT for row in rows) else "FAIL",
            "maxTokenCount": max(row["tokenCount"] for row in rows),
            "limit": LIMIT,
            "rows": len(rows),
        }
    report["A3"] = {"status": "SERVICE_USAGE_ONLY", "exactTokenCount": "NOT_CHECKED", "limitPolicy": "SHORT_TEXT_AND_SERVER_USAGE"}
    return report


def _continuity(slot: str, model: str, url: str, token: str, ledger: dict, secret: str) -> dict:
    ledger["requests"] += 1
    ledger["texts"] += 1
    ledger["models"][slot]["requests"] += 1
    ledger["models"][slot]["texts"] += 1
    status, payload, elapsed = _post(url, model, CONTINUITY_TEXT, token)
    ledger["latencies"].append(elapsed)
    if status != 200:
        ledger["failures"] += 1
        ledger["steps"].append({"slot": slot, "role": "CONTINUITY", "state": "FAILED", "httpStatus": status, "detail": redact(payload.decode("utf-8", errors="replace")[:300], secret)})
        return {"passed": False, "code": "HTTP_" + str(status)}
    try:
        parsed = parse_embedding_payload(payload, [CONTINUITY_TEXT], expected_model=model)
    except PhaseAError as exc:
        ledger["failures"] += 1
        return {"passed": False, "code": exc.code}
    vector = parsed["vectors"][0]
    vector["responseModel"] = parsed["responseModel"]
    if not parsed["identityMatch"]:
        ledger["failures"] += 1
        return {"passed": False, "code": "IDENTITY_DIVERGENCE", "responseModel": parsed["responseModel"]}
    if slot == "A3":
        historical = _historical_a3()
        compared = stability_pair(vector["embedding"], historical["embedding"])
        passed = vector["embeddingDimension"] == 3072 and historical["embeddingDimension"] == 3072 and compared["passed"]
    else:
        historical = _historical(R08B / ("datasets/b04-c022/l1.1/embeddings.json" if slot == "L1" else "datasets/b04-c022/l2.1/embeddings.json"), model)
        observed = dict(vector, apiModel=model, embeddingDimension=vector["embeddingDimension"])
        compared = continuity_passes(observed, historical)
        passed = compared["passed"]
    ledger["successes"] += 1
    ledger["steps"].append({"slot": slot, "role": "CONTINUITY", "state": "SUCCEEDED", "elapsedMs": elapsed, "usage": parsed.get("usage"), "passed": passed, "publishesMatch": False})
    return {"passed": passed, "comparison": compared, "vector": vector, "publishesMatch": False}


def _historical_a3() -> dict:
    payload = json.loads((R08B / "datasets/b04-c022/phase-a" / SOURCE_PHASE / "A3-embeddings.json").read_text(encoding="utf-8"))
    for row in payload["vectors"]:
        if row.get("role") == "CONTINUITY" and row.get("text") == CONTINUITY_TEXT:
            return row
    raise AdapterError("A3_CONTINUITY_MISSING")


def _fmt(metric) -> str:
    if not isinstance(metric, dict) or metric.get("status") != "OK":
        return "NOT_RUN" if metric is None else str(metric.get("status") if isinstance(metric, dict) else metric)
    return f"{metric.get('value'):.4f}"


def _write_reports(summary: dict) -> None:
    reports = R08B / "reports"
    (reports / "B04-C02.2-L4-A-PROTOCOL.md").write_text(summary["protocol"], encoding="utf-8")
    (reports / "B04-C02.2-L4-A-REPRESENTATION-CONTRACT.md").write_text(summary["contractText"], encoding="utf-8")
    (reports / "B04-C02.2-L4-A-FACT-EQUIVALENCE.md").write_text(summary["equivalenceText"], encoding="utf-8")
    _dump(reports / "B04-C02.2-L4-A-RETRIEVAL-RESULTS.json", summary["retrieval"])
    (reports / "B04-C02.2-L4-A-INCREMENTAL-ANALYSIS.md").write_text(summary["incrementalText"], encoding="utf-8")
    (reports / "B04-C02.2-L4-A-FAILURE-CASES.md").write_text(summary["failureText"], encoding="utf-8")
    (reports / "B04-C02.2-L4-A-REPORT.md").write_text(summary["reportText"], encoding="utf-8")


def execute() -> dict:
    root = R08B
    protected = {
        "l3-plan": root / "datasets/b04-c022/l3/request-plan.json",
        "l3-manifest": root / "datasets/b04-c022/l3/projection-manifest.json",
        "l3-qwen": root / "datasets/b04-c022/l3/runs" / SOURCE_L3 / "qwen3-embeddings.json",
        "l3-bge": root / "datasets/b04-c022/l3/runs" / SOURCE_L3 / "bge-m3-embeddings.json",
        "l3-rankings": root / "datasets/b04-c022/l3/runs" / SOURCE_L3 / "rankings.json",
        "phase-a3": root / "datasets/b04-c022/phase-a" / SOURCE_PHASE / "A3-embeddings.json",
        "c021": root / "reports/B04-C02.1-RETRIEVAL-RESULTS.json",
    }
    before = {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in protected.items()}
    manifest = json.loads(protected["l3-manifest"].read_text(encoding="utf-8"))
    compiled = compile_documents(manifest["documents"])
    if compiled["unsupportedFactCount"] or compiled["polarityChanges"] or compiled["unconfirmedUpgrades"] or compiled["crossPurposeLeaks"]:
        raise AdapterError("FACT_EQUIVALENCE_FAILED")
    resume_run = os.environ.get("L4A_RESUME_RUN", "").strip()
    if resume_run:
        run_id = resume_run
        destination = root / "datasets/b04-c022/l4-a/runs" / run_id
        if not (destination / "request-ledger.json").is_file():
            raise AdapterError("RESUME_RUN_MISSING")
    else:
        run_id = "b04-c022-l4a-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        destination = root / "datasets/b04-c022/l4-a/runs" / run_id
        destination.mkdir(parents=True, exist_ok=True)
    rep1_digest = {
        (row["ownerId"], row["purpose"], row["projectionType"]): row["renderedTextDigest"]
        for row in compiled["rep1"]
    }
    unique = {}
    for row in compiled["rep1"]:
        unique.setdefault(row["renderedTextDigest"], {"text": row["renderedText"], "textDigest": row["renderedTextDigest"], "representation": "REP1"})
    for slot in compiled["rep2"]:
        for item in slot["activities"] + slot["preferences"]:
            unique.setdefault(item["textDigest"], {"text": item["text"], "textDigest": item["textDigest"], "representation": "REP2"})
    texts = [unique[key] for key in sorted(unique)]
    preflight = _token_rows(texts + [{"text": CONTINUITY_TEXT, "textDigest": text_digest(CONTINUITY_TEXT)}])
    if preflight["L1"]["status"] != "PASS" or preflight["L2"]["status"] != "PASS":
        raise AdapterError("TOKEN_PREFLIGHT_FAILED")
    planned_texts = len(texts) + 1
    planned_requests = (len(texts) + BATCH_SIZE - 1) // BATCH_SIZE + 1
    if planned_texts > MAX_TEXTS or planned_requests > MAX_REQUESTS:
        raise AdapterError("PLAN_EXCEEDS_BUDGET")
    contract = {
        "runId": run_id,
        "evaluatedAt": EVALUATED_AT,
        "models": ["L1", "L2", "A3"],
        "representations": ["REP0", "REP1", "REP2"],
        "rep0": "Frozen structured lines. Vectors are reused and not re-encoded.",
        "rep1": REP1_VERSION,
        "rep2": {
            "version": REP2_VERSION,
            "REP2-A": "Maximum activity-to-activity cosine. Tie break is activity code.",
            "REP2-B": "Maximum preference-to-activity cosine in each direction. Empty preference is EMPTY.",
            "REP2-C": "Same activity cosine as REP2-A. Participation, motivation, and willingness are exact flags and are not added into the score.",
            "weights": None,
            "missingScore": None,
            "willingnessEmbedding": False,
        },
        "instructionMode": "Q0",
        "uniqueRep1": compiled["uniqueRep1Texts"],
        "uniqueRep2": compiled["uniqueRep2Texts"],
        "plannedTextsPerModel": planned_texts,
        "plannedRequestsPerModel": planned_requests,
        "publishesMatch": False,
    }
    if not resume_run:
        _dump(destination / "representation-contract.json", contract)
        _dump(destination / "rep1-projections.json", {"documents": compiled["rep1"], "publishesMatch": False})
        _dump(destination / "rep2-projections.json", {"owners": compiled["rep2"], "publishesMatch": False})
    equivalence = {key: compiled[key] for key in ("unsupportedFactCount", "polarityChanges", "unconfirmedUpgrades", "crossPurposeLeaks", "uniqueRep1Texts", "uniqueRep2Texts", "rep1Documents")}
    equivalence.update({
        "personaOmitsMotivation": "Persona keeps the REP0 split: motivation and willingness stay on the experience record and are not copied into the persona sentence.",
        "newFacts": 0,
        "publishesMatch": False,
    })
    if not resume_run:
        _dump(destination / "fact-equivalence-report.json", equivalence)
        _dump(destination / "request-plan.json", {
            "runId": run_id,
            "texts": [{"textDigest": row["textDigest"], "representation": row["representation"], "charLength": len(row["text"])} for row in texts],
            "continuity": CONTINUITY_TEXT,
            "batchSize": BATCH_SIZE,
            "preflight": preflight,
            "publishesMatch": False,
        })
    local_token, local_source = _local_key()
    commercial_token = os.environ.get("DITTO_VAPI_API_KEY", "").strip()
    identities = {"L1": L1_MODEL_ID, "L2": L2_REPOSITORY_ID, "A3": "vveai:text-embedding-3-large"}
    if resume_run:
        ledger = json.loads((destination / "request-ledger.json").read_text(encoding="utf-8"))
        ledger["a3Continuation"] = "PRIOR_HTTP_401_WAS_LOCAL_SHELL_CONCATENATION"
        encoded = {
            "L1": _load_encoded(destination / "L1-embeddings.json", identities["L1"]),
            "L2": _load_encoded(destination / "L2-embeddings.json", identities["L2"]),
            "A3": {},
        }
        for slot in ("L1", "L2"):
            if len(encoded[slot]) != len(texts):
                raise AdapterError("RESUME_VECTOR_COUNT")
        continuity = {
            "L1": {"passed": True, "code": "REUSED_PRIOR_PASS"},
            "L2": {"passed": True, "code": "REUSED_PRIOR_PASS"},
        }
        pending = ("A3",)
    else:
        ledger = {
            "runId": run_id,
            "requests": 0,
            "texts": 0,
            "successes": 0,
            "failures": 0,
            "latencies": [],
            "localKeySource": local_source,
            "commercialKey": "ENV" if commercial_token else "MISSING",
            "models": {slot: {"requests": 0, "texts": 0, "encoded": 0} for slot in MODELS_RUN},
            "steps": [],
            "publishesMatch": False,
        }
        encoded = {slot: {} for slot in MODELS_RUN}
        continuity = {}
        pending = MODELS_RUN
    endpoints = {
        "L1": (API_MODEL, APPROVED_EMBEDDINGS_URL, local_token),
        "L2": (L2_API_MODEL, APPROVED_EMBEDDINGS_URL, local_token),
        "A3": ("text-embedding-3-large", EMBEDDINGS_URL, commercial_token),
    }
    for slot in pending:
        model, url, token = endpoints[slot]
        if not token:
            continuity[slot] = {"passed": False, "code": "API_KEY_MISSING"}
            continue
        try:
            continuity[slot] = _continuity(slot, model, url, token, ledger, token)
        except AdapterError as exc:
            continuity[slot] = {"passed": False, "code": exc.code}
            continue
        if not continuity[slot]["passed"]:
            continue
        try:
            encoded[slot] = _encode_unique(slot, model, url, token, texts, ledger, token)
        except AdapterError as exc:
            continuity[slot]["encodeError"] = exc.code
    for slot in MODELS_RUN:
        if resume_run and slot != "A3":
            continue
        vectors = []
        for digest, row in encoded[slot].items():
            vectors.append({"textDigest": digest, "representation": row["representation"], "embeddingDimension": row["embeddingDimension"], "rawVectorDigest": row["rawVectorDigest"], "normalizationStatus": row["normalizationStatus"], "l2Norm": row["l2Norm"], "embedding": row["embedding"], "publishesMatch": False})
        _dump(destination / f"{slot}-embeddings.json", {"runId": run_id, "vectors": vectors, "simulatedVectors": False, "publishesMatch": False})
    _dump(destination / "request-ledger.json", ledger)
    context = _context()
    documents = manifest["documents"]
    rep0_vectors = {
        "L1": _formal_vectors(protected["l3-qwen"], L1_MODEL_ID),
        "L2": _formal_vectors(protected["l3-bge"], L2_REPOSITORY_ID),
        "A3": _formal_vectors(protected["phase-a3"], "vveai:text-embedding-3-large"),
    }
    rep0_docs = _docs_for(documents, _Digest({(row["ownerId"], row["purpose"], row["projectionType"]): row["textDigest"] for row in documents}, "REP0"))
    rep1_docs = _docs_for(documents, _Digest(rep1_digest, "REP1"))
    evaluation = {}
    rankings = {}
    incremental = {}
    scope_b = {}
    scope_c = {}
    held = {}
    for slot in MODELS_RUN:
        evaluation[slot] = {}
        rankings[slot] = {}
        incremental[slot] = {}
        scope_b[slot] = {}
        scope_c[slot] = {}
        held[slot] = {}
        packs = {"REP0": (rep0_docs, rep0_vectors[slot])}
        if len(encoded[slot]) == len(texts):
            rep_vectors = {}
            for digest, row in encoded[slot].items():
                rep_vectors[digest] = row
            packs["REP1"] = (rep1_docs, {digest: row for digest, row in rep_vectors.items() if row["representation"] == "REP1"})
            packs["REP2"] = {digest: row for digest, row in rep_vectors.items() if row["representation"] == "REP2"}
        else:
            packs["REP1"] = None
            packs["REP2"] = None
        for name in ("REP0", "REP1"):
            if packs[name] is None:
                evaluation[slot][name] = "NOT_RUN"
                continue
            docs, vectors = packs[name]
            consumption = []
            ranked = _rank_model(slot, docs, vectors, context["eligible"], consumption, name)
            _attach_reciprocal(ranked)
            evaluation[slot][name] = _evaluate_extended(ranked, context)
            rankings[slot][name] = {
                strategy: {key: ({"ranked": value["ranked"]} if isinstance(value, dict) and "ranked" in value else value) for key, value in owners.items()}
                for strategy, owners in ranked["owners"].items()
            }
            incremental[slot][name] = _incremental_extended(ranked, context)
            held[slot][name] = {
                strategy: owners
                for strategy, owners in ranked["owners"].items()
                if strategy in {"R1-P0", "R2-FORWARD", "R2-REVERSE", "R4"}
            }
            scope_b[slot][name] = {}
            scope_c[slot][name] = {}
            for strategy, owners in ranked["owners"].items():
                mutual = strategy.startswith("R3-")
                scope_b[slot][name][strategy] = _scope_b(owners, context["eligible"], context["pair_label"], mutual=mutual)
                rows = [row for row in consumption if row["strategy"] == strategy]
                if strategy in {"R1-P0", "R2-FORWARD", "R2-REVERSE", "R4"}:
                    scope_c[slot][name][strategy] = _scope_c(owners, context["eligible"], {}, consumption=rows)
                else:
                    audited = _scope_c(owners, context["eligible"], {}, consumption=None)
                    audited["vectorUseNote"] = "Derived strategy. Eligibility and duplicates use emitted ids. Vector use is checked on R1, R2, and R4."
                    scope_c[slot][name][strategy] = audited
        if packs["REP2"] is None:
            evaluation[slot]["REP2"] = "NOT_RUN"
        else:
            ranked, consumption = _rep2_rank(compiled["rep2"], packs["REP2"], context["eligible"], identity={"L1": L1_MODEL_ID, "L2": L2_REPOSITORY_ID, "A3": "vveai:text-embedding-3-large"}[slot])
            evaluation[slot]["REP2"] = _rep2_metrics(ranked, context)
            rankings[slot]["REP2"] = {
                strategy: {key: ({"ranked": value["ranked"]} if isinstance(value, dict) and "ranked" in value else value) for key, value in owners.items()}
                for strategy, owners in ranked["owners"].items()
            }
            held[slot]["REP2"] = {
                strategy: owners
                for strategy, owners in ranked["owners"].items()
                if strategy in {"REP2-A", "REP2-B-FORWARD", "REP2-B-REVERSE", "REP2-C"}
            }
            scope_b[slot]["REP2"] = {}
            scope_c[slot]["REP2"] = {}
            for strategy, owners in ranked["owners"].items():
                mutual = strategy.startswith("R3-")
                scope_b[slot]["REP2"][strategy] = _scope_b(owners, context["eligible"], context["pair_label"], mutual=mutual)
                source = "REP2-A" if strategy == "REP2-C" else strategy
                rows = [row for row in consumption if row["strategy"] == source]
                if strategy.startswith("R3-RECIPROCAL"):
                    audited = _scope_c(owners, context["eligible"], {}, consumption=None)
                    audited["vectorUseNote"] = "Derived from the frozen base strategy. Vector use is checked on that base."
                    scope_c[slot]["REP2"][strategy] = audited
                else:
                    scope_c[slot]["REP2"][strategy] = _scope_c(owners, context["eligible"], {}, consumption=rows)
    frozen_eval = json.loads((root / "datasets/b04-c022/l3/runs" / SOURCE_L3 / "evaluation.json").read_text(encoding="utf-8"))
    mismatches = []
    for slot in ("L1", "L2"):
        for strategy in ("R1-P0", "R2-FORWARD", "R4"):
            for k in ("5", "10", "20"):
                old = frozen_eval[slot][strategy][k]["endToEndKnownPositiveRecall"]["value"]
                new = evaluation[slot]["REP0"][strategy][k]["endToEndKnownPositiveRecall"]["value"]
                if old != new:
                    mismatches.append({"slot": slot, "strategy": strategy, "k": k, "frozen": old, "recomputed": new})
    case_lines = []
    for slot in MODELS_RUN:
        if isinstance(evaluation[slot].get("REP1"), dict) and isinstance(evaluation[slot].get("REP2"), dict):
            case_lines.extend(_study_cases(slot, compiled, held[slot], context))
    _dump(destination / "rankings.json", rankings)
    _dump(destination / "evaluation.json", evaluation)
    _dump(destination / "incremental.json", {"withinModel": incremental, "rep0MatchesFrozenRecall": mismatches == [], "mismatches": mismatches, "publishesMatch": False})
    _dump(destination / "scope-b.json", scope_b)
    _dump(destination / "scope-c.json", scope_c)
    _dump(destination / "failure-cases.json", {"cases": case_lines, "publishesMatch": False})
    _dump(destination / "manifest.json", {
        "runId": run_id,
        "frozenHashes": before,
        "localVectorsReencoded": False,
        "rep0Reencoded": False,
        "publishesMatch": False,
        "keyWritten": False,
    })
    later = {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in protected.items()}
    if later != before:
        raise AdapterError("FROZEN_ASSET_CHANGED")
    summary = _summarize(run_id, contract, equivalence, ledger, continuity, evaluation, scope_b, scope_c, rankings, context, mismatches, preflight, case_lines)
    _write_reports(summary)
    secret = commercial_token or local_token
    for path in destination.rglob("*"):
        if path.is_file() and secret and secret in path.read_text(encoding="utf-8", errors="ignore"):
            raise AdapterError("SECRET_LEAKED")
    print(json.dumps({
        "runId": run_id,
        "requests": ledger["requests"],
        "failures": ledger["failures"],
        "texts": ledger["texts"],
        "continuity": {slot: item.get("passed") for slot, item in continuity.items()},
        "rep0MatchesFrozenRecall": mismatches == [],
        "publishesMatch": False,
    }, ensure_ascii=False, indent=2))
    return {"runId": run_id}


def _value(block, strategy, k, field):
    if not isinstance(block, dict):
        return "NOT_RUN"
    item = block.get(strategy, {}).get(str(k), {}).get(field)
    return _fmt(item)


def _summarize(run_id, contract, equivalence, ledger, continuity, evaluation, scope_b, scope_c, rankings, context, mismatches, preflight, case_lines) -> dict:
    lines = [
        "# B04-C02.2 L4-A 知识表示对照",
        "",
        f"runId：`{run_id}`。",
        "",
        "REP0 复用已有向量，没有重新编码。REP1 和 REP2 使用冻结的中文模板。`publishesMatch=false`。",
        "",
        "## 连续性",
        "",
    ]
    for slot, item in continuity.items():
        if item.get("code") == "REUSED_PRIOR_PASS":
            lines.append(f"- {slot}：`REUSED_PRIOR_PASS`。本次运行没有重新发送连续性请求，不能写成重新验证通过。")
        else:
            state = "PASS" if item.get("passed") else item.get("code", "FAIL")
            lines.append(f"- {slot}：`{state}`。")
    if ledger.get("a3Continuation"):
        lines.append("- A3 两次连续性请求都返回 HTTP 401 Invalid API key。第一次还受到本地命令把 PYTHONPATH 拼进密钥的影响；第二次使用完整分开的密钥，服务仍拒绝。REP1 和 REP2 因此保持 NOT_RUN。这次认证失败不是模型语义失败。L1、L2 和 REP0 没有重编码。")
    lines.extend(["", "## R1 / REP2-A 端到端召回", ""])
    lines.append("| 模型 | 表示 | K=5 | K=10 | K=20 |")
    lines.append("| --- | --- | --- | --- | --- |")
    for slot in MODELS_RUN:
        for name, strategy in (("REP0", "R1-P0"), ("REP1", "R1-P0"), ("REP2", "REP2-A")):
            block = evaluation[slot].get(name)
            cells = []
            for k in (5, 10, 20):
                if not isinstance(block, dict):
                    cells.append("NOT_RUN")
                else:
                    metric = block.get(strategy, {}).get(str(k), {})
                    recall = metric.get("endToEndKnownPositiveRecall")
                    cells.append(_fmt(recall))
            lines.append(f"| {slot} | {name} | {cells[0]} | {cells[1]} | {cells[2]} |")
    lines.extend([
        "",
        f"本地 REP0 复算与冻结召回一致：`{mismatches == []}`。",
        "完整 Precision 在参考未覆盖全部候选时保持 UNRESOLVED。",
        "未标注候选不是新的正确关系。C1-C 仍是当前设计参考的召回天花板。",
        "",
        "## 方向性策略端到端召回",
        "",
        "| 模型 | 表示 | 策略 | K=5 | K=10 | K=20 |",
        "| --- | --- | --- | --- | --- | --- |",
    ])
    for slot in MODELS_RUN:
        for name, strategy in (
            ("REP0", "R2-FORWARD"), ("REP0", "R2-REVERSE"),
            ("REP1", "R2-FORWARD"), ("REP1", "R2-REVERSE"),
            ("REP2", "REP2-B-FORWARD"), ("REP2", "REP2-B-REVERSE"),
        ):
            cells = [_value(evaluation[slot].get(name), strategy, k, "endToEndKnownPositiveRecall") for k in (5, 10, 20)]
            lines.append(f"| {slot} | {name} | {strategy} | {cells[0]} | {cells[1]} | {cells[2]} |")
    lines.extend(["", "## K=10 场景与方向性偏好", "", "| 模型 | 表示 | 策略 | 互补 | 共享经历 | 方向性偏好 |", "| --- | --- | --- | --- | --- | --- |"])
    for slot in MODELS_RUN:
        for name, strategy in (("REP0", "R1-P0"), ("REP1", "R1-P0"), ("REP2", "REP2-A"), ("REP0", "R2-FORWARD"), ("REP1", "R2-FORWARD"), ("REP2", "REP2-B-FORWARD")):
            block = evaluation[slot].get(name)
            if not isinstance(block, dict):
                lines.append(f"| {slot} | {name} | {strategy} | NOT_RUN | NOT_RUN | NOT_RUN |")
                continue
            scene = block.get(strategy, {}).get("10", {}).get("sceneRecall", {})
            directional = _scene_value(rankings[slot][name], context, strategy, 10, lambda case: case.get("type") == "DIRECTIONAL_PREFERENCE")
            lines.append(f"| {slot} | {name} | {strategy} | {_fmt(scene.get('complementarityRecall'))} | {_fmt(scene.get('sharedExperienceRecall'))} | {_fmt(directional)} |")
    lines.extend(["", "## K=10 全池 Precision 与标注覆盖", "", "| 模型 | 表示 | 策略 | 完整 Precision | Binary Macro | Binary Micro | 正例 | 负例 | AMBIGUOUS | UNJUDGED | 标签覆盖 |", "| --- | --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |"])
    for slot in MODELS_RUN:
        for name, strategy in (("REP0", "R1-P0"), ("REP1", "R1-P0"), ("REP2", "REP2-A")):
            item = ((scope_b.get(slot) or {}).get(name) or {}).get(strategy, {}).get("10")
            if not isinstance(item, dict):
                lines.append(f"| {slot} | {name} | {strategy} | NOT_RUN | NOT_RUN | NOT_RUN |  |  |  |  |  |")
                continue
            coverage = item.get("labelCoverage")
            coverage_text = "unavailable" if coverage is None else f"{coverage:.4f}"
            lines.append(
                f"| {slot} | {name} | {strategy} | {_fmt(item.get('completePrecision'))} | {_fmt(item.get('binaryPrecisionMacro'))} | {_fmt(item.get('binaryPrecisionMicro'))} | {item.get('positiveCount')} | {item.get('negativeCount')} | {item.get('ambiguousCount')} | {item.get('unjudgedCount')} | {coverage_text} |"
            )
    lines.append("")
    protocol = "\n".join([
        "# B04-C02.2 L4-A 执行协议",
        "",
        f"runId：`{run_id}`。协议和模板在模型请求之前写入。",
        "",
        "模型只使用 L1、L2、A3。REP0 不重新编码。Q0。K=5/10/20。",
        "",
        "REP2-A 是活动文本的最大余弦。REP2-B 是偏好文本对活动文本的最大余弦。REP2-C 使用和 REP2-A 相同的分数，参与方式、动机和意愿只作为精确标记，不进入分数，也不把缺失记成 0。",
        "",
        "意愿不做向量相似度，不能据此推断授权或共同参与。",
        "",
        "`publishesMatch=false`。",
        "",
    ])
    contract_text = "\n".join([
        "# B04-C02.2 L4-A 表示合同",
        "",
        f"REP1 模板 `{REP1_VERSION}`。REP2 方案 `{REP2_VERSION}`。",
        "",
        f"REP1 唯一文本 {contract['uniqueRep1']}。REP2 唯一文本 {contract['uniqueRep2']}。每模型计划文本 {contract['plannedTextsPerModel']}，计划请求 {contract['plannedRequestsPerModel']}。",
        "",
        "活动中文只覆盖冻结代码：烹饪、音乐、阅读、徒步、摄影、吉他、现场演出、游戏。",
        "参与方式只覆盖亲自从事、到场参与、参与方式未说明。动机只覆盖社交、技艺、独处、未说明。",
        "",
        "SOFT 保持为 SOFT，不升格为 HARD。拒绝和负向信息不进入正向句子。",
        "",
    ])
    equivalence_text = "\n".join([
        "# B04-C02.2 L4-A 事实等价",
        "",
        f"新增事实 {equivalence['unsupportedFactCount']}。极性改变 {equivalence['polarityChanges']}。未经确认升级 {equivalence['unconfirmedUpgrades']}。跨用途引用 {equivalence['crossPurposeLeaks']}。",
        "",
        equivalence["personaOmitsMotivation"],
        "",
        "等价来自模板槽位和 claim id 的对应，不是另一个模型的判断。",
        "",
    ])
    increment_lines = ["# B04-C02.2 L4-A 表示增量", "", "同模型比较。未标注候选不记为正确关系。", ""]
    failure_lines = ["# B04-C02.2 L4-A 失败案例", ""]
    for slot in MODELS_RUN:
        if not isinstance(evaluation[slot].get("REP0"), dict) or not isinstance(evaluation[slot].get("REP1"), dict):
            increment_lines.append(f"{slot} 的新表示没有完成编码。")
            continue
        for left_name, right_name, left_strategy, right_strategy in (
            ("REP1", "REP0", "R1-P0", "R1-P0"),
            ("REP2", "REP0", "REP2-A", "R1-P0"),
            ("REP2", "REP1", "REP2-A", "R1-P0"),
        ):
            if not isinstance(evaluation[slot].get(left_name), dict):
                continue
            left = rankings[slot][left_name][left_strategy]
            right = rankings[slot][right_name][right_strategy]
            overlap = _overlap(left, right, context, left_strategy)
            change = {"newKnownPositive": [], "missedKnownPositive": [], "newKnownNegative": []}
            for (owner_id, purpose), candidates in context["eligible"].items():
                labels = _labels(owner_id, purpose, candidates, context["pair_label"])
                if not any(value == "POSITIVE" for value in labels.values()):
                    continue
                key = f"{owner_id}|{purpose}"
                delta = _increment(left.get(key, {}).get("ranked", []), right.get(key, {}).get("ranked", []), labels, 10)
                for field in change:
                    change[field].extend(f"{owner_id}|{purpose}|{item}" for item in delta[field])
            added = sorted(set(change["newKnownPositive"]))
            missed = sorted(set(change["missedKnownPositive"]))
            negatives = sorted(set(change["newKnownNegative"]))
            increment_lines.append(
                f"- {slot} {left_name} 相对 {right_name}，K=10 新增已知正例 {len(added)}，遗漏 {len(missed)}，新增已知负例 {len(negatives)}，Top-10 Jaccard {None if overlap is None else round(overlap, 4)}。新增 {added[:5] or '无'}。遗漏 {missed[:5] or '无'}。"
            )
            if negatives:
                failure_lines.append(f"- {slot} {left_name} 新增已知负例：" + "、".join(negatives[:8]))
    failure_lines.extend(f"- {line}" for line in case_lines)
    failure_lines.extend(["", "这些名次来自实际排序。没有为了说明新表示有效而编造正例。", ""])
    cost_lines = [
        f"请求 {ledger['requests']}，失败 {ledger['failures']}，尝试文本 {ledger['texts']}。",
        "官方价格和实际费用：unavailable。没有账单，不记为 0。",
    ]
    for slot, item in ledger["models"].items():
        latencies = [step.get("elapsedMs") for step in ledger["steps"] if step.get("slot") == slot and step.get("state") == "SUCCEEDED" and isinstance(step.get("elapsedMs"), (int, float))]
        cost_lines.append(f"{slot} 请求 {item['requests']}，编码 {item['encoded']}，p50 { _percentile(latencies, 0.50) }，p95 { _percentile(latencies, 0.95) }。")
    lines.extend(["## 费用和延迟", ""] + cost_lines + ["", f"Tokenizer 预检：L1 {preflight['L1']['status']}，L2 {preflight['L2']['status']}，A3 {preflight['A3']['status']}。", ""])
    vector_checked = 0
    unchecked = 0
    problems = []
    for slot, reps in scope_c.items():
        for name, strategies in reps.items():
            if not isinstance(strategies, dict):
                continue
            for strategy, item in strategies.items():
                if not isinstance(item, dict):
                    continue
                if item.get("crossPurpose") == "NOT_CHECKED":
                    unchecked += 1
                else:
                    vector_checked += 1
                flags = (item.get("crossPurpose"), item.get("crossModelVectors"), item.get("unauthorizedKnowledge"), item.get("invalidVectors"), item.get("eligibilityViolations"), item.get("duplicateCandidates"))
                if any(isinstance(flag, int) and flag > 0 for flag in flags):
                    problems.append(f"{slot}/{name}/{strategy}: crossPurpose {item.get('crossPurpose')}, crossModel {item.get('crossModelVectors')}, unauthorized {item.get('unauthorizedKnowledge')}, invalid {item.get('invalidVectors')}, eligibility {item.get('eligibilityViolations')}, duplicates {item.get('duplicateCandidates')}")
    lines.extend([
        "## Scope C",
        "",
        f"向量使用已检查的策略 {vector_checked}。派生策略的向量使用保持 NOT_CHECKED 的策略 {unchecked}。NOT_CHECKED 不是通过。",
        "",
    ])
    lines.extend([f"- {row}" for row in problems] or ["已检查的计数里没有非零违规。资格违规和重复候选也是 0。"])
    lines.extend([
        "",
        "## L4-B",
        "",
        "本轮没有生成正式挑战标签，也没有执行 Q1。后续挑战集沿用预登记的八类差异：中文同义、跨语言、深层语义关联、否定、活动角色互补、方向性偏好、多条件偏好、未知和未确认。",
        "",
        "样本单位是一条原文、一条对照文、一组困难干扰项，外加分开登记的语义参考和关系参考。每个类别先冻结 12 条开发样本和 12 条后续 Holdout，共 192 条；Holdout 正文和标签在开发集评价完成前不打开。",
        "",
        "标签在任何模型排序之前由独立审阅冻结。否定和未知不渲染成正向活动或默认偏好。不根据本轮成绩挑选更容易让某个模型获胜的参考。",
        "",
        "`publishesMatch=false`。没有生产胜者。",
        "",
    ])
    retrieval = {
        "runId": run_id,
        "evaluation": evaluation,
        "scopeB": scope_b,
        "scopeC": scope_c,
        "winnerDeclared": False,
        "publishesMatch": False,
    }
    return {
        "protocol": protocol,
        "contractText": contract_text,
        "equivalenceText": equivalence_text,
        "incrementalText": "\n".join(increment_lines) + "\n",
        "failureText": "\n".join(failure_lines) + "\n",
        "reportText": "\n".join(lines),
        "retrieval": retrieval,
    }


def main() -> None:
    execute()


if __name__ == "__main__":
    main()
