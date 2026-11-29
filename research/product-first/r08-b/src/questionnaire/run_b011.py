"""Read-only B01.1 run. Writes a new run directory and the B01.1 report, not frozen inputs."""

from __future__ import annotations

import json
import shutil
import tempfile
from datetime import date
from pathlib import Path

from questionnaire.b011_checks import run_b011_checks, run_tamper_checks
from questionnaire.b011_report import render_report, render_resolution
from questionnaire.freeze import MANIFEST_REL, MANIFEST_SHA256, verify_frozen
from questionnaire.intent import load_matrix
from questionnaire.paths import CONFIGS, DATASETS, OPTIONS, REPORTS, ROOT, RUNS
from questionnaire.run_b01 import execute


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _write(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(payload, str):
        path.write_text(payload, encoding="utf-8")
    else:
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def execute_b011() -> dict:
    manifest = verify_frozen(ROOT)
    before = {item["path"]: (ROOT / item["path"]).read_bytes() for item in manifest["artifacts"]}
    manifest_bytes = (ROOT / MANIFEST_REL).read_bytes()
    with tempfile.TemporaryDirectory() as temporary:
        first = execute(output_dir=Path(temporary) / "first")
        second = execute(output_dir=Path(temporary) / "second")
        for result, folder in ((first, "first"), (second, "second")):
            destination = RUNS / "b01.1" / result["runId"]
            destination.mkdir(parents=True, exist_ok=True)
            shutil.copy2(Path(temporary) / folder / "v2-run.json", destination / "v2-run.json")
    after = {item["path"]: (ROOT / item["path"]).read_bytes() for item in manifest["artifacts"]}
    frozen_unchanged = before == after and (ROOT / MANIFEST_REL).read_bytes() == manifest_bytes
    catalog = _load(CONFIGS / "field-catalog.json")
    options = _load(OPTIONS)["cards"]
    raw_matrix = _load(CONFIGS / "intent-compatibility-matrix.json")
    matrix = load_matrix(raw_matrix)
    constraints = _load(CONFIGS / "constraint-modes.json")
    checks = run_b011_checks(
        _load(DATASETS / "fixtures-v2.json"),
        _load(DATASETS / "fixtures-b01.1.json"),
        catalog,
        options,
        matrix,
        constraints,
        date(2026, 11, 29),
        matrix_document=raw_matrix,
    )
    tamper = run_tamper_checks(ROOT)
    failures = list(first["failures"]) + list(second["failures"]) + list(checks["failures"]) + list(tamper["failures"])
    if not frozen_unchanged:
        failures.append("frozen bytes changed during the read-only run")
    if first["runId"] == second["runId"]:
        failures.append("run ids collided")
    payload = {
        "ok": not failures,
        "failures": failures,
        "runIds": [first["runId"], second["runId"]],
        "frozenUnchanged": frozen_unchanged,
        "wroteFrozenArtifacts": False,
        "manifestId": manifest["id"],
        "manifestSha256": MANIFEST_SHA256,
        "artifacts": manifest["artifacts"],
        "v1": first["regression"]["v1"],
        "v2": {"summary": first["validation"]["summary"], "fixtureSha256": first["validation"]["fixtureSha256"]},
        "checks": checks,
        "tamper": tamper,
        "gates": {
            "engineering": "PARTIAL",
            "modelIntelligence": "NOT_RUN",
            "productEffectiveness": "NOT_RUN",
            "productionRelease": "NO-GO",
        },
        "adapter": {
            "historicalEntry": "assess_pair",
            "purposeEntry": "assess_for_purpose",
            "historicalExpectationsChanged": False,
            "note": "assess_pair revalidates and preserves the V2 decision. It does not read a match purpose.",
        },
    }
    _write(REPORTS / "B01.1-regression-results.json", payload)
    _write(REPORTS / "B01.1-REPORT.md", render_report(payload))
    _write(ROOT / "research/product-first/r08-b/audit/B01.1-FINDING-RESOLUTION.md", render_resolution(payload))
    return payload


def main() -> None:
    result = execute_b011()
    print(json.dumps({"ok": result["ok"], "runIds": result["runIds"], "failures": result["failures"], "checks": {key: result["checks"][key] for key in ("malformedCases", "semanticCases", "purposeCases", "directionCases", "trustCases", "passed")}, "v2": result["v2"]["summary"], "v1": {"passed": result["v1"]["passed"], "failed": result["v1"]["failed"]}}, ensure_ascii=False, indent=2))
    if not result["ok"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
