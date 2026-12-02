"""Build LearningSample research records. usableAsTrainingData always false this round."""

from __future__ import annotations

from learning_b06.b06_02_constants import (
    BUILDER_VERSION,
    FEATURE_DEFINITION_VERSION,
    LABEL_DEFINITION_VERSION,
)
from learning_b06.versioning import digest, with_gate_flags


def build_sample(
    *,
    target_type: str,
    direction: str | None,
    pair_id: str,
    matching_run_id: str,
    matching_decision_id: str,
    feature_snapshot: dict,
    label: dict,
    exposure_event_refs: list[str],
    policy_version: str,
    consent_receipt_refs: list[str],
    dataset_build_as_of: str,
    gate_accepted: bool,
    exclusion_reason: str | None = None,
) -> dict:
    mature_ok = label.get("maturity") == "MATURE" and label.get("labelStatus") in {
        "POSITIVE",
        "NEGATIVE",
        "UNKNOWN",
        "NOT_APPLICABLE",
        "NOT_EXPOSED",
    }
    # IMMATURE / CENSORED / INVALID excluded from research training set
    research_eligible = bool(
        gate_accepted
        and mature_ok
        and label.get("labelStatus") not in {"IMMATURE", "CENSORED", "INVALID"}
        and exclusion_reason is None
    )
    if label.get("labelStatus") == "IMMATURE":
        exclusion_reason = exclusion_reason or "IMMATURE_SAMPLE"
        research_eligible = False
    if label.get("labelStatus") == "CENSORED":
        exclusion_reason = exclusion_reason or "CENSORED_CONSENT"
        research_eligible = False

    body = {
        "sampleId": None,
        "targetType": target_type,
        "direction": direction,
        "pairId": pair_id,
        "matchingRunId": matching_run_id,
        "matchingDecisionId": matching_decision_id,
        "featureSnapshotId": feature_snapshot["featureSnapshotId"],
        "featureSnapshotDigest": feature_snapshot["contentDigest"],
        "featureAsOf": feature_snapshot["featureAsOf"],
        "decisionAt": feature_snapshot["decisionAt"],
        "exposureEventRefs": list(exposure_event_refs),
        "labelRefs": [label["labelId"]],
        "labelStatus": label["labelStatus"],
        "maturity": label["maturity"],
        "policyVersion": policy_version,
        "featureDefinitionVersion": FEATURE_DEFINITION_VERSION,
        "labelDefinitionVersion": LABEL_DEFINITION_VERSION,
        "consentReceiptRefs": list(consent_receipt_refs),
        "datasetBuildAsOf": dataset_build_as_of,
        "sourceDigests": {
            "feature": feature_snapshot["contentDigest"],
            "label": label["sourceDigest"],
        },
        "provenance": "B06-02-SYNTHETIC_RESEARCH",
        "builderVersion": BUILDER_VERSION,
        "researchDatasetEligible": research_eligible,
        "usableAsTrainingData": False,
        "exclusionReason": exclusion_reason,
        "loop": "GLOBAL",
    }
    sid = digest({k: body[k] for k in body if k != "sampleId"})
    body["sampleId"] = f"smp__{sid[:22]}"
    body["sampleDigest"] = digest({k: body[k] for k in body if k != "sampleDigest"})
    return with_gate_flags(body)
