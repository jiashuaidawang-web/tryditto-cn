"""Frozen research constants for B05-01. Not production parameters."""

from __future__ import annotations

DIMENSIONS = (
    "SIMILARITY",
    "COMPLEMENTARITY",
    "PREFERENCE_SATISFACTION",
    "COMPATIBILITY",
    "SHARED_POSSIBILITY",
)

FEATURE_STATUSES = (
    "KNOWN",
    "UNKNOWN",
    "NOT_APPLICABLE",
    "CONFLICT",
    "BLOCKED",
)

PROVENANCES = (
    "DESIGNED_SYNTHETIC_FEATURE",
    "DETERMINISTIC_EVIDENCE_FEATURE",
    "MODEL_INFERENCE_FEATURE",
)

POLICY_IDS = ("P1", "P2", "P3", "P4")

# Illustrative research weights. ILLUSTRATIVE_NOT_LOCKED.
POLICY_WEIGHTS = {
    "P1": {
        "SIMILARITY": 20,
        "COMPLEMENTARITY": 15,
        "PREFERENCE_SATISFACTION": 45,
        "COMPATIBILITY": 15,
        "SHARED_POSSIBILITY": 5,
    },
    "P2": {
        "SIMILARITY": 40,
        "COMPLEMENTARITY": 10,
        "PREFERENCE_SATISFACTION": 20,
        "COMPATIBILITY": 20,
        "SHARED_POSSIBILITY": 10,
    },
    "P3": {
        "SIMILARITY": 10,
        "COMPLEMENTARITY": 35,
        "PREFERENCE_SATISFACTION": 15,
        "COMPATIBILITY": 15,
        "SHARED_POSSIBILITY": 25,
    },
    "P4": {
        "SIMILARITY": 15,
        "COMPLEMENTARITY": 20,
        "PREFERENCE_SATISFACTION": 15,
        "COMPATIBILITY": 20,
        "SHARED_POSSIBILITY": 30,
    },
}

POLICY_STATUS = "ILLUSTRATIVE_NOT_LOCKED"
MAPPING_VERSION = "b05-01-feature-map-0.1"
UTILITY_UNIT = "RESEARCH_RELATIVE_UTILITY"
FORMULA_STATUS = "UNVERIFIED"

AGGREGATION_ARMS = (
    "ARITHMETIC",
    "GEOMETRIC",
    "HARMONIC",
    "MIN",
    "IMBALANCE_PENALTY",
)

IMBALANCE_LAMBDA = 0.25  # research preset, not production optimum
DIRECTION_UTILITY_MIN = 40.0  # synthetic stress threshold
PAIR_UTILITY_MIN = 60.0  # synthetic stress threshold
VALUE_MIN = 0.0
VALUE_MAX = 100.0

EDGE_STATUSES = (
    "RESEARCH_ELIGIBLE",
    "NEEDS_CLARIFICATION",
    "INSUFFICIENT_EVIDENCE",
    "BELOW_UTILITY_THRESHOLD",
    "INELIGIBLE",
    "INVALID_INPUT",
)

DEFAULT_ARM_CANDIDATE = "HARMONIC"
DEFAULT_ARM_RATIONALE = (
    "Design preference for punishing unilateral low utility; "
    "NOT validated product effectiveness."
)
