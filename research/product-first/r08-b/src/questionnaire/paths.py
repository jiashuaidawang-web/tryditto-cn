"""Repository paths for the R08-B experiment tree."""

from pathlib import Path


def repo_root() -> Path:
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "research/product-first/r08/smoke.mjs").is_file():
            return parent
    raise SystemExit("repo root not found from questionnaire package")


ROOT = repo_root()
R08B = ROOT / "research/product-first/r08-b"
V1_FIXTURE = ROOT / "research/product-first/r08/fixtures.json"
V1_SMOKE = ROOT / "research/product-first/r08/smoke.mjs"
V1_RESULTS = ROOT / "research/product-first/r08/smoke-results.json"
OPTIONS = ROOT / "research/tryditto-original/reports/02-all-options.json"
CONFIGS = R08B / "configs"
DATASETS = R08B / "datasets"
REPORTS = R08B / "reports"
RUNS = R08B / "runs"
