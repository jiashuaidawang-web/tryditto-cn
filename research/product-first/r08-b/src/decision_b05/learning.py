"""Directional utility learning records and replay helpers."""

from __future__ import annotations

import hashlib
import json
from copy import deepcopy


def _digest(payload: dict) -> str:
    blob = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def build_directional_utility_record(
    *,
    pair_id: str,
    subject_user_id: str,
    counterpart_user_id: str,
    direction: str,
    purpose: str,
    feature_snapshot: dict,
    utility: dict,
    computed_at: str,
    matching_run_id: str,
) -> dict:
    features = feature_snapshot["features"]
    feature_values = {item["dimension"]: item.get("value") for item in features}
    feature_statuses = {item["dimension"]: item.get("status") for item in features}
    known_mask = {item["dimension"]: bool(item.get("valueKnown")) for item in features}
    applicable_mask = {item["dimension"]: item.get("status") != "NOT_APPLICABLE" for item in features}
    evidence_refs = sorted({ref for item in features for ref in item.get("evidenceRefs") or []})
    record = {
        "directionalUtilityId": f"du__{pair_id}__{direction}__{utility['policyVersion']}",
        "pairId": pair_id,
        "subjectUserId": subject_user_id,
        "counterpartUserId": counterpart_user_id,
        "direction": direction,
        "purpose": purpose,
        "featureSnapshotId": feature_snapshot["featureSnapshotId"],
        "featureValues": feature_values,
        "featureStatuses": feature_statuses,
        "knownMask": known_mask,
        "applicableMask": applicable_mask,
        "evidenceRefs": evidence_refs,
        "policyId": utility["policyId"],
        "policyVersion": utility["policyVersion"],
        "policyWeights": utility["policyWeights"],
        "mappingVersion": feature_snapshot.get("mappingVersion"),
        "knownUtility": utility.get("knownUtility"),
        "knownWeightCoverage": utility.get("knownWeightCoverage"),
        "utilityLowerBound": utility.get("utilityLowerBound"),
        "utilityUpperBound": utility.get("utilityUpperBound"),
        "finalUtility": utility.get("finalUtility"),
        "reasonCodes": utility.get("reasonCodes") or [],
        "computedAt": computed_at,
        "snapshotAsOf": features[0]["sourceSnapshotRevision"] if features else None,
        "synthetic": True,
        "learningConsent": False,
        "usableAsTrainingData": False,
        "matchingRunId": matching_run_id,
        "matchingDecisionId": None,
        "matchExposureEventId": None,
        "feedbackEventId": None,
        "reservedLinks": {
            "MatchingRun": matching_run_id,
            "MatchingDecision": None,
            "MatchExposureEvent": None,
            "FeedbackEvent": None,
        },
        "b06Placeholders": {
            "feedbackOccurredAt": None,
            "feedbackRecordedAt": None,
            "observationWindow": None,
            "sampleMaturity": "NOT_APPLICABLE_SYNTHETIC",
            "selectionProbability": None,
            "exposureProbability": None,
            "trainingPurposeConsent": False,
        },
        "publishesMatch": False,
        "finalRecommendation": False,
    }
    record["sourceDigest"] = _digest({k: record[k] for k in record if k != "sourceDigest"})
    return record


def replay_record(record: dict, feature_snapshot: dict, utility: dict) -> dict:
    """Verify frozen inputs reproduce the same utility fields."""
    rebuilt = build_directional_utility_record(
        pair_id=record["pairId"],
        subject_user_id=record["subjectUserId"],
        counterpart_user_id=record["counterpartUserId"],
        direction=record["direction"],
        purpose=record["purpose"],
        feature_snapshot=feature_snapshot,
        utility=utility,
        computed_at=record["computedAt"],
        matching_run_id=record["matchingRunId"],
    )
    keys = [
        "finalUtility",
        "knownUtility",
        "knownWeightCoverage",
        "utilityLowerBound",
        "utilityUpperBound",
        "featureValues",
        "featureStatuses",
        "policyVersion",
        "sourceDigest",
    ]
    mismatches = [key for key in keys if rebuilt.get(key) != record.get(key)]
    return {
        "directionalUtilityId": record["directionalUtilityId"],
        "replayOk": not mismatches,
        "mismatches": mismatches,
        "historicalSnapshotPreserved": feature_snapshot["featureSnapshotId"] == record["featureSnapshotId"],
        "publishesMatch": False,
        "finalRecommendation": False,
    }


def assert_no_future_leak(old_record: dict, future_snapshot: dict) -> dict:
    """Old decisions must not be rewritten with future knowledge."""
    return {
        "directionalUtilityId": old_record["directionalUtilityId"],
        "futureSnapshotId": future_snapshot.get("featureSnapshotId"),
        "mayRewriteHistoricalUtility": False,
        "mustReplayWithHistoricalSnapshot": True,
        "futureKnowledgeRejected": future_snapshot.get("featureSnapshotId") != old_record.get("featureSnapshotId"),
        "publishesMatch": False,
        "finalRecommendation": False,
    }


def clone_immutable(record: dict) -> dict:
    return deepcopy(record)
