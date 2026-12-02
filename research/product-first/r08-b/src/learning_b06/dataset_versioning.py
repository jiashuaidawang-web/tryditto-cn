"""TrainingDatasetVersion lifecycle. Never overwrite; revoke → REBUILD_REQUIRED."""

from __future__ import annotations

from learning_b06.b06_02_constants import (
    BUILDER_VERSION,
    CONSENT_POLICY_VERSION,
    FEATURE_DEFINITION_VERSION,
    LABEL_DEFINITION_VERSION,
    SEED,
    TARGET_REGISTRY_VERSION,
)
from learning_b06.versioning import digest, with_gate_flags


def build_dataset_version(
    *,
    dataset_id: str,
    dataset_version: str,
    build_as_of: str,
    samples: list[dict],
    split_manifest: dict,
    exclusion_report: dict,
    source_manifest_digest: str,
    status: str = "RESEARCH_ONLY",
) -> dict:
    eligible = [s for s in samples if s.get("researchDatasetEligible")]
    sample_ids = sorted(s["sampleId"] for s in eligible)
    body = {
        "datasetId": dataset_id,
        "datasetVersion": dataset_version,
        "buildAsOf": build_as_of,
        "targetRegistryVersion": TARGET_REGISTRY_VERSION,
        "featureDefinitionVersion": FEATURE_DEFINITION_VERSION,
        "labelDefinitionVersion": LABEL_DEFINITION_VERSION,
        "consentPolicyVersion": CONSENT_POLICY_VERSION,
        "sourceManifest": {"digest": source_manifest_digest},
        "sampleManifest": {"sampleIds": sample_ids, "count": len(sample_ids)},
        "splitManifest": split_manifest,
        "exclusionReport": exclusion_report,
        "builderVersion": BUILDER_VERSION,
        "seed": SEED,
        "status": status,
        "usableAsTrainingData": False,
        "formalModelTrainingAllowed": False,
    }
    row = with_gate_flags(body)
    row["datasetDigest"] = digest(
        {
            "sampleIds": sample_ids,
            "split": {
                k: split_manifest[k]
                for k in split_manifest
                if k in {"temporal", "userDisjoint", "pairDisjoint"}
            },
            "versions": {
                "feature": FEATURE_DEFINITION_VERSION,
                "label": LABEL_DEFINITION_VERSION,
                "builder": BUILDER_VERSION,
            },
            "seed": SEED,
        }
    )
    return row


def mark_rebuild_required(dataset: dict, *, reason: str, revoked_user_ids: list[str]) -> dict:
    out = dict(dataset)
    out["status"] = "REBUILD_REQUIRED"
    out["rebuildReason"] = reason
    out["revokedUserIds"] = list(revoked_user_ids)
    out["usableAsTrainingData"] = False
    out["mayServeAsNewTrainingInput"] = False
    return with_gate_flags(out)


def rebuild_excluding_users(dataset: dict, samples: list[dict], *, excluded_users: set[str], build_as_of: str) -> dict:
    kept = []
    removed = []
    for s in samples:
        parts = (s.get("pairId") or "").split("__")
        users = {parts[0], parts[1]} if len(parts) >= 2 else set()
        if users & excluded_users:
            removed.append(s["sampleId"])
        elif s.get("researchDatasetEligible"):
            kept.append(s)
    new_version = f"{dataset['datasetVersion']}__rebuild"
    rebuilt = build_dataset_version(
        dataset_id=dataset["datasetId"],
        dataset_version=new_version,
        build_as_of=build_as_of,
        samples=kept,
        split_manifest=dataset.get("splitManifest") or {},
        exclusion_report={
            "removedDueToRevocation": removed,
            "removedCount": len(removed),
            "excludedUsers": sorted(excluded_users),
        },
        source_manifest_digest=(dataset.get("sourceManifest") or {}).get("digest") or "",
        status="RESEARCH_ONLY",
    )
    rebuilt["parentDatasetVersion"] = dataset["datasetVersion"]
    rebuilt["parentDatasetDigest"] = dataset.get("datasetDigest")
    return rebuilt
