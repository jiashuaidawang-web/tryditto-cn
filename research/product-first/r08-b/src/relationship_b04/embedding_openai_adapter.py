"""OpenAI-compatible transport for the approved L1 embedding smoke.

The internal research request stays in semantic_endpoint. This module is the
only place that can turn that request into HTTP. Sending is off unless the
process environment enables it, and unit tests cannot open the network.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import ssl
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from relationship_b04.semantic_endpoint import (
    L1_DIMENSION,
    L1_MODEL_ID,
    L1_REVISION,
    L1_TOKENIZER_SHA256,
    L1_WEIGHT_SHA256,
    PHASE_A_ENABLED,
    EmbeddingUnavailable,
    endpoint_for,
)
from relationship_b04.semantic_projection import preflight_text

APPROVED_ORIGIN = "https://operation-deluxe-exceed-beijing.trycloudflare.com"
APPROVED_ENDPOINT = APPROVED_ORIGIN + "/v1"
APPROVED_HEALTH_URL = APPROVED_ORIGIN + "/health"
APPROVED_EMBEDDINGS_URL = APPROVED_ENDPOINT + "/embeddings"
API_MODEL = "qwen3-embedding-0.6b"
L2_API_MODEL = "bge-m3"
L2_REPOSITORY_ID = "BAAI/bge-m3"
ENDPOINT_ENV = "DITTO_L1_EMBEDDING_ENDPOINT"
L2_ENDPOINT_ENV = "DITTO_L2_EMBEDDING_ENDPOINT"
API_KEY_ENV = "DITTO_L1_EMBEDDING_API_KEY"
L2_API_KEY_ENV = "DITTO_L2_EMBEDDING_API_KEY"
SEND_ENV = "DITTO_L1_EMBEDDING_SEND_ENABLED"
L2_SEND_ENV = "DITTO_L2_EMBEDDING_SEND_ENABLED"
FROZEN_L11_SINGLE_DIGEST = "05c6ac14a6817785fa9fb25c34373b30b582083ddc2addda7c1f6bb37b6bdfaa"
MODEL_INFO_URL = APPROVED_ORIGIN + "/research/model-info"
MAX_EMBEDDING_REQUESTS = 12
MAX_ENCODED_TEXTS = 32
NORMALIZATION_TOLERANCE = 1e-3
REPEAT_COSINE_MIN = 0.9999
REPEAT_MAX_ABS_ERROR = 1e-3
WRONG_PROBE_TOKEN = "invalid-research-token"
SINGLE_TEXT = "你好，这是一段测试文本。"
SEMANTIC_TEXTS = (
    ("A1", "我喜欢弹吉他，也喜欢创作音乐。"),
    ("A2", "我的兴趣是演奏吉他和音乐创作。"),
    ("A3", "I enjoy playing guitar and composing music."),
    ("B1", "我喜欢参加现场音乐演出。"),
    ("C1", "我喜欢研究烹饪技巧和制作美食。"),
    ("D1", "我正在研究数据库事务和并发控制。"),
)
INSTRUCTION_MODE = "Q0"
MODEL_REGISTRY = {
    "L1": {
        "slotId": "L1",
        "repositoryId": L1_MODEL_ID,
        "apiModelId": API_MODEL,
        "modelRevision": "UNVERIFIED",
        "targetRevision": L1_REVISION,
        "tokenizerDigest": "UNVERIFIED",
        "targetTokenizerSha256": L1_TOKENIZER_SHA256,
        "weightManifestDigest": "UNVERIFIED",
        "targetWeightSha256": L1_WEIGHT_SHA256,
        "expectedDimension": L1_DIMENSION,
        "outputType": "DENSE",
        "normalizationPolicy": "OBSERVE_RETURNED_VECTOR",
        "modelIdentityStatus": "UNVERIFIED",
        "resolvedRevision": "UNVERIFIED",
        "contentMatchesOfficialRevision": "97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3",
        "contentIdentityStatus": "CONTENT_HASH_MATCHED",
        "researchIdentityGate": "ACCEPTED_WITH_LIMITATIONS",
        "modelWeightManifestDigest": "0437e45c94563b09e13cb7a64478fc406947a93cb34a7e05870fc8dcd48e23fd",
        "tokenizerManifestDigest": "def76fb086971c7867b829c23a26261e38d9d74e02139253b38aeb9df8b4b50a",
        "runtimeConfigurationDigest": "UNVERIFIED",
        "evidenceArtifactDigest": "c0ab29c0d31998af5ac5f5b5591f4d5bae91a43ba697c0da5981f31dcad829df",
        "deploymentEvidenceCollectedAt": "2026-12-01T00:33:34+08:00",
        "truncationPolicyStatus": "UNVERIFIED",
        "poolingMethod": "lasttoken",
        "weightDtype": "torch.float16",
        "allowedExperimentStage": "L1_SMOKE",
        "enabled": False,
        "targetsAreNotServerObservations": True,
    },
    "L2": {
        "slotId": "L2",
        "repositoryId": L2_REPOSITORY_ID,
        "apiModelId": L2_API_MODEL,
        "modelRevision": "UNVERIFIED",
        "targetRevision": "UNVERIFIED",
        "tokenizerDigest": "UNVERIFIED",
        "targetTokenizerSha256": "UNVERIFIED",
        "weightManifestDigest": "UNVERIFIED",
        "targetWeightSha256": "UNVERIFIED",
        "expectedDimension": L1_DIMENSION,
        "outputType": "DENSE",
        "normalizationPolicy": "OBSERVE_RETURNED_VECTOR",
        "modelIdentityStatus": "UNVERIFIED",
        "resolvedRevision": "UNVERIFIED",
        "contentMatchesOfficialRevision": "5617a9f61b028005a4858fdac845db406aefb181",
        "contentIdentityStatus": "CONTENT_HASH_MATCHED",
        "researchIdentityGate": "ACCEPTED_WITH_LIMITATIONS",
        "modelWeightManifestDigest": "b5e0ce3470abf5ef3831aa1bd5553b486803e83251590ab7ff35a117cf6aad38",
        "tokenizerManifestDigest": "21106b6d7dab2952c1d496fb21d5dc9db75c28ed361a05f5020bbba27810dd08",
        "runtimeConfigurationDigest": "UNVERIFIED",
        "evidenceArtifactDigest": "c0ab29c0d31998af5ac5f5b5591f4d5bae91a43ba697c0da5981f31dcad829df",
        "deploymentEvidenceCollectedAt": "2026-12-01T00:33:34+08:00",
        "truncationPolicyStatus": "UNVERIFIED",
        "poolingMethod": "cls_token",
        "weightDtype": "torch.float16",
        "denseOnly": True,
        "allowedExperimentStage": "L2_SMOKE",
        "enabled": False,
        "sparseAllowed": False,
        "colbertAllowed": False,
        "targetsAreNotServerObservations": True,
    },
}
_SECRET_KEY = re.compile(r"emb_[A-Za-z0-9_-]{8,}")
_SECRET_FIELDS = {"authorization", "api_key", "apikey", "token", "secret", "password", "bearer"}


class AdapterError(RuntimeError):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


class CallBudget:
    """Separate counters for health, rejected auth, and real embedding calls."""

    def __init__(self, max_requests: int = MAX_EMBEDDING_REQUESTS, max_texts: int = MAX_ENCODED_TEXTS):
        self.max_requests = max_requests
        self.max_texts = max_texts
        self.embedding_requests = 0
        self.encoded_texts = 0
        self.health_checks = 0
        self.auth_negative_requests = 0
        self.identity_reads = 0
        self.third_party_cloud_requests = 0

    def reserve_embedding(self, count: int) -> None:
        if count < 1:
            raise AdapterError("EMPTY_BATCH")
        if self.embedding_requests + 1 > self.max_requests or self.encoded_texts + count > self.max_texts:
            raise AdapterError("BUDGET_EXCEEDED")
        self.embedding_requests += 1
        self.encoded_texts += count

    def snapshot(self) -> dict:
        return {
            "localModelRemoteHttpRequests": self.health_checks + self.auth_negative_requests + self.embedding_requests,
            "realEmbeddingRequests": self.embedding_requests,
            "encodedTexts": self.encoded_texts,
            "healthChecks": self.health_checks,
            "authNegativeRequests": self.auth_negative_requests,
            "identityReads": self.identity_reads,
            "thirdPartyCloudModelRequests": self.third_party_cloud_requests,
            "maxEmbeddingRequests": self.max_requests,
            "maxEncodedTexts": self.max_texts,
        }


def _root() -> Path:
    return Path(__file__).resolve().parents[2]


def fixture_documents() -> list[dict]:
    payload = json.loads((_root() / "datasets/b04-c022/projection-fixtures.json").read_text(encoding="utf-8"))
    return list(payload["documents"])


def approved_texts() -> set[str]:
    texts = {SINGLE_TEXT, *(text for _, text in SEMANTIC_TEXTS)}
    for document in fixture_documents():
        if document.get("embedAllowed") is True and isinstance(document.get("text"), str) and document["text"]:
            texts.add(document["text"])
    return texts


def frozen_embedding_plan() -> list[dict]:
    """The only embedding calls this round may send, in order."""
    ready = [document for document in fixture_documents() if document.get("embedAllowed") is True and document.get("text")]
    if len(ready) != 6:
        raise AdapterError("FIXTURE_PLAN_UNEXPECTED")
    duplicate = dict(ready[0])
    steps = [
        {"id": "L1-T03", "texts": [SINGLE_TEXT], "roles": [{"label": "T03", "role": "SINGLE_TEXT", "projectionDigest": None, "projectionType": None}]},
        {"id": "L1-T04-A", "texts": [SINGLE_TEXT], "roles": [{"label": "T04-A", "role": "REPEAT", "projectionDigest": None, "projectionType": None}]},
        {"id": "L1-T04-B", "texts": [SINGLE_TEXT], "roles": [{"label": "T04-B", "role": "REPEAT", "projectionDigest": None, "projectionType": None}]},
        {
            "id": "L1-T05",
            "texts": [text for _, text in SEMANTIC_TEXTS],
            "roles": [
                {"label": label, "role": "SEMANTIC_SMOKE", "projectionDigest": None, "projectionType": None}
                for label, _ in SEMANTIC_TEXTS
            ],
        },
        {
            "id": "L1-T06",
            "texts": [document["text"] for document in ready] + [duplicate["text"]],
            "roles": [
                {
                    "label": document["ownerId"] + ":" + document["projectionType"],
                    "role": "PROJECTION_FIXTURE",
                    "projectionDigest": document["projectionDigest"],
                    "projectionType": document["projectionType"],
                    "ownerId": document["ownerId"],
                }
                for document in ready
            ] + [{
                "label": duplicate["ownerId"] + ":" + duplicate["projectionType"] + ":REPEAT",
                "role": "PROJECTION_FIXTURE_REPEAT",
                "projectionDigest": duplicate["projectionDigest"],
                "projectionType": duplicate["projectionType"],
                "ownerId": duplicate["ownerId"],
            }],
        },
    ]
    allowed = approved_texts()
    for step in steps:
        if any(text not in allowed or text == "" for text in step["texts"]):
            raise AdapterError("TEXT_NOT_APPROVED")
        if any(not document.get("embedAllowed") for document in ready):
            raise AdapterError("EMPTY_PROJECTION_IN_PLAN")
    return steps


def l2_is_blocked() -> bool:
    try:
        endpoint_for("L2")
    except EmbeddingUnavailable as exc:
        return str(exc) == "L2_BLOCKED_UNTIL_L1_PASS"
    return False


def registry_entry(slot: str) -> dict:
    entry = MODEL_REGISTRY.get(slot)
    if entry is None:
        raise AdapterError("MODEL_NOT_APPROVED")
    return entry


def embedding_block_reason(
    texts: list[str],
    *,
    endpoint: str,
    token: str,
    send_enabled: bool,
    model: str,
    phase_a_enabled: bool,
    l2_blocked: bool,
    budget: CallBudget,
    slot: str = "L1",
) -> str | None:
    entry = MODEL_REGISTRY.get(slot)
    if entry is None or model != entry["apiModelId"] or entry["outputType"] != "DENSE":
        return "MODEL_NOT_APPROVED"
    if entry["allowedExperimentStage"] not in {"L1_SMOKE", "L2_SMOKE"}:
        return "MODEL_NOT_APPROVED"
    if send_enabled is not True:
        return "SEND_DISABLED"
    if endpoint.rstrip("/") != APPROVED_ENDPOINT:
        return "ENDPOINT_NOT_APPROVED"
    if not isinstance(token, str) or token.strip() == "":
        return "API_KEY_MISSING"
    if phase_a_enabled is not False:
        return "PHASE_A_ENABLED"
    if l2_blocked is not True:
        return "L2_NOT_BLOCKED"
    if not isinstance(texts, list) or not texts:
        return "EMPTY_BATCH"
    allowed = approved_texts()
    for text in texts:
        try:
            preflight_text(text)
        except Exception:
            return "TEXT_NOT_APPROVED"
        if text not in allowed:
            return "TEXT_NOT_APPROVED"
    if budget.embedding_requests + 1 > budget.max_requests or budget.encoded_texts + len(texts) > budget.max_texts:
        return "BUDGET_EXCEEDED"
    return None


def _redact(value):
    secret = os.environ.get(API_KEY_ENV, "")
    if isinstance(value, str):
        if secret:
            value = value.replace(secret, "[REDACTED]")
        return _SECRET_KEY.sub("[REDACTED]", value)
    if isinstance(value, list):
        return [_redact(item) for item in value]
    if isinstance(value, dict):
        cleaned = {}
        for key, item in value.items():
            if str(key).lower() in _SECRET_FIELDS:
                cleaned[key] = "[REDACTED]"
            else:
                cleaned[key] = _redact(item)
        return cleaned
    return value


def _vector_digest(vector: list[float]) -> str:
    raw = json.dumps(vector, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _norm(vector: list[float]) -> float:
    return math.sqrt(sum(item * item for item in vector))


def cosine_similarity(left: list[float], right: list[float]) -> float:
    denominator = _norm(left) * _norm(right)
    if denominator == 0:
        raise AdapterError("ZERO_VECTOR")
    return sum(a * b for a, b in zip(left, right)) / denominator


def compare_vectors(left: list[float], right: list[float]) -> dict:
    errors = [abs(a - b) for a, b in zip(left, right)]
    return {
        "elementwiseEqual": left == right,
        "maxAbsoluteError": max(errors),
        "meanAbsoluteError": sum(errors) / len(errors),
        "cosine": cosine_similarity(left, right),
        "digestEqual": _vector_digest(left) == _vector_digest(right),
    }


class _RefuseRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise AdapterError("REDIRECT_BLOCKED")


def vveai_approved_url(url: str) -> str:
    """Phase A may call only the approved VVEAI host. The local tunnel stays separate."""
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname != "api.vveai.com":
        raise AdapterError("ENDPOINT_NOT_APPROVED")
    if parsed.username or parsed.password or parsed.port not in (None, 443):
        raise AdapterError("ENDPOINT_NOT_APPROVED")
    if parsed.path not in {"/v1/models", "/v1/embeddings"}:
        raise AdapterError("ENDPOINT_NOT_APPROVED")
    return url


def verified_ssl_context() -> ssl.SSLContext:
    """Verify the server certificate. A missing Python CA path may use the system bundle."""
    system_bundle = "/etc/ssl/cert.pem"
    if os.path.isfile(system_bundle):
        context = ssl.create_default_context(cafile=system_bundle)
    else:
        context = ssl.create_default_context()
    context.check_hostname = True
    context.verify_mode = ssl.CERT_REQUIRED
    return context


def _default_transport(method: str, url: str, body: bytes | None, headers: dict, timeout: float) -> tuple[int, bytes]:
    context = verified_ssl_context()
    opener = urllib.request.build_opener(
        _RefuseRedirect,
        urllib.request.HTTPSHandler(context=context),
    )
    request = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with opener.open(request, timeout=timeout) as response:
            return response.status, response.read()
    except AdapterError:
        raise
    except urllib.error.HTTPError as exc:
        payload = exc.read()
        return exc.code, payload
    except (TimeoutError, urllib.error.URLError) as exc:
        reason = str(getattr(exc, "reason", exc)).lower()
        if "timed out" in reason or isinstance(exc, TimeoutError):
            raise AdapterError("REQUEST_TIMEOUT") from None
        if "certificate" in reason or "ssl" in reason:
            raise AdapterError("TLS_VERIFICATION_FAILED") from None
        raise AdapterError("CONNECTION_FAILED") from None


def _load_json(payload: bytes) -> dict:
    try:
        parsed = json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise AdapterError("RESPONSE_NOT_JSON") from None
    if not isinstance(parsed, dict):
        raise AdapterError("RESPONSE_NOT_JSON")
    return parsed


def _check_vector(vector: object) -> tuple[list[float], str, float]:
    if not isinstance(vector, list) or len(vector) != L1_DIMENSION:
        raise AdapterError("DIMENSION_MISMATCH")
    if any(isinstance(item, bool) or not isinstance(item, (int, float)) for item in vector):
        raise AdapterError("VECTOR_NOT_NUMERIC")
    numbers = [float(item) for item in vector]
    if any(math.isnan(item) for item in numbers):
        raise AdapterError("VECTOR_NAN")
    if any(math.isinf(item) for item in numbers):
        raise AdapterError("VECTOR_INFINITY")
    norm = _norm(numbers)
    if norm == 0:
        raise AdapterError("ZERO_VECTOR")
    status = "NATIVE_UNIT" if abs(norm - 1.0) <= NORMALIZATION_TOLERANCE else "NOT_NATIVE_UNIT"
    return numbers, status, norm


def parse_embedding_response(payload: bytes, texts: list[str], *, expected_model: str = API_MODEL) -> dict:
    """Validate one dense embedding response. A bad response does not create a fill-in vector."""
    parsed = _load_json(payload)
    if any(key in parsed for key in ("sparse", "sparse_embedding", "colbert", "colbert_vecs")):
        raise AdapterError("NON_DENSE_OUTPUT")
    if parsed.get("model") != expected_model:
        raise AdapterError("RESPONSE_MODEL_MISMATCH")
    data = parsed.get("data")
    if not isinstance(data, list):
        raise AdapterError("EMBEDDING_MISSING")
    if len(data) != len(texts):
        raise AdapterError("VECTOR_COUNT_MISMATCH")
    indexes = []
    for item in data:
        if not isinstance(item, dict) or "index" not in item:
            raise AdapterError("INDEX_MISSING")
        if any(key in item for key in ("sparse", "sparse_embedding", "colbert", "colbert_vecs")):
            raise AdapterError("NON_DENSE_OUTPUT")
        if not isinstance(item.get("index"), int) or isinstance(item.get("index"), bool):
            raise AdapterError("INDEX_MISSING")
        indexes.append(item["index"])
    if len(set(indexes)) != len(indexes):
        raise AdapterError("INDEX_DUPLICATE")
    if set(indexes) != set(range(len(texts))):
        raise AdapterError("INDEX_MISSING")
    ordered = [None] * len(texts)
    for item in data:
        if "embedding" not in item:
            raise AdapterError("EMBEDDING_MISSING")
        numbers, status, norm = _check_vector(item.get("embedding"))
        ordered[item["index"]] = {
            "responseIndex": item["index"],
            "embedding": numbers,
            "embeddingDimension": L1_DIMENSION,
            "normalizationStatus": status,
            "l2Norm": norm,
            "rawVectorDigest": _vector_digest(numbers),
            "modelIdentityStatus": "UNVERIFIED",
            "publishesMatch": False,
        }
    if any(item is None for item in ordered):
        raise AdapterError("INDEX_MISSING")
    usage = parsed.get("usage") if isinstance(parsed.get("usage"), dict) else None
    return {
        "responseModel": parsed.get("model"),
        "usage": usage,
        "vectors": ordered,
        "modelIdentityStatus": "UNVERIFIED",
        "identityNote": "The response model name does not prove the weight revision or tokenizer hash.",
    }


def _token_count(usage: dict | None) -> int | str:
    if not isinstance(usage, dict):
        return "unavailable"
    for key in ("prompt_tokens", "total_tokens"):
        if isinstance(usage.get(key), int) and not isinstance(usage.get(key), bool):
            return usage[key]
    return "unavailable"


def post_embeddings(
    texts: list[str],
    *,
    endpoint: str,
    token: str,
    send_enabled: bool,
    budget: CallBudget,
    phase_a_enabled: bool = PHASE_A_ENABLED,
    l2_blocked: bool | None = None,
    transport=None,
    allow_network: bool = False,
    timeout: float = 90,
    model: str = API_MODEL,
    slot: str = "L1",
) -> dict:
    if l2_blocked is None:
        l2_blocked = l2_is_blocked()
    reason = embedding_block_reason(
        texts,
        endpoint=endpoint,
        token=token,
        send_enabled=send_enabled,
        model=model,
        phase_a_enabled=phase_a_enabled,
        l2_blocked=l2_blocked,
        budget=budget,
        slot=slot,
    )
    if reason is not None:
        raise AdapterError(reason)
    if transport is None and allow_network is not True:
        raise AdapterError("NETWORK_NOT_AUTHORIZED")
    budget.reserve_embedding(len(texts))
    body = json.dumps({"model": model, "input": list(texts)}, ensure_ascii=False).encode("utf-8")
    headers = {"Authorization": "Bearer " + token, "Content-Type": "application/json"}
    sender = transport or _default_transport
    started = datetime.now(timezone.utc)
    try:
        status, payload = sender("POST", APPROVED_EMBEDDINGS_URL, body, headers, timeout)
    except AdapterError:
        raise
    except TimeoutError:
        raise AdapterError("REQUEST_TIMEOUT") from None
    elapsed_ms = (datetime.now(timezone.utc) - started).total_seconds() * 1000
    if status == 401:
        raise AdapterError("HTTP_401")
    if status == 500:
        raise AdapterError("HTTP_500")
    if status != 200:
        raise AdapterError("HTTP_" + str(status))
    parsed = parse_embedding_response(payload, texts, expected_model=model)
    parsed.update({
        "httpStatus": status,
        "elapsedMs": elapsed_ms,
        "requestedAt": started.isoformat(),
        "tokenCount": _token_count(parsed.get("usage")),
        "countsAsRealCall": transport is None and allow_network is True,
        "httpFixture": transport is not None,
        "optionalParametersSent": [],
        "authorization": "present",
        "slot": slot,
        "apiModel": model,
        "publishesMatch": False,
    })
    return parsed


def frozen_l3_allowlist() -> set[str]:
    """Texts the frozen L3 plan may send. The smoke allowlist stays separate."""
    plan = json.loads((_root() / "datasets/b04-c022/l3/request-plan.json").read_text(encoding="utf-8"))
    texts = {row["text"] for row in plan["batchesAreDigests"] if isinstance(row.get("text"), str) and row["text"]}
    continuity = plan.get("continuityText")
    if isinstance(continuity, str) and continuity:
        texts.add(continuity)
    return texts


def post_l3_embeddings(
    texts: list[str],
    *,
    endpoint: str,
    token: str,
    send_enabled: bool,
    budget: CallBudget,
    model: str,
    slot: str,
    transport=None,
    allow_network: bool = False,
    timeout: float = 90,
) -> dict:
    """Send one frozen L3 batch. No retry, no redirect, no text outside the plan."""
    entry = MODEL_REGISTRY.get(slot)
    if entry is None or model != entry["apiModelId"] or entry["outputType"] != "DENSE":
        raise AdapterError("MODEL_NOT_APPROVED")
    if send_enabled is not True:
        raise AdapterError("SEND_DISABLED")
    if endpoint.rstrip("/") != APPROVED_ENDPOINT:
        raise AdapterError("ENDPOINT_NOT_APPROVED")
    if not isinstance(token, str) or token.strip() == "":
        raise AdapterError("API_KEY_MISSING")
    if PHASE_A_ENABLED is not False:
        raise AdapterError("PHASE_A_ENABLED")
    if not isinstance(texts, list) or not texts or len(texts) > 8:
        raise AdapterError("BATCH_NOT_ALLOWED")
    allowed = frozen_l3_allowlist()
    for text in texts:
        try:
            preflight_text(text)
        except Exception:
            raise AdapterError("TEXT_NOT_IN_FROZEN_PLAN") from None
        if text not in allowed:
            raise AdapterError("TEXT_NOT_IN_FROZEN_PLAN")
    if transport is None and allow_network is not True:
        raise AdapterError("NETWORK_NOT_AUTHORIZED")
    budget.reserve_embedding(len(texts))
    body = json.dumps({"model": model, "input": list(texts)}, ensure_ascii=False).encode("utf-8")
    headers = {"Authorization": "Bearer " + token, "Content-Type": "application/json"}
    sender = transport or _default_transport
    started = datetime.now(timezone.utc)
    try:
        status, payload = sender("POST", APPROVED_EMBEDDINGS_URL, body, headers, timeout)
    except AdapterError:
        raise
    except TimeoutError:
        raise AdapterError("REQUEST_TIMEOUT") from None
    elapsed_ms = (datetime.now(timezone.utc) - started).total_seconds() * 1000
    if status == 401:
        raise AdapterError("HTTP_401")
    if status == 500:
        raise AdapterError("HTTP_500")
    if status != 200:
        raise AdapterError("HTTP_" + str(status))
    parsed = parse_embedding_response(payload, texts, expected_model=model)
    parsed.update({
        "httpStatus": status,
        "elapsedMs": elapsed_ms,
        "requestedAt": started.isoformat(),
        "tokenCount": _token_count(parsed.get("usage")),
        "countsAsRealCall": transport is None and allow_network is True,
        "httpFixture": transport is not None,
        "optionalParametersSent": [],
        "authorization": "present",
        "slot": slot,
        "apiModel": model,
        "publishesMatch": False,
    })
    return parsed


def get_health(*, endpoint: str, send_enabled: bool, budget: CallBudget, transport=None, allow_network: bool = False, timeout: float = 30) -> dict:
    if send_enabled is not True:
        raise AdapterError("SEND_DISABLED")
    if endpoint.rstrip("/") != APPROVED_ENDPOINT:
        raise AdapterError("ENDPOINT_NOT_APPROVED")
    if transport is None and allow_network is not True:
        raise AdapterError("NETWORK_NOT_AUTHORIZED")
    budget.health_checks += 1
    sender = transport or _default_transport
    started = datetime.now(timezone.utc)
    try:
        status, payload = sender("GET", APPROVED_HEALTH_URL, None, {}, timeout)
    except AdapterError:
        raise
    except TimeoutError:
        raise AdapterError("REQUEST_TIMEOUT") from None
    elapsed_ms = (datetime.now(timezone.utc) - started).total_seconds() * 1000
    text = payload.decode("utf-8", errors="replace")[:4000]
    parsed = None
    try:
        loaded = json.loads(text)
        if isinstance(loaded, dict):
            parsed = _redact(loaded)
    except json.JSONDecodeError:
        parsed = None
    return {
        "httpStatus": status,
        "elapsedMs": elapsed_ms,
        "requestedAt": started.isoformat(),
        "body": parsed if parsed is not None else _redact(text),
        "countsAsRealCall": False,
        "httpFixture": transport is not None,
        "publishesMatch": False,
    }


def auth_probe(
    *,
    mode: str,
    endpoint: str,
    token: str,
    send_enabled: bool,
    budget: CallBudget,
    transport=None,
    allow_network: bool = False,
    timeout: float = 90,
    model: str = API_MODEL,
) -> dict:
    if mode not in {"missing", "wrong"}:
        raise AdapterError("AUTH_PROBE_MODE")
    if send_enabled is not True:
        raise AdapterError("SEND_DISABLED")
    if endpoint.rstrip("/") != APPROVED_ENDPOINT:
        raise AdapterError("ENDPOINT_NOT_APPROVED")
    if transport is None and allow_network is not True:
        raise AdapterError("NETWORK_NOT_AUTHORIZED")
    budget.auth_negative_requests += 1
    headers = {"Content-Type": "application/json"}
    if mode == "wrong":
        headers["Authorization"] = "Bearer " + WRONG_PROBE_TOKEN
    body = json.dumps({"model": model, "input": [SINGLE_TEXT]}, ensure_ascii=False).encode("utf-8")
    sender = transport or _default_transport
    started = datetime.now(timezone.utc)
    try:
        status, payload = sender("POST", APPROVED_EMBEDDINGS_URL, body, headers, timeout)
    except AdapterError:
        raise
    except TimeoutError:
        raise AdapterError("REQUEST_TIMEOUT") from None
    snippet = _redact(payload.decode("utf-8", errors="replace")[:300])
    return {
        "mode": mode,
        "httpStatus": status,
        "elapsedMs": (datetime.now(timezone.utc) - started).total_seconds() * 1000,
        "requestedAt": started.isoformat(),
        "bodySnippet": snippet,
        "vectorRetained": False,
        "countsAsRealCall": False,
        "httpFixture": transport is not None,
        "publishesMatch": False,
    }


def _pair_stability(rows: list[dict]) -> dict:
    pairs = []
    passed = True
    for left_at, left in enumerate(rows):
        for right in rows[left_at + 1:]:
            stats = compare_vectors(left["embedding"], right["embedding"])
            stats["left"] = left["label"]
            stats["right"] = right["label"]
            norm_ok = abs(left["l2Norm"] - 1.0) <= NORMALIZATION_TOLERANCE and abs(right["l2Norm"] - 1.0) <= NORMALIZATION_TOLERANCE
            stats["withinPredeclaredTolerance"] = (
                stats["maxAbsoluteError"] <= REPEAT_MAX_ABS_ERROR
                and stats["cosine"] >= REPEAT_COSINE_MIN
                and norm_ok
            )
            if stats["withinPredeclaredTolerance"] is not True:
                passed = False
            pairs.append(stats)
    return {
        "tolerances": {
            "normalizationAbsoluteErrorMax": NORMALIZATION_TOLERANCE,
            "repeatCosineMin": REPEAT_COSINE_MIN,
            "repeatMaxAbsoluteError": REPEAT_MAX_ABS_ERROR,
            "declaredBeforeRequests": True,
            "semanticQualityMetric": False,
        },
        "pairs": pairs,
        "passed": bool(pairs) and passed,
    }


def _matrix(rows: list[dict]) -> dict:
    labels = [row["label"] for row in rows]
    values = []
    for left in rows:
        values.append([cosine_similarity(left["embedding"], right["embedding"]) for right in rows])
    return {
        "labels": labels,
        "cosine": values,
        "kind": "DIAGNOSTIC_SMOKE",
        "notRelationshipGold": True,
        "notRetrievalAcceptance": True,
        "publishesMatch": False,
    }


def _gates(result: dict) -> dict:
    health = result.get("health")
    health_ok = isinstance(health, dict) and health.get("httpStatus") == 200
    auth = result.get("auth") or {}
    negatives_ok = auth.get("missing", {}).get("httpStatus") == 401 and auth.get("wrong", {}).get("httpStatus") == 401
    vectors = result.get("vectors") or []
    correct_key = any(row.get("requestId", "").endswith("L1-T03") and row.get("numericStatus") == "VALID" for row in vectors)
    embedding_ok = bool(vectors) and all(row.get("numericStatus") == "VALID" and row.get("embeddingDimension") == L1_DIMENSION for row in vectors)
    normalization_ok = bool(vectors) and all(row.get("normalizationStatus") == "NATIVE_UNIT" for row in vectors)
    stability = result.get("stability") or {}
    matrix = result.get("similarity")
    if not isinstance(health, dict):
        connectivity = "BLOCKED"
    else:
        connectivity = "PASS" if health_ok else "FAIL"
    if not auth:
        authentication = "BLOCKED"
    elif negatives_ok and correct_key:
        authentication = "PASS"
    else:
        authentication = "FAIL"
    gates = {
        "connectivity": connectivity,
        "authentication": authentication,
        "modelIdentity": "UNVERIFIED",
        "embedding": "PASS" if embedding_ok else ("BLOCKED" if not vectors else "FAIL"),
        "normalization": "PASS" if normalization_ok else ("BLOCKED" if not vectors else "FAIL"),
        "stability": "PASS" if stability.get("passed") is True else ("BLOCKED" if not stability.get("pairs") else "FAIL"),
        "knowledgeProjection": "UNIT_TEST",
        "semanticSmoke": "COMPLETED_NOT_ACCEPTANCE" if matrix else "BLOCKED",
    }
    necessary = ("connectivity", "authentication", "embedding", "normalization", "stability")
    if any(gates[name] == "FAIL" for name in necessary):
        overall = "FAIL"
    elif any(gates[name] != "PASS" for name in necessary) or gates["modelIdentity"] != "PASS":
        overall = "PARTIAL"
    else:
        overall = "PASS"
    gates["overall"] = overall
    return gates


def execute_frozen_plan(
    *,
    allow_network: bool = False,
    transport=None,
    endpoint: str | None = None,
    token: str | None = None,
    send_enabled: bool | None = None,
    budget: CallBudget | None = None,
) -> dict:
    """Run the frozen list once. Failures stop the list and do not add calls."""
    if allow_network is True and transport is not None:
        raise AdapterError("NETWORK_AND_FIXTURE_MIXED")
    if allow_network is not True and transport is None:
        raise AdapterError("NETWORK_NOT_AUTHORIZED")
    if endpoint is None:
        endpoint = os.environ.get(ENDPOINT_ENV, "")
    if token is None:
        token = os.environ.get(API_KEY_ENV, "")
    if send_enabled is None:
        send_enabled = os.environ.get(SEND_ENV) == "true"
    budget = budget or CallBudget()
    run_id = "b04-c022-l11-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    result = {
        "runId": run_id,
        "instructionMode": INSTRUCTION_MODE,
        "q1Executed": False,
        "plan": frozen_embedding_plan(),
        "health": None,
        "auth": {},
        "steps": [],
        "vectors": [],
        "stopped": None,
        "httpFixture": transport is not None,
        "publishesMatch": False,
        "phaseA": PHASE_A_ENABLED,
        "l2": "BLOCKED" if l2_is_blocked() else "NOT_BLOCKED",
    }
    try:
        result["health"] = get_health(
            endpoint=endpoint,
            send_enabled=send_enabled,
            budget=budget,
            transport=transport,
            allow_network=allow_network,
        )
        if result["health"]["httpStatus"] != 200:
            result["stopped"] = "HEALTH_NOT_OK"
            return _finish(result, budget)
        for mode in ("missing", "wrong"):
            result["auth"][mode] = auth_probe(
                mode=mode,
                endpoint=endpoint,
                token=token,
                send_enabled=send_enabled,
                budget=budget,
                transport=transport,
                allow_network=allow_network,
            )
            if result["auth"][mode]["httpStatus"] != 401:
                result["stopped"] = "AUTH_NEGATIVE_UNEXPECTED"
                return _finish(result, budget)
        for step in result["plan"]:
            response = post_embeddings(
                step["texts"],
                endpoint=endpoint,
                token=token,
                send_enabled=send_enabled,
                budget=budget,
                transport=transport,
                allow_network=allow_network,
            )
            result["steps"].append({"id": step["id"], "httpStatus": response["httpStatus"], "elapsedMs": response["elapsedMs"]})
            for role, vector in zip(step["roles"], response["vectors"]):
                result["vectors"].append({
                    "runId": run_id,
                    "requestId": run_id + "-" + step["id"],
                    "stepId": step["id"],
                    "label": role["label"],
                    "role": role["role"],
                    "text": step["texts"][vector["responseIndex"]],
                    "projectionDigest": role.get("projectionDigest"),
                    "projectionType": role.get("projectionType"),
                    "ownerId": role.get("ownerId"),
                    "modelId": L1_MODEL_ID,
                    "apiModel": API_MODEL,
                    "responseModel": response["responseModel"],
                    "modelRevision": "UNVERIFIED",
                    "embeddingDimension": vector["embeddingDimension"],
                    "embedding": vector["embedding"],
                    "rawVectorDigest": vector["rawVectorDigest"],
                    "normalizationStatus": vector["normalizationStatus"],
                    "l2Norm": vector["l2Norm"],
                    "tokenCount": response["tokenCount"],
                    "elapsedMs": response["elapsedMs"],
                    "requestedAt": response["requestedAt"],
                    "responseIndex": vector["responseIndex"],
                    "modelIdentityStatus": "UNVERIFIED",
                    "numericStatus": "VALID",
                    "countsAsRealCall": response["countsAsRealCall"],
                    "publishesMatch": False,
                })
    except AdapterError as exc:
        result["stopped"] = exc.code
    return _finish(result, budget)


def _finish(result: dict, budget: CallBudget) -> dict:
    repeats = [row for row in result["vectors"] if row["stepId"] in {"L1-T03", "L1-T04-A", "L1-T04-B"}]
    semantic = [row for row in result["vectors"] if row["stepId"] == "L1-T05"]
    result["stability"] = _pair_stability(repeats) if len(repeats) >= 2 else {"pairs": [], "passed": False}
    result["similarity"] = _matrix(semantic) if len(semantic) == 6 else None
    fixtures = [row for row in result["vectors"] if row["stepId"] == "L1-T06"]
    result["fixtureCheck"] = {
        "count": len(fixtures),
        "emptyTextSent": any(row["text"] == "" for row in fixtures),
        "indexes": [row["responseIndex"] for row in fixtures],
        "projectionTypes": sorted({row["projectionType"] for row in fixtures if row.get("projectionType")}),
        "digestMatchesRole": all(row.get("projectionDigest") for row in fixtures if row["role"] == "PROJECTION_FIXTURE"),
        "repeatDigest": [row["rawVectorDigest"] for row in fixtures if row["role"] in {"PROJECTION_FIXTURE", "PROJECTION_FIXTURE_REPEAT"} and row["label"].startswith("c022-fixture-musician:PERSONA_DOCUMENT")],
    }
    result["counts"] = budget.snapshot()
    result["counts"]["thirdPartyCloudModelRequests"] = 0
    result["gates"] = _gates(result)
    result["modelIdentity"] = {
        "status": "UNVERIFIED",
        "apiModelObservedOnlyIfPresent": result["vectors"][0]["responseModel"] if result["vectors"] else None,
        "repositoryModel": L1_MODEL_ID,
        "targetRevision": L1_REVISION,
        "targetWeightSha256": L1_WEIGHT_SHA256,
        "targetTokenizerSha256": L1_TOKENIZER_SHA256,
        "targetsAreNotServerObservations": True,
        "responseModelProvesWeights": False,
        "healthObservation": result.get("health"),
        "missingOnThisMachine": [
            "model repository id from the loaded files",
            "model revision from the loaded files",
            "local SHA-256 of the weight file",
            "local SHA-256 of tokenizer.json",
            "inference framework",
            "inference dtype",
            "pooling",
            "server-reported normalization setting",
            "maximum input tokens",
            "silent truncation",
            "quantization",
        ],
        "publishesMatch": False,
    }
    return result


def windows_collection_commands() -> str:
    return "\n".join([
        "# Run on the Windows host that loaded the model. Do not print the API key.",
        "nvidia-smi",
        "Get-CimInstance Win32_VideoController | Select-Object Name, AdapterRAM",
        "Get-FileHash -Algorithm SHA256 <path-to-the-loaded-weight-file>",
        "Get-FileHash -Algorithm SHA256 <path-to-the-loaded-tokenizer.json>",
        "# Record the revision the process loaded, the framework, dtype, pooling,",
        "# normalization, max tokens, truncation, and quantization from that process.",
        "# Target revision 97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3 is a reference, not an observation.",
    ])


def write_assets(result: dict, *, dataset_dir: Path, report_dir: Path) -> None:
    if result.get("httpFixture") is True:
        raise AdapterError("FIXTURE_HTTP_IS_NOT_AN_EXPERIMENT")
    dataset_dir.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "runId": result["runId"],
        "approvedEndpoint": APPROVED_ENDPOINT,
        "apiModel": API_MODEL,
        "repositoryModel": L1_MODEL_ID,
        "instructionMode": INSTRUCTION_MODE,
        "q1": {"status": "NOT_EXECUTED", "intendedUse": "R2 taste query against a persona document", "templateChanged": False},
        "plan": [{key: value for key, value in step.items() if key != "texts"} | {"texts": step["texts"]} for step in result["plan"]],
        "phaseA": False,
        "l2": result["l2"],
        "budget": {"maxEmbeddingRequests": MAX_EMBEDDING_REQUESTS, "maxEncodedTexts": MAX_ENCODED_TEXTS},
        "publishesMatch": False,
    }
    embeddings = {
        "runId": result["runId"],
        "vectors": result["vectors"],
        "publishesMatch": False,
        "httpFixture": False,
    }
    files = {
        dataset_dir / "manifest.json": manifest,
        dataset_dir / "embeddings.json": embeddings,
        report_dir / "B04-C02.2-L1.1-MODEL-IDENTITY.json": result["modelIdentity"],
        report_dir / "B04-C02.2-L1.1-REQUEST-LEDGER.json": {
            "runId": result["runId"],
            "counts": result["counts"],
            "health": result["health"],
            "auth": result["auth"],
            "steps": result["steps"],
            "stopped": result["stopped"],
            "publishesMatch": False,
        },
        report_dir / "B04-C02.2-L1.1-VECTOR-VALIDATION.json": {
            "runId": result["runId"],
            "vectors": [
                {key: value for key, value in row.items() if key != "embedding"}
                for row in result["vectors"]
            ],
            "publishesMatch": False,
        },
        report_dir / "B04-C02.2-L1.1-SIMILARITY-MATRIX.json": result["similarity"] or {"status": "NOT_RUN", "publishesMatch": False},
        report_dir / "B04-C02.2-L1.1-STABILITY-REPORT.json": result["stability"],
    }
    for path, payload in files.items():
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def l21_request_plan() -> list[dict]:
    """Frozen L2 smoke plus one L1 continuity request. Nothing is added after results."""
    steps = []
    for step in frozen_embedding_plan():
        copied = {key: value for key, value in step.items()}
        copied["slot"] = "L2"
        copied["model"] = L2_API_MODEL
        steps.append(copied)
    steps.append({
        "id": "L1-CONTINUITY",
        "slot": "L1",
        "model": API_MODEL,
        "texts": [SINGLE_TEXT],
        "roles": [{"label": "L1-CONTINUITY", "role": "CONTINUITY", "projectionDigest": None, "projectionType": None}],
    })
    return steps


def within_model_cosine(left: dict, right: dict) -> float:
    if left.get("apiModel") != right.get("apiModel") or not left.get("apiModel"):
        raise AdapterError("CROSS_MODEL_COSINE_FORBIDDEN")
    return cosine_similarity(left["embedding"], right["embedding"])


def get_model_info(*, endpoint: str, token: str, send_enabled: bool, budget: CallBudget, transport=None, allow_network: bool = False, timeout: float = 30) -> dict:
    if send_enabled is not True:
        raise AdapterError("SEND_DISABLED")
    if endpoint.rstrip("/") != APPROVED_ENDPOINT:
        raise AdapterError("ENDPOINT_NOT_APPROVED")
    if transport is None and allow_network is not True:
        raise AdapterError("NETWORK_NOT_AUTHORIZED")
    budget.identity_reads += 1
    headers = {"Authorization": "Bearer " + token} if token else {}
    sender = transport or _default_transport
    started = datetime.now(timezone.utc)
    try:
        status, payload = sender("GET", MODEL_INFO_URL, None, headers, timeout)
    except AdapterError:
        raise
    except TimeoutError:
        raise AdapterError("REQUEST_TIMEOUT") from None
    text = _redact(payload.decode("utf-8", errors="replace")[:4000])
    parsed = None
    try:
        loaded = json.loads(text)
        if isinstance(loaded, dict):
            parsed = _redact(loaded)
    except json.JSONDecodeError:
        parsed = None
    return {
        "httpStatus": status,
        "present": status == 200 and isinstance(parsed, dict),
        "elapsedMs": (datetime.now(timezone.utc) - started).total_seconds() * 1000,
        "requestedAt": started.isoformat(),
        "body": parsed if parsed is not None else text,
        "countsAsRealCall": False,
        "publishesMatch": False,
    }


def _slot_rows(result: dict, slot: str) -> list[dict]:
    return [row for row in result["vectors"] if row.get("slot") == slot]


def execute_l21_smoke(
    *,
    allow_network: bool = False,
    transport=None,
    endpoint: str | None = None,
    token: str | None = None,
    l1_send_enabled: bool | None = None,
    l2_send_enabled: bool | None = None,
    l1_budget: CallBudget | None = None,
    l2_budget: CallBudget | None = None,
) -> dict:
    """Run the frozen L2.1 list once. A failure stops the list."""
    if allow_network is True and transport is not None:
        raise AdapterError("NETWORK_AND_FIXTURE_MIXED")
    if allow_network is not True and transport is None:
        raise AdapterError("NETWORK_NOT_AUTHORIZED")
    if endpoint is None:
        endpoint = os.environ.get(L2_ENDPOINT_ENV) or os.environ.get(ENDPOINT_ENV, "")
    if token is None:
        token = os.environ.get(L2_API_KEY_ENV) or os.environ.get(API_KEY_ENV, "")
    if l2_send_enabled is None:
        l2_send_enabled = os.environ.get(L2_SEND_ENV) == "true"
    if l1_send_enabled is None:
        l1_send_enabled = os.environ.get(SEND_ENV) == "true"
    l1_budget = l1_budget or CallBudget()
    l2_budget = l2_budget or CallBudget()
    run_id = "b04-c022-l21-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    result = {
        "runId": run_id,
        "instructionMode": INSTRUCTION_MODE,
        "q1Executed": False,
        "plan": l21_request_plan(),
        "health": None,
        "modelInfo": None,
        "auth": {},
        "steps": [],
        "vectors": [],
        "stopped": None,
        "httpFixture": transport is not None,
        "publishesMatch": False,
        "phaseA": PHASE_A_ENABLED,
        "registryEnabled": {slot: entry["enabled"] for slot, entry in MODEL_REGISTRY.items()},
    }
    try:
        result["health"] = get_health(
            endpoint=endpoint,
            send_enabled=l2_send_enabled,
            budget=l2_budget,
            transport=transport,
            allow_network=allow_network,
        )
        if result["health"]["httpStatus"] != 200:
            result["stopped"] = "HEALTH_NOT_OK"
            return _finish_l21(result, l1_budget, l2_budget)
        result["modelInfo"] = get_model_info(
            endpoint=endpoint,
            token=token,
            send_enabled=l2_send_enabled,
            budget=l2_budget,
            transport=transport,
            allow_network=allow_network,
        )
        for mode in ("missing", "wrong"):
            result["auth"][mode] = auth_probe(
                mode=mode,
                endpoint=endpoint,
                token=token,
                send_enabled=l2_send_enabled,
                budget=l2_budget,
                transport=transport,
                allow_network=allow_network,
                model=L2_API_MODEL,
            )
            if result["auth"][mode]["httpStatus"] != 401:
                result["stopped"] = "AUTH_NEGATIVE_UNEXPECTED"
                return _finish_l21(result, l1_budget, l2_budget)
        for step in result["plan"]:
            budget = l2_budget if step["slot"] == "L2" else l1_budget
            send_enabled = l2_send_enabled if step["slot"] == "L2" else l1_send_enabled
            response = post_embeddings(
                step["texts"],
                endpoint=endpoint,
                token=token,
                send_enabled=send_enabled,
                budget=budget,
                transport=transport,
                allow_network=allow_network,
                model=step["model"],
                slot=step["slot"],
            )
            result["steps"].append({
                "id": step["id"],
                "slot": step["slot"],
                "model": step["model"],
                "httpStatus": response["httpStatus"],
                "elapsedMs": response["elapsedMs"],
                "responseModel": response["responseModel"],
            })
            for role, vector in zip(step["roles"], response["vectors"]):
                result["vectors"].append({
                    "runId": run_id,
                    "requestId": run_id + "-" + step["id"],
                    "stepId": step["id"],
                    "slot": step["slot"],
                    "label": role["label"],
                    "role": role["role"],
                    "text": step["texts"][vector["responseIndex"]],
                    "projectionDigest": role.get("projectionDigest"),
                    "projectionType": role.get("projectionType"),
                    "ownerId": role.get("ownerId"),
                    "modelId": registry_entry(step["slot"])["repositoryId"],
                    "apiModel": step["model"],
                    "responseModel": response["responseModel"],
                    "modelRevision": "UNVERIFIED",
                    "embeddingDimension": vector["embeddingDimension"],
                    "embedding": vector["embedding"],
                    "rawVectorDigest": vector["rawVectorDigest"],
                    "normalizationStatus": vector["normalizationStatus"],
                    "l2Norm": vector["l2Norm"],
                    "tokenCount": response["tokenCount"],
                    "elapsedMs": response["elapsedMs"],
                    "requestedAt": response["requestedAt"],
                    "responseIndex": vector["responseIndex"],
                    "modelIdentityStatus": "UNVERIFIED",
                    "outputType": "DENSE",
                    "numericStatus": "VALID",
                    "countsAsRealCall": response["countsAsRealCall"],
                    "historicalL11Vector": False,
                    "publishesMatch": False,
                })
    except AdapterError as exc:
        result["stopped"] = exc.code
    return _finish_l21(result, l1_budget, l2_budget)


def _matrix_for(rows: list[dict]) -> dict | None:
    if len(rows) != 6:
        return None
    return {
        "labels": [row["label"] for row in rows],
        "apiModel": rows[0]["apiModel"],
        "cosine": [[within_model_cosine(left, right) for right in rows] for left in rows],
        "kind": "DIAGNOSTIC_SMOKE",
        "notRelationshipGold": True,
        "notCrossModel": True,
        "notRetrievalAcceptance": True,
        "publishesMatch": False,
    }


def _finish_l21(result: dict, l1_budget: CallBudget, l2_budget: CallBudget) -> dict:
    l2_rows = _slot_rows(result, "L2")
    l1_rows = _slot_rows(result, "L1")
    l2_repeats = [row for row in l2_rows if row["stepId"] in {"L1-T03", "L1-T04-A", "L1-T04-B"}]
    l2_semantic = [row for row in l2_rows if row["stepId"] == "L1-T05"]
    result["stability"] = _pair_stability(l2_repeats) if len(l2_repeats) >= 2 else {"pairs": [], "passed": False}
    result["similarity"] = _matrix_for(l2_semantic)
    continuity = next((row for row in l1_rows if row["stepId"] == "L1-CONTINUITY"), None)
    result["l1Continuity"] = {
        "requested": True,
        "observed": continuity is not None,
        "outputDigestMatchesFrozenL11": bool(continuity and continuity["rawVectorDigest"] == FROZEN_L11_SINGLE_DIGEST),
        "frozenDigest": FROZEN_L11_SINGLE_DIGEST,
        "observedDigest": None if continuity is None else continuity["rawVectorDigest"],
        "identityStatus": "UNVERIFIED",
        "historicalVectorsReassigned": False,
    }
    fixtures = [row for row in l2_rows if row["stepId"] == "L1-T06"]
    result["fixtureCheck"] = {
        "count": len(fixtures),
        "emptyTextSent": any(row["text"] == "" for row in fixtures),
        "indexes": [row["responseIndex"] for row in fixtures],
        "projectionTypes": sorted({row["projectionType"] for row in fixtures if row.get("projectionType")}),
        "publishesMatch": False,
    }
    result["counts"] = {
        "L1": l1_budget.snapshot(),
        "L2": l2_budget.snapshot(),
        "combinedEmbeddingRequests": l1_budget.embedding_requests + l2_budget.embedding_requests,
        "combinedEncodedTexts": l1_budget.encoded_texts + l2_budget.encoded_texts,
        "thirdPartyCloudModelRequests": 0,
    }
    l2_norms_ok = bool(l2_rows) and all(row["normalizationStatus"] == "NATIVE_UNIT" for row in l2_rows)
    l2_numeric_ok = bool(l2_rows) and all(row["numericStatus"] == "VALID" and row["embeddingDimension"] == 1024 for row in l2_rows)
    result["gates"] = {
        "l1Connectivity": "PASS" if result.get("health", {}) and result["health"].get("httpStatus") == 200 else "BLOCKED",
        "l1ModelIdentity": "UNVERIFIED",
        "l1Embedding": "OUTPUT_MATCHES_FROZEN_DIGEST" if result["l1Continuity"]["outputDigestMatchesFrozenL11"] else ("BLOCKED" if continuity is None else "OUTPUT_DIFFERS_FROM_FROZEN"),
        "l1Normalization": "BLOCKED" if continuity is None else ("PASS" if continuity["normalizationStatus"] == "NATIVE_UNIT" else "FAIL"),
        "l1Stability": "NOT_RERUN",
        "l2Connectivity": "PASS" if result.get("health", {}) and result["health"].get("httpStatus") == 200 else "BLOCKED",
        "l2ModelIdentity": "UNVERIFIED",
        "l2Embedding": "PASS" if l2_numeric_ok else ("BLOCKED" if not l2_rows else "FAIL"),
        "l2Normalization": "PASS" if l2_norms_ok else ("BLOCKED" if not l2_rows else "FAIL"),
        "l2Stability": "PASS" if result["stability"].get("passed") is True else ("BLOCKED" if not result["stability"].get("pairs") else "FAIL"),
        "knowledgeProjection": "UNIT_TEST",
        "modelIsolation": "PASS" if result["similarity"] and result["similarity"].get("notCrossModel") is True else "BLOCKED",
        "semanticSmoke": "COMPLETED_NOT_ACCEPTANCE" if result["similarity"] else "BLOCKED",
        "formalC2": "NOT_RUN",
        "overall": "PARTIAL",
    }
    if any(result["gates"][name] == "FAIL" for name in ("l2Embedding", "l2Normalization", "l2Stability")):
        result["gates"]["overall"] = "FAIL"
    result["modelIdentity"] = {
        "L1": registry_entry("L1"),
        "L2": registry_entry("L2"),
        "healthObservation": result.get("health"),
        "modelInfoObservation": result.get("modelInfo"),
        "responseModelIsNotWeightProof": True,
        "windowsLocalHashes": "UNVERIFIED",
        "publishesMatch": False,
    }
    return result


def main() -> int:
    if os.environ.get(SEND_ENV) != "true" or not os.environ.get(ENDPOINT_ENV) or not os.environ.get(API_KEY_ENV):
        print("L1 send is not enabled. Set the endpoint, the key, and DITTO_L1_EMBEDDING_SEND_ENABLED=true in this process. The key is not read from the repository.")
        return 2
    result = execute_frozen_plan(allow_network=True)
    root = _root()
    write_assets(result, dataset_dir=root / "datasets/b04-c022/l1.1", report_dir=root / "reports")
    print(json.dumps({"runId": result["runId"], "stopped": result["stopped"], "counts": result["counts"], "gates": result["gates"]}, ensure_ascii=False))
    return 0 if result["stopped"] is None else 1


if __name__ == "__main__":
    raise SystemExit(main())
