"""Paired call plan. This preparation stage cannot send the plan."""

from __future__ import annotations

import os
import random

from experiment.lite import CALLS_AUTHORIZED

MODELS = ("LongCat-2.5", "deepseek-flash")
ARMS = ("P0", "P1-Lite")
ORDER_SEED = 20261130
MAX_TOKENS = 2000
HISTORICAL_INPUT_TOKENS = {
    "LongCat-2.5": {"P0": 6479, "P1": 79535, "calls": 12},
    "deepseek-flash": {"P0": 6724, "P1": 82948, "calls": 12},
}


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
        slot["fallback"] = False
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
        "p0PromptId": "b03a-extract-v1",
        "p2": "NOT_RUN",
        "callsAuthorized": False,
        "executedCalls": 0,
        "transportTimeoutSeconds": 150,
        "contextWindow": "unavailable",
        "fee": "unavailable",
    }


def execute_calls() -> None:
    authorized = CALLS_AUTHORIZED and os.environ.get("B03A41_CALLS_AUTHORIZED") == "yes"
    if not authorized:
        raise RuntimeError("model calls are not authorized")
    raise RuntimeError("the call client is not included in the preparation stage")


def p2_request() -> None:
    raise RuntimeError("P2 is not part of B03-A4.1")
