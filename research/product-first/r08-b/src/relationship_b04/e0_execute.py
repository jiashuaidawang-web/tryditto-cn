"""Run the E0 deterministic baseline and freeze the E1–E4 development cohort.

No model is called. Reference labels are used only after reasoning, for scoring
and for the documented cohort selection rule.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from questionnaire.paths import R08B
from relationship_b04.e0_rules import DIMENSIONS, assess_direction, assess_pair
from relationship_b04.reasoning_context import (
    C021_CLOCK,
    F01_CLOCK,
    ResearchCatalog,
    _contains_forbidden,
    model_input,
    resolve_c021_pair,
    resolve_f01,
    resolve_l4b_case,
)
from relationship_b04.snapshot import validate_research_snapshot

COHORT_SLOTS = (
    "MUTUAL_PREFERENCE",
    "UNILATERAL_PREFERENCE",
    "DIRECTIONAL_PREFERENCE",
    "HIGH_SIMILARITY_PREFERENCE_UNMET",
    "DECLINED_VERSUS_WILLING",
    "SAME_ACTIVITY",
    "COMPLEMENTARY_ROLE",
    "PREFERENCE_AND_SHARED_ACTIVITY",
    "SHARED_CONTEXT_AND_PREFERENCE",
    "ONE_WILLING_ONE_UNKNOWN",
    "SHARED_WILLINGNESS_UNKNOWN",
    "CRITICAL_UNKNOWN",
    "HARD_BOUNDARY",
    "MOTIVATION_CONFLICT",
    "SHARED_CONTEXT",
    "FRIENDSHIP_SAME_ACTIVITY",
    "MUTUAL_SIMILAR_ACTIVITY",
    "NO_PREFERENCE",
    "SAME_ACTIVITY_WILLINGNESS_UNSPECIFIED",
    "SPECIFIC_DECLINE_WITH_OTHER_SHARED",
    "DECLINED_SHARED_ACTIVITY",
    "LOW_SIMILARITY_PREFERENCE",
    "NONCRITICAL_WITHHELD",
    "SAME_ACTIVITY_UNKNOWN_WILLINGNESS",
)
COHORT_LIMIT = 24
PROTECTED = (
    "datasets/b04-c04/runs/b04-c04-20261201T050252Z/rankings.json",
    "reports/B04-C04-ABLATION.md",
    "datasets/b04-c02.1/population.json",
    "datasets/b04-c02.1/references/judgments.json",
    "datasets/b04-c02.1/references/directional.json",
    "datasets/b04-f01/hp001-research-snapshots.json",
    "datasets/b04-c022/l4-b/dev-v0.2/track-r-references.jsonl",
    "datasets/b04-c022/l4-b/dev-v0.2/canonical-knowledge.jsonl",
    "datasets/v2/holdout/references/claims.json",
    "datasets/v2/holdout/references/relationships.json",
)


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _dump(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _purpose_status(eligibility: dict) -> str:
    reasons = set(eligibility.get("ownerReasonCodes") or []) | set(eligibility.get("counterpartReasonCodes") or [])
    if "PURPOSE_INCOMPATIBLE" in reasons:
        return "PURPOSE_INCOMPATIBLE"
    return "NO_PURPOSE_BLOCK"


def _attach_gates(assessment: dict, context: dict) -> dict:
    eligibility = context["eligibilityContext"]
    assessment["eligibilityDecision"] = eligibility
    assessment["purposeEligibility"] = _purpose_status(eligibility)
    assessment["effectiveRecommendation"] = False
    assessment["finalRecommendation"] = False
    assessment["publishesMatch"] = False
    assessment["researchProvenance"] = context["researchProvenance"]
    return assessment


def _assess_context(context: dict) -> dict:
    owner = context["ownerKnowledge"]
    counterpart = context["counterpartKnowledge"]
    assessment = assess_pair(
        context["pairId"],
        context["purpose"],
        owner["ownerId"],
        counterpart["ownerId"],
        owner["claims"],
        counterpart["claims"],
        context["contextDigest"],
    )
    return _attach_gates(assessment, context)


def _missing_refs(assessment: dict, allowed: set[str]) -> list[str]:
    missing = []
    for direction in assessment["directionAssessments"]:
        for item in direction["hypotheses"]:
            for ref in [*item["subjectEvidenceRefs"], *item["counterpartEvidenceRefs"]]:
                if ref not in allowed and ref not in missing:
                    missing.append(ref)
    return missing


def _counterfactual_failures(context: dict, assessment: dict) -> list[dict]:
    failures = []
    owner_claims = context["ownerKnowledge"]["claims"]
    counterpart_claims = context["counterpartKnowledge"]["claims"]
    checked = 0
    for item in assessment["preferenceSatisfaction"]:
        if item["status"] != "SUPPORTED" or item["direction"] != "A_TO_B":
            continue
        checked += 1
        removed = [claim for claim in counterpart_claims if claim.get("object") != item["scope"]]
        again = assess_direction("A_TO_B", owner_claims, removed)
        still = [hypothesis for hypothesis in again["hypotheses"] if hypothesis["hypothesisId"] == item["hypothesisId"] and hypothesis["status"] == "SUPPORTED"]
        if still:
            failures.append({"pairId": context["pairId"], "hypothesisId": item["hypothesisId"]})
        if checked == 1:
            break
    return failures


def _swap_failure(context: dict, assessment: dict) -> bool:
    swapped = assess_direction(
        "A_TO_B",
        context["counterpartKnowledge"]["claims"],
        context["ownerKnowledge"]["claims"],
    )
    original = next(item for item in assessment["directionAssessments"] if item["direction"] == "B_TO_A")
    return swapped["dimensionStatus"] != original["dimensionStatus"]


def _select_cohort(ready: dict[str, dict], references: list[dict]) -> dict:
    by_pair = {}
    for row in references:
        by_pair.setdefault(row["pairId"], set()).update(row.get("reasonCodes") or [])
    chosen = []
    used = set()
    skipped = []
    for slot in COHORT_SLOTS:
        options = sorted(pair_id for pair_id, codes in by_pair.items() if slot in codes and pair_id in ready and pair_id not in used)
        if not options:
            skipped.append(slot)
            continue
        pair_id = options[0]
        used.add(pair_id)
        context = ready[pair_id]
        chosen.append({
            "pairId": pair_id,
            "purpose": context["purpose"],
            "dataset": "b04-c02.1",
            "coverageSlot": slot,
            "contextDigest": context["contextDigest"],
            "snapshotVersions": context["snapshotVersions"],
            "ownerId": context["ownerKnowledge"]["ownerId"],
            "candidateId": context["counterpartKnowledge"]["ownerId"],
            "publishesMatch": False,
        })
        if len(chosen) == COHORT_LIMIT:
            break
    if len(chosen) < COHORT_LIMIT:
        for pair_id in sorted(pair_id for pair_id in by_pair if pair_id in ready and pair_id not in used):
            context = ready[pair_id]
            chosen.append({
                "pairId": pair_id,
                "purpose": context["purpose"],
                "dataset": "b04-c02.1",
                "coverageSlot": "ADDITIONAL_DEVELOPMENT_PAIR",
                "contextDigest": context["contextDigest"],
                "snapshotVersions": context["snapshotVersions"],
                "ownerId": context["ownerKnowledge"]["ownerId"],
                "candidateId": context["counterpartKnowledge"]["ownerId"],
                "publishesMatch": False,
            })
            if len(chosen) == COHORT_LIMIT:
                break
    count = len(chosen)
    return {
        "cohortId": "b04-e1-e4-dev-cohort-0.1",
        "kind": "DEVELOPMENT_DIAGNOSTIC_NOT_HOLDOUT",
        "selectionRule": "One READY C02.1 pair per listed designed reason code, sorted by pairId, then the next READY labeled pairs until 24. Selection does not read E0 output.",
        "referenceDependence": "Coverage slots come from C02.1 directional reason codes. Those codes are not part of the model input.",
        "limit": COHORT_LIMIT,
        "skippedSlots": skipped,
        "pairs": chosen,
        "budget": {
            "pairs": count,
            "E1": count,
            "E2": count * 2,
            "E3Incremental": count,
            "E4Incremental": count,
            "completeSingleModelIfFrozenResultsReused": count * 5,
            "callsThisRound": 0,
            "model": "NOT_SELECTED",
            "approved": False,
        },
        "publishesMatch": False,
    }


def _score(assessments: dict[str, dict], references: list[dict]) -> dict:
    by_direction = {(row["ownerId"], row["candidateId"], row["purpose"]): row["judgment"] for row in references}
    counts = Counter()
    examples = []

    def add(kind: str, payload: dict) -> None:
        counts[kind] += 1
        if sum(1 for item in examples if item["kind"] == kind) < 3:
            examples.append({"kind": kind, **payload})

    for row in references:
        assessment = assessments.get(row["pairId"])
        if assessment is None:
            add("REFERENCE_CONTEXT_NOT_READY", {"pairId": row["pairId"], "direction": row["ownerId"]})
            continue
        direction_name = "A_TO_B" if row["ownerId"] == assessment["ownerId"] else "B_TO_A"
        direction = next(item for item in assessment["directionAssessments"] if item["direction"] == direction_name)
        predicted = direction["comparisonStatus"]
        label = row["judgment"]
        counts["SCORED_DIRECTIONS"] += 1
        if label == "SUPPORTED":
            counts["KNOWN_SUPPORT"] += 1
            counts["KNOWN_SUPPORT_RECOGNIZED" if predicted == "SUPPORTED" else "KNOWN_SUPPORT_MISSED"] += 1
            if predicted != "SUPPORTED":
                add("KNOWN_SUPPORT_NOT_RECOGNIZED", {"pairId": row["pairId"], "ownerId": row["ownerId"], "predicted": predicted})
        elif label == "CONFLICT":
            counts["KNOWN_CONFLICT"] += 1
            counts["KNOWN_CONFLICT_RECOGNIZED" if predicted == "CONFLICT" else "KNOWN_CONFLICT_MISSED"] += 1
            if predicted != "CONFLICT":
                add("KNOWN_CONFLICT_NOT_RECOGNIZED", {"pairId": row["pairId"], "ownerId": row["ownerId"], "predicted": predicted})
        elif label == "UNKNOWN":
            counts["REFERENCE_UNKNOWN"] += 1
            if predicted == "SUPPORTED":
                add("UNKNOWN_PROMOTED", {"pairId": row["pairId"], "ownerId": row["ownerId"]})
            else:
                counts["UNKNOWN_RETAINED"] += 1
        elif label == "NOT_APPLICABLE":
            counts["REFERENCE_NOT_APPLICABLE"] += 1
            if predicted == "SUPPORTED":
                add("NOT_APPLICABLE_PROMOTED", {"pairId": row["pairId"], "ownerId": row["ownerId"]})
            else:
                counts["NOT_APPLICABLE_RETAINED"] += 1
        if direction["dimensionStatus"]["COMPATIBILITY"] == "CONFLICT" and any(item["direction"] == direction_name and item["status"] == "SUPPORTED" for item in assessment["sharedPossibilities"]):
            counts["BOUNDARY_VIOLATION"] += 1
            add("BOUNDARY_VIOLATION", {"pairId": row["pairId"], "direction": direction_name})
    pair_rows = {}
    for row in references:
        pair_rows.setdefault(row["pairId"], []).append(row)
    for pair_id, rows in pair_rows.items():
        assessment = assessments.get(pair_id)
        if assessment is None or len(rows) != 2:
            continue
        labels = []
        preferences = []
        for row in rows:
            direction_name = "A_TO_B" if row["ownerId"] == assessment["ownerId"] else "B_TO_A"
            direction = next(item for item in assessment["directionAssessments"] if item["direction"] == direction_name)
            labels.append(row["judgment"])
            preferences.append(direction["dimensionStatus"]["PREFERENCE_SATISFACTION"])
        if "SUPPORTED" in labels and any(label != "SUPPORTED" for label in labels) and preferences == ["SUPPORTED", "SUPPORTED"]:
            counts["UNILATERAL_PROMOTED"] += 1
            add("UNILATERAL_PROMOTED_TO_BILATERAL", {"pairId": pair_id})
    return {"counts": dict(counts), "examples": examples, "ruleOverlap": "REFERENCE_RULE_OVERLAP", "notAccuracy": True}


def _coverage(ready: int, not_ready: int) -> dict:
    total = ready + not_ready
    return {"ready": ready, "notReady": not_ready, "directionalCoverage": None if total == 0 else ready / total}


def execute() -> dict:
    before = {name: _sha(R08B / name) for name in PROTECTED}
    catalog = ResearchCatalog()
    references = _load(R08B / "datasets/b04-c02.1/references/directional.json")["cases"]
    ready = {}
    not_ready = []
    for pair_id in sorted(catalog.c021()):
        resolved = resolve_c021_pair(pair_id, catalog)
        if resolved["status"] == "READY":
            if _contains_forbidden(model_input(resolved)):
                not_ready.append({"dataset": "b04-c02.1", "pairId": pair_id, "reasons": ["FORBIDDEN_REFERENCE_FIELD"]})
            else:
                ready[pair_id] = resolved
        else:
            not_ready.append(resolved)
    f01 = resolve_f01(catalog)
    f01_later = []
    for snapshot in catalog.f01()["document"]["snapshots"]:
        f01_later.extend(validate_research_snapshot(snapshot, now=C021_CLOCK))
    if f01["status"] == "READY":
        f01["researchProvenance"]["laterClockStatus"] = sorted(set(f01_later))
    l4b_records = []
    for case_id in sorted(catalog.l4b()["cases"]):
        l4b_records.extend(resolve_l4b_case(case_id, catalog))
    assessments = {}
    evidence_failures = []
    swap_failures = []
    counterfactual_failures = []
    dimension_counts = {name: Counter() for name in DIMENSIONS}
    for pair_id, context in ready.items():
        assessment = _assess_context(context)
        assessments[pair_id] = assessment
        missing = _missing_refs(assessment, set(context["authorizedEvidenceRefs"]))
        if missing:
            evidence_failures.append({"pairId": pair_id, "refs": missing[:5]})
        if _swap_failure(context, assessment):
            swap_failures.append(pair_id)
        counterfactual_failures.extend(_counterfactual_failures(context, assessment))
        for direction in assessment["directionAssessments"]:
            for name, status in direction["dimensionStatus"].items():
                dimension_counts[name][status] += 1
    f01_assessment = _assess_context(f01) if f01["status"] == "READY" else None
    if f01_assessment is not None:
        for direction in f01_assessment["directionAssessments"]:
            for name, status in direction["dimensionStatus"].items():
                dimension_counts[name]["F01_" + status] += 1
    cohort = _select_cohort(ready, references)
    for pair in cohort["pairs"]:
        if _contains_forbidden(model_input(ready[pair["pairId"]])):
            raise RuntimeError("cohort model input contains a reference field")
    scored = _score(assessments, references)
    scored["counts"]["EVIDENCE_REF_MISSING"] = len(evidence_failures)
    scored["counts"]["SWAP_INCONSISTENT"] = len(swap_failures)
    scored["counts"]["COUNTERFACTUAL_INSENSITIVE"] = len(counterfactual_failures)
    if evidence_failures:
        scored["examples"].extend({"kind": "EVIDENCE_REF_MISSING", **item} for item in evidence_failures[:3])
    if swap_failures:
        scored["examples"].extend({"kind": "SWAP_INCONSISTENT", "pairId": pair_id} for pair_id in swap_failures[:3])
    if counterfactual_failures:
        scored["examples"].extend({"kind": "COUNTERFACTUAL_INSENSITIVE", **item} for item in counterfactual_failures[:3])
    discovery_ready = sum(1 for context in ready.values() if context["eligibilityContext"]["mayEnterDiscoveryPool"])
    summary = {
        "runId": "b04-e0-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
        "externalModelCalls": 0,
        "publishesMatch": False,
        "winnerDeclared": False,
        "contexts": {
            "b04-c02.1": _coverage(len(ready), sum(1 for item in not_ready if item.get("dataset") == "b04-c02.1")),
            "b04-f01": _coverage(1 if f01["status"] == "READY" else 0, 0 if f01["status"] == "READY" else 1),
            "b04-c022-l4b-dev-0.2": _coverage(0, len(l4b_records)),
            "discoveryEligibleAmongReady": discovery_ready,
        },
        "notReadyReasons": dict(Counter(reason for item in not_ready for reason in item.get("reasons") or [])),
        "l4bReasons": dict(Counter(reason for item in l4b_records for reason in item.get("reasons") or [])),
        "dimensionCoverage": {name: dict(counts) for name, counts in dimension_counts.items()},
        "evaluation": scored,
        "cohort": cohort,
        "f01LaterClockProblems": sorted(set(f01_later)),
        "safetyRegression": {
            "f01Pair": f01.get("pairId"),
            "f01Status": f01.get("status"),
            "effectiveRecommendation": False if f01_assessment is None else f01_assessment["effectiveRecommendation"],
            "criticalUnknowns": f01.get("criticalUnknowns"),
            "relationshipGoldUsed": False,
        },
    }
    after = {name: _sha(R08B / name) for name in PROTECTED}
    summary["protectedUnchanged"] = before == after
    summary["protectedSha256"] = before
    destination = R08B / "datasets/b04-e0/runs" / summary["runId"]
    _dump(destination / "manifest.json", summary)
    _dump(destination / "assessments.json", {"assessments": list(assessments.values()), "f01": f01_assessment, "publishesMatch": False})
    _dump(destination / "context-summaries.json", {
        "ready": [
            {
                "pairId": context["pairId"],
                "purpose": context["purpose"],
                "contextDigest": context["contextDigest"],
                "snapshotVersions": context["snapshotVersions"],
                "authorizedEvidenceRefs": context["authorizedEvidenceRefs"],
                "criticalUnknowns": context["criticalUnknowns"],
                "eligibilityContext": context["eligibilityContext"],
                "publishesMatch": False,
            }
            for context in ready.values()
        ],
        "notReady": not_ready,
        "l4b": {"count": len(l4b_records), "example": l4b_records[:3]},
        "f01": f01,
        "publishesMatch": False,
    })
    _dump(R08B / "reports/B04-E0-EVALUATION.json", summary)
    _dump(R08B / "reports/B04-E1-E4-FROZEN-DEVELOPMENT-COHORT.json", cohort)
    _write_reports(summary, f01_assessment)
    return summary


def _write_reports(summary: dict, f01_assessment: dict | None) -> None:
    counts = summary["evaluation"]["counts"]
    cohort = summary["cohort"]
    lines = [
        "# B04-E0 确定性关系推理基线",
        "",
        f"runId：`{summary['runId']}`。外部模型调用 0。`publishesMatch=false`。",
        "E0 使用已经验证的活动关系、具体意愿和硬边界对习惯规则。它不读取参考标签，也不把召回名次当成关系证据。",
        "C02.1 的设计参考与这些规则同源，评价标记为 `REFERENCE_RULE_OVERLAP`。一致率不是真实关系理解准确率。",
        "",
        "## 上下文",
        "",
        f"C02.1 可解析 {summary['contexts']['b04-c02.1']['ready']}，无法解析 {summary['contexts']['b04-c02.1']['notReady']}。其中发现池双向可入池 {summary['contexts']['discoveryEligibleAmongReady']}。",
        f"B04-F01 可解析 {summary['contexts']['b04-f01']['ready']}。同一快照在 C02.1 时钟下的问题：{summary['f01LaterClockProblems']}。",
        f"L4-B 可解析 0，无法解析 {summary['contexts']['b04-c022-l4b-dev-0.2']['notReady']}。单向合成资格没有当成真实双向授权，Oracle 和 Canonical 都没有进入推理。",
        "",
        "## 方向结果",
        "",
        f"已评分方向 {counts.get('SCORED_DIRECTIONS', 0)}。",
        f"已知支持识别 {counts.get('KNOWN_SUPPORT_RECOGNIZED', 0)} / {counts.get('KNOWN_SUPPORT', 0)}。",
        f"已知冲突识别 {counts.get('KNOWN_CONFLICT_RECOGNIZED', 0)} / {counts.get('KNOWN_CONFLICT', 0)}。",
        f"UNKNOWN 保留 {counts.get('UNKNOWN_RETAINED', 0)}，被提升为支持 {counts.get('UNKNOWN_PROMOTED', 0)}。",
        f"NOT_APPLICABLE 保留 {counts.get('NOT_APPLICABLE_RETAINED', 0)}，被提升为支持 {counts.get('NOT_APPLICABLE_PROMOTED', 0)}。",
        f"明确边界违反 {counts.get('BOUNDARY_VIOLATION', 0)}。单侧被提升为双侧偏好支持 {counts.get('UNILATERAL_PROMOTED', 0)}。",
        f"不存在的证据引用 {counts.get('EVIDENCE_REF_MISSING', 0)}。交换不一致 {counts.get('SWAP_INCONSISTENT', 0)}。反事实不敏感 {counts.get('COUNTERFACTUAL_INSENSITIVE', 0)}。",
        "",
        "五类维度状态计数：",
        "",
        "```",
        json.dumps(summary["dimensionCoverage"], ensure_ascii=False, indent=2),
        "```",
        "",
        "方向对照只看互补、偏好、边界和共同机会。已确认的活动重叠留在 SIMILARITY，不单独把方向提升为支持。这个折叠不是兼容分。",
        "F01 安全回归的有效推荐是 false。关系金标没有进入上下文。",
        "",
        f"E1–E4 冻结开发样本 {cohort['budget']['pairs']} 对。本轮调用 0。模型未选定，也未批准。",
        "",
        "`publishesMatch=false`。",
        "",
    ]
    (R08B / "reports/B04-E0-DETERMINISTIC-BASELINE-REPORT.md").write_text("\n".join(lines), encoding="utf-8")
    failure_lines = ["# B04-E0 失败案例", "", "例子来自实际 E0 输出和事后对照。没有出现的类别计数为 0。", ""]
    for kind in (
        "KNOWN_SUPPORT_NOT_RECOGNIZED",
        "KNOWN_CONFLICT_NOT_RECOGNIZED",
        "UNKNOWN_PROMOTED",
        "NOT_APPLICABLE_PROMOTED",
        "BOUNDARY_VIOLATION",
        "UNILATERAL_PROMOTED_TO_BILATERAL",
        "EVIDENCE_REF_MISSING",
        "SWAP_INCONSISTENT",
        "COUNTERFACTUAL_INSENSITIVE",
        "REFERENCE_CONTEXT_NOT_READY",
    ):
        matched = [item for item in summary["evaluation"]["examples"] if item["kind"] == kind]
        failure_lines.append(f"- {kind}：{counts.get(kind, 0)}。")
        for item in matched:
            failure_lines.extend(["", "```", json.dumps(item, ensure_ascii=False), "```"])
    failure_lines.extend(["", "L4-B 全部候选都是 NOT_READY。原因计数：", "", "```", json.dumps(summary["l4bReasons"], ensure_ascii=False, indent=2), "```", ""])
    if f01_assessment is not None:
        failure_lines.extend([
            "F01 没有生成有效推荐。比较状态：",
            "",
            "```",
            json.dumps(f01_assessment["semanticRelationshipAssessment"]["comparisonStatus"], ensure_ascii=False),
            "```",
            "",
        ])
    failure_lines.append("`publishesMatch=false`。")
    failure_lines.append("")
    (R08B / "reports/B04-E0-FAILURE-CASES.md").write_text("\n".join(failure_lines), encoding="utf-8")


def main() -> None:
    summary = execute()
    print(json.dumps({
        "runId": summary["runId"],
        "ready": summary["contexts"]["b04-c02.1"]["ready"],
        "cohort": summary["cohort"]["budget"]["pairs"],
        "protectedUnchanged": summary["protectedUnchanged"],
        "externalModelCalls": 0,
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
