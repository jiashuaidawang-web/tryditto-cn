"""Frozen research constants for B06-01. Not production parameters."""

from __future__ import annotations

from decision_b05.constants import DIMENSIONS, POLICY_WEIGHTS

RUN_ID = "b06-01-20261202T100000Z"
SCHEMA_VERSION = "b06-01-personal-learning-0.1"
EXTERNAL_MODEL_CALL_HARD_LIMIT = 0

PURPOSES = ("MATCH", "PERSONAL_LEARNING", "GLOBAL_MODEL_TRAINING")
LEARNING_PURPOSE = "PERSONAL_LEARNING"

CONSENT_STATES = (
    "ACTIVE",
    "EXPIRED",
    "REVOKED",
    "MISSING",
    "UNKNOWN",
    "WRONG_PURPOSE",
)

EVENT_COMMIT_CLASSES = (
    "COMMITTED_EVENT",
    "REJECTED_ATTEMPT",
    "DUPLICATE_REPLAY",
    "UNVERIFIED_HISTORICAL_EVENT",
)

GATE_STATUSES = (
    "ACCEPTED_RESEARCH_EVENT",
    "DUPLICATE",
    "HISTORICAL_UNVERIFIED",
    "INVALID_LINEAGE",
    "INVALID_ACTOR",
    "UNCONFIRMED",
    "CONSENT_MISSING",
    "CONSENT_REVOKED",
    "PURPOSE_NOT_ALLOWED",
    "EVENT_NOT_COMMITTED",
    "QUARANTINED",
)

FEEDBACK_CLASSES = (
    "EVENT_ONLY",
    "FEASIBILITY_FEEDBACK",
    "PREFERENCE_HYPOTHESIS",
    "EXPLICIT_CONFIRMED_PREFERENCE",
    "EXPLICIT_KNOWLEDGE_CORRECTION",
    "NEEDS_CLARIFICATION",
    "NO_LEARNING_SIGNAL",
    "BLOCKED",
)

HYPOTHESIS_STATUSES = (
    "PROPOSED",
    "NEEDS_CLARIFICATION",
    "CONFIRMED",
    "REJECTED",
    "SUPERSEDED",
    "EXPIRED",
    "REVOKED",
)

KNOWLEDGE_OPS = ("ADD", "UPDATE", "NARROW_SCOPE", "SUPERSEDE", "RETRACT", "NO_CHANGE")

MEMORY_LAYERS = (
    "SEMANTIC_MEMORY",
    "EPISODIC_MEMORY",
    "PREFERENCE_HYPOTHESIS",
    "PERSONAL_MATCHING_POLICY",
)

LEARNING_ARMS = ("L0_STATIC", "L1_MEMORY", "L2_CONFIRMED_KNOWLEDGE", "L2_POLICY_PROPOSAL")

# Research constraints for policy proposals (not production values).
POLICY_L1_TOTAL_CHANGE_MAX_PP = 10.0
POLICY_SINGLE_DIM_CHANGE_MAX_PP = 5.0
POLICY_WEIGHT_SUM = 100.0

# Reuse B05-01 illustrative weights; never treat as personality labels.
ILLUSTRATIVE_POLICY_WEIGHTS = POLICY_WEIGHTS
POLICY_DIMENSIONS = DIMENSIONS

B05_03_RUN_ID = "b05-03-20261202T080000Z"
B05_03_AUDIT_LIMITATIONS = (
    "expected_bind_computed_but_not_enforced",
    "receipt_identity_binding_insufficient",
    "state_machine_participant_checks_incomplete",
    "apply_appends_before_version_check",
    "submit_feedback_subject_auth_incomplete",
    "confirmed_defaults_true",
    "learning_consent_is_aggregate_boolean",
    "replay_covers_limited_ab_ba_only",
    "crossDirectionFeedbackPollution_checks_enum_only",
)

GATE_FLAGS = {
    "publishesMatch": False,
    "finalRecommendation": False,
    "usableAsTrainingData": False,
    "externalModelCalls": 0,
    "synthetic": True,
}
