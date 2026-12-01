"""Offline precision scope for the frozen C4 rankings.

This reads the saved orderings. It does not fuse again and it does not call a model.
Scope A is recall on slices that have a known positive.
Scope B is binary precision, complete precision, and coverage on every legal slice.
The original ablation's precision is Scope A and is not full-pool precision.
"""

from __future__ import annotations

import json
from pathlib import Path

from questionnaire.paths import R08B
from relationship_b04.build_c02 import _pair_judgments, materialize_inputs
from relationship_b04.c4_execute import C021_PRIMARY_K, L4B_PRIMARY_K, L4B_RUN
from relationship_b04.discovery import C021_POOL_VERSION, enumerate_discovery
from relationship_b04.evaluation import complete_precision_scope, macro_average, recall_at_k
from relationship_b04.semantic_retrieval import EVALUATED_AT

SOURCE_RUN = "b04-c04-20261201T050252Z"
C021_KS = (5, 10, 20)
L4B_KS = (1, 3, 5)


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def _metric_block(orders: dict[str, list[str]], labels: dict[str, dict[str, str]], ks: tuple[int, ...]) -> dict:
    positives = {
        key: [item for item, label in judgments.items() if label == "POSITIVE"]
        for key, judgments in labels.items()
    }
    scope_a_keys = [key for key, relevant in positives.items() if relevant]
    per_combo = {}
    for combo, ranked in orders.items():
        per_k = {}
        for k in ks:
            recall_rows = []
            recall_counts = []
            scope_a_slices = []
            scope_b_slices = []
            nonempty = 0
            for key, judgments in labels.items():
                order = list(ranked.get(key) or [])
                scope_b_slices.append({"ranked": order, "judgments": judgments})
                if order:
                    nonempty += 1
                relevant = positives[key]
                if not relevant:
                    continue
                metric = recall_at_k(order, relevant, k)
                recall_rows.append(metric)
                recall_counts.append({"hits": metric.get("hits", 0), "relevant": len(relevant)})
                scope_a_slices.append({"ranked": order, "judgments": judgments})
            per_k[str(k)] = {
                "scopeA": {
                    "definition": "slices with at least one known positive",
                    "slices": len(scope_a_keys),
                    "macroRecall": macro_average(recall_rows),
                    "precisionOnPositiveSlices": complete_precision_scope(scope_a_slices, k),
                },
                "scopeB": {
                    "definition": "every legal user-purpose or case slice",
                    "slices": len(labels),
                    "slicesWithRanking": nonempty,
                    "userCoverage": None if not labels else nonempty / len(labels),
                    "precisionOnAllLegalSlices": complete_precision_scope(scope_b_slices, k),
                },
            }
        per_combo[combo] = per_k
    return per_combo


def _c021_labels() -> dict[str, dict[str, str]]:
    population = _load(R08B / "datasets/b04-c02.1/population.json")
    judgments = _load(R08B / "datasets/b04-c02.1/references/judgments.json")["cases"]
    enumeration = enumerate_discovery(materialize_inputs(population, pool_version=C021_POOL_VERSION), as_of=EVALUATED_AT)
    eligible: dict[tuple[str, str], set[str]] = {}
    for pair in enumeration["pairs"]:
        if not pair["mayEnterDiscoveryPool"]:
            continue
        eligible.setdefault((pair["leftId"], pair["purpose"]), set()).add(pair["rightId"])
        eligible.setdefault((pair["rightId"], pair["purpose"]), set()).add(pair["leftId"])
    pair_label = _pair_judgments(judgments)
    labels = {}
    for (owner_id, purpose), candidates in eligible.items():
        key = f"{owner_id}|{purpose}"
        labels[key] = {
            candidate_id: pair_label.get((owner_id, candidate_id, purpose), "UNJUDGED")
            for candidate_id in candidates
        }
    return labels


def _map_relationship(value: str) -> str:
    return {"SUPPORTED": "POSITIVE", "CONFLICT": "NEGATIVE"}.get(value, "AMBIGUOUS")


def _l4b_labels(budget: str) -> dict[str, dict[str, str]]:
    root = R08B / L4B_RUN
    name = "track-r-equal-information-rankings.json" if budget == "EQUAL" else "track-r-expanded-information-rankings.json"
    rows = _load(root / name)["L1"]
    references = _jsonl(R08B / "datasets/b04-c022/l4-b/dev-v0.2/track-r-references.jsonl")
    raw = {}
    for row in references:
        if row["referenceDimension"] == "relationshipHypothesis" and row["direction"] == "NONE":
            raw[row["candidateId"]] = _map_relationship(row["value"])
    labels = {}
    for row in rows:
        labels[row["caseId"]] = {
            candidate_id: raw.get(candidate_id, "UNJUDGED")
            for candidate_id in row["legalCandidateIds"]
        }
    return labels


