"""Read-only B02.1 run. v1 and v2 bytes stay frozen."""

from __future__ import annotations

import json
import uuid
from datetime import date, datetime, timezone
from pathlib import Path

from questionnaire.archive import archive_run
from questionnaire.b021_report import pair_report, render_annotation, render_language, render_report, render_resolution, render_safety, schema_report
from questionnaire.b021_schema import CORE_DIMENSIONS, EPISTEMIC_STATES, NAMESPACES
from questionnaire.dataset_b021 import build_documents
from questionnaire.dataset_freeze import verify_dataset
from questionnaire.dataset_freeze_v2 import DATASET_MANIFEST_SHA256, HOLDOUT_MANIFEST_SHA256, verify_dataset_v2
from questionnaire.dataset_quality_v2 import check_dataset
from questionnaire.freeze import verify_frozen
from questionnaire.intent import load_matrix
from questionnaire.paths import CONFIGS, DATASETS, OPTIONS, REPORTS, ROOT, RUNS


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _run_id() -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{stamp}-{uuid.uuid4().hex[:8]}"


def execute_b021(index_dir: Path | None = None, run_root: Path | None = None) -> dict:
    historical = verify_frozen(ROOT)
    v1 = verify_dataset(ROOT)
    frozen = verify_dataset_v2(ROOT)
    before = {item["path"]: (ROOT / item["path"]).read_bytes() for item in historical["artifacts"]}
    before.update({item["path"]: (ROOT / item["path"]).read_bytes() for item in v1["dataset"]["artifacts"]})
    before.update({item["path"]: (ROOT / item["path"]).read_bytes() for item in frozen["dataset"]["artifacts"]})
    catalog = _load(CONFIGS / "field-catalog.json")
    options = _load(OPTIONS)["cards"]
    raw_matrix = _load(CONFIGS / "intent-compatibility-matrix.json")
    schema = _load(CONFIGS / "claim-schema-v2.json")
    failures = []
    if schema["coreDimensions"] != list(CORE_DIMENSIONS) or schema["namespaces"] != list(NAMESPACES) or schema["epistemicState"] != list(EPISTEMIC_STATES):
        failures.append("claim schema file drifted from the checker enums")
    quality = check_dataset(DATASETS / "v2")
    failures.extend(quality["failures"])
    generated = build_documents(options, catalog, load_matrix(raw_matrix), date(2026, 11, 29))
    for relative, payload in generated.items():
        if _load(DATASETS / "v2" / relative) != payload:
            failures.append(f"frozen v2 drifted from the explicit generator: {relative}")
    run_id = _run_id()
    example_payload = _load(DATASETS / "v2/holdout/inputs/model-payloads.json")["payloads"][0]
    result = {
        "ok": not failures,
        "failures": failures,
        "runId": run_id,
        "counts": quality["counts"],
        "datasetManifestSha256": DATASET_MANIFEST_SHA256,
        "holdoutManifestSha256": HOLDOUT_MANIFEST_SHA256,
        "example": example_payload["texts"][0],
        "gates": {
            "engineering": "PARTIAL",
            "modelIntelligence": "NOT_RUN",
            "productEffectiveness": "NOT_RUN",
            "productionRelease": "NO-GO",
        },
        "modelCalled": False,
        "b03Started": False,
    }
    documents = {
        "result.json": result,
        "B02.1-REPORT.md": render_report(result),
        "claim-schema-alignment-report.json": schema_report(result),
        "annotation-completeness-report.md": render_annotation(result),
        "bilateral-pair-coverage-report.json": pair_report(result),
        "normalized-leakage-report.json": quality["leakage"],
        "natural-language-quality-report.md": render_language(result),
        "safety-coverage-report.md": render_safety(result),
        "B02.1-FINDING-RESOLUTION.md": render_resolution(result),
    }
    archive_run(run_root or (RUNS / "b02.1"), run_id, documents, index_dir)
    after = {item["path"]: (ROOT / item["path"]).read_bytes() for item in historical["artifacts"]}
    after.update({item["path"]: (ROOT / item["path"]).read_bytes() for item in v1["dataset"]["artifacts"]})
    after.update({item["path"]: (ROOT / item["path"]).read_bytes() for item in frozen["dataset"]["artifacts"]})
    if before != after:
        raise RuntimeError("frozen v1 or v2 bytes changed during the read-only run")
    return result


def main() -> None:
    result = execute_b021()
    run_dir = RUNS / "b02.1" / result["runId"]
    named = [
        "B02.1-REPORT.md",
        "claim-schema-alignment-report.json",
        "annotation-completeness-report.md",
        "bilateral-pair-coverage-report.json",
        "normalized-leakage-report.json",
        "natural-language-quality-report.md",
        "safety-coverage-report.md",
    ]
    for name in named:
        (REPORTS / name).write_text((run_dir / name).read_text(encoding="utf-8"), encoding="utf-8")
    audit = ROOT / "research/product-first/r08-b/audit"
    (audit / "B02.1-FINDING-RESOLUTION.md").write_text((run_dir / "B02.1-FINDING-RESOLUTION.md").read_text(encoding="utf-8"), encoding="utf-8")
    print(json.dumps({"ok": result["ok"], "runId": result["runId"], "failures": result["failures"], "counts": {key: result["counts"][key] for key in ("developmentUsers", "holdoutUsers", "holdoutPairs", "holdoutDirections", "safetyCases")}}, ensure_ascii=False, indent=2))
    if not result["ok"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
