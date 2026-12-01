"""Phase A commercial embedding calls for the frozen B04-C02.2 texts.

Only https://api.vveai.com is approved. The bearer token is read from
DITTO_VAPI_API_KEY and is never written to disk. Local L3 vectors are reused.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
from datetime import datetime, timezone
from pathlib import Path

from questionnaire.paths import R08B
from relationship_b04.build_c02 import materialize_inputs
from relationship_b04.discovery import C021_POOL_VERSION, enumerate_discovery
from relationship_b04.embedding_openai_adapter import (
    L1_MODEL_ID,
    L2_REPOSITORY_ID,
    NORMALIZATION_TOLERANCE,
    REPEAT_COSINE_MIN,
    REPEAT_MAX_ABS_ERROR,
    SEMANTIC_TEXTS,
    SINGLE_TEXT,
    AdapterError,
    _default_transport,
    _vector_digest,
    vveai_approved_url,
    compare_vectors,
    cosine_similarity,
)
from relationship_b04.l3_execute import (
    BASELINES,
    EVALUATED_AT,
    KS,
    _ceiling,
    _evaluate,
    _increment,
    _incremental,
    _index_documents,
    _labels,
    _mapping,
    _metric_block,
    _pair_judgments,
    _public_slices,
    _rank_model,
)
from relationship_b04.l3_reconcile import _scope_b, _scope_c
from relationship_b04.semantic_retrieval import reciprocal_owner_top_k

APPROVED_ORIGIN = "https://api.vveai.com"
APPROVED_BASE = APPROVED_ORIGIN + "/v1"
MODELS_URL = APPROVED_BASE + "/models"
EMBEDDINGS_URL = APPROVED_BASE + "/embeddings"
API_KEY_ENV = "DITTO_VAPI_API_KEY"
PROVIDER = "VVEAI"
SOURCE_RUN = "b04-c022-l3-20261201T005218Z"
TIMEOUT_SECONDS = 120
BATCH_SIZE = 8
MAX_REQUESTS_PER_MODEL = 60
MAX_TEXTS_PER_MODEL = 64
MAX_REQUESTS_TOTAL = 300
MAX_TEXTS_TOTAL = 320
CONTINUITY_REPEATS = 3
SERVICE_STOP_CODES = {401, 402, 403, 429}
MODEL_STOP_CODES = {404}
FORMAL_STRATEGIES = (
    "R1-P0",
    "R2-FORWARD",
    "R2-REVERSE",
    "R3-UNION",
    "R3-INTERSECTION",
    "R3-DUAL",
    "R4",
)
RECIPROCAL_SPECS = (
    ("R3-RECIPROCAL-OWNER-TOP-K/FORWARD", "R2-FORWARD"),
    ("R3-RECIPROCAL-OWNER-TOP-K/UNION", "R3-UNION"),
)
COMMERCIAL_MODELS = (
    {"slot": "A1", "modelRequested": "Qwen3-Embedding-8B"},
    {"slot": "A2", "modelRequested": "bge-m3"},
    {"slot": "A3", "modelRequested": "text-embedding-3-large"},
    {"slot": "A4", "modelRequested": "gemini-embedding-001"},
    {"slot": "A5", "modelRequested": "gemini-embedding-2"},
)
_SECRET_PATTERN = re.compile(r"sk-[A-Za-z0-9]+")
_BEARER_PATTERN = re.compile(r"Bearer\s+\S+", re.IGNORECASE)


class PhaseAError(RuntimeError):
    def __init__(self, code: str, *, http_status: int | None = None, detail: str | None = None):
        super().__init__(code)
        self.code = code
        self.http_status = http_status
        self.detail = detail


def redact(value, secret: str = ""):
    if isinstance(value, str):
        if secret:
            value = value.replace(secret, "[REDACTED]")
        value = _BEARER_PATTERN.sub("Bearer [REDACTED]", value)
        return _SECRET_PATTERN.sub("[REDACTED]", value)
    if isinstance(value, list):
        return [redact(item, secret) for item in value]
    if isinstance(value, dict):
        cleaned = {}
        for key, item in value.items():
            if str(key).lower() in {"authorization", "api_key", "apikey", "token", "secret", "password", "bearer"}:
                cleaned[key] = "[REDACTED]"
            else:
                cleaned[key] = redact(item, secret)
        return cleaned
    return value


def approved_url(url: str) -> str:
    try:
        return vveai_approved_url(url)
    except AdapterError as exc:
        raise PhaseAError(exc.code) from None


def request_document(model: str, value) -> dict:
    if not isinstance(model, str) or not model or model == "gte-rerank-v2":
        raise PhaseAError("MODEL_NOT_APPROVED")
    if isinstance(value, str):
        if not value:
            raise PhaseAError("EMPTY_INPUT")
    elif isinstance(value, list):
        if not value or len(value) > BATCH_SIZE or not all(isinstance(item, str) and item for item in value):
            raise PhaseAError("BATCH_NOT_ALLOWED")
    else:
        raise PhaseAError("INPUT_NOT_ALLOWED")
    return {"model": model, "input": value}


def _norm(vector: list[float]) -> float:
    return math.sqrt(sum(item * item for item in vector))


def client_normalize(vector: list[float]) -> list[float]:
    norm = _norm(vector)
    if norm == 0:
        raise PhaseAError("ZERO_VECTOR")
    return [item / norm for item in vector]


def _check_vector(vector: object) -> tuple[list[float], str, float]:
    if not isinstance(vector, list) or not vector:
        raise PhaseAError("EMBEDDING_MISSING")
    if any(isinstance(item, bool) or not isinstance(item, (int, float)) for item in vector):
        raise PhaseAError("VECTOR_NOT_NUMERIC")
    numbers = [float(item) for item in vector]
    if any(math.isnan(item) for item in numbers):
        raise PhaseAError("VECTOR_NAN")
    if any(math.isinf(item) for item in numbers):
        raise PhaseAError("VECTOR_INFINITY")
    norm = _norm(numbers)
    if norm == 0:
        raise PhaseAError("ZERO_VECTOR")
    status = "NATIVE_UNIT" if abs(norm - 1.0) <= NORMALIZATION_TOLERANCE else "CLIENT_NORMALIZED"
    return numbers, status, norm


def parse_embedding_payload(payload: bytes, texts: list[str], *, expected_model: str) -> dict:
    try:
        parsed = json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise PhaseAError("RESPONSE_NOT_JSON") from None
    if not isinstance(parsed, dict):
        raise PhaseAError("RESPONSE_NOT_JSON")
    if "error" in parsed and "data" not in parsed:
        raise PhaseAError("PROVIDER_ERROR", detail=json.dumps(redact(parsed), ensure_ascii=False)[:500])
    data = parsed.get("data")
    if not isinstance(data, list) or len(data) != len(texts):
        raise PhaseAError("VECTOR_COUNT_MISMATCH")
    indexes = []
    for item in data:
        if not isinstance(item, dict) or not isinstance(item.get("index"), int) or isinstance(item.get("index"), bool):
            raise PhaseAError("INDEX_MISSING")
        indexes.append(item["index"])
    if set(indexes) != set(range(len(texts))):
        raise PhaseAError("INDEX_MISSING")
    ordered = [None] * len(texts)
    dimension = None
    for item in data:
        numbers, status, norm = _check_vector(item.get("embedding"))
        if dimension is None:
            dimension = len(numbers)
        elif len(numbers) != dimension:
            raise PhaseAError("DIMENSION_INCONSISTENT")
        ordered[item["index"]] = {
            "responseIndex": item["index"],
            "embedding": numbers,
            "embeddingDimension": len(numbers),
            "normalizationStatus": status,
            "l2Norm": norm,
            "rawVectorDigest": _vector_digest(numbers),
            "publishesMatch": False,
        }
    response_model = parsed.get("model")
    usage = parsed.get("usage") if isinstance(parsed.get("usage"), dict) else None
    return {
        "responseModel": response_model,
        "identityMatch": response_model == expected_model,
        "usage": redact(usage) if usage else None,
        "vectors": ordered,
        "publishesMatch": False,
    }


def stability_pair(left: list[float], right: list[float]) -> dict:
    raw = compare_vectors(left, right)
    normalized_error = max(
        abs(a - b) for a, b in zip(client_normalize(left), client_normalize(right))
    )
    return {
        "rawCosine": raw["cosine"],
        "rawMaxAbsoluteError": raw["maxAbsoluteError"],
        "normalizedMaxAbsoluteError": normalized_error,
        "passed": raw["cosine"] >= REPEAT_COSINE_MIN and normalized_error <= REPEAT_MAX_ABS_ERROR,
        "publishesMatch": False,
    }


def stability_report(vectors: list[list[float]]) -> dict:
    pairs = []
    passed = len(vectors) >= 2
    for left_index, left in enumerate(vectors):
        for right in vectors[left_index + 1:]:
            item = stability_pair(left, right)
            pairs.append(item)
            passed = passed and item["passed"]
    if len(vectors) < 2:
        passed = False
    return {"pairs": pairs, "passed": passed, "toleranceRelaxed": False, "publishesMatch": False}


def _percentile(values: list[float], fraction: float):
    if not values:
        return "unavailable"
    ordered = sorted(values)
    index = max(0, math.ceil(fraction * len(ordered)) - 1)
    return ordered[min(index, len(ordered) - 1)]


def _token_count(usage: dict | None):
    if not isinstance(usage, dict):
        return None
    for key in ("prompt_tokens", "total_tokens", "input_tokens"):
        value = usage.get(key)
        if isinstance(value, int) and not isinstance(value, bool):
            return value
    return None


def _transport(method: str, url: str, body: bytes | None, headers: dict, timeout: float) -> tuple[int, bytes]:
    approved_url(url)
    try:
        return _default_transport(method, url, body, headers, timeout)
    except AdapterError as exc:
        raise PhaseAError(exc.code) from None


def _dump(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _matrix(rows: list[dict]) -> dict:
    labels = [row["label"] for row in rows]
    matrix = []
    for left in rows:
        matrix.append([cosine_similarity(left["embedding"], right["embedding"]) for right in rows])
    index = {label: position for position, label in enumerate(labels)}
    closer = None
    if "A2" in index and "B1" in index and "C1" in index:
        topic = matrix[index["A2"]][index["B1"]]
        other = matrix[index["A2"]][index["C1"]]
        if topic > other:
            closer = "B1"
        elif other > topic:
            closer = "C1"
        else:
            closer = "TIE"
    native = all(row["normalizationStatus"] == "NATIVE_UNIT" for row in rows)
    return {
        "labels": labels,
        "cosine": matrix,
        "cosineSpace": "NATIVE_UNIT" if native else "CLIENT_NORMALIZED",
        "a2ToB1": None if closer is None else matrix[index["A2"]][index["B1"]],
        "a2ToC1": None if closer is None else matrix[index["A2"]][index["C1"]],
        "a2CloserDiagnostic": closer,
        "relationshipAccuracyClaim": False,
        "publishesMatch": False,
    }


class Sender:
    def __init__(self, secret: str, ledger: dict, destination: Path):
        self.secret = secret
        self.ledger = ledger
        self.destination = destination
        self.service_stopped = None

    def _headers(self) -> dict:
        return {
            "Authorization": "Bearer " + self.secret,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def _reserve(self, slot: str, texts: int, *, embedding: bool) -> None:
        if self.service_stopped:
            raise PhaseAError(self.service_stopped)
        model = self.ledger["models"][slot]
        if embedding:
            if model["requests"] + 1 > MAX_REQUESTS_PER_MODEL or model["texts"] + texts > MAX_TEXTS_PER_MODEL:
                raise PhaseAError("BUDGET_EXCEEDED")
            if self.ledger["embeddingRequests"] + 1 > MAX_REQUESTS_TOTAL or self.ledger["attemptedTexts"] + texts > MAX_TEXTS_TOTAL:
                raise PhaseAError("BUDGET_EXCEEDED")
            model["requests"] += 1
            model["texts"] += texts
            self.ledger["embeddingRequests"] += 1
            self.ledger["attemptedTexts"] += texts

    def _record(self, step: dict) -> None:
        self.ledger["steps"].append(redact(step, self.secret))
        _dump(self.destination / "request-ledger.json", self.ledger)

    def _classify(self, status: int, payload: bytes) -> PhaseAError:
        detail = redact(payload.decode("utf-8", errors="replace")[:500], self.secret)
        lowered = detail.lower()
        if status in SERVICE_STOP_CODES or any(word in lowered for word in ("insufficient", "quota", "balance", "余额", "额度不足")):
            code = "SERVICE_STOPPED_HTTP_" + str(status)
            self.service_stopped = code
            return PhaseAError(code, http_status=status, detail=detail)
        if status in MODEL_STOP_CODES or "model" in lowered and "not" in lowered:
            return PhaseAError("MODEL_NOT_AVAILABLE", http_status=status, detail=detail)
        return PhaseAError("HTTP_" + str(status), http_status=status, detail=detail)

    def get_models(self) -> dict:
        started = datetime.now(timezone.utc)
        step = {"role": "MODELS_LIST", "state": "STARTED", "requestedAt": started.isoformat(), "publishesMatch": False}
        try:
            status, payload = _transport("GET", MODELS_URL, None, self._headers(), TIMEOUT_SECONDS)
        except (PhaseAError, AdapterError) as exc:
            code = exc.code if isinstance(exc, PhaseAError) else "REDIRECT_BLOCKED"
            step.update({"state": "FAILED", "code": code})
            self.ledger["failures"] += 1
            self.service_stopped = code
            self._record(step)
            raise PhaseAError(code) from None
        elapsed = (datetime.now(timezone.utc) - started).total_seconds() * 1000
        step["elapsedMs"] = elapsed
        step["httpStatus"] = status
        if status != 200:
            error = self._classify(status, payload)
            step.update({"state": "FAILED", "code": error.code})
            self.ledger["failures"] += 1
            self._record(step)
            raise error
        try:
            parsed = json.loads(payload.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            step.update({"state": "FAILED", "code": "RESPONSE_NOT_JSON"})
            self.ledger["failures"] += 1
            self._record(step)
            raise PhaseAError("RESPONSE_NOT_JSON") from None
        identifiers = []
        if isinstance(parsed, dict) and isinstance(parsed.get("data"), list):
            identifiers = [item.get("id") for item in parsed["data"] if isinstance(item, dict)]
        step.update({"state": "SUCCEEDED", "listed": len(identifiers)})
        self.ledger["successes"] += 1
        self._record(step)
        return {"ids": [item for item in identifiers if isinstance(item, str)], "count": len(identifiers)}

    def embeddings(self, slot: str, model: str, value, *, role: str) -> dict:
        texts = [value] if isinstance(value, str) else list(value)
        self._reserve(slot, len(texts), embedding=True)
        document = request_document(model, value)
        body = json.dumps(document, ensure_ascii=False).encode("utf-8")
        started = datetime.now(timezone.utc)
        step = {
            "slot": slot,
            "role": role,
            "modelRequested": model,
            "inputCount": len(texts),
            "inputShape": "string" if isinstance(value, str) else "array",
            "state": "STARTED",
            "requestedAt": started.isoformat(),
            "optionalParametersSent": [],
            "publishesMatch": False,
        }
        try:
            status, payload = _transport("POST", EMBEDDINGS_URL, body, self._headers(), TIMEOUT_SECONDS)
        except (PhaseAError, AdapterError) as exc:
            code = exc.code if isinstance(exc, PhaseAError) else "REDIRECT_BLOCKED"
            step.update({"state": "FAILED", "code": code})
            self.ledger["failures"] += 1
            self.ledger["models"][slot]["failedRequests"] += 1
            self._record(step)
            if isinstance(exc, PhaseAError) and exc.code in {"TLS_VERIFICATION_FAILED", "CONNECTION_FAILED"}:
                self.service_stopped = exc.code
            raise PhaseAError(code) from None
        elapsed = (datetime.now(timezone.utc) - started).total_seconds() * 1000
        step["elapsedMs"] = elapsed
        step["httpStatus"] = status
        self.ledger["latencies"].append(elapsed)
        if status != 200:
            error = self._classify(status, payload)
            step.update({"state": "FAILED", "code": error.code, "detail": error.detail})
            self.ledger["failures"] += 1
            self.ledger["models"][slot]["failedRequests"] += 1
            self._record(step)
            raise error
        try:
            parsed = parse_embedding_payload(payload, texts, expected_model=model)
        except PhaseAError as exc:
            step.update({"state": "FAILED", "code": exc.code, "detail": redact(exc.detail or "", self.secret)})
            self.ledger["failures"] += 1
            self.ledger["models"][slot]["failedRequests"] += 1
            self._record(step)
            raise
        parsed["elapsedMs"] = elapsed
        parsed["requestedAt"] = started.isoformat()
        parsed["httpStatus"] = status
        step.update({
            "state": "SUCCEEDED",
            "responseModel": parsed["responseModel"],
            "identityMatch": parsed["identityMatch"],
            "dimension": parsed["vectors"][0]["embeddingDimension"],
            "usage": parsed["usage"],
        })
        self.ledger["successes"] += 1
        self.ledger["models"][slot]["succeededRequests"] += 1
        self._record(step)
        return parsed


def _vector_record(parsed_row: dict, *, run_id: str, slot: str, model: str, text: str, role: str, label: str | None) -> dict:
    return {
        "runId": run_id,
        "slot": slot,
        "role": role,
        "label": label,
        "text": text,
        "textDigest": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "provider": PROVIDER,
        "endpoint": APPROVED_BASE,
        "modelRequested": model,
        "modelReturned": parsed_row.get("responseModel"),
        "providerDeclaredModel": parsed_row.get("responseModel"),
        "actualBackendRevision": "BACKEND_UNVERIFIED",
        "modelIdentityStatus": "PROVIDER_DECLARED",
        "taskType": "UNKNOWN",
        "instructionMode": "Q0",
        "embeddingDimension": parsed_row["embeddingDimension"],
        "embedding": parsed_row["embedding"],
        "rawVectorDigest": parsed_row["rawVectorDigest"],
        "normalizationStatus": parsed_row["normalizationStatus"],
        "l2Norm": parsed_row["l2Norm"],
        "responseIndex": parsed_row["responseIndex"],
        "simulated": False,
        "publishesMatch": False,
    }


def _local_formal(path: Path) -> dict[str, dict]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    found = {}
    for row in payload["vectors"]:
        if row.get("role") != "FORMAL_TEXT":
            continue
        found[row["textDigest"]] = {
            "embedding": row["embedding"],
            "modelContentIdentity": row["modelId"],
            "rawVectorDigest": row["rawVectorDigest"],
            "embeddingDimension": row["embeddingDimension"],
            "normalizationStatus": row["normalizationStatus"],
            "l2Norm": row["l2Norm"],
        }
    return found


def _local_diagnostic(path: Path, slot: str) -> list[dict]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    by_text = {}
    for row in payload["vectors"]:
        if row.get("text") in {text for _, text in SEMANTIC_TEXTS} and isinstance(row.get("embedding"), list):
            by_text[row["text"]] = row
    rows = []
    for label, text in SEMANTIC_TEXTS:
        row = by_text.get(text)
        if row is None:
            return []
        rows.append({
            "slot": slot,
            "label": label,
            "text": text,
            "embedding": row["embedding"],
            "normalizationStatus": row.get("normalizationStatus"),
            "embeddingDimension": row.get("embeddingDimension"),
            "reencoded": False,
            "publishesMatch": False,
        })
    return rows


def _context() -> dict:
    root = R08B
    population = json.loads((root / "datasets/b04-c02.1/population.json").read_text(encoding="utf-8"))
    judgments = json.loads((root / "datasets/b04-c02.1/references/judgments.json").read_text(encoding="utf-8"))["cases"]
    manifest = json.loads((root / "datasets/b04-c022/l3/projection-manifest.json").read_text(encoding="utf-8"))
    enumeration = enumerate_discovery(materialize_inputs(population, pool_version=C021_POOL_VERSION), as_of=EVALUATED_AT)
    eligible = {}
    for pair in enumeration["pairs"]:
        if not pair["mayEnterDiscoveryPool"]:
            continue
        eligible.setdefault((pair["leftId"], pair["purpose"]), []).append(pair["rightId"])
        eligible.setdefault((pair["rightId"], pair["purpose"]), []).append(pair["leftId"])
    eligible = {key: sorted(set(values)) for key, values in eligible.items()}
    return {
        "documents": manifest["documents"],
        "docs": _index_documents(manifest),
        "eligible": eligible,
        "judgments": judgments,
        "pair_label": _pair_judgments(judgments),
        "eligible_ids": set(enumeration["eligiblePairIds"]),
        "baseline": json.loads((root / "reports/B04-C02.1-RETRIEVAL-RESULTS.json").read_text(encoding="utf-8")),
        "frozen_evaluation": json.loads((root / "datasets/b04-c022/l3/runs" / SOURCE_RUN / "evaluation.json").read_text(encoding="utf-8")),
    }


def _attach_reciprocal(ranked: dict) -> None:
    owners = ranked["owners"]
    for name, base in RECIPROCAL_SPECS:
        owners[name] = {}
        for k in KS:
            by_purpose: dict[str, dict[str, list[str]]] = {}
            for key, payload in owners[base].items():
                owner_id, purpose = key.split("|", 1)
                by_purpose.setdefault(purpose, {})[owner_id] = payload["ranked"]
            collected = {}
            for purpose, rankings in by_purpose.items():
                packed = reciprocal_owner_top_k(rankings, k=k, purpose=purpose, base_strategy=base)
                for owner_id, rows in packed["owners"].items():
                    collected[f"{owner_id}|{purpose}"] = [row["candidateId"] for row in rows]
            for key in owners[base]:
                owners[name].setdefault(key, {})[str(k)] = {
                    "ranked": collected.get(key, []),
                    "publishesMatch": False,
                }
    owners["R3-LOCAL-DIRECTION-PREFIX-INTERSECTION"] = owners["R3-MUTUAL-TOP-K"]


def _evaluate_extended(ranked: dict, context: dict) -> dict:
    base = _evaluate(ranked, context["eligible"], context["judgments"], context["eligible_ids"], context["pair_label"])
    for name, _base_name in RECIPROCAL_SPECS:
        owners = ranked["owners"][name]
        per_k = {}
        for k in KS:
            slices = _public_slices(owners, context["eligible"], context["pair_label"], mutual_k=k)
            owner_view = {key: value.get(str(k), {}) for key, value in owners.items()}
            block = _metric_block(slices, owner_view, context["judgments"], context["eligible_ids"])
            per_k[str(k)] = block[str(k)]
        base[name] = per_k
    base["R3-LOCAL-DIRECTION-PREFIX-INTERSECTION"] = base["R3-MUTUAL-TOP-K"]
    return base


def _incremental_extended(ranked: dict, context: dict) -> dict:
    output = _incremental(ranked, context["baseline"], context["eligible"], context["pair_label"])
    for name, _base_name in RECIPROCAL_SPECS:
        output[name] = {}
        owners = ranked["owners"][name]
        for baseline_name in BASELINES:
            base_owners = context["baseline"]["methods"][baseline_name]
            per_k = {}
            for k in KS:
                totals = {key: [] for key in ("newKnownPositive", "missedKnownPositive", "newKnownNegative", "newAmbiguous", "newUnjudged")}
                differ = added = removed = slices = 0
                for (owner_id, purpose), candidates in context["eligible"].items():
                    judgments = _labels(owner_id, purpose, candidates, context["pair_label"])
                    if not any(label == "POSITIVE" for label in judgments.values()):
                        continue
                    key = f"{owner_id}|{purpose}"
                    change = _increment(
                        owners.get(key, {}).get(str(k), {}).get("ranked", []),
                        base_owners.get(key, {}).get("ranked", []),
                        judgments,
                        k,
                    )
                    slices += 1
                    for field in totals:
                        totals[field].extend(f"{owner_id}|{purpose}|{candidate}" for candidate in change[field])
                    differ += int(change["rankOrderDiffers"])
                    added += change["candidatesAdded"]
                    removed += change["candidatesRemoved"]
                per_k[str(k)] = {
                    "slices": slices,
                    "newKnownPositive": len(set(totals["newKnownPositive"])),
                    "missedKnownPositive": len(set(totals["missedKnownPositive"])),
                    "newKnownNegative": len(set(totals["newKnownNegative"])),
                    "newAmbiguous": len(set(totals["newAmbiguous"])),
                    "newUnjudged": len(set(totals["newUnjudged"])),
                    "newKnownPositiveIds": sorted(set(totals["newKnownPositive"])),
                    "missedKnownPositiveIds": sorted(set(totals["missedKnownPositive"])),
                    "rankOrderDiffers": differ,
                    "candidatesAdded": added,
                    "candidatesRemoved": removed,
                    "publishesMatch": False,
                }
            output[name][baseline_name] = per_k
    output["R3-LOCAL-DIRECTION-PREFIX-INTERSECTION"] = output["R3-MUTUAL-TOP-K"]
    return output


def _scope_report(ranked: dict, vectors: dict, context: dict) -> dict:
    report = {}
    owners = ranked["owners"]
    for strategy, payload in owners.items():
        mutual = strategy in {"R3-MUTUAL-TOP-K", "R3-LOCAL-DIRECTION-PREFIX-INTERSECTION"} or strategy.startswith("R3-RECIPROCAL")
        report[strategy] = {
            "scopeA": "see-evaluation",
            "scopeB": _scope_b(payload, context["eligible"], context["pair_label"], mutual=mutual),
            "scopeC": _scope_c({} if mutual else payload, context["eligible"], vectors) if not mutual else {
                str(k): _scope_c(
                    {key: value.get(str(k), {"ranked": []}) for key, value in payload.items()},
                    context["eligible"],
                    vectors,
                )
                for k in KS
            },
        }
    return report


def _failures(models: dict, context: dict) -> dict:
    misses = []
    negatives = []
    empty = []
    for (owner_id, purpose), candidates in sorted(context["eligible"].items()):
        judgments = _labels(owner_id, purpose, candidates, context["pair_label"])
        positives = [candidate for candidate, label in judgments.items() if label == "POSITIVE"]
        if not positives:
            continue
        key = f"{owner_id}|{purpose}"
        covered = {}
        for slot, ranked in models.items():
            order = ranked["owners"]["R1-P0"].get(key, {}).get("ranked", [])
            rows = {row["candidateId"]: row for row in ranked["owners"]["R1-P0"].get(key, {}).get("rows", [])}
            if not order:
                empty.append({"slot": slot, "ownerId": owner_id, "purpose": purpose})
            missed = [candidate for candidate in positives if candidate not in order[:10]]
            if missed:
                misses.append({"slot": slot, "ownerId": owner_id, "purpose": purpose, "k": 10, "missed": missed})
            for candidate_id in order[:5]:
                if judgments.get(candidate_id) == "NEGATIVE":
                    negatives.append({
                        "slot": slot,
                        "ownerId": owner_id,
                        "purpose": purpose,
                        "candidateId": candidate_id,
                        "score": rows.get(candidate_id, {}).get("score"),
                    })
            covered[slot] = [candidate for candidate in order[:10] if judgments.get(candidate) == "POSITIVE"]
        if len(covered) >= 2:
            union = set()
            for ids in covered.values():
                union.update(ids)
            if any(set(ids) != union for ids in covered.values()):
                misses.append({
                    "kind": "MODEL_DIVERGENCE",
                    "ownerId": owner_id,
                    "purpose": purpose,
                    "k": 10,
                    "positiveCoveredBySlot": covered,
                })
    return {
        "knownPositiveMissesAt10": [item for item in misses if item.get("kind") != "MODEL_DIVERGENCE"],
        "knownNegativeInTop5": negatives,
        "divergencesAt10": [item for item in misses if item.get("kind") == "MODEL_DIVERGENCE"][:30],
        "emptyPositiveSlices": empty,
        "publishesMatch": False,
    }


def _overlap(left: dict, right: dict, context: dict, k: int = 10) -> dict:
    scores = []
    top_differs = 0
    considered = 0
    for (owner_id, purpose), candidates in context["eligible"].items():
        judgments = _labels(owner_id, purpose, candidates, context["pair_label"])
        if not any(label == "POSITIVE" for label in judgments.values()):
            continue
        key = f"{owner_id}|{purpose}"
        a = left["owners"]["R1-P0"].get(key, {}).get("ranked", [])[:k]
        b = right["owners"]["R1-P0"].get(key, {}).get("ranked", [])[:k]
        considered += 1
        union = set(a) | set(b)
        scores.append(0 if not union else len(set(a) & set(b)) / len(union))
        if (a[:1] != b[:1]):
            top_differs += 1
    return {
        "slices": considered,
        "meanJaccardAt10": None if not scores else sum(scores) / len(scores),
        "top1Differs": top_differs,
        "sameWeightsClaim": False,
        "publishesMatch": False,
    }


def _fmt(metric: dict | None) -> str:
    if not isinstance(metric, dict):
        return "NOT_RUN"
    if metric.get("status") != "OK":
        return str(metric.get("status"))
    return f"{metric.get('value'):.4f}"


def _write_reports(summary: dict) -> None:
    reports = R08B / "reports"
    validation = ["# B04-C02.2 Phase A 商用模型验证", "", f"runId：`{summary['runId']}`。", "", "批准地址是 `https://api.vveai.com/v1`。没有改用其他服务地址。", ""]
    validation.append("| 模型 | 状态 | 返回模型 | 维度 | 归一化 | 稳定性 |")
    validation.append("| --- | --- | --- | --- | --- | --- |")
    for item in summary["capabilities"]["models"]:
        validation.append(
            f"| {item['modelRequested']} | {item['status']} | {item.get('modelReturned')} | {item.get('actualDimension')} | {item.get('normalizationStatus')} | {item.get('stability')} |"
        )
    validation.extend([
        "",
        "身份状态是 `PROVIDER_DECLARED`，后端修订是 `BACKEND_UNVERIFIED`。同名不表示本地权重与商用权重一致，也不是官方直连。",
        "",
        f"服务停止原因：`{summary['ledger'].get('serviceStopped')}`。",
        "",
        "`publishesMatch=false`。",
        "",
    ])
    (reports / "B04-C02.2-PHASE-A-MODEL-VALIDATION.md").write_text("\n".join(validation), encoding="utf-8")

    lines = ["# B04-C02.2 Phase A 七模型对照", "", f"runId：`{summary['runId']}`。本地 L1/L2 复用 `{SOURCE_RUN}` 的向量，没有重新编码。", ""]
    lines.append("公共切片是固定的 19 个含已知正例切片。模型未运行记为 NOT_RUN，不缩小切片。")
    lines.append("")
    lines.append("## R1-P0 端到端召回 / 条件召回 / 微召回")
    lines.append("")
    lines.append("| 模型 | K=5 | K=10 | K=20 |")
    lines.append("| --- | --- | --- | --- |")
    for slot, evaluation in summary["evaluation"].items():
        cells = []
        for k in KS:
            block = evaluation.get("R1-P0", {}).get(str(k)) if isinstance(evaluation, dict) else None
            if not isinstance(block, dict):
                cells.append("NOT_RUN")
            else:
                cells.append(f"{_fmt(block['endToEndKnownPositiveRecall'])} / {_fmt(block['historicalConditionalRecall'])} / {_fmt(block['microRecall'])}")
        lines.append(f"| {slot} | {cells[0]} | {cells[1]} | {cells[2]} |")
    lines.extend(["", "## Scope B 全池二元 Precision（R1）", ""])
    lines.append("| 模型 | K | 完整 Precision | 宏平均 | 微平均 | 正例 | 负例 | UNJUDGED | 覆盖 |")
    lines.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for slot, scopes in summary["scopes"].items():
        for k in KS:
            item = scopes.get("R1-P0", {}).get("scopeB", {}).get(str(k), {}) if isinstance(scopes, dict) else {}
            if not item:
                lines.append(f"| {slot} | {k} | NOT_RUN | NOT_RUN | NOT_RUN |  |  |  |  |")
                continue
            lines.append(
                f"| {slot} | {k} | {_fmt(item.get('completePrecision'))} | {_fmt(item.get('binaryPrecisionMacro'))} | {_fmt(item.get('binaryPrecisionMicro'))} | {item.get('positiveCount')} | {item.get('negativeCount')} | {item.get('unjudgedCount')} | {item.get('labelCoverage')} |"
            )
    studies = summary["studies"]
    lines.extend([
        "",
        "## 对照",
        "",
        f"本地复算与冻结 L3 召回一致：`{summary['localRecomputeConsistent']}`。",
        f"C1-C 天花板：`{studies['referenceCeiling']}`。",
        f"G2 本地 BGE 与商用 bge-m3 的 R1 Top-10 平均 Jaccard：`{studies['g2'].get('meanJaccardAt10')}`。不据此声明权重相同。",
        "",
        "未标注候选不是新的正确关系。当前开发集上 C1-C 已覆盖全部已知正例，因此更大的模型也不能证明结构化知识之外的独立增益。",
        "",
        "`publishesMatch=false`。没有生产胜者。",
        "",
    ])
    (reports / "B04-C02.2-PHASE-A-SEVEN-MODEL-COMPARISON.md").write_text("\n".join(lines), encoding="utf-8")

    failures = summary["failures"]
    failure_lines = [
        "# B04-C02.2 Phase A 失败与分歧",
        "",
        f"接口失败 {summary['ledger']['failures']} 次。检索未运行的模型保持 NOT_RUN。",
        "",
        f"R1 K=10 已知正例遗漏 {len(failures.get('knownPositiveMissesAt10') or [])} 条记录。",
        f"R1 Top-5 明确负例 {len(failures.get('knownNegativeInTop5') or [])} 条记录。",
        f"空的正例切片 {len(failures.get('emptyPositiveSlices') or [])} 条记录。",
        "",
        "完整名单在 run 目录的 `failure-cases.json`。",
        "",
        "`publishesMatch=false`。",
        "",
    ]
    (reports / "B04-C02.2-PHASE-A-FAILURE-CASES.md").write_text("\n".join(failure_lines), encoding="utf-8")
    cost = summary["cost"]
    cost_lines = [
        "# B04-C02.2 Phase A 费用与延迟",
        "",
        f"Embedding 请求 {cost['embeddingRequests']}，失败 {cost['failures']}，尝试编码文本 {cost['attemptedTexts']}。",
        f"服务端 usage 覆盖 {cost['usageCoverage']}。输入 Token：`{cost['inputTokens']}`。",
        f"官方价格、VVEAI 实际计费、本轮实际费用、currency：`{cost['officialPrice']}` / `{cost['providerPrice']}` / `{cost['actualCost']}` / `{cost['currency']}`。",
        "没有账单证据，费用不是 0。",
        "",
        "| 模型 | 请求 | 成功编码文本 | p50 ms | p95 ms | 失败率 |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for item in cost["models"]:
        cost_lines.append(
            f"| {item['slot']} | {item['requests']} | {item['encodedTexts']} | {item['p50Ms']} | {item['p95Ms']} | {item['failureRate']} |"
        )
    cost_lines.extend(["", "`publishesMatch=false`。", ""])
    (reports / "B04-C02.2-PHASE-A-COST-LATENCY.md").write_text("\n".join(cost_lines), encoding="utf-8")


def _assert_clean(paths: list[Path], secret: str) -> None:
    for path in paths:
        if path.is_dir():
            files = [item for item in path.rglob("*") if item.is_file()]
        elif path.is_file():
            files = [path]
        else:
            continue
        for item in files:
            text = item.read_text(encoding="utf-8", errors="ignore")
            if secret and secret in text:
                raise PhaseAError("SECRET_LEAKED")
            if _SECRET_PATTERN.search(text):
                raise PhaseAError("SECRET_PATTERN_LEAKED")


def _cost(ledger: dict) -> dict:
    observed = 0
    observed_responses = 0
    priced = False
    for step in ledger["steps"]:
        usage = step.get("usage")
        count = _token_count(usage)
        if count is not None:
            observed += count
            observed_responses += 1
        if isinstance(usage, dict) and any(key in usage for key in ("cost", "price", "billing")):
            priced = True
    successes = sum(1 for step in ledger["steps"] if step.get("state") == "SUCCEEDED" and step.get("role") != "MODELS_LIST")
    models = []
    for slot, item in ledger["models"].items():
        latencies = [step["elapsedMs"] for step in ledger["steps"] if step.get("slot") == slot and step.get("state") == "SUCCEEDED" and isinstance(step.get("elapsedMs"), (int, float))]
        requests = item["requests"]
        models.append({
            "slot": slot,
            "modelRequested": item["modelRequested"],
            "requests": requests,
            "encodedTexts": item["encodedTexts"],
            "p50Ms": _percentile(latencies, 0.50),
            "p95Ms": _percentile(latencies, 0.95),
            "failureRate": None if requests == 0 else item["failedRequests"] / requests,
        })
    return {
        "embeddingRequests": ledger["embeddingRequests"],
        "failures": ledger["failures"],
        "attemptedTexts": ledger["attemptedTexts"],
        "usageCoverage": None if successes == 0 else observed_responses / successes,
        "inputTokens": observed if successes and observed_responses == successes else "unavailable",
        "observedInputTokens": observed,
        "observedUsageResponses": observed_responses,
        "officialPrice": "unavailable",
        "providerPrice": "unavailable" if not priced else "SEE_USAGE",
        "actualCost": "unavailable",
        "currency": "unavailable",
        "p50Ms": _percentile([step["elapsedMs"] for step in ledger["steps"] if step.get("state") == "SUCCEEDED" and isinstance(step.get("elapsedMs"), (int, float))], 0.50),
        "p95Ms": _percentile([step["elapsedMs"] for step in ledger["steps"] if step.get("state") == "SUCCEEDED" and isinstance(step.get("elapsedMs"), (int, float))], 0.95),
        "models": models,
        "publishesMatch": False,
    }


def execute() -> dict:
    secret = os.environ.get(API_KEY_ENV, "")
    if not isinstance(secret, str) or not secret.strip():
        raise PhaseAError("API_KEY_MISSING")
    secret = secret.strip()
    root = R08B
    protected = {
        "request-plan.json": root / "datasets/b04-c022/l3/request-plan.json",
        "projection-manifest.json": root / "datasets/b04-c022/l3/projection-manifest.json",
        "l3-rankings.json": root / "datasets/b04-c022/l3/runs" / SOURCE_RUN / "rankings.json",
        "l3-qwen.json": root / "datasets/b04-c022/l3/runs" / SOURCE_RUN / "qwen3-embeddings.json",
        "l3-bge.json": root / "datasets/b04-c022/l3/runs" / SOURCE_RUN / "bge-m3-embeddings.json",
        "c021-retrieval.json": root / "reports/B04-C02.1-RETRIEVAL-RESULTS.json",
    }
    before = {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in protected.items()}
    plan = json.loads(protected["request-plan.json"].read_text(encoding="utf-8"))
    formal = plan["batchesAreDigests"]
    if len(formal) != 43 or plan.get("continuityText") != SINGLE_TEXT:
        raise PhaseAError("FROZEN_PLAN_CHANGED")
    if any(hashlib.sha256(row["text"].encode("utf-8")).hexdigest() != row["textDigest"] for row in formal):
        raise PhaseAError("FROZEN_PLAN_CHANGED")
    run_id = "b04-c022-phase-a-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    destination = root / "datasets/b04-c022/phase-a" / run_id
    destination.mkdir(parents=True, exist_ok=True)
    ledger = {
        "runId": run_id,
        "provider": PROVIDER,
        "endpoint": APPROVED_BASE,
        "embeddingRequests": 0,
        "attemptedTexts": 0,
        "successes": 0,
        "failures": 0,
        "latencies": [],
        "serviceStopped": None,
        "thirdPartyCloudModelRequests": 0,
        "q1Executed": False,
        "simulatedVectors": False,
        "publishesMatch": False,
        "models": {
            item["slot"]: {
                "modelRequested": item["modelRequested"],
                "requests": 0,
                "texts": 0,
                "encodedTexts": 0,
                "failedRequests": 0,
                "succeededRequests": 0,
            }
            for item in COMMERCIAL_MODELS
        },
        "steps": [],
    }
    sender = Sender(secret, ledger, destination)
    capabilities = []
    diagnostic_rows = {
        "L1": _local_diagnostic(root / "datasets/b04-c022/l1.1/embeddings.json", "L1"),
        "L2": _local_diagnostic(root / "datasets/b04-c022/l2.1/embeddings.json", "L2"),
    }
    formal_by_slot = {
        "L1": _local_formal(protected["l3-qwen.json"]),
        "L2": _local_formal(protected["l3-bge.json"]),
    }
    if len(formal_by_slot["L1"]) != 43 or len(formal_by_slot["L2"]) != 43:
        raise PhaseAError("LOCAL_VECTORS_INCOMPLETE")
    identities = {"L1": L1_MODEL_ID, "L2": L2_REPOSITORY_ID}
    try:
        listed = sender.get_models()
    except PhaseAError as exc:
        listed = {"ids": [], "count": 0, "error": exc.code}
        ledger["serviceStopped"] = exc.code
    listed_ids = set(listed.get("ids") or [])
    single_shape = "string"
    for spec in COMMERCIAL_MODELS:
        slot = spec["slot"]
        model = spec["modelRequested"]
        record = {
            "slot": slot,
            "modelRequested": model,
            "provider": PROVIDER,
            "endpoint": APPROVED_BASE,
            "listedByProvider": model in listed_ids,
            "providerDeclaredModel": None,
            "modelReturned": None,
            "actualBackendRevision": "BACKEND_UNVERIFIED",
            "modelIdentityStatus": "PROVIDER_DECLARED",
            "taskType": "UNKNOWN",
            "instructionMode": "Q0",
            "actualDimension": None,
            "normalizationStatus": None,
            "stability": "NOT_RUN",
            "arrayInput": "NOT_RUN",
            "status": "NOT_RUN",
            "publishesMatch": False,
        }
        if ledger["serviceStopped"]:
            record["status"] = "NOT_RUN"
            record["stop"] = ledger["serviceStopped"]
            capabilities.append(record)
            continue
        continuity = []
        stopped = None
        for repeat in range(CONTINUITY_REPEATS):
            value = SINGLE_TEXT if single_shape == "string" else [SINGLE_TEXT]
            try:
                response = sender.embeddings(slot, model, value, role="CONTINUITY")
            except PhaseAError as exc:
                if repeat == 0 and exc.http_status in {400, 422} and single_shape == "string":
                    single_shape = "array"
                    try:
                        response = sender.embeddings(slot, model, [SINGLE_TEXT], role="CONTINUITY_SINGLE_ARRAY")
                    except PhaseAError as second:
                        stopped = second.code
                        break
                else:
                    stopped = exc.code
                    break
            if not response["identityMatch"]:
                record["modelReturned"] = response["responseModel"]
                record["status"] = "IDENTITY_DIVERGENCE"
                stopped = "IDENTITY_DIVERGENCE"
                row = response["vectors"][0]
                row["responseModel"] = response["responseModel"]
                continuity.append(row)
                break
            row = response["vectors"][0]
            row["responseModel"] = response["responseModel"]
            row["elapsedMs"] = response["elapsedMs"]
            continuity.append(row)
            record["modelReturned"] = response["responseModel"]
            record["providerDeclaredModel"] = response["responseModel"]
        dimensions = {row["embeddingDimension"] for row in continuity}
        norms = {row["normalizationStatus"] for row in continuity}
        record["actualDimension"] = next(iter(dimensions)) if len(dimensions) == 1 else None
        if len(norms) == 1:
            record["normalizationStatus"] = next(iter(norms))
        elif not continuity:
            record["normalizationStatus"] = None
        else:
            record["normalizationStatus"] = "MIXED"
        if stopped == "IDENTITY_DIVERGENCE" or len(continuity) != CONTINUITY_REPEATS or len(dimensions) != 1:
            record["status"] = stopped or "CONTINUITY_INCOMPLETE"
            record["stability"] = "NOT_RUN"
            capabilities.append(record)
            _dump(destination / f"{slot}-embeddings.json", {"runId": run_id, "vectors": [
                _vector_record(row, run_id=run_id, slot=slot, model=model, text=SINGLE_TEXT, role="CONTINUITY", label=None)
                for row in continuity
            ], "publishesMatch": False})
            if ledger["serviceStopped"]:
                record["stop"] = ledger["serviceStopped"]
            continue
        report = stability_report([row["embedding"] for row in continuity])
        record["stability"] = "PASS" if report["passed"] else "FAIL"
        record["stabilityDetail"] = report
        diagnostic = []
        array_supported = None
        if not ledger["serviceStopped"]:
            try:
                response = sender.embeddings(slot, model, [text for _, text in SEMANTIC_TEXTS], role="DIAGNOSTIC_BATCH")
                array_supported = response["identityMatch"] and response["vectors"][0]["embeddingDimension"] == record["actualDimension"]
                if array_supported:
                    for (label, text), row in zip(SEMANTIC_TEXTS, response["vectors"]):
                        row["responseModel"] = response["responseModel"]
                        diagnostic.append(_vector_record(row, run_id=run_id, slot=slot, model=model, text=text, role="DIAGNOSTIC", label=label))
                else:
                    stopped = "IDENTITY_DIVERGENCE" if not response["identityMatch"] else "DIMENSION_INCONSISTENT"
            except PhaseAError as exc:
                if exc.http_status in {400, 422}:
                    array_supported = False
                    for label, text in SEMANTIC_TEXTS:
                        if ledger["serviceStopped"]:
                            break
                        value = text if single_shape == "string" else [text]
                        try:
                            single = sender.embeddings(slot, model, value, role="DIAGNOSTIC_SINGLE")
                        except PhaseAError as single_error:
                            stopped = single_error.code
                            break
                        if not single["identityMatch"] or single["vectors"][0]["embeddingDimension"] != record["actualDimension"]:
                            stopped = "IDENTITY_DIVERGENCE" if not single["identityMatch"] else "DIMENSION_INCONSISTENT"
                            break
                        row = single["vectors"][0]
                        row["responseModel"] = single["responseModel"]
                        diagnostic.append(_vector_record(row, run_id=run_id, slot=slot, model=model, text=text, role="DIAGNOSTIC", label=label))
                else:
                    stopped = exc.code
                    array_supported = "FAILED"
        record["arrayInput"] = array_supported
        encoded_formal = []
        if report["passed"] and not stopped and len(diagnostic) == len(SEMANTIC_TEXTS) and not ledger["serviceStopped"]:
            batches = [formal[index:index + BATCH_SIZE] for index in range(0, len(formal), BATCH_SIZE)] if array_supported else [[row] for row in formal]
            for batch in batches:
                if ledger["serviceStopped"] or stopped:
                    break
                value = [row["text"] for row in batch] if array_supported else (batch[0]["text"] if single_shape == "string" else [batch[0]["text"]])
                try:
                    response = sender.embeddings(slot, model, value, role="FORMAL")
                except PhaseAError as exc:
                    stopped = exc.code
                    break
                expected = batch if isinstance(value, list) and array_supported else batch
                if not response["identityMatch"]:
                    stopped = "IDENTITY_DIVERGENCE"
                    break
                for item, row in zip(expected, response["vectors"]):
                    if row["embeddingDimension"] != record["actualDimension"]:
                        stopped = "DIMENSION_INCONSISTENT"
                        break
                    row["responseModel"] = response["responseModel"]
                    encoded_formal.append(_vector_record(row, run_id=run_id, slot=slot, model=model, text=item["text"], role="FORMAL_TEXT", label=None))
                if stopped:
                    break
        ledger["models"][slot]["encodedTexts"] = len(continuity) + len(diagnostic) + len(encoded_formal)
        if len(encoded_formal) == 43 and not stopped:
            record["status"] = "RAN"
            formal_by_slot[slot] = {
                row["textDigest"]: {
                    "embedding": row["embedding"],
                    "modelContentIdentity": "vveai:" + model,
                    "rawVectorDigest": row["rawVectorDigest"],
                }
                for row in encoded_formal
            }
            identities[slot] = "vveai:" + model
        elif report["passed"] is False:
            record["status"] = "STABILITY_FAILED"
        else:
            record["status"] = stopped or "INCOMPLETE"
        if diagnostic:
            diagnostic_rows[slot] = diagnostic
        vectors = [
            _vector_record(row, run_id=run_id, slot=slot, model=model, text=SINGLE_TEXT, role="CONTINUITY", label=None)
            for row in continuity
        ] + diagnostic + encoded_formal
        _dump(destination / f"{slot}-embeddings.json", {"runId": run_id, "slot": slot, "vectors": vectors, "simulatedVectors": False, "publishesMatch": False})
        capabilities.append(record)
        if ledger["serviceStopped"]:
            break
    for spec in COMMERCIAL_MODELS:
        if not any(item["slot"] == spec["slot"] for item in capabilities):
            capabilities.append({
                "slot": spec["slot"],
                "modelRequested": spec["modelRequested"],
                "status": "NOT_RUN",
                "stop": ledger["serviceStopped"],
                "modelIdentityStatus": "PROVIDER_DECLARED",
                "actualBackendRevision": "BACKEND_UNVERIFIED",
                "publishesMatch": False,
            })
    ledger["serviceStopped"] = sender.service_stopped or ledger.get("serviceStopped")
    context = _context()
    evaluation = {}
    scopes = {}
    incremental = {"models": {}, "referenceCeiling": {}, "publishesMatch": False}
    rankings = {}
    mappings = {}
    ranked_models = {}
    for slot, vectors in formal_by_slot.items():
        if len(vectors) != 43:
            evaluation[slot] = "NOT_RUN"
            scopes[slot] = "NOT_RUN"
            incremental["models"][slot] = "NOT_RUN"
            continue
        identity = identities[slot]
        by_digest = {
            digest: dict(row, modelContentIdentity=identity)
            for digest, row in vectors.items()
        }
        ranked = _rank_model(slot, context["docs"], by_digest, context["eligible"])
        _attach_reciprocal(ranked)
        ranked_models[slot] = ranked
        evaluation[slot] = _evaluate_extended(ranked, context)
        vector_audit = {digest: {"problem": None} for digest in by_digest}
        scopes[slot] = _scope_report(ranked, vector_audit, context)
        incremental["models"][slot] = _incremental_extended(ranked, context)
        rankings[slot] = {
            strategy: {
                key: ({"ranked": value["ranked"]} if "ranked" in value else value)
                for key, value in owners.items()
            }
            for strategy, owners in ranked["owners"].items()
        }
        if slot in {"L1", "L2"}:
            repository = identity
            tokenizer = "FROZEN_LOCAL_TOKENIZER"
        else:
            repository = identity
            tokenizer = "UNKNOWN"
        mappings[slot] = _mapping(
            context["documents"],
            by_digest,
            slot=slot,
            repository=repository,
            tokenizer=tokenizer,
            runtime=hashlib.sha256(f"{APPROVED_BASE}|{slot}|Q0|UNKNOWN".encode("utf-8")).hexdigest(),
        )
    for spec in COMMERCIAL_MODELS:
        evaluation.setdefault(spec["slot"], "NOT_RUN")
        scopes.setdefault(spec["slot"], "NOT_RUN")
        incremental["models"].setdefault(spec["slot"], "NOT_RUN")
    frozen = context["frozen_evaluation"]
    mismatches = []
    for slot in ("L1", "L2"):
        for strategy in ("R1-P0", "R2-FORWARD", "R2-REVERSE", "R3-UNION", "R4"):
            for k in KS:
                old = frozen[slot][strategy][str(k)]["endToEndKnownPositiveRecall"]["value"]
                new = evaluation[slot][strategy][str(k)]["endToEndKnownPositiveRecall"]["value"]
                if old != new:
                    mismatches.append({"slot": slot, "strategy": strategy, "k": k, "frozen": old, "recomputed": new})
    incremental["referenceCeiling"]["C1-C"] = _ceiling(context["baseline"]["methods"]["C1-C"], context["eligible"], context["pair_label"])
    studies = {
        "g1": {
            "models": ["L1", "A1"],
            "note": "参数规模、输出维度、服务配置和运行精度可能同时变化。",
            "statuses": {slot: evaluation.get(slot, "NOT_RUN") if isinstance(evaluation.get(slot), str) else "RAN" for slot in ("L1", "A1")},
        },
        "g2": _overlap(ranked_models["L2"], ranked_models["A2"], context) if "L2" in ranked_models and "A2" in ranked_models else {"status": "NOT_RUN", "sameWeightsClaim": False},
        "g3": {"models": ["A3", "A4", "A5"], "statuses": {slot: "RAN" if slot in ranked_models else "NOT_RUN" for slot in ("A3", "A4", "A5")}},
        "g4": {
            slot: {
                "versusC1C": (incremental["models"][slot].get("R1-P0") or {}).get("C1-C") if isinstance(incremental["models"].get(slot), dict) else "NOT_RUN",
                "versusC3": (incremental["models"][slot].get("R1-P0") or {}).get("C3") if isinstance(incremental["models"].get(slot), dict) else "NOT_RUN",
            }
            for slot in ("L1", "L2", "A1", "A2", "A3", "A4", "A5")
        },
        "referenceCeiling": incremental["referenceCeiling"]["C1-C"],
        "publishesMatch": False,
    }
    failures = _failures(ranked_models, context) if ranked_models else {"publishesMatch": False}
    matrices = {slot: _matrix(rows) for slot, rows in diagnostic_rows.items() if rows}
    for slot in ("L1", "L2", "A1", "A2", "A3", "A4", "A5"):
        matrices.setdefault(slot, "NOT_RUN")
    cost = _cost(ledger)
    summary = {
        "runId": run_id,
        "localRecomputeConsistent": mismatches == [],
        "localRecomputeMismatches": mismatches,
        "capabilities": {"models": capabilities, "listedCount": listed.get("count"), "publishesMatch": False},
        "evaluation": {slot: ("NOT_RUN" if isinstance(value, str) else value) for slot, value in evaluation.items()},
        "scopes": scopes,
        "studies": studies,
        "failures": failures,
        "ledger": ledger,
        "cost": cost,
        "publishesMatch": False,
    }
    _dump(destination / "model-registry.json", {
        "runId": run_id,
        "provider": PROVIDER,
        "endpoint": APPROVED_BASE,
        "models": capabilities,
        "officialDirectClaim": False,
        "publishesMatch": False,
    })
    _dump(destination / "request-plan.json", {
        "runId": run_id,
        "formalTexts": 43,
        "diagnosticTexts": len(SEMANTIC_TEXTS),
        "continuityRepeats": CONTINUITY_REPEATS,
        "batchSize": BATCH_SIZE,
        "optionalParameters": [],
        "instructionMode": "Q0",
        "taskType": "UNKNOWN",
        "publishesMatch": False,
    })
    _dump(destination / "model-capabilities.json", summary["capabilities"])
    _dump(destination / "diagnostic-embeddings.json", {slot: "STORED" if slot in diagnostic_rows and diagnostic_rows[slot] else "NOT_RUN" for slot in matrices})
    _dump(destination / "similarity-matrices.json", matrices)
    _dump(destination / "projection-vector-mapping.json", mappings)
    _dump(destination / "rankings.json", rankings)
    _dump(destination / "evaluation.json", summary["evaluation"])
    _dump(destination / "incremental.json", incremental)
    _dump(destination / "failure-cases.json", failures)
    _dump(destination / "manifest.json", {
        "runId": run_id,
        "sourceRun": SOURCE_RUN,
        "localVectorsReencoded": False,
        "frozenHashes": before,
        "publishesMatch": False,
        "keyWritten": False,
    })
    _write_reports(summary)
    later = {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in protected.items()}
    if later != before:
        raise PhaseAError("FROZEN_ASSET_CHANGED")
    _assert_clean([destination, root / "reports/B04-C02.2-PHASE-A-MODEL-VALIDATION.md", root / "reports/B04-C02.2-PHASE-A-SEVEN-MODEL-COMPARISON.md", root / "reports/B04-C02.2-PHASE-A-FAILURE-CASES.md", root / "reports/B04-C02.2-PHASE-A-COST-LATENCY.md"], secret)
    public = {
        "runId": run_id,
        "serviceStopped": ledger["serviceStopped"],
        "requests": ledger["embeddingRequests"],
        "failures": ledger["failures"],
        "texts": ledger["attemptedTexts"],
        "models": [{"slot": item["slot"], "status": item["status"], "dimension": item.get("actualDimension"), "stability": item.get("stability")} for item in capabilities],
        "localRecomputeConsistent": mismatches == [],
        "inputTokens": cost["inputTokens"],
        "actualCost": cost["actualCost"],
        "publishesMatch": False,
    }
    print(json.dumps(public, ensure_ascii=False, indent=2))
    return public


def main() -> None:
    execute()


if __name__ == "__main__":
    main()