def build_supplement() -> dict:
    saved = _load(R08B / "datasets/b04-c04/runs" / SOURCE_RUN / "rankings.json")
    c021_labels = _c021_labels()
    datasets = []
    for model in ("L1", "L2", "A3"):
        block = saved["rankings"][f"b04-c02.1|{model}|REP0"]
        datasets.append({
            "dataset": "b04-c02.1",
            "model": model,
            "budget": "REP0_R1_P0",
            "legalSlices": len(c021_labels),
            "metrics": _metric_block(block, c021_labels, C021_KS),
            "primaryK": C021_PRIMARY_K,
        })
    for model in ("L1", "L2"):
        for budget in ("EQUAL", "EXPANDED"):
            labels = _l4b_labels(budget)
            block = saved["rankings"][f"l4b|{model}|{budget}"]
            datasets.append({
                "dataset": "b04-c022-l4b-dev-0.2",
                "model": model,
                "budget": budget,
                "legalSlices": len(labels),
                "metrics": _metric_block(block, labels, L4B_KS),
                "primaryK": L4B_PRIMARY_K,
            })
    return {
        "sourceRun": SOURCE_RUN,
        "retrievalRerun": False,
        "externalModelCalls": 0,
        "publishesMatch": False,
        "scopeA": "Recall and the old positive-slice precision. This is not full-pool precision.",
        "scopeB": "Binary precision, complete precision, and coverage over every legal slice.",
        "datasets": datasets,
    }


def _fmt(metric: dict) -> str:
    if not isinstance(metric, dict) or metric.get("value") is None:
        return str(metric.get("status") if isinstance(metric, dict) else metric)
    return f"{float(metric['value']):.4f}"


def render_markdown(summary: dict) -> str:
    lines = [
        "# B04-C04 离线评价补充",
        "",
        f"来源排名 `datasets/b04-c04/runs/{SOURCE_RUN}/rankings.json`。没有重跑召回，没有新的融合，没有外部模型调用。",
        "原报告 `B04-C04-ABLATION.md` 保持不动。那里的 Precision 只统计了有已知正例的切片，不能称为全池 Precision。",
        "",
        "Scope A：有已知正例的切片，报告 Recall。同一切片上的 Precision 仍叫正例切片 Precision。",
        "Scope B：全部合法用户用途切片，或 L4-B 的全部合法案例。报告 Binary Precision、完整 Precision 和覆盖率。",
        "完整 Precision 在返回候选里还有 AMBIGUOUS 或 UNJUDGED 时保持 UNRESOLVED。",
        "",
    ]
    for block in summary["datasets"]:
        lines.append(f"## {block['dataset']} / {block['model']} / {block['budget']}")
        lines.append("")
        lines.append(f"合法切片 {block['legalSlices']}。主 K={block['primaryK']}。")
        lines.append("")
        lines.append("| 组合 | Scope A Recall | Scope A 正例切片 Binary Precision | Scope B Binary Precision | Scope B 完整 Precision | Scope B 标签覆盖 |")
        lines.append("| --- | ---: | ---: | ---: | ---: | ---: |")
        k = str(block["primaryK"])
        for combo, per_k in block["metrics"].items():
            item = per_k[k]
            scope_a = item["scopeA"]
            scope_b = item["scopeB"]["precisionOnAllLegalSlices"]
            lines.append(
                "| {combo} | {recall} | {old} | {binary} | {complete} | {coverage} |".format(
                    combo=combo,
                    recall=_fmt(scope_a["macroRecall"]),
                    old=_fmt(scope_a["precisionOnPositiveSlices"]["binaryPrecisionMicro"]),
                    binary=_fmt(scope_b["binaryPrecisionMicro"]),
                    complete=_fmt(scope_b["completePrecision"]),
                    coverage="不适用" if scope_b["labelCoverage"] is None else f"{scope_b['labelCoverage']:.4f}",
                )
            )
        lines.append("")
    lines.extend([
        "L4-B 的关系参考里，UNRESOLVED 映射为 AMBIGUOUS，不进入 Binary Precision，也不算已知正例的漏召回。",
        "C02.1 与 L4-B 的参考仍然分开。两套数字都不能写成生产准确率。",
        "",
        "`publishesMatch=false`。",
        "",
    ])
    return "\n".join(lines)


def write_supplement() -> dict:
    summary = build_supplement()
    report = R08B / "reports/B04-C04-OFFLINE-EVALUATION-SUPPLEMENT.md"
    data = R08B / "reports/B04-C04-OFFLINE-EVALUATION-SUPPLEMENT.json"
    report.write_text(render_markdown(summary), encoding="utf-8")
    data.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return summary


def main() -> None:
    summary = write_supplement()
    print(json.dumps({"datasets": len(summary["datasets"]), "externalModelCalls": 0}, ensure_ascii=False))


if __name__ == "__main__":
    main()
