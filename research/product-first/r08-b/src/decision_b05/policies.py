"""Personal matching policy registry and validation."""

from __future__ import annotations

from copy import deepcopy

from decision_b05.constants import (
    DIMENSIONS,
    POLICY_IDS,
    POLICY_STATUS,
    POLICY_WEIGHTS,
)


class PolicyValidationError(ValueError):
    """Illegal policy input must be rejected without silent repair."""


def _finite_nonneg(value) -> bool:
    return isinstance(value, (int, float)) and value == value and abs(value) != float("inf") and value >= 0


def validate_policy_weights(weights: dict, *, purpose: str | None = None) -> dict:
    if not isinstance(weights, dict):
        raise PolicyValidationError("WEIGHTS_NOT_OBJECT")
    missing = [dim for dim in DIMENSIONS if dim not in weights]
    if missing:
        raise PolicyValidationError(f"MISSING_DIMENSIONS:{','.join(missing)}")
    unknown = [key for key in weights if key not in DIMENSIONS]
    if unknown:
        raise PolicyValidationError(f"UNKNOWN_DIMENSIONS:{','.join(sorted(unknown))}")
    cleaned = {}
    for dim in DIMENSIONS:
        value = weights[dim]
        if not _finite_nonneg(value):
            raise PolicyValidationError(f"INVALID_WEIGHT:{dim}")
        cleaned[dim] = float(value)
    total = sum(cleaned.values())
    if abs(total - 100.0) > 1e-9 and abs(total - 1.0) > 1e-9:
        raise PolicyValidationError(f"WEIGHT_SUM_INVALID:{total}")
    if total <= 0:
        raise PolicyValidationError("WEIGHT_SUM_ZERO")
    if purpose is not None and purpose not in {"ROMANTIC_MATCH", "FRIENDSHIP_MATCH"}:
        raise PolicyValidationError(f"PURPOSE_UNSUPPORTED:{purpose}")
    return cleaned


def normalize_weights(weights: dict) -> dict:
    validated = validate_policy_weights(weights)
    total = sum(validated.values())
    if abs(total - 1.0) <= 1e-9:
        return {dim: validated[dim] * 100.0 for dim in DIMENSIONS}
    return validated


def build_policy_registry() -> dict:
    policies = {}
    for policy_id in POLICY_IDS:
        weights = normalize_weights(POLICY_WEIGHTS[policy_id])
        policies[policy_id] = {
            "policyId": policy_id,
            "policyVersion": f"{policy_id}-illustrative-0.1",
            "status": POLICY_STATUS,
            "weights": weights,
            "weightSum": 100.0,
            "allowedPurposes": ["ROMANTIC_MATCH", "FRIENDSHIP_MATCH"],
            "mayOverrideHardBoundary": False,
            "mayBypassAuthorization": False,
            "note": "Research template only. Not a personality label.",
            "publishesMatch": False,
            "finalRecommendation": False,
        }
    return {
        "registryVersion": "b05-01-policy-registry-0.1",
        "status": POLICY_STATUS,
        "policies": policies,
        "publishesMatch": False,
        "finalRecommendation": False,
    }


def resolve_policy(policy_id: str, registry: dict | None = None) -> dict:
    registry = registry or build_policy_registry()
    if policy_id not in registry["policies"]:
        raise PolicyValidationError(f"UNKNOWN_POLICY:{policy_id}")
    return deepcopy(registry["policies"][policy_id])
