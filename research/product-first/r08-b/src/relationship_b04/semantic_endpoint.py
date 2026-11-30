"""Reserved local embedding endpoint for B04-C02.2.

The Windows service address is supplied later through an environment variable.
This module builds the request and refuses to send it. It never invents a vector.
"""

from __future__ import annotations

import math
import os

from relationship_b04.semantic_projection import preflight_text

L1_MODEL_ID = "Qwen/Qwen3-Embedding-0.6B"
L1_REVISION = "97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3"
L1_TOKENIZER_SHA256 = "def76fb086971c7867b829c23a26261e38d9d74e02139253b38aeb9df8b4b50a"
L1_WEIGHT_SHA256 = "0437e45c94563b09e13cb7a64478fc406947a93cb34a7e05870fc8dcd48e23fd"
L1_DIMENSION = 1024
L2_MODEL_ID = "BAAI/bge-m3"
PHASE_A_ENABLED = False
NETWORK_SEND_ENABLED = False
L1_ENV = "DITTO_L1_EMBEDDING_ENDPOINT"
L2_ENV = "DITTO_L2_EMBEDDING_ENDPOINT"


class EmbeddingUnavailable(RuntimeError):
    """The model did not return a vector. Callers must not fill one in."""


class EmbeddingDeferred(RuntimeError):
    """The request is reserved and was not sent."""


def endpoint_for(slot: str) -> str | None:
    if slot == "PHASE_A" or PHASE_A_ENABLED:
        raise EmbeddingUnavailable("PHASE_A_BLOCKED")
    if slot == "L2":
        raise EmbeddingUnavailable("L2_BLOCKED_UNTIL_L1_PASS")
    if slot != "L1":
        raise EmbeddingUnavailable("UNKNOWN_EMBEDDING_SLOT")
    value = os.environ.get(L1_ENV)
    if value is None or value.strip() == "":
        return None
    return value.strip()


def build_embed_request(texts: list[str], *, model_id: str = L1_MODEL_ID) -> dict:
    if model_id != L1_MODEL_ID:
        raise EmbeddingUnavailable("MODEL_NOT_APPROVED_FOR_THIS_PHASE")
    if not isinstance(texts, list) or not texts:
        raise EmbeddingUnavailable("EMPTY_BATCH")
    for text in texts:
        preflight_text(text)
    return {
        "protocol": "b04-c022-dense-embed-0.1",
        "slot": "L1",
        "modelId": L1_MODEL_ID,
        "modelRevision": L1_REVISION,
        "tokenizerSha256": L1_TOKENIZER_SHA256,
        "weightSha256": L1_WEIGHT_SHA256,
        "expectedDimension": L1_DIMENSION,
        "denseOnly": True,
        "normalize": True,
        "truncation": False,
        "inputs": texts,
        "phaseA": False,
        "publishesMatch": False,
    }


def embed_texts(texts: list[str], *, send: bool = False) -> dict:
    """Prepare one dense request. Sending stays off until a later audited phase."""
    request = build_embed_request(texts)
    endpoint = endpoint_for("L1")
    if endpoint is None:
        raise EmbeddingUnavailable("L1_ENDPOINT_UNSET")
    if send is not True or NETWORK_SEND_ENABLED is not True:
        raise EmbeddingDeferred("L1_REQUEST_RESERVED_NOT_SENT")
    raise EmbeddingUnavailable("L1_NETWORK_SEND_IS_DISABLED")


def validate_vector(vector: object, *, expected_dimension: int = L1_DIMENSION) -> None:
    """Check a returned vector. This function does not create one."""
    if not isinstance(vector, list) or len(vector) != expected_dimension:
        raise EmbeddingUnavailable("DIMENSION_MISMATCH")
    if any(isinstance(item, bool) or not isinstance(item, (int, float)) for item in vector):
        raise EmbeddingUnavailable("VECTOR_NOT_NUMERIC")
    if any(math.isnan(item) for item in vector):
        raise EmbeddingUnavailable("VECTOR_NAN")
    if any(math.isinf(item) for item in vector):
        raise EmbeddingUnavailable("VECTOR_INFINITY")
    norm = math.sqrt(sum(item * item for item in vector))
    if norm == 0:
        raise EmbeddingUnavailable("ZERO_VECTOR")
    if abs(norm - 1.0) > 1e-3:
        raise EmbeddingUnavailable("VECTOR_NOT_NORMALIZED")


def same_embedding_identity(left: dict, right: dict) -> None:
    keys = ("modelId", "modelRevision", "embeddingDimension")
    if any(left.get(key) != right.get(key) for key in keys):
        raise EmbeddingUnavailable("EMBEDDING_IDENTITY_MISMATCH")


def repeat_stable(first: list[float], second: list[float]) -> bool:
    validate_vector(first, expected_dimension=len(first))
    validate_vector(second, expected_dimension=len(first))
    return first == second


def cosine(left: list[float], right: list[float]) -> float:
    validate_vector(left, expected_dimension=len(left))
    validate_vector(right, expected_dimension=len(left))
    return sum(a * b for a, b in zip(left, right))
