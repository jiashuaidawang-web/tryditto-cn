"""Read-only B02 run. Dataset files stay frozen. The run directory is the full record."""

from __future__ import annotations

import json
import uuid
from datetime import date, datetime, timezone
from pathlib import Path

from questionnaire.archive import archive_run
from questionnaire.b02_controls import check_controls
from questionnaire.b02_report import render_annotation, render_coverage, render_report, render_resolution
from questionnaire.dataset_b02 import build_documents
from questionnaire.dataset_freeze import DATASET_MANIFEST_SHA256, HOLDOUT_MANIFEST_SHA256, verify_dataset
from questionnaire.dataset_quality import check_dataset
from questionnaire.freeze import verify_frozen
from questionnaire.intent import load_matrix
from questionnaire.paths import CONFIGS, DATASETS, OPTIONS, REPORTS, ROOT, RUNS


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _run_id() -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{stamp}-{uuid.uuid4().hex[:8]}"


def execute_b02(index_dir: Path | None = None, run_root: Path | None = None) -> dict:
    historical = verify_frozen(ROOT)
    frozen = verify_dataset(ROOT)
    before = {item["path"]: (ROOT / item["path"]).read_bytes() for item in historical["artifacts"]}
    before.update({item["path"]: (ROOT / item["path"]).read_bytes() for item in frozen["dataset"]["artifacts"]})
    catalog = _load(CONFIGS / "field-catalog.json")
    options = _load(OPTIONS)["cards"]
    matrix_document = _load(CONFIGS / "intent-compatibility-matrix.json")
    matrix = load_matrix(matrix_document)
    constraints = _load(CONFIGS / "constraint-modes.json")
    users = {user["id"]: user for user in _load(DATASETS / "fixtures-v2.json")["users"]}
    as_of = date(2026, 11, 29)
    controls = check_controls(users, catalog, options, matrix, matrix_document, constraints, as_of)
    quality = check_dataset(DATASETS, catalog, options)
    generated = build_documents(options)
    drift = []
    for relative, payload in generated.items():
        loaded = _load(DATASETS / relative)
        if loaded != payload:
            drift.append(relative)
    failures = list(controls["failures"]) + list(quality["failures"])
    if drift:
        failures.append("frozen dataset drifted from the explicit generator: " + ", ".join(drift))
    run_id = _run_id()
    payload = {
        "ok": not failures,
        "failures": failures,
        "runId": run_id,
        "counts": quality["counts"],
        "controls": controls,
        "artifacts": frozen["dataset"]["artifacts"],
        "datasetManifestSha256": DATASET_MANIFEST_SHA256,
        "holdoutManifestSha256": HOLDOUT_MANIFEST_SHA256,
        "gates": {
            "engineering": "PARTIAL",
            "modelIntelligence": "NOT_RUN",
            "productEffectiveness": "NOT_RUN",
            "productionRelease": "NO-GO",
        },
        "modelCalled": False,
        "b03Started": False,
    }
    leakage = quality["leakage"]
    documents = {
        "result.json": payload,
        "B02-REPORT.md": render_report(payload),
        "dataset-coverage-report.md": render_coverage(payload),
        "leakage-check-report.json": leakage,
        "annotation-quality-report.md": render_annotation(payload),
        "B02-FINDING-RESOLUTION.md": render_resolution(payload),
    }
    archive_run(run_root or (RUNS / "b02"), run_id, documents, index_dir)
    after = {item["path"]: (ROOT / item["path"]).read_bytes() for item in historical["artifacts"]}
    after.update({item["path"]: (ROOT / item["path"]).read_bytes() for item in frozen["dataset"]["artifacts"]})
    if before != after:
        raise RuntimeError("frozen historical or dataset bytes changed during the read-only run")
    return payload


def main() -> None:
    result = execute_b02(index_dir=REPORTS)
    run_dir = RUNS / "b02" / result["runId"]
    audit = ROOT / "research/product-first/r08-b/audit"
    (audit / "B02-FINDING-RESOLUTION.md").write_text((run_dir / "B02-FINDING-RESOLUTION.md").read_text(encoding="utf-8"), encoding="utf-8")
    print(json.dumps({"ok": result["ok"], "runId": result["runId"], "failures": result["failures"], "counts": result["counts"]}, ensure_ascii=False, indent=2))
    if not result["ok"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
