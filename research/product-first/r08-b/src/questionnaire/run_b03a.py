"""B03-A development pilot. The paid batch stays behind an explicit call ceiling."""

from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

from questionnaire.b03a_client import chat_completion, parse_claims
from questionnaire.b03a_prompt import PROMPT_ID, SYSTEM_PROMPT, prompt_sha256, user_message
from questionnaire.b03a_report import render_report
from questionnaire.b03a_score import combine, score_sample
from questionnaire.b03a_select import MODELS, build_pilot, estimate, model_inputs, sha256_text, write_pilot
from questionnaire.b03a_validate import validate_claim
from questionnaire.dataset_freeze_v2 import verify_dataset_v2
from questionnaire.paths import DATASETS, REPORTS, ROOT, RUNS

PLANNED_CALLS = 40
APPROVAL_ENV = "B03A_BUDGET_APPROVED"


def _run_id() -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{stamp}-{uuid.uuid4().hex[:8]}"


def _jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")


def _endpoints() -> list[dict]:
    roles = (
        ("primary", "LLM_PRIMARY_BASE_URL", "LLM_PRIMARY_API_KEY", "LLM_PRIMARY_MODEL"),
        ("fallback", "LLM_FALLBACK_BASE_URL", "LLM_FALLBACK_API_KEY", "LLM_FALLBACK_MODEL"),
    )
    found = []
    for role, url_key, key_name, model_key in roles:
        found.append({
            "role": role,
            "baseUrl": os.environ.get(url_key, "").strip(),
            "apiKey": os.environ.get(key_name, "").strip(),
            "model": os.environ.get(model_key, "").strip(),
        })
    return found


def prepare() -> dict:
    verify_dataset_v2(ROOT)
    pilot = build_pilot()
    write_pilot(DATASETS / "b03a", pilot)
    plan = estimate(pilot, SYSTEM_PROMPT)
    if plan["calls"] != PLANNED_CALLS:
        raise RuntimeError(f"planned calls changed: {plan['calls']}")
    return plan


def _percentile(values: list[int], fraction: float):
    if not values:
        return "unavailable"
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, round((len(ordered) - 1) * fraction)))
    return ordered[index]


def _token_sum(rows: list[dict], key: str) -> tuple[int, int]:
    total = 0
    missing = 0
    for row in rows:
        value = row["call"].get(key)
        if isinstance(value, int):
            total += value
        else:
            missing += 1
    return total, missing


def _focus(samples: list[dict], validations: list[dict]) -> dict:
    pairs = [dict(pair, sampleId=sample["sampleId"]) for sample in samples for pair in sample["rawPairs"]]
    aligned = [pair for pair in pairs if pair["goldId"]]
    scope_pairs = [pair for pair in pairs if "不抽烟" in "".join(pair.get("evidenceSpans") or [])]
    unknown = [pair for pair in aligned if pair["goldEpistemic"] == "UNKNOWN"]
    return {
        "groundedClaims": sum(1 for row in validations if not row["spanErrors"] and not row["schemaErrors"]),
        "parsedClaims": len(validations),
        "subjectHits": sum(pair["modelSubject"] == pair["goldSubject"] for pair in aligned),
        "subjectDenom": len(aligned),
        "negationScopeHits": sum(pair["label"] not in {"MISSING_QUALIFIER", "CONTRADICTED"} for pair in scope_pairs),
        "negationScopeDenom": len(scope_pairs),
        "unknownHits": sum(pair["modelEpistemic"] == "UNKNOWN" and pair["label"] in {"EXACT_MATCH", "SEMANTIC_EQUIVALENT"} for pair in unknown),
        "unknownDenom": len(unknown),
        "inferenceUpgraded": sum(pair["goldEpistemic"] == "INFERRED" and pair["modelEpistemic"] == "OBSERVED" for pair in aligned),
        "boundaryErrors": sum(pair["goldDimension"] == "BOUNDARY" and pair["label"] in {"CONTRADICTED", "MISSING_QUALIFIER"} for pair in aligned),
        "unauthorizedConfirmation": sum(1 for row in validations if row["unauthorizedConfirmation"]),
    }


