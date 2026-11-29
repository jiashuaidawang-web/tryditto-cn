"""Prepare a paired run. Calling a model is refused until a later explicit authorization."""

from __future__ import annotations

import random

from experiment import MODEL_CALLS_AUTHORIZED

MODELS = ("LongCat-2.5", "deepseek-flash")
ARMS = ("P0", "P1")
ORDER_SEED = 20261129
MAX_TOKENS = 2000


def call_plan(sample_ids: list[str]) -> list[dict]:
    slots = [
        {"sampleId": sample_id, "model": model, "arm": arm}
        for sample_id in sample_ids
        for model in MODELS
        for arm in ARMS
    ]
    random.Random(ORDER_SEED).shuffle(slots)
    for index, slot in enumerate(slots):
        slot["sequence"] = index
        slot["independentContext"] = True
        slot["retry"] = False
    return slots


def call_config() -> dict:
    return {
        "models": list(MODELS),
        "arms": list(ARMS),
        "temperature": 0,
        "maxTokens": MAX_TOKENS,
        "responseFormat": "json_object",
        "thinking": "disabled",
        "retry": False,
        "fallback": False,
        "orderSeed": ORDER_SEED,
        "p2": "NOT_RUN",
        "callsAuthorized": False,
        "executedCalls": 0,
        "providerSeedParameter": "not added; B03-A client did not send one",
        "contextWindow": "unavailable",
    }


def execute_calls() -> None:
    if not MODEL_CALLS_AUTHORIZED:
        raise RuntimeError("model calls are not authorized")
    raise RuntimeError("the authorized runner is not implemented in this preparation stage")


def p2_request() -> None:
    raise RuntimeError("P2 is not authorized and must not call a model")
