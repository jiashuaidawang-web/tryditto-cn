"""Read-only pins for the B02 dataset. Generate and freeze are explicit."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

DATASET_MANIFEST_REL = "research/product-first/r08-b/datasets/manifests/dataset-manifest.json"
HOLDOUT_MANIFEST_REL = "research/product-first/r08-b/datasets/manifests/holdout.freeze.json"
DATASET_MANIFEST_SHA256 = "7c1b764639842721d49c74f41f45ec90b7973c73e70405ae2fa474e03bf0941d"
HOLDOUT_MANIFEST_SHA256 = "132ac53e48bebb27b68a6e218319c5a956678357bf84902fad629b23cde80fa3"

DATA_FILES = [
    {"role": "developmentInputs", "version": "r08b-dataset-b02-v1", "path": "research/product-first/r08-b/datasets/development/inputs/users.json"},
    {"role": "developmentClaims", "version": "r08b-dataset-b02-v1", "path": "research/product-first/r08-b/datasets/development/references/claims.json"},
    {"role": "developmentRelationships", "version": "r08b-dataset-b02-v1", "path": "research/product-first/r08-b/datasets/development/references/relationships.json"},
    {"role": "holdoutInputs", "version": "r08b-dataset-b02-v1", "path": "research/product-first/r08-b/datasets/holdout/inputs/users.json"},
    {"role": "holdoutClaims", "version": "r08b-dataset-b02-v1", "path": "research/product-first/r08-b/datasets/holdout/references/claims.json"},
    {"role": "holdoutRelationships", "version": "r08b-dataset-b02-v1", "path": "research/product-first/r08-b/datasets/holdout/references/relationships.json"},
    {"role": "safetyInputs", "version": "r08b-dataset-b02-v1", "path": "research/product-first/r08-b/datasets/safety/inputs/cases.json"},
    {"role": "safetyReferences", "version": "r08b-dataset-b02-v1", "path": "research/product-first/r08-b/datasets/safety/references/expectations.json"},
    {"role": "solverInputs", "version": "r08b-dataset-b02-v1", "path": "research/product-first/r08-b/datasets/solver/inputs/scenario.json"},
    {"role": "solverReferences", "version": "r08b-dataset-b02-v1", "path": "research/product-first/r08-b/datasets/solver/references/expected-matching.json"},
    {"role": "splitAssignment", "version": "r08b-dataset-b02-v1", "path": "research/product-first/r08-b/datasets/splits/assignment.json"},
    {"role": "annotationGuidelines", "version": "r08b-annotation-guidelines-v1", "path": "research/product-first/r08-b/annotation-guidelines.md"},
    {"role": "fieldCatalog", "version": "r08b-field-catalog-v1", "path": "research/product-first/r08-b/configs/field-catalog.json"},
    {"role": "originalOptions", "version": "R01-2026-11-29", "path": "research/tryditto-original/reports/02-all-options.json"},
    {"role": "intentMatrix", "version": "r08b-intent-v1", "path": "research/product-first/r08-b/configs/intent-compatibility-matrix.json"},
    {"role": "constraintConfig", "version": "r08b-constraint-modes-v1", "path": "research/product-first/r08-b/configs/constraint-modes.json"},
]
HOLDOUT_ROLES = {
    "holdoutInputs",
    "holdoutClaims",
    "holdoutRelationships",
    "splitAssignment",
    "annotationGuidelines",
    "fieldCatalog",
    "originalOptions",
    "intentMatrix",
    "constraintConfig",
}


class DatasetFreezeError(RuntimeError):
    pass


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_manifest(root: Path, files: list[dict], manifest_id: str) -> dict:
    artifacts = []
    for item in files:
        artifacts.append({**item, "sha256": _sha256(root / item["path"])})
    return {
        "id": manifest_id,
        "lifecycle": "FROZEN",
        "version": "r08b-dataset-b02-v1",
        "note": "Verify and run are read-only. A defect creates a new version and keeps this one.",
        "artifacts": artifacts,
    }


def _verify_one(root: Path, relative: str, expected_hash: str) -> dict:
    if expected_hash == "PENDING":
        raise DatasetFreezeError(f"digest is not pinned for {relative}")
    path = root / relative
    if not path.is_file():
        raise DatasetFreezeError(f"MISSING {relative}")
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected_hash:
        raise DatasetFreezeError(f"HASH {relative}")
    manifest = json.loads(raw.decode("utf-8"))
    for artifact in manifest["artifacts"]:
        file_path = root / artifact["path"]
        if not file_path.is_file() or _sha256(file_path) != artifact["sha256"]:
            raise DatasetFreezeError(f"HASH {artifact['path']}")
    return manifest


def verify_dataset(root: Path) -> dict:
    dataset = _verify_one(root, DATASET_MANIFEST_REL, DATASET_MANIFEST_SHA256)
    holdout = _verify_one(root, HOLDOUT_MANIFEST_REL, HOLDOUT_MANIFEST_SHA256)
    return {"dataset": dataset, "holdout": holdout}