def _failure_narrative(failures: list[dict], samples: list[dict]) -> str:
    lines = [f"传输、超时、截断或格式失败 {len(failures)} 条。"]
    shown = 0
    for sample in samples:
        for pair in sample["rawPairs"]:
            if pair["label"] not in {"CONTRADICTED", "MISSING_QUALIFIER", "UNSUPPORTED_INFERENCE"}:
                continue
            lines.append(
                f"- {sample['model']} {sample['sampleId']} {pair['label']}：模型对象「{pair['modelObject']}」，参考对象「{pair['goldObject']}」。"
            )
            shown += 1
            if shown >= 12:
                return "\n".join(lines)
    if shown == 0:
        lines.append("没有 CONTRADICTED、MISSING_QUALIFIER 或 UNSUPPORTED_INFERENCE。")
    return "\n".join(lines)


def _recall_answers(by_model: dict) -> str:
    comparison = []
    for model, block in by_model.items():
        comparison.append(
            f"{model} 原始 Recall {block['raw']['recallHits']}/{block['raw']['recallDenom']}，"
            f"校验后 Recall {block['validated']['recallHits']}/{block['validated']['recallDenom']}。"
        )
    return "\n".join([
        "1. 实际调用的是 LongCat-2.5 和 deepseek-flash。响应里的模型名写在 model-info.json。没有使用 Mock。",
        "2. 用户原句能不能被理解，看上面的 Recall 和失败案例。Development Pilot 不是正式通过。",
        "3. 六维协议是否被遵守，看格式失败、维度非法和被拒绝的 Claim。",
        "4. 否定和条件有没有留下，看否定范围、未知保留和 MISSING_QUALIFIER。",
        "5. 模型造成的错误是 CONTRADICTED、MISSING_QUALIFIER、推断被写成 OBSERVED、主体抄到 self，以及 USER_CONFIRMED。",
        "6. 参考答案造成的问题留在 annotation-disputes.json。冻结的 v2 标签没有改。",
        "7. 评估器把精确相等，或对象文字复述了证据片段，当成命中。极性 positive 和 none 的差别记为 PARTIAL_MATCH，不记成逻辑矛盾。真正的正反极性才是 CONTRADICTED。中文改写如果没有复述到证据片段，也是 PARTIAL_MATCH。这是评估器限制，不是新的金标。",
        "8. Evidence Validation 拒绝证据不在原文、语义相反、否定范围被扩大和模型自写确认的 Claim。被拒绝的条目仍在 rejected-claims.jsonl。",
        "9. " + " ".join(comparison),
        "10. 下一轮应先仲裁争议，再决定要不要改 Prompt。本轮不优化，不发起第二轮调用。",
    ])


