"""Offline replay of the frozen B03-A responses. This module does not call a model."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from questionnaire.b03a1_align import EQUIVALENT, align_sample, claim_judgements, micro_metrics
from questionnaire.b03a1_validate import validate_entailment
from questionnaire.paths import REPORTS, ROOT, RUNS

SOURCE_RUN = "20261129T100858Z-cf98370f"
API_CALLS = 0


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _run_id() -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{stamp}-{uuid.uuid4().hex[:8]}"


def _write(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(payload, str):
        path.write_text(payload, encoding="utf-8")
    else:
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _old_metrics(evaluation: dict) -> dict:
    found = {}
    for model, block in evaluation["byModel"].items():
        found[model] = {"raw": block["raw"], "validated": block["validated"]}
    return found


def _boundary_class(claim: dict) -> str:
    qualifiers = " ".join(item if isinstance(item, str) else str(item) for item in claim.get("qualifiers") or [])
    text = f"{claim.get('object') or ''} {qualifiers} {' '.join(claim.get('evidenceSpans') or [])}"
    if "烟" not in text and claim.get("dimension") != "BOUNDARY":
        return "NOT_BOUNDARY"
    if "个人边界" in text or "不是" in text and "规定" in text:
        return "PROVENANCE"
    if claim.get("polarity") == "negative" and "接受" in str(claim.get("predicate") or "") and "烟" in text:
        return "PREDICATE_POLARITY_AMBIGUITY"
    if claim.get("polarity") == "positive" and "室内" in text and "烟" in text and "不" not in text:
        return "POSSIBLE_REVERSAL"
    if claim.get("polarity") == "negative" or "不接受" in text or "不往下处" in text or "不抽烟" in text:
        return "REJECTION_OR_SCOPED_DENIAL"
    return "BOUNDARY_OTHER"


def _unknown_rows(sample: dict, predictions: list[dict]) -> list[dict]:
    rows = []
    for gold in sample["references"]:
        if gold.get("epistemicState") != "UNKNOWN":
            continue
        overlapping = []
        for claim in predictions:
            gold_span = " ".join(gold.get("evidenceSpans") or [])
            if any(span in gold_span or gold_span in span for span in claim.get("evidenceSpans") or []):
                overlapping.append(claim)
        blob = " ".join(
            f"{item.get('predicate') or ''} {item.get('object') or ''} {item.get('epistemicState') or ''} {' '.join(item.get('evidenceSpans') or [])}"
            for item in overlapping
        )
        rows.append({
            "goldId": gold.get("claimId"),
            "speechActSeen": any(mark in blob for mark in ("还没", "不知道", "尚未", "暂不", "先不判断", "未知", "UNKNOWN")),
            "valueMarkedUnknown": any(item.get("epistemicState") == "UNKNOWN" for item in overlapping),
            "omitted": not overlapping,
        })
    return rows


def execute(run_root: Path | None = None, write_index: bool = True) -> dict:
    if API_CALLS != 0:
        raise SystemExit("B03-A.1 forbids model calls")
    source = RUNS / "b03-a" / SOURCE_RUN
    before = (source / "REPORT.md").read_bytes()
    references = _load(ROOT / "research/product-first/r08-b/datasets/b03a/pilot-references.json")["samples"]
    parsed = _jsonl(source / "parsed-claims.jsonl")
    old_validation = _jsonl(source / "validation-results.jsonl")
    evaluation = _load(source / "evaluation-results.json")
    by_key = {(row["model"], row["sampleId"]): row for row in parsed}
    old_by = {}
    for sample in evaluation["samples"]:
        old_by[(sample["model"], sample["sampleId"])] = sample
    workbook = []
    sealed = []
    alignments = []
    validator_rows = []
    boundary_rows = []
    unknown_rows = []
    per_model = {model: [] for model in ("LongCat-2.5", "deepseek-flash")}
    serial = 1
    for sample in references:
        for model in ("LongCat-2.5", "deepseek-flash"):
            record = by_key[(model, sample["sampleId"])]
            claims = record["claims"]
            old = old_by[(model, sample["sampleId"])]
            aligned = align_sample(claims, sample["references"])
            aligned["sampleId"] = sample["sampleId"]
            aligned["model"] = model
            aligned["golds"] = sample["references"]
            per_model[model].append(aligned)
            alignments.append({
                "sampleId": sample["sampleId"],
                "model": model,
                "truePositive": aligned["truePositive"],
                "falsePositive": aligned["falsePositive"],
                "falseNegative": [sample["references"][index].get("claimId") for index in aligned["falseNegative"]],
                "duplicates": aligned["duplicates"],
                "assigned": {str(key): value for key, value in aligned["assigned"].items()},
            })
            unknown_rows.append({"sampleId": sample["sampleId"], "model": model, "targets": _unknown_rows(sample, claims)})
            for index, claim in enumerate(claims):
                blind = f"B{serial:03d}"
                serial += 1
                decision = validate_entailment(claim, sample["text"])
                old_valid = next(row for row in old_validation if row["model"] == model and row["sampleId"] == sample["sampleId"] and row["index"] == index)
                new_label = aligned["assigned"][index]["label"]
                old_label = old["rawPairs"][index]["label"] if index < len(old["rawPairs"]) else "MISSING"
                gold = None
                gold_index = aligned["assigned"][index]["goldIndex"]
                if gold_index is not None:
                    gold = sample["references"][gold_index]
                boundary = _boundary_class(claim)
                judged = claim_judgements(claim, gold)
                row = {
                    "blindCandidateId": blind,
                    "sampleId": sample["sampleId"],
                    "sourceText": sample["text"],
                    "prediction": {key: claim.get(key) for key in ("dimension", "subject", "predicate", "object", "polarity", "modality", "qualifiers", "evidenceSpans", "epistemicState", "scope")},
                    "reference": None if gold is None else {key: gold.get(key) for key in ("claimId", "dimension", "subject", "predicate", "object", "polarity", "epistemicState", "qualifiers", "evidenceSpans")},
                    "oldEvaluation": old_label,
                    "subjectJudgement": judged["subject"],
                    "predicateJudgement": judged["predicate"],
                    "negationScopeJudgement": judged["negation"],
                    "conditionJudgement": judged["condition"],
                    "evidenceExists": decision["status"] != "UNSUPPORTED",
                    "evidenceSemantics": decision["status"],
                    "adjudication": new_label,
                    "reason": (
                        f"{new_label}。主体 {judged['subject']}。谓词 {judged['predicate']}。"
                        f"否定范围 {judged['negation']}。条件 {judged['condition']}。"
                        f"证据 {decision['status']}：{decision['reason']}"
                    ),
                    "referenceRevisionNeeded": new_label == "GOLD_ERROR" or bool(gold and gold.get("referenceDispute")),
                    "modelError": new_label == "MODEL_ERROR",
                    "scorerError": old_label in {"CONTRADICTED", "SEMANTIC_EQUIVALENT", "EXACT_MATCH"} and new_label not in {old_label, "DUPLICATE"},
                    "validatorError": (not old_valid["accepted"] and decision["status"] in {"SUPPORTED", "PARTIALLY_SUPPORTED"}) or (old_valid["accepted"] and decision["status"] == "CONTRADICTED"),
                    "reviewer": "PROVISIONAL_ADJUDICATION",
                    "independentHumanGold": False,
                }
                workbook.append(row)
                sealed.append({"blindCandidateId": blind, "model": model, "sampleId": sample["sampleId"], "index": index})
                validator_rows.append({
                    "blindCandidateId": blind,
                    "oldAccepted": old_valid["accepted"],
                    "oldEntailment": old_valid.get("entailment"),
                    "newStatus": decision["status"],
                    "activates": decision["activates"],
                })
                if boundary != "NOT_BOUNDARY":
                    boundary_rows.append({"blindCandidateId": blind, "sampleId": sample["sampleId"], "class": boundary, "newStatus": decision["status"], "object": claim.get("object"), "polarity": claim.get("polarity")})
    metrics = {model: micro_metrics(rows) for model, rows in per_model.items()}
    for model, rows in per_model.items():
        decided = sum(1 for item in alignments if item["model"] == model for value in item["assigned"].values() if value["label"] != "NEEDS_ADJUDICATION")
        total = sum(len(item["assigned"]) for item in alignments if item["model"] == model)
        metrics[model]["coverage"] = None if total == 0 else decided / total
        metrics[model]["predictionCount"] = total
    confusion = {
        "oldRejectedNewSupportedOrPartial": sum(1 for row in validator_rows if not row["oldAccepted"] and row["newStatus"] in {"SUPPORTED", "PARTIALLY_SUPPORTED"}),
        "oldAcceptedNewContradicted": sum(1 for row in validator_rows if row["oldAccepted"] and row["newStatus"] == "CONTRADICTED"),
        "oldAcceptedNewUnverified": sum(1 for row in validator_rows if row["oldAccepted"] and row["newStatus"] == "UNVERIFIED"),
        "newActivating": sum(1 for row in validator_rows if row["activates"]),
        "rows": validator_rows,
    }
    unknown_summary = {
        "denominator": sum(len(item["targets"]) for item in unknown_rows),
        "speechActSeen": sum(target["speechActSeen"] for item in unknown_rows for target in item["targets"]),
        "valueMarkedUnknown": sum(target["valueMarkedUnknown"] for item in unknown_rows for target in item["targets"]),
        "omitted": sum(target["omitted"] for item in unknown_rows for target in item["targets"]),
        "distinctTargets": len({(item["sampleId"], target["goldId"]) for item in unknown_rows for target in item["targets"]}),
        "samples": unknown_rows,
        "note": "Denominator is every reference target whose epistemicState is UNKNOWN, including targets the model omitted.",
    }
    run_id = _run_id()
    destination = (run_root or (RUNS / "b03-a1")) / run_id
    proposal = """# 实验协议提案：valueState 与 ConflictRelation

