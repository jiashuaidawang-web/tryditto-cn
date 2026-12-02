"""B06-02 Global Learning research constants. Not production parameters."""

from __future__ import annotations

RUN_ID = "b06-02-20261202T120000Z"
SCHEMA_VERSION = "b06-02-global-learning-0.1"
SEED = 20261202
EXTERNAL_MODEL_CALL_HARD_LIMIT = 0
FORMAL_MODEL_TRAINING = 0

B05_03_RUN_ID = "b05-03-20261202T080000Z"
B06_01_RUN_ID = "b06-01-20261202T100000Z"

TRAINING_PURPOSE = "GLOBAL_MODEL_TRAINING"
PERSONAL_PURPOSE = "PERSONAL_LEARNING"
MATCH_PURPOSE = "MATCH"

TARGET_TYPES = (
    "DMM_01_DIRECTIONAL_ACCEPTANCE",
    "DMM_02_MUTUAL_ACCEPTANCE",
    "DMM_03_DATE_CONVERSION",
    "DMM_04_RELATIONSHIP_CONTINUATION",
    "DMM_05_PERSONALIZED_CANDIDATE_RANKING",
)

LABEL_STATUSES = (
    "POSITIVE",
    "NEGATIVE",
    "UNKNOWN",
    "NOT_EXPOSED",
    "IMMATURE",
    "CENSORED",
    "NOT_APPLICABLE",
    "INVALID",
)

DATASET_STATUSES = (
    "DRAFT",
    "VALIDATED_RESEARCH",
    "QUARANTINED",
    "REBUILD_REQUIRED",
    "RETIRED",
    "RESEARCH_ONLY",
)

# Prefrozen synthetic observation windows (not production durations).
WINDOWS = {
    "INVITE_ACCEPT": {"hours": 72, "definitionVersion": "ow-invite-0.1"},
    "DATE_OCCURRENCE": {"hours": 336, "definitionVersion": "ow-date-0.1"},
    "MEET_AGAIN": {"hours": 48, "definitionVersion": "ow-meet-again-0.1"},
}

FEATURE_DEFINITION_VERSION = "fdv-b06-02-0.1"
LABEL_DEFINITION_VERSION = "ldv-b06-02-0.1"
TARGET_REGISTRY_VERSION = "trv-b06-02-0.1"
CONSENT_POLICY_VERSION = "cpv-b06-02-0.1"
BUILDER_VERSION = "b06-02-builder-0.1"

# Synthetic cohort scale (mechanism test, not model training volume).
N_USERS = 160
N_PERIODS = 4
DECISIONS_PER_PERIOD = 180  # ~720 decisions total

B06_01_AUDIT_LIMITATIONS = (
    "trusted_registry_id_only_not_content_bound",
    "learning_events_incomplete_relation_binding",
    "consent_ref_not_fully_bound_at_consume_time",
    "apply_confirmed_update_incomplete_binding",
    "stale_version_check_not_via_apply_path",
    "same_id_different_content_both_accepted_as_pass",
    "ranking_uniform_feature_boost",
    "unknown_assigned_base_50_then_known",
    "replay_aggregates_digests_not_e2e",
    "futureInformationLeak_hardcoded_zero",
)

GATE_FLAGS = {
    "publishesMatch": False,
    "finalRecommendation": False,
    "usableAsTrainingData": False,
    "externalModelCalls": 0,
    "formalModelTraining": 0,
    "synthetic": True,
    "designedSyntheticData": True,
}