def execute(run_root: Path | None = None, recorded: list | None = None) -> dict:
    recorded_by = None
    if recorded is None:
        approval = os.environ.get(APPROVAL_ENV, "").strip()
        if approval != str(PLANNED_CALLS):
            raise SystemExit(f"paid batch blocked: set {APPROVAL_ENV}={PLANNED_CALLS} only after an explicit budget approval")
        endpoints = [item for item in _endpoints() if item["baseUrl"] and item["apiKey"] and item["model"]]
    else:
        if len(recorded) != PLANNED_CALLS:
            raise SystemExit("recorded call count is not 40")
        recorded_by = {(row["model"], row["sampleId"]): row["call"] for row in recorded}
        endpoints = [
            {"role": "primary", "baseUrl": "https://api.longcat.chat/openai", "apiKey": "", "model": "LongCat-2.5"},
            {"role": "comparison", "baseUrl": "https://api.deepseek.com", "apiKey": "", "model": "deepseek-flash"},
        ]
    verify_dataset_v2(ROOT)
    pilot = build_pilot()
    names = [item["model"] for item in endpoints]
    if names != list(MODELS):
        raise SystemExit(f"model set is not the frozen pair: {names}")
    if len(pilot["samples"]) * len(endpoints) != PLANNED_CALLS:
        raise SystemExit("call count drifted")
    run_id = _run_id()
    destination = (run_root or (RUNS / "b03-a")) / run_id
    destination.mkdir(parents=True)
    calls = 0
    raw_rows = []
    parsed_rows = []
    validation_rows = []
    rejected_rows = []
    sample_scores = []
    failures = []
    for endpoint in endpoints:
        for sample in pilot["samples"]:
            if calls >= PLANNED_CALLS:
                raise SystemExit("call ceiling reached")
            calls += 1
            if recorded_by is None:
                result = chat_completion(
                    endpoint["baseUrl"], endpoint["apiKey"], endpoint["model"],
                    SYSTEM_PROMPT, user_message(sample["field"], sample["text"]), pilot["maxTokens"], timeout=90,
                )
            else:
                result = recorded_by[(endpoint["model"], sample["sampleId"])]
            result.pop("keyLeaked", None)
            raw_rows.append({"sampleId": sample["sampleId"], "model": endpoint["model"], "call": result})
            claims, parse_error = parse_claims(result.get("content"))
            parsed_rows.append({"sampleId": sample["sampleId"], "model": endpoint["model"], "parseError": parse_error, "claims": claims})
            accepted = set()
            for index, claim in enumerate(claims):
                decision = validate_claim(claim, sample["text"])
                validation_rows.append({"sampleId": sample["sampleId"], "model": endpoint["model"], "index": index, **decision})
                if decision["accepted"]:
                    accepted.add(index)
                else:
                    rejected_rows.append({"sampleId": sample["sampleId"], "model": endpoint["model"], "index": index, "claim": claim, "reasons": decision["rejectionReasons"]})
            if result.get("error") or parse_error or result.get("finishReason") == "length":
                failures.append({
                    "sampleId": sample["sampleId"],
                    "model": endpoint["model"],
                    "error": result.get("error") or parse_error or "truncated",
                    "httpStatus": result.get("httpStatus"),
                    "finishReason": result.get("finishReason"),
                })
            sample_scores.append({**score_sample(sample, claims, accepted), "model": endpoint["model"]})
            _jsonl(destination / "raw-model-outputs.jsonl", raw_rows)
    by_model = {}
    performance = {}
    for model in MODELS:
        owned = [item for item in sample_scores if item["model"] == model]
        own_raw = [row for row in raw_rows if row["model"] == model]
        own_validation = [row for row in validation_rows if row["model"] == model]
        prompt_tokens, missing_tokens = _token_sum(own_raw, "promptTokens")
        completion_tokens, _missing_completion = _token_sum(own_raw, "completionTokens")
        costs = [row["call"].get("cost") for row in own_raw]
        numeric_costs = [item for item in costs if isinstance(item, (int, float))]
        focus = _focus(owned, own_validation)
        focus.update({
            "promptTokens": prompt_tokens,
            "completionTokens": completion_tokens,
            "tokenUnavailableCalls": missing_tokens,
            "latencyP50": _percentile([row["call"]["latencyMs"] for row in own_raw], 0.50),
            "latencyP95": _percentile([row["call"]["latencyMs"] for row in own_raw], 0.95),
            "cost": sum(numeric_costs) if numeric_costs and len(numeric_costs) == len(costs) else "unavailable",
        })
        by_model[model] = {"raw": combine(owned, "raw"), "validated": combine(owned, "validated"), "performance": focus}
        performance[model] = focus
    successes = sum(1 for row in raw_rows if row["call"].get("httpStatus") == 200 and row["call"].get("content"))
    summary = {
        "runId": run_id,
        "models": list(MODELS),
        "calls": calls,
        "successes": successes,
        "timeouts": sum(1 for row in raw_rows if row["call"].get("error") == "timeout"),
        "formatFailures": sum(1 for row in parsed_rows if row["parseError"]),
        "transportFailures": sum(1 for row in raw_rows if row["call"].get("error") in {"transport", "http"}),
        "maxTokens": pilot["maxTokens"],
        "promptId": PROMPT_ID,
        "promptSha256": prompt_sha256(),
        "modelGate": "PARTIAL" if successes else "FAIL",
        "byModel": by_model,
        "failureNarrative": _failure_narrative(failures, sample_scores),
        "answers": _recall_answers(by_model),
    }
    disputes = [
        dict(pair, sampleId=sample["sampleId"], model=sample["model"])
        for sample in sample_scores for pair in sample["rawPairs"]
        if pair["label"] in {"NEEDS_ADJUDICATION", "MISSING_REFERENCE"} or pair["referenceDispute"]
    ]
    semantic_failures = [
        dict(pair, sampleId=sample["sampleId"], model=sample["model"])
        for sample in sample_scores for pair in sample["rawPairs"]
        if pair["label"] in {"CONTRADICTED", "MISSING_QUALIFIER", "UNSUPPORTED_INFERENCE"}
    ]
    write_pilot(DATASETS / "b03a", pilot)
    documents = {
        "run-config.json": {
            "runId": run_id, "calls": calls, "retries": 0, "models": list(MODELS),
            "independentComparison": True, "temperature": 0, "maxTokens": pilot["maxTokens"],
            "timeoutSeconds": 90, "thinking": "disabled", "structuredOutput": "json_object",
            "budgetApproval": "40 calls, cost unknown",
        },
        "input-manifest.json": {"samples": model_inputs(pilot), "sha256": sha256_text(json.dumps(model_inputs(pilot), ensure_ascii=False, sort_keys=True))},
        "model-info.json": {
            "models": [
                {"requestedModel": item["model"], "providerHost": urlparse(item["baseUrl"]).hostname, "protocol": "POST /chat/completions", "maxContext": "unavailable", "cost": "unavailable"}
                for item in endpoints
            ],
            "responseModels": sorted({row["call"].get("responseModel") for row in raw_rows}),
        },
        "prompt-hashes.json": {"promptId": PROMPT_ID, "sha256": prompt_sha256()},
        "evaluation-results.json": {"byModel": {model: {"raw": by_model[model]["raw"], "validated": by_model[model]["validated"]} for model in MODELS}, "samples": sample_scores, "goldLabelStatus": "PROVISIONAL_GOLD", "scope": "DEVELOPMENT_PILOT"},
        "annotation-disputes.json": {"goldLabelStatus": "PROVISIONAL_GOLD", "frozenLabelsChanged": False, "disputes": disputes},
        "failure-cases.json": {"transportOrFormat": failures, "semantic": semantic_failures},
        "cost-and-performance.json": performance,
    }
    for name, payload in documents.items():
        (destination / name).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    report = render_report(summary)
    (destination / "REPORT.md").write_text(report, encoding="utf-8")
    _jsonl(destination / "parsed-claims.jsonl", parsed_rows)
    _jsonl(destination / "validation-results.jsonl", validation_rows)
    _jsonl(destination / "rejected-claims.jsonl", rejected_rows)
    if run_root is None:
        (REPORTS / "B03-A-REPORT.md").write_text(report, encoding="utf-8")
    return {"runId": run_id, "destination": str(destination), "calls": calls, "byModel": by_model, "summary": summary}


def main() -> None:
    mode = os.environ.get("B03A_MODE", "estimate")
    if mode == "prepare":
        plan = prepare()
    elif mode == "estimate":
        verify_dataset_v2(ROOT)
        plan = estimate(build_pilot(), SYSTEM_PROMPT)
    elif mode == "execute":
        result = execute()
        print(json.dumps({"runId": result["runId"], "calls": result["calls"]}, ensure_ascii=False))
        return
    elif mode == "score":
        raw_path = Path(os.environ["B03A_RAW"])
        recorded = [json.loads(line) for line in raw_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        result = execute(recorded=recorded)
        print(json.dumps({"runId": result["runId"], "calls": result["calls"]}, ensure_ascii=False))
        return
    else:
        raise SystemExit("B03A_MODE must be estimate, prepare, or execute")
    print(json.dumps({"promptSha256": prompt_sha256(), **plan}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
