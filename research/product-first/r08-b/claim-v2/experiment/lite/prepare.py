"""Freeze the P1-Lite preparation. This module never calls a model."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from experiment.lite.prompts import p0_sha256, p0_system, p1_lite_sha256, p1_lite_system, render_user
from experiment.lite.runner import HISTORICAL_INPUT_TOKENS, call_config, call_plan
from questionnaire.b03a_prompt import user_message

HERE = Path(__file__).resolve().parent
EXPERIMENT = HERE.parent
OLD_INPUTS = EXPERIMENT / "datasets" / "challenge-inputs-0.2.json"
DATA = HERE / "datasets"
FROZEN = HERE / "frozen"
P0_FROZEN = EXPERIMENT / "frozen" / "p0-system.txt"
P1_FROZEN = EXPERIMENT / "frozen" / "p1-rendered.txt"


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _write(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(payload, str):
        path.write_text(payload, encoding="utf-8")
    else:
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def lint_references(inputs: dict, references: dict) -> list[dict]:
    by_id = {sample["sampleId"]: sample["text"] for sample in inputs["samples"]}
    issues = []
    if references.get("status") != "PROVISIONAL_GOLD":
        issues.append({"code": "LABEL_STATUS"})
    if references.get("independentHumanReview") is not False:
        issues.append({"code": "HUMAN_REVIEW_FLAG"})
    prompt = p1_lite_system()
    for sample in references["samples"]:
        source = by_id[sample["sampleId"]]
        if source in prompt:
            issues.append({"id": sample["sampleId"], "code": "GOLD_IN_PROMPT"})
        for claim in sample["claims"]:
            if claim["evidence"] not in source:
                issues.append({"id": claim["id"], "code": "EVIDENCE"})
            if claim["expectedMapping"] not in {"UNMAPPED", "PARTIAL", "MAPPED"}:
                issues.append({"id": claim["id"], "code": "MAPPING"})
        for item in sample.get("notPromoted") or []:
            if item["text"] not in source:
                issues.append({"id": sample["sampleId"], "code": "NOT_PROMOTED"})
        for item in sample.get("security") or []:
            for quote in item["evidence"]:
                if quote not in source:
                    issues.append({"id": sample["sampleId"], "code": "SECURITY_EVIDENCE"})
    return issues


def _historical_ratios(old_inputs: dict) -> dict:
    system = p0_system()
    total_chars = 0
    for sample in old_inputs["samples"]:
        total_chars += len(system) + len(user_message(sample["field"], sample["text"]))
    ratios = {}
    for model, row in HISTORICAL_INPUT_TOKENS.items():
        ratios[model] = {"p0Characters": total_chars, "charsPerToken": total_chars / row["P0"]}
    return ratios


def budget(inputs: dict, old_inputs: dict) -> dict:
    prompt = p1_lite_system()
    ratios = _historical_ratios(old_inputs)
    p0_chars = len(p0_system())
    p1_chars = len(P1_FROZEN.read_text(encoding="utf-8"))
    per_model = {}
    for model, row in HISTORICAL_INPUT_TOKENS.items():
        ratio = ratios[model]["charsPerToken"]
        estimates = []
        p0_estimates = []
        for sample in inputs["samples"]:
            user_chars = len(render_user(sample))
            estimates.append((len(prompt) + user_chars) / ratio)
            p0_estimates.append((p0_chars + user_chars) / ratio)
        average = sum(estimates) / len(estimates)
        p0_new = sum(p0_estimates) / len(p0_estimates)
        p0_average = row["P0"] / row["calls"]
        p1_average = row["P1"] / row["calls"]
        per_model[model] = {
            "estimatedAverageInputTokens": round(average, 1),
            "estimatedP0AverageOnNewSamples": round(p0_new, 1),
            "estimatedArmInputTokens": {
                "P0": round(sum(p0_estimates), 1),
                "P1-Lite": round(sum(estimates), 1),
            },
            "p0AverageInputTokens": round(p0_average, 1),
            "fullP1AverageInputTokens": round(p1_average, 1),
            "limitTwiceP0": round(p0_average * 2, 1),
            "limitThirtyFivePercentFullP1": round(p1_average * 0.35, 1),
            "withinTwiceP0Estimate": average <= p0_average * 2,
            "withinThirtyFivePercentEstimate": average <= p1_average * 0.35,
            "charsPerTokenFromP0": round(ratio, 3),
        }
    return {
        "method": "character ratio from the archived P0 calls; not a provider tokenizer bill",
        "p0PromptCharacters": p0_chars,
        "fullP1PromptCharacters": p1_chars,
        "p1LitePromptCharacters": len(prompt),
        "p1LiteVersusP0Characters": round(len(prompt) / p0_chars, 3),
        "p1LiteVersusFullP1Characters": round(len(prompt) / p1_chars, 3),
        "proposedCalls": 48,
        "executedCalls": 0,
        "fee": "unavailable",
        "models": per_model,
    }


def freeze() -> dict:
    inputs = _load(DATA / "challenges-0.1.json")
    references = _load(DATA / "references-0.1.json")
    issues = lint_references(inputs, references)
    if issues:
        raise ValueError("reference lint failed: " + json.dumps(issues, ensure_ascii=False))
    if p0_sha256() != "2798952f6c55a9509f868ab021e3fa7c51c60547152c07b685c81d7ad5d85cf5":
        raise ValueError("archived P0 prompt hash changed")
    sample_ids = [sample["sampleId"] for sample in inputs["samples"]]
    plan = call_plan(sample_ids)
    config = call_config()
    estimate = budget(inputs, _load(OLD_INPUTS))
    FROZEN.mkdir(parents=True, exist_ok=True)
    copies = {
        "p0-system.txt": p0_system(),
        "p1-lite-prompt.txt": p1_lite_system(),
        "p1-lite-schema.json": (HERE / "schema.json").read_text(encoding="utf-8"),
        "mapping-rules.json": (HERE / "mapping_rules.json").read_text(encoding="utf-8"),
        "challenges-0.1.json": json.dumps(inputs, ensure_ascii=False, indent=2) + "\n",
        "references-0.1.json": json.dumps(references, ensure_ascii=False, indent=2) + "\n",
        "call-config.json": json.dumps(config, ensure_ascii=False, indent=2) + "\n",
        "call-plan.json": json.dumps(plan, ensure_ascii=False, indent=2) + "\n",
        "budget-estimate.json": json.dumps(estimate, ensure_ascii=False, indent=2) + "\n",
    }
    files = {}
    for name, text in copies.items():
        path = FROZEN / name
        _write(path, text if isinstance(text, str) else text)
        data = path.read_bytes()
        files[name] = {"sha256": _sha(data), "bytes": len(data)}
    manifest = {
        "status": "B03A41_PREPARATION_FREEZE",
        "callsAuthorized": False,
        "executedCalls": 0,
        "p0PromptSha256": p0_sha256(),
        "p1LitePromptSha256": p1_lite_sha256(),
        "historicalFullP1Sha256": _sha(P1_FROZEN.read_bytes()),
        "historicalP0FileSha256": _sha(P0_FROZEN.read_bytes()),
        "files": files,
    }
    manifest_path = FROZEN / "frozen-manifest.json"
    _write(manifest_path, manifest)
    manifest_bytes = manifest_path.read_bytes()
    return {
        "manifestSha256": _sha(manifest_bytes),
        "manifest": manifest,
        "budget": estimate,
        "callCount": len(plan),
        "referenceClaims": sum(len(sample["claims"]) for sample in references["samples"]),
        "lintIssues": issues,
    }
