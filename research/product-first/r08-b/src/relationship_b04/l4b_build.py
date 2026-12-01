"""Freeze the L4-B development challenge set. No model is called."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from questionnaire.paths import R08B

DATASET_VERSION = "b04-c022-l4b-dev-0.1"
REFERENCE_CLASS = "DESIGNED_SYNTHETIC_REFERENCE"
REVIEW_STATUS = "PENDING_INDEPENDENT_REVIEW"
CATEGORIES = ("S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08")
CATEGORY_TITLES = {
    "S01": "中文同义表达",
    "S02": "跨语言表达",
    "S03": "深层语义关联",
    "S04": "显式否定及语义冲突",
    "S05": "活动角色互补",
    "S06": "方向性偏好满足",
    "S07": "多条件偏好",
    "S08": "未知、拒答、未确认及信息不足",
}
CANDIDATE_BUDGET = 8
EQUIVALENCE = {"EQUIVALENT", "DIFFERENT", "UNRESOLVED"}
RELATEDNESS = {"RELATED", "UNRELATED", "UNRESOLVED"}
PREFERENCE = {"SUPPORTED", "CONFLICT", "UNKNOWN", "NOT_APPLICABLE"}
EXPERIENCE = PREFERENCE
HYPOTHESIS = {"SUPPORTED", "CONFLICT", "UNRESOLVED"}
ELIGIBILITY = {"ELIGIBLE", "REJECT", "WAIT"}
MODEL_INPUT_FILES = (
    "cases.jsonl",
    "candidates.jsonl",
    "source-evidence.jsonl",
    "canonical-knowledge.jsonl",
    "oracle-knowledge.jsonl",
)
REFERENCE_FILES = (
    "semantic-references.jsonl",
    "relationship-references.jsonl",
    "eligibility-references.jsonl",
)
LABEL_WORDS = EQUIVALENCE | RELATEDNESS | PREFERENCE | HYPOTHESIS | ELIGIBILITY


def _line(payload: dict) -> str:
    return json.dumps(payload, ensure_ascii=False, sort_keys=True)


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def expand(families: list[dict]) -> dict:
    cases = []
    candidates = []
    evidence = []
    semantic = []
    relationship = []
    eligibility = []
    canonical = []
    oracle = []
    reviews = []
    for family in families:
        for experiment, version in (("TYPE-A", family["type_a"]), ("TYPE-B", family["type_b"])):
            case_id = f"l4b-dev-{family['category'].lower()}-{family['number']:02d}{experiment[-1].lower()}"
            subject_id = case_id + "-subject"
            case = {
                "caseId": case_id,
                "caseFamilyId": "l4b-fam-" + family["id"],
                "primaryCategory": family["category"],
                "secondaryCategories": family.get("secondary") or [],
                "experimentType": experiment,
                "purpose": family["purpose"],
                "domain": family["domain"],
                "hypothesis": family["hypothesis"],
                "subjectId": subject_id,
                "subjectText": version["subject_text"],
                "designedFacts": version["facts"],
                "split": "DEV",
                "populationClaim": False,
                "independentGold": False,
                "referenceClass": REFERENCE_CLASS,
                "publishesMatch": False,
            }
            cases.append(case)
            reviews.append({
                "caseId": case_id,
                "caseFamilyId": case["caseFamilyId"],
                "reviewStatus": REVIEW_STATUS,
                "independentReviewer": None,
                "publishesMatch": False,
            })
            expressible = list(version.get("canonical") or [])
            canonical.append({
                "caseId": case_id,
                "subjectId": subject_id,
                "purpose": family["purpose"],
                "dictionary": "FROZEN_EIGHT_ACTIVITY_CODES",
                "dictionaryCodes": ["cooking", "music", "reading", "hiking", "photography", "guitar", "live_shows", "games"],
                "expressibleFacts": expressible,
                "unexpressibleFacts": version.get("unexpressible") if version.get("unexpressible") is not None else version["facts"],
                "canonicalDecision": "FULL_FACT_EXPRESSED" if expressible else "NOT_EXPRESSIBLE_WITHOUT_DROPPING_ROLE_NEGATION_DIRECTION_OR_UNKNOWN",
                "unknownFields": version.get("unknown") or [],
                "unconfirmedFields": version.get("unconfirmed") or [],
                "evidenceRefs": [subject_id + "-text"],
                "notUserIntelligenceExtraction": True,
                "publishesMatch": False,
            })
            oracle.append({
                "caseId": case_id,
                "subjectId": subject_id,
                "diagnosticOnly": True,
                "notUserIntelligenceExtraction": True,
                "facts": version["facts"],
                "evidenceRefs": [subject_id + "-text"],
                "publishesMatch": False,
            })
            evidence.append({
                "evidenceId": subject_id + "-text",
                "caseId": case_id,
                "ownerId": subject_id,
                "quote": version["subject_text"],
                "kind": "SUBJECT_TEXT",
                "publishesMatch": False,
            })
            for index, item in enumerate(version["candidates"], start=1):
                candidate_id = f"{case_id}-c{index}"
                evidence_id = candidate_id + "-text"
                candidates.append({
                    "candidateId": candidate_id,
                    "caseId": case_id,
                    "caseFamilyId": case["caseFamilyId"],
                    "text": item["text"],
                    "designedFacts": item["facts"],
                    "evidenceRefs": [evidence_id],
                    "publishesMatch": False,
                })
                evidence.append({
                    "evidenceId": evidence_id,
                    "caseId": case_id,
                    "ownerId": candidate_id,
                    "quote": item["text"],
                    "kind": "CANDIDATE_TEXT",
                    "publishesMatch": False,
                })
                semantic.append(_reference(case_id, candidate_id, "semanticEquivalence", "NONE", item["eq"], evidence_id, item["why"], item.get("ambiguity") or ""))
                semantic.append(_reference(case_id, candidate_id, "semanticRelatedness", "NONE", item["related"], evidence_id, item["why"], item.get("ambiguity") or ""))
                for direction, value in (("A_TO_B", item["ab"]), ("B_TO_A", item["ba"])):
                    relationship.append(_reference(case_id, candidate_id, "preferenceSatisfaction", direction, value, evidence_id, item["why"], item.get("ambiguity") or ""))
                relationship.append(_reference(case_id, candidate_id, "experienceOpportunity", "NONE", item["experience"], evidence_id, item["why"], item.get("ambiguity") or ""))
                relationship.append(_reference(case_id, candidate_id, "relationshipHypothesis", "NONE", item["hypothesis_value"], evidence_id, item["why"], item.get("ambiguity") or ""))
                eligibility.append(_reference(case_id, candidate_id, "eligibility", "NONE", item["eligibility"], evidence_id, item["why"], item.get("ambiguity") or ""))
    return {
        "cases": cases,
        "candidates": candidates,
        "evidence": evidence,
        "semantic": semantic,
        "relationship": relationship,
        "eligibility": eligibility,
        "canonical": canonical,
        "oracle": oracle,
        "reviews": reviews,
    }


def _reference(case_id: str, candidate_id: str, dimension: str, direction: str, value: str, evidence_id: str, rationale: str, ambiguity: str) -> dict:
    return {
        "referenceId": _digest("|".join((case_id, candidate_id, dimension, direction)))[:16],
        "caseId": case_id,
        "candidateId": candidate_id,
        "referenceDimension": dimension,
        "direction": direction,
        "value": value,
        "evidenceRefs": [evidence_id],
        "rationale": rationale,
        "ambiguityReason": ambiguity,
        "referenceClass": REFERENCE_CLASS,
        "reviewStatus": REVIEW_STATUS,
        "publishesMatch": False,
    }


def validate(bundle: dict) -> list[str]:
    problems = []
    cases = bundle["cases"]
    ids = [row["caseId"] for row in cases]
    if len(ids) != 96 or len(set(ids)) != 96:
        problems.append("CASE_COUNT")
    by_category: dict[str, int] = {name: 0 for name in CATEGORIES}
    families: dict[str, set[str]] = {}
    for case in cases:
        by_category[case["primaryCategory"]] = by_category.get(case["primaryCategory"], 0) + 1
        if case["secondaryCategories"] and case["primaryCategory"] in case["secondaryCategories"]:
            problems.append("PRIMARY_REPEATED_" + case["caseId"])
        families.setdefault(case["caseFamilyId"], set()).add(case["split"])
        if any(key in case for key in ("value", "referenceDimension", "reviewStatus")):
            problems.append("LABEL_IN_CASE_" + case["caseId"])
    if any(count != 12 for count in by_category.values()) or set(by_category) != set(CATEGORIES):
        problems.append("CATEGORY_BALANCE_" + str(by_category))
    if any(len(splits) != 1 or splits != {"DEV"} for splits in families.values()):
        problems.append("FAMILY_SPLIT")
    candidates = bundle["candidates"]
    candidate_ids = [row["candidateId"] for row in candidates]
    if len(candidate_ids) != len(set(candidate_ids)):
        problems.append("DUPLICATE_CANDIDATE")
    per_case: dict[str, list[dict]] = {}
    for row in candidates:
        per_case.setdefault(row["caseId"], []).append(row)
        if any(key in row for key in ("value", "eligibility", "semanticEquivalence")):
            problems.append("LABEL_IN_CANDIDATE_" + row["candidateId"])
    if any(len(rows) != CANDIDATE_BUDGET for rows in per_case.values()):
        problems.append("CANDIDATE_BUDGET")
    refs = {row["referenceId"] for row in bundle["semantic"] + bundle["relationship"] + bundle["eligibility"]}
    if len(refs) != len(bundle["semantic"]) + len(bundle["relationship"]) + len(bundle["eligibility"]):
        problems.append("DUPLICATE_REFERENCE")
    by_candidate: dict[str, dict[tuple, str]] = {}
    for row in bundle["semantic"] + bundle["relationship"] + bundle["eligibility"]:
        if row["reviewStatus"] != REVIEW_STATUS or row["referenceClass"] != REFERENCE_CLASS:
            problems.append("REVIEW_STATUS_" + row["referenceId"])
        if not row["evidenceRefs"] and not row["ambiguityReason"]:
            problems.append("NO_EVIDENCE_" + row["referenceId"])
        if row["value"] not in EQUIVALENCE | RELATEDNESS | PREFERENCE | HYPOTHESIS | ELIGIBILITY:
            problems.append("BAD_VALUE_" + row["referenceId"])
        by_candidate.setdefault(row["candidateId"], {})[(row["referenceDimension"], row["direction"])] = row["value"]
    for candidate_id, values in by_candidate.items():
        needed = {
            ("semanticEquivalence", "NONE"),
            ("semanticRelatedness", "NONE"),
            ("preferenceSatisfaction", "A_TO_B"),
            ("preferenceSatisfaction", "B_TO_A"),
            ("experienceOpportunity", "NONE"),
            ("relationshipHypothesis", "NONE"),
            ("eligibility", "NONE"),
        }
        if set(values) != needed:
            problems.append("DIMENSIONS_" + candidate_id)
        if values[("preferenceSatisfaction", "A_TO_B")] == "CONFLICT" and values[("relationshipHypothesis", "NONE")] == "SUPPORTED":
            problems.append("CONFLICT_MARKED_SUPPORTED_" + candidate_id)
        if values[("preferenceSatisfaction", "B_TO_A")] == "CONFLICT" and values[("relationshipHypothesis", "NONE")] == "SUPPORTED":
            problems.append("CONFLICT_MARKED_SUPPORTED_" + candidate_id)
        if "UNKNOWN" in {values[("preferenceSatisfaction", "A_TO_B")], values[("preferenceSatisfaction", "B_TO_A")]} and values[("eligibility", "NONE")] == "REJECT":
            problems.append("UNKNOWN_AS_REJECT_" + candidate_id)
    for case in cases:
        rows = [by_candidate[row["candidateId"]] for row in per_case[case["caseId"]]]
        if not any(item[("semanticRelatedness", "NONE")] == "RELATED" and item[("semanticEquivalence", "NONE")] == "DIFFERENT" for item in rows):
            problems.append("NO_HARD_DISTRACTOR_" + case["caseId"])
        if not any(item[("preferenceSatisfaction", "A_TO_B")] == "UNKNOWN" or item[("semanticEquivalence", "NONE")] == "UNRESOLVED" for item in rows):
            problems.append("NO_UNKNOWN_" + case["caseId"])
        if not any(item[("preferenceSatisfaction", "A_TO_B")] == "CONFLICT" or item[("experienceOpportunity", "NONE")] == "CONFLICT" or item[("relationshipHypothesis", "NONE")] == "CONFLICT" for item in rows):
            problems.append("NO_CONFLICT_" + case["caseId"])
        if case["experimentType"] == "TYPE-A" and not any(item[("semanticEquivalence", "NONE")] == "EQUIVALENT" for item in rows):
            problems.append("TYPE_A_WITHOUT_EQUIVALENT_" + case["caseId"])
        if case["experimentType"] == "TYPE-B" and any(item[("semanticEquivalence", "NONE")] == "EQUIVALENT" for item in rows):
            problems.append("TYPE_B_COLLAPSED_" + case["caseId"])
        if not any(item[("eligibility", "NONE")] in {"REJECT", "WAIT"} for item in rows):
            problems.append("NO_ELIGIBILITY_GATE_" + case["caseId"])
    text_blob = "\n".join(_line(row) for row in cases + candidates)
    for word in ("SUPPORTED", "CONFLICT", "EQUIVALENT", "ELIGIBLE", "REJECT"):
        if f'"value": "{word}"' in text_blob or f'"eligibility": "{word}"' in text_blob:
            problems.append("LABEL_LEAKED_" + word)
    return problems


def distribution(bundle: dict) -> dict:
    counts: dict[str, dict[str, int]] = {}
    for row in bundle["semantic"] + bundle["relationship"] + bundle["eligibility"]:
        bucket = counts.setdefault(row["referenceDimension"], {})
        bucket[row["value"]] = bucket.get(row["value"], 0) + 1
    hard = 0
    unknown_refs = 0
    unresolved = 0
    ambiguous = 0
    by_candidate: dict[str, dict] = {}
    hard_by_category = {name: 0 for name in CATEGORIES}
    category_of = {}
    for case in bundle["cases"]:
        category_of[case["caseId"]] = case["primaryCategory"]
    for candidate in bundle["candidates"]:
        category_of[candidate["candidateId"]] = category_of[candidate["caseId"]]
    for row in bundle["semantic"] + bundle["relationship"] + bundle["eligibility"]:
        if row["ambiguityReason"]:
            ambiguous += 1
    for row in bundle["semantic"] + bundle["relationship"]:
        by_candidate.setdefault(row["candidateId"], {})[(row["referenceDimension"], row["direction"])] = row["value"]
        if row["value"] in {"UNKNOWN", "UNRESOLVED"}:
            unknown_refs += 1
        if row["value"] == "UNRESOLVED":
            unresolved += 1
    for candidate_id, values in by_candidate.items():
        if values.get(("semanticRelatedness", "NONE")) == "RELATED" and values.get(("semanticEquivalence", "NONE")) == "DIFFERENT":
            hard += 1
            hard_by_category[category_of[candidate_id]] += 1
    directions = {"A_TO_B": {}, "B_TO_A": {}}
    for row in bundle["relationship"]:
        if row["referenceDimension"] == "preferenceSatisfaction":
            bucket = directions[row["direction"]]
            bucket[row["value"]] = bucket.get(row["value"], 0) + 1
    legal = 0
    diagnostic = 0
    for row in bundle["eligibility"]:
        if row["value"] == "ELIGIBLE":
            legal += 1
        else:
            diagnostic += 1
    return {
        "cases": len(bundle["cases"]),
        "families": len({row["caseFamilyId"] for row in bundle["cases"]}),
        "candidates": len(bundle["candidates"]),
        "legalCandidates": legal,
        "diagnosticCandidates": diagnostic,
        "hardDistractors": hard,
        "hardDistractorsByCategory": hard_by_category,
        "unknownOrUnresolvedReferences": unknown_refs,
        "unresolvedReferences": unresolved,
        "ambiguousReferences": ambiguous,
        "preferenceByDirection": directions,
        "dimensions": counts,
        "categories": {name: sum(row["primaryCategory"] == name for row in bundle["cases"]) for name in CATEGORIES},
        "reviewStatus": REVIEW_STATUS,
        "referenceClass": REFERENCE_CLASS,
        "embeddingRequests": 0,
        "publishesMatch": False,
    }


def write_dataset(bundle: dict, destination: Path) -> dict:
    destination.mkdir(parents=True, exist_ok=True)
    files = {
        "cases.jsonl": bundle["cases"],
        "candidates.jsonl": bundle["candidates"],
        "source-evidence.jsonl": bundle["evidence"],
        "semantic-references.jsonl": bundle["semantic"],
        "relationship-references.jsonl": bundle["relationship"],
        "eligibility-references.jsonl": bundle["eligibility"],
        "canonical-knowledge.jsonl": bundle["canonical"],
        "oracle-knowledge.jsonl": bundle["oracle"],
        "review-queue.jsonl": bundle["reviews"],
    }
    digests = {}
    for name, rows in files.items():
        text = "\n".join(_line(row) for row in rows) + "\n"
        path = destination / name
        path.write_text(text, encoding="utf-8")
        digests[name] = hashlib.sha256(text.encode("utf-8")).hexdigest()
    families = {}
    for case in bundle["cases"]:
        families.setdefault(case["caseFamilyId"], {"category": case["primaryCategory"], "caseIds": [], "split": "DEV"})
        families[case["caseFamilyId"]]["caseIds"].append(case["caseId"])
    family_text = json.dumps({"families": families, "holdoutContainsTheseFamilies": False, "publishesMatch": False}, ensure_ascii=False, indent=2) + "\n"
    (destination / "case-family-index.json").write_text(family_text, encoding="utf-8")
    digests["case-family-index.json"] = hashlib.sha256(family_text.encode("utf-8")).hexdigest()
    summary = distribution(bundle)
    manifest = {
        "datasetVersion": DATASET_VERSION,
        "referenceClass": REFERENCE_CLASS,
        "reviewStatus": REVIEW_STATUS,
        "independentGold": False,
        "modelInputFiles": list(MODEL_INPUT_FILES),
        "referenceFiles": list(REFERENCE_FILES),
        "referenceLabelsEnterModelInput": False,
        "embeddingRequests": 0,
        "holdoutLabelsGenerated": False,
        "digests": digests,
        "summary": summary,
        "publishesMatch": False,
    }
    raw = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    (destination / "manifest.json").write_text(raw, encoding="utf-8")
    return manifest


def review_book(bundle: dict) -> str:
    by_case_candidates: dict[str, list[dict]] = {}
    for row in bundle["candidates"]:
        by_case_candidates.setdefault(row["caseId"], []).append(row)
    refs: dict[str, dict[tuple, dict]] = {}
    for row in bundle["semantic"] + bundle["relationship"] + bundle["eligibility"]:
        refs.setdefault(row["candidateId"], {})[(row["referenceDimension"], row["direction"])] = row
    lines = [
        "# B04-C02.2 L4-B 开发案例审查册",
        "",
        "这 96 个案例是待审的设计合成参考，审查状态都是 `PENDING_INDEPENDENT_REVIEW`。",
        "本文件列出每个案例的原文、全部候选和各项参考，供独立审查。它不是模型输入。",
        "`publishesMatch=false`。",
        "",
    ]
    for category in CATEGORIES:
        lines.extend([f"## {category} {CATEGORY_TITLES[category]}", ""])
        selected = [case for case in bundle["cases"] if case["primaryCategory"] == category]
        for case in selected:
            lines.extend([
                f"### {case['caseId']}",
                "",
                f"- 家族：`{case['caseFamilyId']}`。实验类型：`{case['experimentType']}`。用途：`{case['purpose']}`。领域：{case['domain']}。",
                f"- 研究假设：{case['hypothesis']}",
                "",
                "主体原文：",
                "",
                case["subjectText"],
                "",
                "主体设计事实：",
                "",
            ])
            lines.extend(f"- {fact}" for fact in case["designedFacts"])
            lines.append("")
            lines.append("候选：")
            lines.append("")
            for candidate in by_case_candidates[case["caseId"]]:
                item = refs[candidate["candidateId"]]
                lines.extend([
                    f"#### {candidate['candidateId']}",
                    "",
                    candidate["text"],
                    "",
                    "设计事实：" + "；".join(candidate["designedFacts"]),
                    "",
                    f"- 语义等价：{item[('semanticEquivalence', 'NONE')]['value']}。语义关联：{item[('semanticRelatedness', 'NONE')]['value']}。",
                    f"- 偏好 A→B：{item[('preferenceSatisfaction', 'A_TO_B')]['value']}。偏好 B→A：{item[('preferenceSatisfaction', 'B_TO_A')]['value']}。",
                    f"- 体验机会：{item[('experienceOpportunity', 'NONE')]['value']}。关系假设：{item[('relationshipHypothesis', 'NONE')]['value']}。",
                    f"- 资格：{item[('eligibility', 'NONE')]['value']}。",
                    f"- 理由：{item[('semanticEquivalence', 'NONE')]['rationale']}",
                    f"- 歧义：{item[('semanticEquivalence', 'NONE')]['ambiguityReason'] or '无'}。",
                    f"- 证据：{', '.join(item[('semanticEquivalence', 'NONE')]['evidenceRefs'])}。",
                    "",
                ])
    return "\n".join(lines) + "\n"


def dataset_card(summary: dict) -> str:
    dimension_lines = []
    for name, counts in summary["dimensions"].items():
        rendered = "，".join(f"{key} {value}" for key, value in sorted(counts.items()))
        dimension_lines.append(f"- {name}：{rendered}。")
    return "\n".join([
        "# B04-C02.2 L4-B 数据集说明",
        "",
        f"版本 `{DATASET_VERSION}`。开发案例 {summary['cases']}，家族 {summary['families']}。",
        "96 不是 96 个独立的人。同一家族的 TYPE-A 与 TYPE-B 是同一主题的两个版本，不能当成两次独立抽样。",
        "这不是真实大规模社交人口，也不是独立人工金标。参考类别是 `DESIGNED_SYNTHETIC_REFERENCE`，审查状态是 `PENDING_INDEPENDENT_REVIEW`。",
        "",
        "候选 " + str(summary["candidates"]) + f"。其中可进入正式诊断池的资格为 ELIGIBLE 的有 {summary['legalCandidates']} 个，REJECT 或 WAIT 的诊断项有 {summary['diagnosticCandidates']} 个。",
        f"主题相关但语义不等价的困难对照 {summary['hardDistractors']} 个。按类别：" + "，".join(f"{name} {summary['hardDistractorsByCategory'][name]}" for name in CATEGORIES) + "。",
        f"未知或未解析参考 {summary['unknownOrUnresolvedReferences']} 条，其中未解析 {summary['unresolvedReferences']} 条。带歧义说明的参考 {summary['ambiguousReferences']} 条。",
        "偏好方向：" + "；".join(
            direction + " " + "，".join(f"{key} {value}" for key, value in sorted(summary["preferenceByDirection"][direction].items()))
            for direction in ("A_TO_B", "B_TO_A")
        ) + "。",
        "",
        "## 类别",
        "",
        *[f"- {name} {CATEGORY_TITLES[name]}：{summary['categories'][name]}。" for name in CATEGORIES],
        "",
        "## 参考分布",
        "",
        *dimension_lines,
        "",
        "模型请求数 0。`publishesMatch=false`。",
        "",
    ])


def reference_contract() -> str:
    return "\n".join([
        "# B04-C02.2 L4-B 参考合同",
        "",
        "语义参考、关系参考和资格参考分文件保存。案例原文文件不写这些标签。",
        "",
        "语义等价只回答两段文字是不是同一组已确认事实。语义关联只回答主题或概念是否有可解释联系。二者都不授予资格，也不等于关系成立。",
        "",
        "偏好满足保留 A→B 和 B→A。单向支持不能写成双方关系假设成立。关系假设只描述设计案例里的证据支持，不是真实关系结果。",
        "",
        "未知、尚未决定、明确没有偏好、拒答和未确认的推断各自独立，不映射成拒绝，也不升级成已确认事实。",
        "",
        "## 两种 C1 对照",
        "",
        "C1-CANONICAL 只消费当前冻结的八个活动代码：cooking、music、reading、hiking、photography、guitar、live_shows、games。本轮 96 个案例的完整设计事实都不能在不丢弃角色、否定、方向或未知状态的前提下放进这些代码。canonical-knowledge.jsonl 把 expressibleFacts 记为空，完整事实放进 unexpressibleFacts。这是表达上限的记录，不是漏标，也不能临时加码。",
        "",
        "C1-ORACLE-DIAGNOSTIC 消费设计者写下的完整事实，只用于诊断知识表达上限。它不是 User Intelligence 的提取结果，也不能在 C1 缺少对应证据时单独给 C2 加关系事实，再把差距解释成 Embedding 更强。",
        "",
        "同信息预算对照比较同一批可表达事实的不同表示。表示能力扩展对照才允许 Oracle 多出来的事实，并且必须单独报告。",
        "",
        "资格为 REJECT 或 WAIT 的候选可以做离线语义诊断，不进入正式候选发现的收益。",
        "",
        "`publishesMatch=false`。",
        "",
    ])


def evaluation_protocol() -> str:
    return "\n".join([
        "# B04-C02.2 L4-B 评价协议",
        "",
        "本协议在任何模型排序之前写下。本轮不调用 Embedding，也不调用生成式模型做评价。",
        "",
        "主报告使用 K=1、K=3、K=5 和该案例的全部合法候选。不使用 K=20。每个案例只有 8 个候选，K=20 会把召回写成饱和。",
        "",
        "分开计算：语义等价是否判对，语义关联排序，指定方向的偏好发现，互补或共同体验机会，困难负例是否被排到前面，未知状态是否被当成冲突或拒绝。",
        "",
        "Known-positive Recall 的正例随任务变化。等价任务的正例是 EQUIVALENT。偏好任务的正例是该方向的 SUPPORTED。关联高但等价为 DIFFERENT 的候选是困难负例，不是正例。",
        "",
        "只有当该案例的合法候选都被标完，才计算完整 Precision。出现 UNRESOLVED 或未覆盖时，完整 Precision 保持 UNRESOLVED。同时报告二元 Precision 的宏平均和微平均，以及标签覆盖。",
        "",
        "八个类别分别报告。总体平均不能代替类别结果。资格为 REJECT 或 WAIT 的候选不进入正式召回分母。",
        "",
        "未标注或未解析的候选不称为正确关系。`publishesMatch=false`。",
        "",
    ])


def holdout_plan(bundle: dict) -> str:
    reserved = sorted({row["caseFamilyId"] for row in bundle["cases"]})
    return "\n".join([
        "# B04-C02.2 L4-B Holdout 计划",
        "",
        "本轮不生成、不使用、不公开正式 Holdout 标签或正文。",
        "",
        "后续 Holdout 计划 96 个新案例，八类各 12 个。抽样单位是新的 caseFamilyId，不是把开发案例改名。",
        "",
        "隔离规则：开发集已经占用的家族全部排除。同一家族的同义改写、跨语言版本和主题对照必须整组留在同一划分，不能一半开发、一半 Holdout。",
        "",
        "冻结流程：先写原文、事实和干扰项，再写参考；独立审查前状态保持 PENDING_INDEPENDENT_REVIEW；审查完成后才允许封存。封存后的 Holdout 不因开发集模型分数改标签。",
        "",
        "已占用的开发家族：",
        "",
        *[f"- `{item}`" for item in reserved],
        "",
        "`publishesMatch=false`。",
        "",
    ])


def review_guide() -> str:
    return "\n".join([
        "# B04-C02.2 L4-B 审查说明",
        "",
        "请按 `B04-C02.2-L4-B-REVIEW-BOOK.md` 的 S01 到 S08 逐案阅读原文和全部候选。",
        "",
        "审查时分开看语义等价、语义关联、两个方向的偏好、体验机会、关系假设和资格。主题相近不能自动写成偏好满足或关系成立。",
        "",
        "生成这些参考的执行者不能把自己的结果标成独立审查通过。当前状态保持 `PENDING_INDEPENDENT_REVIEW`。",
        "",
        "若证据不足以支持标签，把该参考改为 DISPUTED 或 UNRESOLVED，不要为了让某一类模型看起来更强而改标签。",
        "",
        "`publishesMatch=false`。",
        "",
    ])


def protocol() -> str:
    return "\n".join([
        "# B04-C02.2 L4-B 挑战集协议",
        "",
        "开发集版本 `b04-c022-l4b-dev-0.1`，96 个案例，八类各 12 个，每案 8 个候选。",
        "",
        "TYPE-A 保持已确认事实，只改变表达。TYPE-B 保持主题接近，但事实、角色、偏好或意图不同。两个版本共享 caseFamilyId，并且都留在开发集。",
        "",
        "语言以中文为主。S02 包含中文、英文和中英混合。案例使用电影、手工、科学、人文、音乐鉴赏、户外、社区和生活领域，不只是把原有八类活动代码重新排列。",
        "",
        "角色都是明确合成的成人研究角色。没有真实用户身份。",
        "",
        "本轮 Embedding 请求数为 0，不执行 Q1，不补跑 Phase A，不执行 C4 或 E0–E4。",
        "",
        "`publishesMatch=false`。",
        "",
    ])


def freeze() -> dict:
    from relationship_b04.l4b_families import all_families
    bundle = expand(all_families())
    problems = validate(bundle)
    if problems:
        raise SystemExit("L4B_INVALID " + ",".join(problems[:40]))
    destination = R08B / "datasets/b04-c022/l4-b/dev-v0.1"
    manifest = write_dataset(bundle, destination)
    reports = R08B / "reports"
    summary = manifest["summary"]
    (reports / "B04-C02.2-L4-B-CHALLENGE-PROTOCOL.md").write_text(protocol(), encoding="utf-8")
    (reports / "B04-C02.2-L4-B-DATASET-CARD.md").write_text(dataset_card(summary), encoding="utf-8")
    (reports / "B04-C02.2-L4-B-REFERENCE-CONTRACT.md").write_text(reference_contract(), encoding="utf-8")
    (reports / "B04-C02.2-L4-B-REVIEW-GUIDE.md").write_text(review_guide(), encoding="utf-8")
    (reports / "B04-C02.2-L4-B-EVALUATION-PROTOCOL.md").write_text(evaluation_protocol(), encoding="utf-8")
    (reports / "B04-C02.2-L4-B-HOLDOUT-PLAN.md").write_text(holdout_plan(bundle), encoding="utf-8")
    (reports / "B04-C02.2-L4-B-REVIEW-BOOK.md").write_text(review_book(bundle), encoding="utf-8")
    return manifest
