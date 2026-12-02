"""Point-in-time feature snapshots for training. availableAt <= decisionAt required."""

from __future__ import annotations

from learning_b06.b06_02_constants import FEATURE_DEFINITION_VERSION
from learning_b06.versioning import digest, with_gate_flags

DIMENSIONS = (
    "SIMILARITY",
    "COMPLEMENTARITY",
    "PREFERENCE_SATISFACTION",
    "COMPATIBILITY",
    "SHARED_POSSIBILITY",
)


def build_feature_snapshot(
    *,
    subject_user_id: str,
    counterpart_user_id: str,
    direction: str,
    purpose: str,
    matching_decision_id: str,
    source_knowledge_versions: dict,
    source_assessment_digest: str,
    feature_values: dict,
    feature_statuses: dict,
    personal_policy_version: str,
    model_version: str | None,
    prompt_version: str | None,
    feature_as_of: str,
    available_at: str,
    recorded_at: str,
    decision_at: str,
) -> dict:
    known_mask = {d: feature_statuses.get(d) == "KNOWN" for d in DIMENSIONS}
    applicable_mask = {d: feature_statuses.get(d) not in {"NOT_APPLICABLE", None} for d in DIMENSIONS}
    # Preserve UNKNOWN / NOT_APPLICABLE / known-zero independently — never coerce UNKNOWN→50.
    for d in DIMENSIONS:
        status = feature_statuses.get(d)
        if status == "UNKNOWN":
            if feature_values.get(d) is not None:
                raise ValueError(f"UNKNOWN_MUST_HAVE_NULL_VALUE:{d}")
        if status == "KNOWN" and feature_values.get(d) is None:
            raise ValueError(f"KNOWN_REQUIRES_VALUE:{d}")
        if status == "KNOWN" and feature_values.get(d) == 0:
            # known zero is legal and distinct from unknown
            pass

    if available_at > decision_at:
        raise ValueError("FEATURE_AVAILABLE_AFTER_DECISION")
    if feature_as_of > decision_at:
        raise ValueError("FEATURE_AS_OF_AFTER_DECISION")

    body = {
        "featureSnapshotId": None,  # filled after digest
        "subjectUserId": subject_user_id,
        "counterpartUserId": counterpart_user_id,
        "direction": direction,
        "purpose": purpose,
        "matchingDecisionId": matching_decision_id,
        "sourceKnowledgeVersions": source_knowledge_versions,
        "sourceAssessmentDigest": source_assessment_digest,
        "featureDefinitionVersion": FEATURE_DEFINITION_VERSION,
        "featureValues": {d: feature_values.get(d) for d in DIMENSIONS},
        "featureStatuses": {d: feature_statuses.get(d) for d in DIMENSIONS},
        "knownMask": known_mask,
        "applicableMask": applicable_mask,
        "evidenceCoverage": sum(1 for d in DIMENSIONS if known_mask[d]) / len(DIMENSIONS),
        "personalPolicyVersion": personal_policy_version,
        "modelVersion": model_version,
        "promptVersion": prompt_version,
        "featureAsOf": feature_as_of,
        "availableAt": available_at,
        "recordedAt": recorded_at,
        "decisionAt": decision_at,
    }
    content_digest = digest({k: body[k] for k in body if k != "featureSnapshotId"})
    body["contentDigest"] = content_digest
    body["featureSnapshotId"] = f"fs_pit__{content_digest[:20]}"
    return with_gate_flags(body)


def assert_no_future_backfill(snapshot: dict, later_knowledge_as_of: str) -> dict:
    leak = later_knowledge_as_of <= snapshot["decisionAt"] and later_knowledge_as_of > snapshot["featureAsOf"]
    # Information that became available after decision cannot rewrite snapshot
    return with_gate_flags(
        {
            "featureSnapshotId": snapshot["featureSnapshotId"],
            "laterKnowledgeAsOf": later_knowledge_as_of,
            "mayRewriteHistoricalFeatures": False,
            "futureBackfillBlocked": True,
            "detectedAttempt": leak,
        }
    )
