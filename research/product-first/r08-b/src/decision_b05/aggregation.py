"""Bidirectional utility aggregation arms."""

from __future__ import annotations

import math

from decision_b05.constants import AGGREGATION_ARMS, IMBALANCE_LAMBDA, VALUE_MAX, VALUE_MIN


def _clip(value: float) -> float:
    return max(VALUE_MIN, min(VALUE_MAX, value))


def aggregate_pair(u, v, arm: str, *, lambda_: float = IMBALANCE_LAMBDA) -> dict:
    if arm not in AGGREGATION_ARMS:
        return {"arm": arm, "pairUtility": None, "status": "INVALID_ARM", "reasonCodes": ["UNKNOWN_ARM"]}
    if u is None or v is None:
        return {
            "arm": arm,
            "pairUtility": None,
            "status": "UNDEFINED",
            "reasonCodes": ["DIRECTION_UTILITY_UNDEFINED"],
            "u": u,
            "v": v,
            "lambda": lambda_ if arm == "IMBALANCE_PENALTY" else None,
        }
    if not _finite(u) or not _finite(v) or u < 0 or v < 0:
        return {
            "arm": arm,
            "pairUtility": None,
            "status": "UNDEFINED",
            "reasonCodes": ["NON_FINITE_OR_NEGATIVE"],
            "u": u,
            "v": v,
        }

    if arm == "ARITHMETIC":
        value = (u + v) / 2.0
    elif arm == "GEOMETRIC":
        value = math.sqrt(u * v)
    elif arm == "HARMONIC":
        # Both known; if either side is 0 (including both 0), harmonic is 0.
        if u == 0 or v == 0:
            value = 0.0
        else:
            value = 2.0 * u * v / (u + v)
    elif arm == "MIN":
        value = min(u, v)
    else:  # IMBALANCE_PENALTY
        value = (u + v) / 2.0 - float(lambda_) * abs(u - v)

    value = _clip(value)
    if not _finite(value):
        return {
            "arm": arm,
            "pairUtility": None,
            "status": "UNDEFINED",
            "reasonCodes": ["NON_FINITE_RESULT"],
            "u": u,
            "v": v,
        }
    return {
        "arm": arm,
        "pairUtility": value,
        "status": "KNOWN",
        "reasonCodes": [],
        "u": u,
        "v": v,
        "lambda": lambda_ if arm == "IMBALANCE_PENALTY" else None,
        "formulaStatus": "UNVERIFIED",
        "publishesMatch": False,
        "finalRecommendation": False,
    }


def _finite(value) -> bool:
    return isinstance(value, (int, float)) and value == value and abs(value) != float("inf")


def compare_all_arms(u, v, *, lambda_: float = IMBALANCE_LAMBDA) -> dict:
    results = {arm: aggregate_pair(u, v, arm, lambda_=lambda_) for arm in AGGREGATION_ARMS}
    return {
        "u": u,
        "v": v,
        "lambda": lambda_,
        "arms": results,
        "publishesMatch": False,
        "finalRecommendation": False,
    }