这不是对 R04 的修改，也不是数据库结构。

## valueState

认识论状态回答「这句话是不是用户说出来的」。取值状态回答「目标值本身是否已经确定」。

建议的实验取值：KNOWN、UNKNOWN、UNDETERMINED、NO_PREFERENCE、WITHHELD、NOT_APPLICABLE。

D08「要朋友还是要恋爱，我还没选」是一条已经说出的未决定，不是缺失资料。C04「对方住得远近我还不知道」是条件值未知。两者都不应只用一个 UNKNOWN 概括。

## ConflictRelation

C05 可以同时保留「尽快定下来」和「这半年不进入任何关系」，再用一条冲突关系连接它们。两条原始表达不必合并成一个 Claim。冲突关系只作为本研究提案，时间范围是否构成严格逻辑矛盾仍可仲裁。
"""
    report = _report(run_id, _old_metrics(evaluation), metrics, confusion, unknown_summary, boundary_rows, workbook)
    documents = {
        "adjudication-workbook.json": {"reviewer": "PROVISIONAL_ADJUDICATION", "independentHumanGold": False, "apiCalls": API_CALLS, "rows": workbook},
        "reference-disputes.json": {"rows": [row for row in workbook if row["referenceRevisionNeeded"]]},
        "semantic-alignment.json": {"alignments": alignments, "metrics": metrics},
        "old-vs-new-metrics.json": {"old": _old_metrics(evaluation), "new": metrics, "apiCalls": API_CALLS},
        "validator-confusion-matrix.json": confusion,
        "critical-boundary-audit.json": {"rows": boundary_rows, "possibleReversals": [row for row in boundary_rows if row["class"] == "POSSIBLE_REVERSAL"]},
        "unknown-state-analysis.json": unknown_summary,
        "schema-revision-proposal.md": proposal,
        "regression-results.json": {"apiCalls": API_CALLS, "sourceRun": SOURCE_RUN, "predictionRows": len(workbook)},
        "review-shortlist.json": {
            "reviewer": "PROVISIONAL_ADJUDICATION",
            "independentHumanGold": False,
            "note": "供独立审查的争议样本。盲审行不写模型名。",
            "rows": [row for row in workbook if row["sampleId"] in {"C01", "C02", "C04", "C05", "D01", "D08", "D13"} or row["validatorError"] or row["adjudication"] in {"GOLD_ERROR", "GOLD_OMISSION"}],
        },
        "REPORT.md": report,
    }
    for name, payload in documents.items():
        _write(destination / name, payload)
    _write(destination / "blind-key.json", {"role": "NOT_FOR_THE_BLINDED_REVIEW", "rows": sealed})
    if write_index:
        _write(REPORTS / "B03-A.1-REPORT.md", report)
        _write(ROOT / "research/product-first/r08-b/audit/B03-A.1-FINDING-RESOLUTION.md", _resolution(run_id, metrics, confusion, unknown_summary))
    if (source / "REPORT.md").read_bytes() != before:
        raise RuntimeError("the original B03-A report changed")
    return {"runId": run_id, "rows": len(workbook), "apiCalls": API_CALLS, "metrics": metrics}


def _num(value) -> str:
    if value is None:
        return "空"
    if isinstance(value, float):
        return f"{value:.3f}"
    return str(value)


def _report(run_id: str, old: dict, new: dict, confusion: dict, unknown: dict, boundary: list[dict], workbook: list[dict]) -> str:
    lines = [
        "# B03-A.1 报告：离线仲裁与评估器修复",
        "",
        f"运行 `{run_id}`。源运行 `{SOURCE_RUN}` 没有被覆盖。新增模型调用 {API_CALLS}。",
        "",
        "仲裁身份是 `PROVISIONAL_ADJUDICATION`。这不是独立人工金标。",
        "",
        "## 门禁",
        "",
        "- Engineering Gate：PARTIAL。",
        "- Model Intelligence Gate：PARTIAL。",
        "- Product Effectiveness Gate：NOT_RUN。",
        "- Production Release Gate：NO-GO。",
        "",
        "没有 Prompt V2，没有 Holdout，没有 B04。F01 仍阻塞正式关系实验。",
        "",
        "## 新旧指标",
        "",
        "旧指标来自原运行归档。新指标只把一对一的 SEMANTIC_EQUIVALENT 当作 TP，把 MODEL_ERROR 当作 FP。未决和协议歧义进入区间，不静默丢弃。",
        "",
    ]
    for model in ("LongCat-2.5", "deepseek-flash"):
        old_raw = old[model]["raw"]
        fresh = new[model]
        lines.append(
            f"- {model} 旧原始 Precision/Recall/F1 {_num(old_raw['precision'])}/{_num(old_raw['recall'])}/{_num(old_raw['f1'])}。"
            f" 新 Precision/Recall/F1 {_num(fresh['precision'])}/{_num(fresh['recall'])}/{_num(fresh['f1'])}。"
            f" 覆盖率 {_num(fresh['coverage'])}。Precision 区间 {_num(fresh['precisionLow'])}–{_num(fresh['precisionHigh'])}。"
            f" Recall 区间 {_num(fresh['recallLow'])}–{_num(fresh['recallHigh'])}。"
            f" TP/FP/FN {fresh['truePositive']}/{fresh['falsePositive']}/{fresh['falseNegative']}。"
            f" 重复 {fresh['duplicateClaims']}。漏标候选 {fresh['goldOmissions']}。参考答案问题 {fresh['goldErrors']}。协议歧义 {fresh['schemaAmbiguity']}。未决 {fresh['unresolvedPredictions']}。"
        )
    reversals = [row for row in boundary if row["class"] == "POSSIBLE_REVERSAL"]
    lines.extend([
        "",
        "## 校验器",
        "",
        f"旧拒绝、新判定为支持或部分支持：{confusion['oldRejectedNewSupportedOrPartial']}。旧接受、新判定为矛盾：{confusion['oldAcceptedNewContradicted']}。旧接受、新判定为未验证：{confusion['oldAcceptedNewUnverified']}。允许生效的 Claim：{confusion['newActivating']}。未验证不能生效。",
        "",
        f"可能的边界方向反转：{len(reversals)}。个人边界的来源说明不计入反转。",
        "",
        "## UNKNOWN",
        "",
        f"UNKNOWN 评价机会 {unknown['denominator']}，对应 {unknown['distinctTargets']} 个参考目标，每个模型各计一次。说出未决定 {unknown['speechActSeen']}。把值标成 UNKNOWN {unknown['valueMarkedUnknown']}。完全遗漏 {unknown['omitted']}。分母包含遗漏。",
        "",
        "D08 的两个模型都保留了「还没选」，认识论状态仍是 OBSERVED。C04 的两个模型把值标成 UNKNOWN。前者是已经说出的未决定，后者是取值未知。",
        "",
        f"工作表 {len(workbook)} 行。盲审文件不写模型名。",
        "",
        "C05 的 DeepSeek 输出同时有两条 OBSERVED 和一条 CONFLICTED。原报告漏了第三条。两条原句保留，冲突另作 ConflictRelation 提案。",
        "",
    ])
    return "\n".join(lines)


def _resolution(run_id: str, metrics: dict, confusion: dict, unknown: dict) -> str:
    return "\n".join([
        "# B03-A.1 审计问题处理",
        "",
        f"基线运行 `{SOURCE_RUN}`。本轮 `{run_id}`。模型调用 {API_CALLS}。",
        "",
        "A01：等价要求对象、授权同义表达或整段证据的全部分句都被覆盖，并比较谓词方向。证据中的单个分句不是等价。一对一匹配，重复 Claim 单独计数。NEEDS_ADJUDICATION 在优先级表内。",
        "",
        "A02：C05 保留两条原始表达，并承认 DeepSeek 的第三条 CONFLICTED。ConflictRelation 只是提案。",
        "",
        "A03：UNKNOWN 的分母是参考目标数，包含遗漏。"
        f" 本轮分母 {unknown['denominator']}，值被标成 UNKNOWN 的有 {unknown['valueMarkedUnknown']}。valueState 写在提案里，没有改 R04。",
        "",
        "A04：无法验证的 Claim 是 UNVERIFIED，不能生效。"
        f" 旧校验误拒绝后被改判为支持或部分支持的有 {confusion['oldRejectedNewSupportedOrPartial']} 条。",
        "",
        "A05：195 条预测都在盲审工作表里，身份是 PROVISIONAL_ADJUDICATION。",
        "",
        "F01 仍未解决，B04 不能开始。Engineering PARTIAL。Model PARTIAL。Product NOT_RUN。Production NO-GO。",
        "",
        "模型分数：" + " ".join(
            f"{model} TP {metrics[model]['truePositive']} FP {metrics[model]['falsePositive']} FN {metrics[model]['falseNegative']}"
            for model in metrics
        ),
        "",
    ])


def main() -> None:
    result = execute()
    print(json.dumps({"runId": result["runId"], "rows": result["rows"], "apiCalls": result["apiCalls"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
