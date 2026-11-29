"""Read-only verification of frozen experiment inputs.

Generate and freeze are explicit steps outside the ordinary run. This module only checks pins.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

MANIFEST_REL = "research/product-first/r08-b/datasets/manifests/b01.1.freeze.json"
MANIFEST_SHA256 = "49e4518042a66636c1295068b55dc6fbab0ed18060eb4fa0a958cdcbb6716b7a"

ARTIFACTS = [
    {"role": "dataset", "version": "r08-smoke-v1", "path": "research/product-first/r08/fixtures.json"},
    {"role": "v1Results", "version": "r08-smoke-v1", "path": "research/product-first/r08/smoke-results.json"},
    {"role": "dataset", "version": "r08b-fixtures-v2", "path": "research/product-first/r08-b/datasets/fixtures-v2.json"},
    {"role": "referenceAnswers", "version": "r08b-fixtures-v2-references", "path": "research/product-first/r08-b/datasets/reference-answers-v2.json"},
    {"role": "supplementDataset", "version": "r08b-b01.1-supplement-v1", "path": "research/product-first/r08-b/datasets/fixtures-b01.1.json"},
    {"role": "fieldCatalog", "version": "r08b-field-catalog-v1", "path": "research/product-first/r08-b/configs/field-catalog.json"},
    {"role": "originalOptions", "version": "R01-2026-11-29", "path": "research/tryditto-original/reports/02-all-options.json"},
    {"role": "intentMatrix", "version": "r08b-intent-v1", "path": "research/product-first/r08-b/configs/intent-compatibility-matrix.json"},
    {"role": "constraintConfig", "version": "r08b-constraint-modes-v1", "path": "research/product-first/r08-b/configs/constraint-modes.json"},
    {"role": "generator", "version": "r08b-fixtures-v2-generator", "path": "research/product-first/r08-b/src/questionnaire/fixture_spec.py"},
    {"role": "historicalV2Manifest", "version": "r08b-fixtures-v2", "path": "research/product-first/r08-b/datasets/manifests/fixtures-v2.sha256.json"},
    {"role": "historicalReport", "version": "b01", "path": "research/product-first/r08-b/reports/B01-REPORT.md"},
    {"role": "historicalRegression", "version": "b01", "path": "research/product-first/r08-b/reports/regression-results.json"},
    {"role": "historicalValidation", "version": "b01", "path": "research/product-first/r08-b/reports/questionnaire-validation-report.json"},
    {"role": "historicalRun", "version": "b01", "path": "research/product-first/r08-b/runs/b01-run.json"},
    {"role": "holdoutPlaceholder", "version": "holdout-placeholder", "path": "research/product-first/r08-b/datasets/holdout/README.md"},
]


class FreezeError(RuntimeError):
    pass


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_manifest(root: Path) -> dict:
    artifacts = []
    for item in ARTIFACTS:
        artifacts.append({**item, "sha256": sha256_file(root / item["path"])})
    return {
        "id": "r08b-b01.1-freeze-v1",
        "lifecycle": "FROZEN",
        "note": "Verify and run are read-only. Generate and freeze are explicit and are not part of an ordinary experiment run.",
        "artifacts": artifacts,
    }


def verify_frozen(root: Path) -> dict:
    if MANIFEST_SHA256 == "PENDING":
        raise FreezeError("freeze manifest digest is not pinned")
    manifest_path = root / MANIFEST_REL
    if not manifest_path.is_file():
        raise FreezeError(f"MISSING {MANIFEST_REL}")
    raw = manifest_path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != MANIFEST_SHA256:
        raise FreezeError("HASH freeze manifest")
    manifest = json.loads(raw.decode("utf-8"))
    for artifact in manifest["artifacts"]:
        if not artifact.get("version") or not artifact.get("role"):
            raise FreezeError(f"VERSION {artifact.get('path')}")
        path = root / artifact["path"]
        if not path.is_file():
            raise FreezeError(f"MISSING {artifact['path']}")
        if sha256_file(path) != artifact["sha256"]:
            raise FreezeError(f"HASH {artifact['path']}")
    return manifest
