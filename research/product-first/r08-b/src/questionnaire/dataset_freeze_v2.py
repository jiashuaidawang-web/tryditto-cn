"""Read-only pins for the B02.1 dataset. v1 pins stay in dataset_freeze.py."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

DATASET_MANIFEST_REL = "research/product-first/r08-b/datasets/v2/manifests/dataset-manifest.json"
HOLDOUT_MANIFEST_REL = "research/product-first/r08-b/datasets/v2/manifests/holdout.freeze.json"
DATASET_MANIFEST_SHA256 = "74913f60f735d081ae1f411551ca077513ad6dd2a043a5e54414e12d1e0b70f7"
HOLDOUT_MANIFEST_SHA256 = "67b979ff343d67d95eea42e5b47e5d42ef7c228f4a457da070c150806e75661e"

DATA_FILES = [
    {"role": "developmentInputs", "version": "r08b-dataset-b02-v2", "path": "research/product-first/r08-b/datasets/v2/development/inputs/model-payloads.json"},
    {"role": "developmentProfiles", "version": "r08b-dataset-b02-v2", "path": "research/product-first/r08-b/datasets/v2/development/research/profiles.json"},
    {"role": "developmentRecords", "version": "r08b-dataset-b02-v2", "path": "research/product-first/r08-b/datasets/v2/development/research/records.json"},
    {"role": "developmentClaims", "version": "r08b-dataset-b02-v2", "path": "research/product-first/r08-b/datasets/v2/development/references/claims.json"},
    {"role": "developmentRelationships", "version": "r08b-dataset-b02-v2", "path": "research/product-first/r08-b/datasets/v2/development/references/relationships.json"},
    {"role": "holdoutInputs", "version": "r08b-dataset-b02-v2", "path": "research/product-first/r08-b/datasets/v2/holdout/inputs/model-payloads.json"},
    {"role": "holdoutProfiles", "version": "r08b-dataset-b02-v2", "path": "research/product-first/r08-b/datasets/v2/holdout/research/profiles.json"},
    {"role": "holdoutRecords", "version": "r08b-dataset-b02-v2", "path": "research/product-first/r08-b/datasets/v2/holdout/research/records.json"},
    {"role": "holdoutClaims", "version": "r08b-dataset-b02-v2", "path": "research/product-first/r08-b/datasets/v2/holdout/references/claims.json"},
    {"role": "holdoutRelationships", "version": "r08b-dataset-b02-v2", "path": "research/product-first/r08-b/datasets/v2/holdout/references/relationships.json"},
    {"role": "holdoutCounterfactuals", "version": "r08b-dataset-b02-v2", "path": "research/product-first/r08-b/datasets/v2/holdout/references/counterfactuals.json"},
    {"role": "safetyInputs", "version": "r08b-dataset-b02-v2", "path": "research/product-first/r08-b/datasets/v2/safety/inputs/cases.json"},
    {"role": "safetyReferences", "version": "r08b-dataset-b02-v2", "path": "research/product-first/r08-b/datasets/v2/safety/references/expectations.json"},
    {"role": "auditSample", "version": "r08b-dataset-b02-v2", "path": "research/product-first/r08-b/datasets/v2/audit-sample/sample-pack.json"},
    {"role": "annotationGuidelines", "version": "r08b-annotation-guidelines-v2", "path": "research/product-first/r08-b/annotation-guidelines-v2.md"},
    {"role": "claimSchema", "version": "r08b-claim-schema-v2", "path": "research/product-first/r08-b/configs/claim-schema-v2.json"},
    {"role": "fieldCatalog", "version": "r08b-field-catalog-v1", "path": "research/product-first/r08-b/configs/field-catalog.json"},
    {"role": "originalOptions", "version": "R01-2026-11-29", "path": "research/tryditto-original/reports/02-all-options.json"},
]
HOLDOUT_ROLES = {
    "holdoutInputs", "holdoutProfiles", "holdoutRecords", "holdoutClaims", "holdoutRelationships",
    "holdoutCounterfactuals", "annotationGuidelines", "claimSchema", "fieldCatalog", "originalOptions",
}


class DatasetFreezeError(RuntimeError):
    pass


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_manifest(root: Path, files: list[dict], manifest_id: str) -> dict:
    return {
        "id": manifest_id,
        "lifecycle": "FROZEN_PENDING_INDEPENDENT_AUDIT",
        "version": "r08b-dataset-b02-v2",
        "supersedes": "r08b-dataset-b02-v1",
        "note": "v1 remains a diagnostic artifact. Verify and run are read-only.",
        "artifacts": [{**item, "sha256": _sha256(root / item["path"])} for item in files],
    }


def _verify_one(root: Path, relative: str, expected_hash: str) -> dict:
    if expected_hash == "PENDING":
        raise DatasetFreezeError(f"digest is not pinned for {relative}")
    path = root / relative
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected_hash:
        raise DatasetFreezeError(f"HASH {relative}")
    manifest = json.loads(raw.decode("utf-8"))
    for artifact in manifest["artifacts"]:
        file_path = root / artifact["path"]
        if not file_path.is_file() or _sha256(file_path) != artifact["sha256"]:
            raise DatasetFreezeError(f"HASH {artifact['path']}")
    return manifest


def verify_dataset_v2(root: Path) -> dict:
    return {
        "dataset": _verify_one(root, DATASET_MANIFEST_REL, DATASET_MANIFEST_SHA256),
        "holdout": _verify_one(root, HOLDOUT_MANIFEST_REL, HOLDOUT_MANIFEST_SHA256),
    }
