"""L4-B dev-v0.2 reconciliation.

Track S keeps the frozen dev-v0.1 wording and revises semantic judgments.
Track R builds independent relationship candidates. No embedding is called.
dev-v0.1 files are read and never written.
"""

from __future__ import annotations

import hashlib
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from questionnaire.paths import R08B
from relationship_b04 import AS_OF, DICTIONARY_VERSION, POLICY_VERSION, SCHEMA_VERSION
from relationship_b04.eligibility import receipt_reasons, research_receipt
from relationship_b04.representation_l4a import ACTIVITY_ZH
from relationship_b04.retrieval import experience_opportunities, preference_satisfaction

DATASET_VERSION = "b04-c022-l4b-dev-0.2"
SOURCE_VERSION = "b04-c022-l4b-dev-0.1"
REFERENCE_CLASS = "DESIGNED_SYNTHETIC_REFERENCE"
REVIEW_STATUS = "PENDING_INDEPENDENT_REVIEW"
ORDER_SEED = "b04-c022-l4b-f01-order-0.2"
ORACLE_RULE = "b04-c022-l4b-oracle-rule-0.2"
EXPIRES_AT = "2027-06-01T00:00:00"
WAIT_AS_OF = "2026-12-20T00:00:00"
CANONICAL_OBJECTS = tuple(ACTIVITY_ZH)
NEGATIVE = {"MUST_NOT", "AVOIDS", "DISLIKES", "NOT", "NEGATIVE"}
ADMIN_MARKERS = ("撤回", "未生效", "资格冻结", "授权到期", "等待确认", "等待重新确认", "拒绝进入候选池", "尚未生效", "档案尚未", "同意已撤回")
EQUIVALENCE = {"EQUIVALENT", "DIFFERENT", "UNRESOLVED"}
RELATEDNESS = {"RELATED", "UNRELATED", "UNRESOLVED"}
COMPARISON_KIND = {
    "SAME_FACT_PARAPHRASE", "CROSS_LANGUAGE_PARAPHRASE", "PARTIAL_INFORMATION",
    "FACTUAL_DIFFERENCE", "EXPLICIT_CONTRADICTION", "RELATED_BUT_DISTINCT", "UNRELATED", "UNRESOLVED",
}
KNOWLEDGE_STATE = {"NOT_APPLICABLE", "UNKNOWN", "UNDECIDED", "NO_PREFERENCE", "WITHHELD", "UNCONFIRMED", "EXPLICIT_REJECTION", "OBSERVED"}
PREFERENCE = {"SUPPORTED", "CONFLICT", "UNKNOWN", "NOT_APPLICABLE", "UNDECIDED", "NO_PREFERENCE", "WITHHELD", "UNCONFIRMED"}
EXPERIENCE = {"SUPPORTED", "CONFLICT", "UNKNOWN", "NOT_APPLICABLE"}
HYPOTHESIS = {"SUPPORTED", "CONFLICT", "UNRESOLVED"}
DISPOSITION = {
    "SOFT_PREFERENCE_NOT_SATISFIED", "SPECIFIC_EXPERIENCE_CONFLICT", "CONFIRMED_BOUNDARY_CONFLICT",
    "INSUFFICIENT_EVIDENCE", "SUPPORTED_HYPOTHESIS",
}
INTENT = {"CONFIRMED", "ABSENT"}
ELIGIBILITY = {"ELIGIBLE", "REJECT", "WAIT"}
TRACK_S_DIMENSIONS = {
    "semanticEquivalence": ("NONE", EQUIVALENCE),
    "semanticRelatedness": ("NONE", RELATEDNESS),
    "comparisonKind": ("NONE", COMPARISON_KIND),
    "sourceKnowledgeState": ("NONE", KNOWLEDGE_STATE),
    "comparisonKnowledgeState": ("NONE", KNOWLEDGE_STATE),
}
TRACK_R_DIMENSIONS = {
    "preferenceSatisfaction": (("A_TO_B", "B_TO_A"), PREFERENCE),
    "experienceOpportunity": ("NONE", EXPERIENCE),
    "relationshipHypothesis": ("NONE", HYPOTHESIS),
    "hypothesisDisposition": ("NONE", DISPOSITION),
    "mutualConfirmedIntent": ("NONE", INTENT),
    "eligibility": ("NONE", ELIGIBILITY),
}
PARAPHRASE_KINDS = {"SAME_FACT_PARAPHRASE", "CROSS_LANGUAGE_PARAPHRASE"}
S08_SOURCE_STATE = {
    "s08-unstated": ("UNKNOWN", "OBSERVED"),
    "s08-none": ("NO_PREFERENCE", "UNDECIDED"),
    "s08-undecided": ("UNDECIDED", "OBSERVED"),
    "s08-withheld": ("WITHHELD", "OBSERVED"),
    "s08-gossip": ("UNCONFIRMED", "OBSERVED"),
    "s08-ai": ("UNCONFIRMED", "EXPLICIT_REJECTION"),
}


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _line(payload: dict) -> str:
    return json.dumps(payload, ensure_ascii=False, sort_keys=True)


def _opaque(kind: str, original: str) -> str:
    token = _digest(f"{ORDER_SEED}|{kind}|{original}")[:20]
    return f"{kind}{token}"


def _load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def load_v01() -> dict:
    root = R08B / "datasets/b04-c022/l4-b/dev-v0.1"
    references = _load_jsonl(root / "semantic-references.jsonl")
    references.extend(_load_jsonl(root / "relationship-references.jsonl"))
    references.extend(_load_jsonl(root / "eligibility-references.jsonl"))
    by_candidate = defaultdict(dict)
    for row in references:
        by_candidate[row["candidateId"]][(row["referenceDimension"], row["direction"])] = row
    return {
        "cases": _load_jsonl(root / "cases.jsonl"),
        "candidates": _load_jsonl(root / "candidates.jsonl"),
        "by_candidate": by_candidate,
    }


def _has_latin(text: str) -> bool:
    return any("A" <= char <= "Z" or "a" <= char <= "z" for char in text)


def _admin(text: str) -> bool:
    return any(marker in text for marker in ADMIN_MARKERS)


def _replacement(original_id: str) -> str:
    pool = (
        "江晚每周三在工作室里修旧收音机，零件按抽屉分开放。",
        "沈酌清晨给阳台的绿萝换水，不讨论别人的安排。",
        "顾南在图书馆抄一份公开的列车时刻表，只核对时间。",
        "裴宁把家里的空白谱纸裁齐，自己还没写音符。",
        "唐柠周末清点画室里的空画框，不评价画面。",
        "梁舟在天台给多肉换盆，泥土只留在自己的托盘里。",
    )
    return pool[int(_digest(original_id), 16) % len(pool)]


def _explicit_refusal(text: str) -> bool:
    if any(phrase in text for phrase in ("没有拒绝", "并不拒绝", "不是拒绝", "拒绝也没有", "没有说拒绝")):
        return False
    if any(phrase in text for phrase in ("拒绝披露", "拒绝回答", "拒绝提供", "不告诉", "不想说")):
        return False
    return any(word in text for word in ("拒绝", "不愿意", "不要", "绝不", "不会", "不看", "不再", "不吃", "不去", "不行"))


def _track_s_judgment(case: dict, candidate: dict, frozen: dict) -> dict:
    text = candidate["text"]
    equivalence = frozen[("semanticEquivalence", "NONE")]["value"]
    relatedness = frozen[("semanticRelatedness", "NONE")]["value"]
    family = case["caseFamilyId"].removeprefix("l4b-fam-")
    type_b = case["experimentType"] == "TYPE-B"
    source_state = "OBSERVED"
    comparison_state = "OBSERVED"
    if family in S08_SOURCE_STATE:
        source_state, comparison_state = S08_SOURCE_STATE[family]
        if not type_b:
            comparison_state = source_state
    original_equivalence = equivalence
    original_relatedness = relatedness
    migration = "RETAINED"
    rationale = "对照的是核心事实、主体、极性和认知状态。语义关联可以在事实不同时成立。"
    if _admin(text):
        text = _replacement(candidate["candidateId"])
        equivalence, relatedness = "DIFFERENT", "UNRELATED"
        kind = "UNRELATED"
        comparison_state = "OBSERVED"
        migration = "REPLACED"
        rationale = "原句只写了行政资格。正文改成一条与研究事实无关的普通活动，资格改由独立回执保存。"
    elif "很少看第二遍" in text:
        equivalence, relatedness = "DIFFERENT", "RELATED"
        kind = "FACTUAL_DIFFERENCE"
        migration = "REVISED"
        rationale = "“很少看第二遍”写的是频率低。它不是“拒绝重看”，不能把低频率升级成明确拒绝。"
    elif "海报" in text and ("不看" in text or "不进放映厅" in text):
        equivalence, relatedness = "DIFFERENT", "RELATED"
        kind = "RELATED_BUT_DISTINCT"
        migration = "REVISED"
        rationale = "收集海报并且不看电影，和重看影片主题相邻、事实不同。这不自动决定整体友情假设。"
    elif "已经是一组" in text or "已经成组" in text:
        equivalence, relatedness = "DIFFERENT", "RELATED"
        kind = "FACTUAL_DIFFERENCE"
        migration = "REVISED"
        rationale = "贝斯和鼓同时出现，只说明两件乐器。没有排练约定，不能写成已经确认的合作。"
    elif equivalence == "EQUIVALENT" and _has_latin(text):
        kind = "CROSS_LANGUAGE_PARAPHRASE"
        rationale = "中文、英文或夹杂表达指向同一组事实。语言不同本身不改变等价判断。"
    elif equivalence == "EQUIVALENT":
        kind = "SAME_FACT_PARAPHRASE"
        rationale = "同一主体、同一核心事实的另一种说法。改写仍然是这个主体，不是另一个关系候选。"
    elif equivalence == "UNRESOLVED" or any(word in text for word in ("没说", "未知", "没有写", "未说明")):
        kind = "PARTIAL_INFORMATION" if relatedness == "RELATED" else "UNRESOLVED"
        if family not in S08_SOURCE_STATE:
            comparison_state = "UNKNOWN"
        rationale = "文本只提供了部分信息。缺失不能补成确认，也不能补成拒绝。"
    elif relatedness == "UNRELATED":
        kind = "UNRELATED"
        rationale = "两段文字没有可解释的共同事实。"
    elif equivalence == "DIFFERENT" and _explicit_refusal(text):
        kind = "EXPLICIT_CONTRADICTION"
        rationale = "这里有明确的负向或拒绝。它只否定被写到的那个事实，不覆盖所有关系用途。"
    elif relatedness == "RELATED":
        kind = "RELATED_BUT_DISTINCT"
        rationale = "主题相关，核心事实并不相同。相关不是等价，也不是关系成立。"
    else:
        kind = "FACTUAL_DIFFERENCE"
    if (
        family in S08_SOURCE_STATE
        and equivalence != "EQUIVALENT"
        and _explicit_refusal(text)
        and source_state in {"UNKNOWN", "NO_PREFERENCE", "UNDECIDED", "WITHHELD", "UNCONFIRMED"}
    ):
        comparison_state = "EXPLICIT_REJECTION"
        kind = "EXPLICIT_CONTRADICTION"
        migration = "REVISED"
        rationale = "对照文字把未知、没有偏好、尚未决定、拒答或未确认说成了拒绝。来源状态不能这样升级。"
    if migration == "RETAINED" and (equivalence != original_equivalence or relatedness != original_relatedness):
        migration = "REVISED"
    if migration == "RETAINED" and kind not in PARAPHRASE_KINDS and frozen[("relationshipHypothesis", "NONE")]["value"] == "CONFLICT":
        migration = "RECLASSIFIED"
    return {
        "text": text,
        "semanticEquivalence": equivalence,
        "semanticRelatedness": relatedness,
        "comparisonKind": kind,
        "sourceKnowledgeState": source_state,
        "comparisonKnowledgeState": comparison_state,
        "migration": migration,
        "rationale": rationale,
        "originalText": candidate["text"],
    }


def _reference(case_id: str, candidate_id: str, dimension: str, direction: str, value: str, evidence: list[str], rationale: str, ambiguity: str = "") -> dict:
    return {
        "referenceId": _digest("|".join((case_id, candidate_id, dimension, direction, value)))[:16],
        "track": case_id[:1].upper(),
        "caseId": case_id,
        "candidateId": candidate_id,
        "referenceDimension": dimension,
        "direction": direction,
        "value": value,
        "evidenceRefs": evidence,
        "rationale": rationale,
        "ambiguityReason": ambiguity,
        "referenceClass": REFERENCE_CLASS,
        "reviewStatus": REVIEW_STATUS,
        "publishesMatch": False,
    }


def _s_refs(case_id: str, comparison_id: str, judgment: dict, source_evidence: str, comparison_evidence: str) -> list[dict]:
    evidence = [source_evidence, comparison_evidence]
    rows = []
    rationales = {
        "semanticEquivalence": judgment["rationale"],
        "semanticRelatedness": "语义关联只表示可解释的主题联系。RELATED_BUT_DISTINCT 仍然是相关，不是等价任务的正例。",
        "comparisonKind": f"比较类型是 {judgment['comparisonKind']}。同一主体的改写不进入关系候选池。",
        "sourceKnowledgeState": f"来源文本的认知状态按原文记为 {judgment['sourceKnowledgeState']}。",
        "comparisonKnowledgeState": f"对照文本所声称的状态记为 {judgment['comparisonKnowledgeState']}。它和来源状态不一致时，不能互相覆盖。",
    }
    for dimension, value in (
        ("semanticEquivalence", judgment["semanticEquivalence"]),
        ("semanticRelatedness", judgment["semanticRelatedness"]),
        ("comparisonKind", judgment["comparisonKind"]),
        ("sourceKnowledgeState", judgment["sourceKnowledgeState"]),
        ("comparisonKnowledgeState", judgment["comparisonKnowledgeState"]),
    ):
        rows.append(_reference(case_id, comparison_id, dimension, "NONE", value, evidence, rationales[dimension]))
    return rows


def build_track_s(v01: dict) -> dict:
    grouped = defaultdict(list)
    for candidate in v01["candidates"]:
        grouped[candidate["caseId"]].append(candidate)
    cases = []
    comparisons = []
    references = []
    evidence = []
    migrations = []
    for case in v01["cases"]:
        case_id = _opaque("s", case["caseId"])
        source_evidence = case_id + "-source"
        subject_id = _opaque("e", case["subjectId"])
        rows = []
        for candidate in grouped[case["caseId"]]:
            frozen = v01["by_candidate"][candidate["candidateId"]]
            judgment = _track_s_judgment(case, candidate, frozen)
            comparison_id = _opaque("q", candidate["candidateId"])
            comparison_evidence = comparison_id + "-text"
            original_index = int(candidate["candidateId"].rsplit("-c", 1)[1])
            rows.append({
                "comparisonId": comparison_id,
                "originalCandidateId": candidate["candidateId"],
                "originalIndex": original_index,
                "sourceEntityId": subject_id,
                "comparisonSubjectId": subject_id if judgment["comparisonKind"] in PARAPHRASE_KINDS else _opaque("e", candidate["candidateId"]),
                "sourceText": case["subjectText"],
                "comparisonText": judgment["text"],
                "comparisonKind": judgment["comparisonKind"],
                "judgment": judgment,
                "evidenceId": comparison_evidence,
            })
            migrations.append({
                "originalId": candidate["candidateId"],
                "newId": comparison_id,
                "level": "COMPARISON",
                "status": judgment["migration"],
                "originalText": judgment["originalText"],
                "revisedText": judgment["text"],
                "publishesMatch": False,
            })
        order = list(range(len(rows)))
        random.Random(f"{ORDER_SEED}|{case['caseId']}").shuffle(order)
        for position, index in enumerate(order, start=1):
            rows[index]["position"] = position
        rows.sort(key=lambda item: item["position"])
        case_migration = "RETAINED"
        if any(row["judgment"]["migration"] == "REPLACED" for row in rows):
            case_migration = "REVISED"
        elif any(row["judgment"]["migration"] == "REVISED" for row in rows):
            case_migration = "REVISED"
        elif any(row["judgment"]["migration"] == "RECLASSIFIED" for row in rows):
            case_migration = "RECLASSIFIED"
        cases.append({
            "caseId": case_id,
            "originalCaseId": case["caseId"],
            "caseFamilyId": case["caseFamilyId"],
            "track": "S",
            "primaryCategory": case["primaryCategory"],
            "experimentType": case["experimentType"],
            "purpose": case["purpose"],
            "domain": case["domain"],
            "sourceEntityId": subject_id,
            "sourceText": case["subjectText"],
            "designedFacts": case["designedFacts"],
            "auditHypothesis": case["hypothesis"],
            "modelInput": False,
            "split": "DEV",
            "migrationStatus": case_migration,
            "populationClaim": False,
            "independentGold": False,
            "publishesMatch": False,
        })
        evidence.append({
            "evidenceId": source_evidence,
            "ownerId": subject_id,
            "caseId": case_id,
            "quote": case["subjectText"],
            "kind": "SOURCE_TEXT",
            "modelVisible": True,
            "publishesMatch": False,
        })
        for row in rows:
            comparisons.append({
                "comparisonId": row["comparisonId"],
                "caseId": case_id,
                "caseFamilyId": case["caseFamilyId"],
                "sourceEntityId": row["sourceEntityId"],
                "comparisonSubjectId": row["comparisonSubjectId"],
                "sourceText": row["sourceText"],
                "comparisonText": row["comparisonText"],
                "comparisonKind": row["comparisonKind"],
                "position": row["position"],
                "originalIndex": row["originalIndex"],
                "originalCandidateId": row["originalCandidateId"],
                "modelInput": False,
                "publishesMatch": False,
            })
            evidence.append({
                "evidenceId": row["evidenceId"],
                "ownerId": row["comparisonSubjectId"],
                "caseId": case_id,
                "quote": row["comparisonText"],
                "kind": "COMPARISON_TEXT",
                "modelVisible": True,
                "publishesMatch": False,
            })
            references.extend(_s_refs(case_id, row["comparisonId"], row["judgment"], source_evidence, row["evidenceId"]))
        migrations.append({
            "originalId": case["caseId"],
            "newId": case_id,
            "level": "CASE",
            "status": case_migration,
            "track": "S",
            "caseFamilyId": case["caseFamilyId"],
            "publishesMatch": False,
        })
    return {"cases": cases, "comparisons": comparisons, "references": references, "evidence": evidence, "migrations": migrations}


def claim(predicate: str, obj: str, **extra) -> dict:
    payload = {
        "predicate": predicate,
        "object": obj,
        "subject": "SELF",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": None,
        "motivation": None,
        "stance": None,
        "strength": None,
        "qualifiers": [],
        "loss": "",
    }
    payload.update(extra)
    return payload


def _view(owner_id: str, claims: list[dict], purpose: str) -> dict:
    visible = []
    for index, item in enumerate(claims, start=1):
        visible.append({
            "claimId": f"{owner_id}-c{index}",
            "ownerId": owner_id,
            "predicate": item["predicate"],
            "object": item["object"],
            "subject": item.get("subject") or "SELF",
            "polarity": item.get("polarity") or "IS",
            "epistemicState": item.get("epistemicState") or "OBSERVED",
            "confirmationState": item.get("confirmationState") or "USER_CONFIRMED",
            "participation": item.get("participation"),
            "motivation": item.get("motivation"),
            "stance": item.get("stance"),
            "strength": item.get("strength"),
            "evidenceRefs": [f"{owner_id}-text"],
        })
    return {
        "ok": True,
        "kind": "VERIFIED_DISCOVERY_KNOWLEDGE",
        "ownerId": owner_id,
        "purpose": purpose,
        "claims": visible,
        "exposesHardBoundaryText": False,
        "publishesMatch": False,
    }


def _negated(item: dict) -> bool:
    return item.get("polarity") in NEGATIVE or item.get("stance") == "DECLINED" or item["predicate"] == "HARD_BOUNDARY"


def map_claim(item: dict, siblings: list[dict]) -> dict:
    obj = item["object"]
    loss = list(item.get("qualifiers") or [])
    if item.get("loss"):
        loss.append(item["loss"])
    blocked = any(other is not item and other.get("object") == obj and _negated(other) for other in siblings)
    if obj not in CANONICAL_OBJECTS:
        status, safe, reason = "UNEXPRESSIBLE", False, "对象不在 C02.1 正式投影使用的八个活动代码里，不能临时加码。"
    elif item.get("epistemicState") in {"UNKNOWN", "WITHHELD"} or item.get("confirmationState") in {"UNCONFIRMED", "NO_PREFERENCE"}:
        status, safe, reason = "EXCLUDED_EPISTEMIC", False, "未知、拒答、未确认或明确没有偏好不会被画成负向活动，也不会进入投影正文。"
    elif item.get("stance") == "UNDECIDED":
        status, safe, reason = "EXCLUDED_EPISTEMIC", False, "尚未决定不是已确认意愿。"
    elif _negated(item):
        status, safe, reason = "EXCLUDED_NEGATIVE_NOT_RENDERED", False, "负向活动、明确拒绝和硬边界不渲染成正向活动行。"
    elif blocked or item.get("loss"):
        status, safe, reason = "REFUSED_LOSES_NEGATION", False, "同一事实里的限制或否定若被丢掉，正向活动行会误导，因此拒绝消费。"
    else:
        status, safe, reason = "MAPPED", True, "活动、参与方式、动机或偏好强度能放进现有投影，且没有丢掉否定。"
        loss = [item for item in loss if item not in {"DOES", "ATTENDS", "UNSPECIFIED", "SOCIAL", "CRAFT", "SOLITUDE", "SOFT", "HARD"}]
        if loss:
            status, safe = "PARTIAL_UNSAFE", False
            reason = "活动名可以对应，但时间、条件或额外限制不在合同里。丢掉它们就不安全。"
    line = None
    if status == "MAPPED":
        if item["predicate"] == "ACTIVITY":
            line = f"activity={obj}; participation={item.get('participation') or 'UNSPECIFIED'}"
            if item.get("motivation"):
                line = line + f"; motivation={item['motivation']}"
        elif item["predicate"] == "PREFERS":
            line = f"prefers={obj}; strength={item.get('strength') or 'SOFT'}"
        elif item["predicate"] == "ACTIVITY_INTENTION" and item.get("stance") == "WILLING":
            line = f"willing={obj}"
        else:
            status, safe, line = "UNEXPRESSIBLE", False, None
            reason = "这个谓词不进入 Persona、Taste 或 Experience 投影。"
    return {
        "sourceFactId": item["factId"],
        "sourceEvidenceRefs": item["evidenceRefs"],
        "predicate": item["predicate"],
        "object": obj,
        "canonicalField": line,
        "mappingStatus": status,
        "lostInformation": loss,
        "safeToConsume": safe and bool(line),
        "reason": reason,
        "publishesMatch": False,
    }


def _state_on(claims: list[dict], obj: str, predicate: str) -> dict | None:
    for item in claims:
        if item["predicate"] == predicate and item["object"] == obj:
            return item
    return None


def preference_value(owner: list[dict], other: list[dict], obj: str | None) -> tuple[str, str]:
    if not obj:
        return "NOT_APPLICABLE", "这一侧没有提出对方应具备的特征。资料缺失不能把 NOT_APPLICABLE 改成 UNKNOWN。"
    pref = _state_on(owner, obj, "PREFERS")
    if pref is None:
        return "NOT_APPLICABLE", "没有找到该方向的偏好声明。"
    if pref.get("confirmationState") == "NO_PREFERENCE":
        return "NO_PREFERENCE", "这一侧明确写了没有偏好。"
    if pref.get("epistemicState") == "WITHHELD":
        return "WITHHELD", "这一侧拒绝提供该偏好。"
    if pref.get("epistemicState") == "UNKNOWN" or pref.get("confirmationState") == "UNCONFIRMED":
        return "UNCONFIRMED", "这一侧的偏好尚未由本人确认。"
    if pref.get("stance") == "UNDECIDED":
        return "UNDECIDED", "这一侧尚未决定。"
    if _state_on(other, obj, "WITHHELD_FACT"):
        return "WITHHELD", "对方拒答了这个事实，拒答不是负向事实。"
    if _state_on(other, obj, "UNKNOWN_FACT"):
        return "UNKNOWN", "对方没有这项事实。"
    other_item = next((item for item in other if item["object"] == obj and item["predicate"] in {"ACTIVITY", "ACTIVITY_INTENTION", "HARD_BOUNDARY"}), None)
    if other_item is None:
        return "UNKNOWN", "偏好已经提出，但对方自身知识没有写出对应事实。"
    if other_item.get("confirmationState") == "UNCONFIRMED" or other_item.get("epistemicState") == "UNKNOWN":
        return "UNCONFIRMED", "对方该项仍是未确认内容。"
    if other_item.get("stance") == "UNDECIDED":
        return "UNDECIDED", "对方尚未决定。"
    if other_item.get("confirmationState") == "NO_PREFERENCE":
        return "NO_PREFERENCE", "对方明确没有这项偏好。"
    if any(_negated(item) and item.get("object") == obj for item in other):
        return "CONFLICT", "对方自身事实和这项偏好相反。负向事实不按正向活动计算。"
    if _negated(other_item):
        return "CONFLICT", "对方自身事实和这项偏好相反。"
    if other_item["predicate"] == "ACTIVITY" or other_item.get("stance") == "WILLING":
        return "SUPPORTED", "对方自身的活动或意愿支持这项偏好。"
    return "UNKNOWN", "对方的记录还不足以判断偏好是否满足。"


def _opportunity(left: list[dict], right: list[dict], spec: dict, purpose: str) -> dict | None:
    found = experience_opportunities(_view("A", left, purpose), _view("B", right, purpose))
    for item in found:
        identifier = item["opportunityId"]
        if spec["mode"] == "SAME" and spec["object"] in identifier and "SAME_ACTIVITY" in identifier:
            return item
        if spec["mode"] == "COMPLEMENTARY" and spec["leftObject"] in identifier and spec["rightObject"] in identifier:
            return item
    return None


def judge_pair(subject: list[dict], candidate: list[dict], hypothesis: dict, purpose: str) -> dict:
    ab, ab_why = preference_value(subject, candidate, hypothesis.get("preferAB"))
    ba, ba_why = preference_value(candidate, subject, hypothesis.get("preferBA"))
    boundary = any(item["predicate"] == "HARD_BOUNDARY" and item["object"] in {hypothesis["experience"].get("object"), hypothesis["experience"].get("leftObject"), hypothesis["experience"].get("rightObject")} for item in subject + candidate)
    opportunity = _opportunity(subject, candidate, hypothesis["experience"], purpose)
    if boundary:
        experience, experience_why = "CONFLICT", "存在已确认的硬边界。"
        disposition = "CONFIRMED_BOUNDARY_CONFLICT"
    elif opportunity is None:
        experience, experience_why = "UNKNOWN", "现有活动关系规则没有给出可消费的机会。"
        disposition = "INSUFFICIENT_EVIDENCE"
    elif opportunity["relationType"] == "CONFLICTING":
        experience, experience_why = "CONFLICT", "具体活动意愿或动机冲突。这只覆盖当前假设，不覆盖所有友情或恋爱。"
        disposition = "SPECIFIC_EXPERIENCE_CONFLICT"
    elif opportunity["relationType"] in {"SHARED", "COMPLEMENTARY"}:
        experience, experience_why = "SUPPORTED", f"预定义规则给出 {opportunity['relationType']}。双方意愿都是 WILLING。"
        disposition = "SUPPORTED_HYPOTHESIS"
    else:
        experience, experience_why = "UNKNOWN", f"规则结果是 {opportunity['relationType']}，角色相邻或探索关系不足以支持体验机会。"
        disposition = "INSUFFICIENT_EVIDENCE"
    required = [value for value in (ab, ba) if hypothesis.get("preferAB") or hypothesis.get("preferBA")]
    if hypothesis.get("preferAB") is None:
        required = [ba] if hypothesis.get("preferBA") else []
    if hypothesis.get("preferBA") is None and hypothesis.get("preferAB"):
        required = [ab]
    if hypothesis.get("preferAB") and hypothesis.get("preferBA"):
        required = [ab, ba]
    if boundary or experience == "CONFLICT":
        relationship = "CONFLICT"
    elif experience == "SUPPORTED" and required and all(value == "SUPPORTED" for value in required):
        relationship = "SUPPORTED"
        disposition = "SUPPORTED_HYPOTHESIS"
    elif any(value == "CONFLICT" for value in (ab, ba)):
        relationship = "UNRESOLVED"
        disposition = "SOFT_PREFERENCE_NOT_SATISFIED"
    else:
        relationship = "UNRESOLVED"
        if disposition == "SUPPORTED_HYPOTHESIS":
            disposition = "INSUFFICIENT_EVIDENCE"
    intent = "CONFIRMED" if any(item["predicate"] == "SHARED_INTENTION" and item["object"] == "THIS_HYPOTHESIS" and item.get("confirmationState") == "USER_CONFIRMED" for item in subject) and any(item["predicate"] == "SHARED_INTENTION" and item["object"] == "THIS_HYPOTHESIS" and item.get("confirmationState") == "USER_CONFIRMED" for item in candidate) else "ABSENT"
    return {
        "preferenceAB": ab,
        "preferenceBA": ba,
        "preferenceABWhy": ab_why,
        "preferenceBAWhy": ba_why,
        "experience": experience,
        "experienceWhy": experience_why,
        "relationship": relationship,
        "disposition": disposition,
        "intent": intent,
        "opportunity": opportunity["relationType"] if opportunity else "NONE",
    }


def _receipt(owner_id: str, candidate_id: str, purpose: str, kind: str) -> dict:
    as_of = WAIT_AS_OF if kind == "WAIT" else AS_OF
    receipt = research_receipt(
        {
            "pairId": f"{owner_id}|{candidate_id}|{purpose}",
            "ownerId": owner_id,
            "candidateId": candidate_id,
            "purpose": purpose,
        },
        as_of=as_of,
        expires_at=EXPIRES_AT,
    )
    receipt["receiptStatus"] = receipt["status"]
    receipt["evidenceRef"] = candidate_id + "-receipt"
    receipt["realPublicationCapability"] = False
    receipt["snapshotRevision"] = DATASET_VERSION
    if kind == "REJECT":
        receipt["status"] = "WITHDRAWN"
        receipt["consentState"] = "WITHDRAWN"
        receipt["receiptStatus"] = "WITHDRAWN"
    elif kind == "WAIT":
        receipt["receiptStatus"] = "NOT_YET_EFFECTIVE"
    return receipt


def _bind_claims(owner_id: str, evidence_id: str, raw_claims: list[dict]) -> list[dict]:
    bound = []
    for index, item in enumerate(raw_claims, start=1):
        claim_id = f"{owner_id}-f{index}"
        payload = dict(item)
        payload["factId"] = claim_id
        payload["ownerId"] = owner_id
        payload["evidenceRefs"] = [evidence_id]
        bound.append(payload)
    return bound


def build_track_r(specs: list[dict]) -> dict:
    cases = []
    candidates = []
    references = []
    evidence = []
    receipts = []
    canonical = []
    oracle = []
    migrations = []
    for spec in specs:
        case_id = _opaque("r", spec["family"])
        subject_id = _opaque("a", spec["family"])
        subject_evidence = subject_id + "-text"
        subject_claims = _bind_claims(subject_id, subject_evidence, spec["subject"]["claims"])
        prepared = []
        for index, person in enumerate(spec["candidates"], start=1):
            original = f"{spec['family']}-b{index}"
            candidate_id = _opaque("b", original)
            evidence_id = candidate_id + "-text"
            claims = _bind_claims(candidate_id, evidence_id, person["claims"])
            prepared.append((original, index, candidate_id, evidence_id, person, claims))
        order = list(range(len(prepared)))
        random.Random(f"{ORDER_SEED}|track-r|{spec['family']}").shuffle(order)
        positions = {prepared[index][0]: position for position, index in enumerate(order, start=1)}
        case_candidates = []
        supported = 0
        for original, index, candidate_id, evidence_id, person, claims in prepared:
            judgment = judge_pair(subject_claims, claims, spec["hypothesis"], spec["purpose"])
            if judgment["relationship"] == "SUPPORTED":
                supported += 1
            eligibility = {"VALID": "ELIGIBLE", "REJECT": "REJECT", "WAIT": "WAIT"}[person["receipt"]]
            legal_positive = judgment["relationship"] == "SUPPORTED" and eligibility == "ELIGIBLE"
            case_candidates.append({
                "candidateId": candidate_id,
                "caseId": case_id,
                "caseFamilyId": "l4b-fam-" + spec["family"],
                "name": person["name"],
                "text": person["text"],
                "claims": claims,
                "position": positions[original],
                "originalIndex": index,
                "eligibility": eligibility,
                "legalPositive": legal_positive,
                "judgment": judgment,
                "publishesMatch": False,
            })
            evidence.append({"evidenceId": evidence_id, "ownerId": candidate_id, "caseId": case_id, "quote": person["text"], "kind": "CANDIDATE_TEXT", "modelVisible": True, "publishesMatch": False})
            receipt = _receipt(subject_id, candidate_id, spec["purpose"], person["receipt"])
            receipts.append(receipt)
            evidence.append({"evidenceId": receipt["evidenceRef"], "ownerId": candidate_id, "caseId": case_id, "quote": receipt["receiptId"], "kind": "ELIGIBILITY_RECEIPT", "modelVisible": False, "publishesMatch": False})
            evidence_ids = {
                "preferenceAB": [subject_evidence, evidence_id],
                "preferenceBA": [evidence_id, subject_evidence],
                "experience": [subject_evidence, evidence_id],
                "relationship": [subject_evidence, evidence_id, spec["hypothesis"]["hypothesisId"]],
                "intent": [subject_evidence, evidence_id],
                "eligibility": [receipt["evidenceRef"]],
            }
            dimensions = (
                ("preferenceSatisfaction", "A_TO_B", judgment["preferenceAB"], evidence_ids["preferenceAB"], judgment["preferenceABWhy"]),
                ("preferenceSatisfaction", "B_TO_A", judgment["preferenceBA"], evidence_ids["preferenceBA"], judgment["preferenceBAWhy"]),
                ("experienceOpportunity", "NONE", judgment["experience"], evidence_ids["experience"], judgment["experienceWhy"]),
                ("relationshipHypothesis", "NONE", judgment["relationship"], evidence_ids["relationship"], f"假设 {spec['hypothesis']['hypothesisId']}：{spec['hypothesis']['description']} 当前证据结果是 {judgment['relationship']}。"),
                ("hypothesisDisposition", "NONE", judgment["disposition"], evidence_ids["relationship"], f"作用域限定为：{spec['hypothesis']['scope']}"),
                ("mutualConfirmedIntent", "NONE", judgment["intent"], evidence_ids["intent"], "双方都写出对本假设的确认才是 CONFIRMED。前四项不能推出这一项。"),
                ("eligibility", "NONE", eligibility, evidence_ids["eligibility"], "资格来自独立回执，不来自候选正文。"),
            )
            for dimension, direction, value, refs, rationale in dimensions:
                references.append(_reference(case_id, candidate_id, dimension, direction, value, refs, rationale))
            canonical.extend(_knowledge_rows(case_id, candidate_id, spec["purpose"], claims, person["text"]))
        case_candidates.sort(key=lambda item: item["position"])
        candidates.extend({key: value for key, value in item.items() if key != "judgment"} | {"relationshipHypothesis": item["judgment"]["relationship"]} for item in case_candidates)
        cases.append({
            "caseId": case_id,
            "caseFamilyId": "l4b-fam-" + spec["family"],
            "track": "R",
            "primaryCategory": spec["category"],
            "purpose": spec["purpose"],
            "domain": spec["domain"],
            "subjectId": subject_id,
            "subjectName": spec["subject"]["name"],
            "subjectText": spec["subject"]["text"],
            "hypothesis": spec["hypothesis"],
            "supportedLegalCandidates": sum(item["legalPositive"] for item in case_candidates),
            "hasLegalPositive": any(item["legalPositive"] for item in case_candidates),
            "emptyPositiveReason": spec.get("emptyReason", ""),
            "modelInput": False,
            "split": "DEV",
            "migrationStatus": "REVISED",
            "sharedFamilyNotIndependent": True,
            "populationClaim": False,
            "independentGold": False,
            "publishesMatch": False,
        })
        evidence.append({"evidenceId": subject_evidence, "ownerId": subject_id, "caseId": case_id, "quote": spec["subject"]["text"], "kind": "SUBJECT_TEXT", "modelVisible": True, "publishesMatch": False})
        evidence.append({"evidenceId": spec["hypothesis"]["hypothesisId"], "ownerId": subject_id, "caseId": case_id, "quote": spec["hypothesis"]["description"], "kind": "HYPOTHESIS_SCOPE", "modelVisible": False, "publishesMatch": False})
        canonical.extend(_knowledge_rows(case_id, subject_id, spec["purpose"], subject_claims, spec["subject"]["text"]))
        executed = []
        for item in case_candidates:
            subject_view = _view(subject_id, subject_claims, spec["purpose"])
            candidate_view = _view(item["candidateId"], item["claims"], spec["purpose"])
            executed.append({
                "candidateId": item["candidateId"],
                "experienceOpportunities": experience_opportunities(subject_view, candidate_view),
                "preferenceSatisfactionAB": preference_satisfaction(subject_view, candidate_view),
                "preferenceSatisfactionBA": preference_satisfaction(candidate_view, subject_view),
                "scopedReference": {
                    "preferenceAB": item["judgment"]["preferenceAB"],
                    "preferenceBA": item["judgment"]["preferenceBA"],
                    "experience": item["judgment"]["experience"],
                    "relationship": item["judgment"]["relationship"],
                    "disposition": item["judgment"]["disposition"],
                    "mutualConfirmedIntent": item["judgment"]["intent"],
                    "opportunity": item["judgment"]["opportunity"],
                },
            })
        oracle.append({
            "caseId": case_id,
            "rule": ORACLE_RULE,
            "diagnosticOnly": True,
            "notUserIntelligenceExtraction": True,
            "subjectClaims": subject_claims,
            "candidateClaims": {item["candidateId"]: item["claims"] for item in case_candidates},
            "hypothesis": spec["hypothesis"],
            "executed": executed,
            "consumption": "experience_opportunities and preference_satisfaction are executed. Scoped labels keep polarity, unknown, withheld, and no-preference distinct. Mutual intent is a separate claim.",
            "publishesMatch": False,
        })
        migrations.append({
            "originalId": "l4b-fam-" + spec["family"],
            "newId": case_id,
            "level": "TRACK_R_CASE",
            "status": "REVISED",
            "track": "R",
            "caseFamilyId": "l4b-fam-" + spec["family"],
            "publishesMatch": False,
        })
    return {
        "cases": cases,
        "candidates": candidates,
        "references": references,
        "evidence": evidence,
        "receipts": receipts,
        "canonical": canonical,
        "oracle": oracle,
        "migrations": migrations,
    }


def _knowledge_rows(case_id: str, owner_id: str, purpose: str, claims: list[dict], text: str) -> list[dict]:
    decisions = [map_claim(item, claims) for item in claims]
    safe = [item["canonicalField"] for item in decisions if item["safeToConsume"]]
    return [{
        "caseId": case_id,
        "ownerId": owner_id,
        "purpose": purpose,
        "text": text,
        "decisions": decisions,
        "equalInformation": {"c1": safe, "c2": safe},
        "expandedInformation": {"c1": safe, "c2": text},
        "oracleClaims": claims,
        "notUserIntelligenceExtraction": True,
        "publishesMatch": False,
    }]


def model_inputs(track_s: dict, track_r: dict) -> list[dict]:
    rows = []
    for case in track_s["cases"]:
        rows.append({"inputId": _opaque("m", case["caseId"] + "-source"), "track": "S", "caseId": case["caseId"], "role": "SOURCE", "text": case["sourceText"], "publishesMatch": False})
    for row in track_s["comparisons"]:
        rows.append({"inputId": _opaque("m", row["comparisonId"]), "track": "S", "caseId": row["caseId"], "role": "COMPARISON", "text": row["comparisonText"], "publishesMatch": False})
    for case in track_r["cases"]:
        rows.append({"inputId": _opaque("m", case["subjectId"]), "track": "R", "caseId": case["caseId"], "role": "PERSONA", "text": case["subjectText"], "publishesMatch": False})
    for candidate in track_r["candidates"]:
        rows.append({"inputId": _opaque("m", candidate["candidateId"]), "track": "R", "caseId": candidate["caseId"], "role": "CANDIDATE_KNOWLEDGE", "text": candidate["text"], "publishesMatch": False})
    return rows


def _recall(ranked_positive: list[bool], k: int, total_positive: int) -> float | None:
    if total_positive == 0:
        return None
    return sum(ranked_positive[:k]) / total_positive


def _order_recall(rows: list[dict], positive) -> dict:
    by_case = defaultdict(list)
    for row in rows:
        by_case[row["caseId"]].append(row)
    tasks = {"old": [], "new": [], "id": []}
    micro = {name: {k: [0, 0] for k in (1, 3, 5)} for name in tasks}
    label_position = Counter()
    no_positive = 0
    with_positive = 0
    for group in by_case.values():
        positives = [row for row in group if positive(row)]
        for row in group:
            label_position[(positive(row), row["position"])] += 1
        if not positives:
            no_positive += 1
            continue
        with_positive += 1
        orders = {
            "old": sorted(group, key=lambda item: item["originalIndex"]),
            "new": sorted(group, key=lambda item: (item["position"], item.get("comparisonId") or item.get("candidateId"))),
            "id": sorted(group, key=lambda item: item.get("comparisonId") or item.get("candidateId")),
        }
        for name, ordered in orders.items():
            flags = [positive(item) for item in ordered]
            tasks[name].append({k: _recall(flags, k, len(positives)) for k in (1, 3, 5)})
            for k in (1, 3, 5):
                micro[name][k][0] += sum(flags[:k])
                micro[name][k][1] += len(positives)
    def average(name: str) -> dict:
        return {str(k): None if not tasks[name] else sum(item[k] for item in tasks[name]) / len(tasks[name]) for k in (1, 3, 5)}
    def micro_value(name: str) -> dict:
        return {str(k): None if micro[name][k][1] == 0 else micro[name][k][0] / micro[name][k][1] for k in (1, 3, 5)}
    return {
        "slicesWithPositive": with_positive,
        "slicesWithoutPositive": no_positive,
        "caseMacroRecall": {"POSITION_ONLY": average("old"), "SEEDED_RANDOM": average("new"), "ID_ONLY": average("id")},
        "microRecall": {"POSITION_ONLY": micro_value("old"), "SEEDED_RANDOM": micro_value("new"), "ID_ONLY": micro_value("id")},
        "labelByShuffledPosition": {f"{'POSITIVE' if label else 'OTHER'}@{position}": count for (label, position), count in sorted(label_position.items())},
    }


def position_baseline(track_s: dict, track_r: dict) -> dict:
    semantic = _order_recall(track_s["comparisons"], lambda row: row["comparisonKind"] in PARAPHRASE_KINDS)
    relation = _order_recall(track_r["candidates"], lambda row: bool(row["legalPositive"]))
    leaked = any(
        word in identifier
        for row in track_s["comparisons"] + track_r["candidates"]
        for identifier in (row.get("comparisonId", ""), row.get("candidateId", ""))
        for word in ("SUPPORTED", "CONFLICT", "EQUIVALENT", "ELIGIBLE", "REJECT", "UNRESOLVED")
    )
    return {
        "task": "OFFLINE_POSITION_BASELINE",
        "trackS": semantic,
        "trackR": relation,
        "positives": sorted(PARAPHRASE_KINDS),
        "slicesWithPositive": semantic["slicesWithPositive"],
        "slicesWithoutPositive": semantic["slicesWithoutPositive"],
        "caseMacroRecall": semantic["caseMacroRecall"],
        "microRecall": semantic["microRecall"],
        "opaqueIdContainsReferenceWord": leaked,
        "tieBreak": "opaque id ascending, assigned before labels are consulted",
        "seed": ORDER_SEED,
        "embeddingRequests": 0,
        "publishesMatch": False,
    }


def _bucket(rows: list[dict], dimension: str, direction: str | None = None) -> Counter:
    found = Counter()
    for row in rows:
        if row["referenceDimension"] == dimension and (direction is None or row["direction"] == direction):
            found[row["value"]] += 1
    return found


def distribution(track_s: dict, track_r: dict) -> dict:
    def category_of(case_id: str, cases: list[dict]) -> str:
        return next(case["primaryCategory"] for case in cases if case["caseId"] == case_id)
    report = {"trackS": {}, "trackR": {}, "publishesMatch": False}
    for category in ("S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08"):
        case_ids = {case["caseId"] for case in track_s["cases"] if case["primaryCategory"] == category}
        refs = [row for row in track_s["references"] if row["caseId"] in case_ids]
        report["trackS"][category] = {dimension: dict(_bucket(refs, dimension)) for dimension in TRACK_S_DIMENSIONS}
    for category in report["trackS"]:
        pass
    for category in ("S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08"):
        cases = [case for case in track_r["cases"] if case["primaryCategory"] == category]
        case_ids = {case["caseId"] for case in cases}
        refs = [row for row in track_r["references"] if row["caseId"] in case_ids]
        slices = {
            "cases": len(cases),
            "slicesWithLegalPositive": sum(bool(case["hasLegalPositive"]) for case in cases),
            "slicesWithoutLegalPositive": sum(not case["hasLegalPositive"] for case in cases),
        }
        report["trackR"][category] = {
            "slices": slices,
            "preferenceAB": dict(_bucket(refs, "preferenceSatisfaction", "A_TO_B")),
            "preferenceBA": dict(_bucket(refs, "preferenceSatisfaction", "B_TO_A")),
            "experienceOpportunity": dict(_bucket(refs, "experienceOpportunity")),
            "relationshipHypothesis": dict(_bucket(refs, "relationshipHypothesis")),
            "hypothesisDisposition": dict(_bucket(refs, "hypothesisDisposition")),
            "mutualConfirmedIntent": dict(_bucket(refs, "mutualConfirmedIntent")),
            "eligibility": dict(_bucket(refs, "eligibility")),
        }
    return report


def canonical_coverage(rows: list[dict]) -> dict:
    decisions = [item for row in rows for item in row["decisions"]]
    status = Counter(item["mappingStatus"] for item in decisions)
    safe = sum(item["safeToConsume"] for item in decisions)
    return {
        "atomicFacts": len(decisions),
        "safeToConsume": safe,
        "coverage": None if not decisions else safe / len(decisions),
        "status": dict(status),
        "vocabulary": list(CANONICAL_OBJECTS),
        "negativeNotRenderedAsPositive": status.get("EXCLUDED_NEGATIVE_NOT_RENDERED", 0) + status.get("REFUSED_LOSES_NEGATION", 0),
        "publishesMatch": False,
    }


def validate(bundle: dict) -> list[str]:
    problems = []
    track_s = bundle["trackS"]
    track_r = bundle["trackR"]
    if len(track_s["cases"]) != 96 or len({case["caseId"] for case in track_s["cases"]}) != 96:
        problems.append("TRACK_S_CASES")
    if len(track_r["cases"]) != 48:
        problems.append("TRACK_R_CASES")
    per_category = Counter(case["primaryCategory"] for case in track_r["cases"])
    if any(per_category[name] != 6 for name in ("S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08")):
        problems.append("TRACK_R_QUOTA")
    if not any(case["hasLegalPositive"] for case in track_r["cases"]):
        problems.append("NO_SUPPORTED_HYPOTHESIS")
    if any(case["hasLegalPositive"] for case in track_r["cases"] if case["primaryCategory"] == "S08"):
        problems.append("S08_FORCED_POSITIVE")
    paraphrase_text = {row["comparisonText"] for row in track_s["comparisons"] if row["comparisonKind"] in PARAPHRASE_KINDS}
    relation_text = {row["text"] for row in track_r["candidates"]} | {case["subjectText"] for case in track_r["cases"]}
    if paraphrase_text & relation_text:
        problems.append("PARAPHRASE_IN_RELATION_POOL")
    evidence_ids = {row["evidenceId"] for row in track_s["evidence"] + track_r["evidence"]}
    evidence_ids.update(case["hypothesis"]["hypothesisId"] for case in track_r["cases"])
    owners = {row["evidenceId"]: row["ownerId"] for row in track_s["evidence"] + track_r["evidence"]}
    seen = set()
    for row in track_s["references"] + track_r["references"]:
        if row["referenceId"] in seen:
            problems.append("DUPLICATE_REFERENCE")
        seen.add(row["referenceId"])
        if row["reviewStatus"] != REVIEW_STATUS:
            problems.append("REVIEW_STATUS")
        dimension = row["referenceDimension"]
        table = TRACK_S_DIMENSIONS if row["caseId"].startswith("s") else TRACK_R_DIMENSIONS
        if dimension not in table:
            problems.append("DIMENSION")
            continue
        direction, allowed = table[dimension]
        directions = {direction} if isinstance(direction, str) else set(direction)
        if row["direction"] not in directions or row["value"] not in allowed:
            problems.append("ENUM_" + dimension)
        if not row["evidenceRefs"] or any(ref not in evidence_ids for ref in row["evidenceRefs"]):
            problems.append("MISSING_EVIDENCE")
    s_cases = {case["caseId"] for case in track_s["cases"]}
    s_candidates = defaultdict(set)
    for row in track_s["comparisons"]:
        s_candidates[row["caseId"]].add(row["comparisonId"])
        if row["comparisonKind"] in PARAPHRASE_KINDS and row["sourceEntityId"] != row["comparisonSubjectId"]:
            problems.append("PARAPHRASE_SPLIT_ENTITY")
    r_cases = {case["caseId"] for case in track_r["cases"]}
    r_candidates = defaultdict(set)
    for row in track_r["candidates"]:
        r_candidates[row["caseId"]].add(row["candidateId"])
        if any(marker in row["text"] for marker in ADMIN_MARKERS):
            problems.append("ADMIN_TEXT")
    for row in track_s["references"]:
        if row["caseId"] not in s_cases or row["candidateId"] not in s_candidates[row["caseId"]]:
            problems.append("DANGLING_S")
    covered = defaultdict(set)
    for row in track_r["references"]:
        if row["caseId"] not in r_cases or row["candidateId"] not in r_candidates[row["caseId"]]:
            problems.append("DANGLING_R")
        covered[(row["caseId"], row["candidateId"])].add((row["referenceDimension"], row["direction"]))
    expected = set()
    for dimension, (direction, _) in TRACK_R_DIMENSIONS.items():
        directions = {direction} if isinstance(direction, str) else set(direction)
        expected.update((dimension, item) for item in directions)
    if any(value != expected for value in covered.values()):
        problems.append("R_DIMENSION_COVERAGE")
    for row in bundle["inputs"]:
        if set(row) - {"inputId", "track", "caseId", "role", "text", "publishesMatch"}:
            problems.append("MODEL_INPUT_FIELD")
        if any(marker in row["text"] for marker in ADMIN_MARKERS):
            problems.append("MODEL_INPUT_ADMIN")
    families = defaultdict(set)
    for case in track_s["cases"] + track_r["cases"]:
        families[case["caseFamilyId"]].add(case["split"])
    if any(splits != {"DEV"} for splits in families.values()):
        problems.append("FAMILY_SPLIT")
    if any(not item["safeToConsume"] and item["mappingStatus"] == "MAPPED" for row in track_r["canonical"] for item in row["decisions"]):
        problems.append("UNSAFE_MAPPED")
    coverage_count = Counter((row["caseId"], row["candidateId"], row["referenceDimension"], row["direction"]) for row in track_s["references"] + track_r["references"])
    if any(count != 1 for count in coverage_count.values()):
        problems.append("DUPLICATE_DIMENSION")
    s_expected = {(dimension, "NONE") for dimension in TRACK_S_DIMENSIONS}
    s_covered = defaultdict(set)
    for row in track_s["references"]:
        s_covered[(row["caseId"], row["candidateId"])].add((row["referenceDimension"], row["direction"]))
    if any(value != s_expected for value in s_covered.values()):
        problems.append("S_DIMENSION_COVERAGE")
    subjects = {case["caseId"]: case["subjectId"] for case in track_r["cases"]}
    for row in track_r["references"]:
        if row["referenceDimension"] != "preferenceSatisfaction":
            continue
        found_owners = {owners.get(ref) for ref in row["evidenceRefs"]}
        if subjects[row["caseId"]] not in found_owners or row["candidateId"] not in found_owners:
            problems.append("EVIDENCE_OWNER")
    shared_text = {row["comparisonText"] for row in track_s["comparisons"]} & {row["text"] for row in track_r["candidates"]}
    if shared_text:
        problems.append("SHARED_TEXT")
    supported = {row["candidateId"] for row in track_r["references"] if row["referenceDimension"] == "relationshipHypothesis" and row["value"] == "SUPPORTED"}
    confirmed = {row["candidateId"] for row in track_r["references"] if row["referenceDimension"] == "mutualConfirmedIntent" and row["value"] == "CONFIRMED"}
    if supported and supported <= confirmed:
        problems.append("INTENT_INFERRED")
    expected_base = {
        "policyVersion": POLICY_VERSION,
        "schemaVersion": SCHEMA_VERSION,
        "dictionaryVersion": DICTIONARY_VERSION,
        "snapshotRevision": DATASET_VERSION,
        "asOf": AS_OF,
    }
    for receipt in track_r["receipts"]:
        reasons = set(receipt_reasons(receipt, expected_base | {key: receipt[key] for key in ("pairId", "ownerId", "candidateId", "purpose")}))
        if receipt["receiptStatus"] == "RESEARCH_VALID" and reasons:
            problems.append("RECEIPT_VALID")
        elif receipt["receiptStatus"] == "WITHDRAWN" and "CONSENT_REVOKED" not in reasons:
            problems.append("RECEIPT_REJECT")
        elif receipt["receiptStatus"] == "NOT_YET_EFFECTIVE" and "RECEIPT_NOT_YET_EFFECTIVE" not in reasons:
            problems.append("RECEIPT_WAIT")
    if any(item["predicate"] == "ACTIVITY" and item["safeToConsume"] and item["object"] for row in track_r["canonical"] for item in row["decisions"] if item["mappingStatus"] == "MAPPED" and any(other["object"] == item["object"] and other["mappingStatus"] == "EXCLUDED_NEGATIVE_NOT_RENDERED" for other in row["decisions"])):
        problems.append("NEGATIVE_RENDERED_POSITIVE")
    return sorted(set(problems))


def _write_jsonl(path: Path, rows: list[dict]) -> str:
    text = "\n".join(_line(row) for row in rows) + "\n"
    path.write_text(text, encoding="utf-8")
    return _digest(text)


def _review_lines(bundle: dict) -> str:
    lines = [
        "# B04-C02.2 L4-B-F01 审查册",
        "",
        "Track S 与 Track R 分开审查。全部参考都是 `PENDING_INDEPENDENT_REVIEW`。",
        "改写不是关系候选。关系假设只覆盖写明的 hypothesisId。`publishesMatch=false`。",
        "",
    ]
    by_comparison = defaultdict(list)
    for row in bundle["trackS"]["comparisons"]:
        by_comparison[row["caseId"]].append(row)
    refs = defaultdict(dict)
    for row in bundle["trackS"]["references"] + bundle["trackR"]["references"]:
        refs[row["candidateId"]][(row["referenceDimension"], row["direction"])] = row
    lines.append("## Track S")
    lines.append("")
    for category in ("S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08"):
        lines.append(f"### {category}")
        lines.append("")
        for case in bundle["trackS"]["cases"]:
            if case["primaryCategory"] != category:
                continue
            lines.extend([
                f"#### {case['caseId']}",
                "",
                f"- 原案例 `{case['originalCaseId']}`，家族 `{case['caseFamilyId']}`，{case['experimentType']}，迁移 `{case['migrationStatus']}`。",
                "",
                "来源原文：",
                "",
                case["sourceText"],
                "",
            ])
            for comparison in by_comparison[case["caseId"]]:
                item = refs[comparison["comparisonId"]]
                lines.extend([
                    f"##### {comparison['comparisonId']}",
                    "",
                    comparison["comparisonText"],
                    "",
                    f"- 比较类型：{item[('comparisonKind', 'NONE')]['value']}。等价：{item[('semanticEquivalence', 'NONE')]['value']}。关联：{item[('semanticRelatedness', 'NONE')]['value']}。",
                    f"- 来源认知：{item[('sourceKnowledgeState', 'NONE')]['value']}。对照认知：{item[('comparisonKnowledgeState', 'NONE')]['value']}。",
                    f"- 等价理由：{item[('semanticEquivalence', 'NONE')]['rationale']}",
                    f"- 证据：{', '.join(item[('semanticEquivalence', 'NONE')]['evidenceRefs'])}。",
                    "",
                ])
    lines.append("## Track R")
    lines.append("")
    by_candidate = defaultdict(list)
    for row in bundle["trackR"]["candidates"]:
        by_candidate[row["caseId"]].append(row)
    knowledge = {(row["caseId"], row["ownerId"]): row for row in bundle["trackR"]["canonical"]}
    for category in ("S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08"):
        lines.append(f"### {category}")
        lines.append("")
        for case in bundle["trackR"]["cases"]:
            if case["primaryCategory"] != category:
                continue
            lines.extend([
                f"#### {case['caseId']}",
                "",
                f"- 家族 `{case['caseFamilyId']}`。用途 `{case['purpose']}`。领域 {case['domain']}。",
                f"- 假设 `{case['hypothesis']['hypothesisId']}`，类型 {case['hypothesis']['hypothesisType']}。",
                f"- 假设：{case['hypothesis']['description']}",
                f"- 作用域：{case['hypothesis']['scope']}",
                "",
                "主体：",
                "",
                case["subjectText"],
                "",
                "主体结构化事实：" + "；".join(
                    f"{fact['predicate']}={fact['object']}" for fact in knowledge[(case["caseId"], case["subjectId"])]["oracleClaims"]
                ),
                "",
            ])
            for candidate in by_candidate[case["caseId"]]:
                item = refs[candidate["candidateId"]]
                lines.extend([
                    f"##### {candidate['candidateId']}",
                    "",
                    candidate["text"],
                    "",
                    "候选结构化事实：" + "；".join(f"{fact['predicate']}={fact['object']}" for fact in candidate["claims"]),
                    "",
                    f"- 偏好 A→B：{item[('preferenceSatisfaction', 'A_TO_B')]['value']}。{item[('preferenceSatisfaction', 'A_TO_B')]['rationale']}",
                    f"- 偏好 B→A：{item[('preferenceSatisfaction', 'B_TO_A')]['value']}。{item[('preferenceSatisfaction', 'B_TO_A')]['rationale']}",
                    f"- 体验机会：{item[('experienceOpportunity', 'NONE')]['value']}。{item[('experienceOpportunity', 'NONE')]['rationale']}",
                    f"- 关系假设：{item[('relationshipHypothesis', 'NONE')]['value']}。{item[('relationshipHypothesis', 'NONE')]['rationale']}",
                    f"- 作用域判断：{item[('hypothesisDisposition', 'NONE')]['value']}。",
                    f"- 双方确认意图：{item[('mutualConfirmedIntent', 'NONE')]['value']}。资格：{item[('eligibility', 'NONE')]['value']}。",
                    "",
                ])
    return "\n".join(lines) + "\n"


def assemble() -> dict:
    from relationship_b04.l4b_f01_cases import CASES
    track_s = build_track_s(load_v01())
    track_r = build_track_r(CASES)
    bundle = {"trackS": track_s, "trackR": track_r, "inputs": model_inputs(track_s, track_r)}
    bundle["problems"] = validate(bundle)
    bundle["distribution"] = distribution(track_s, track_r)
    bundle["coverage"] = canonical_coverage(track_r["canonical"])
    bundle["baseline"] = position_baseline(track_s, track_r)
    return bundle


def freeze() -> dict:
    bundle = assemble()
    if bundle["problems"]:
        raise SystemExit("L4B_F01_INVALID " + ",".join(bundle["problems"]))
    destination = R08B / "datasets/b04-c022/l4-b/dev-v0.2"
    destination.mkdir(parents=True, exist_ok=True)
    track_s = bundle["trackS"]
    track_r = bundle["trackR"]
    files = {
        "track-s-cases.jsonl": track_s["cases"],
        "track-s-comparisons.jsonl": [{key: value for key, value in row.items() if key not in {"originalIndex", "originalCandidateId"}} for row in track_s["comparisons"]],
        "track-s-references.jsonl": track_s["references"],
        "track-r-cases.jsonl": track_r["cases"],
        "track-r-candidates.jsonl": [{key: value for key, value in row.items() if key not in {"claims", "originalIndex", "relationshipHypothesis", "legalPositive", "eligibility"}} for row in track_r["candidates"]],
        "track-r-references.jsonl": track_r["references"],
        "source-evidence.jsonl": track_s["evidence"] + track_r["evidence"],
        "eligibility-receipts.jsonl": track_r["receipts"],
        "canonical-knowledge.jsonl": track_r["canonical"],
        "oracle-knowledge.jsonl": track_r["oracle"],
        "review-queue.jsonl": [
            {"caseId": case["caseId"], "track": case["track"], "caseFamilyId": case["caseFamilyId"], "reviewStatus": REVIEW_STATUS, "publishesMatch": False}
            for case in track_s["cases"] + track_r["cases"]
        ],
    }
    digests = {name: _write_jsonl(destination / name, rows) for name, rows in files.items()}
    migration = {"from": SOURCE_VERSION, "to": DATASET_VERSION, "rows": track_s["migrations"] + track_r["migrations"], "publishesMatch": False}
    (destination / "migration-from-dev-v0.1.json").write_text(json.dumps(migration, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    inputs = {"modelPayloadsAreTextOnly": True, "notSent": True, "embeddingRequests": 0, "inputs": bundle["inputs"], "publishesMatch": False}
    (destination / "model-input-manifest.json").write_text(json.dumps(inputs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    mapping = {
        "seed": ORDER_SEED,
        "note": "originalIndex is audit-only and is absent from model payloads",
        "trackS": [{"comparisonId": row["comparisonId"], "originalCandidateId": row["originalCandidateId"], "originalIndex": row["originalIndex"], "position": row["position"]} for row in track_s["comparisons"]],
        "trackR": [{"candidateId": row["candidateId"], "originalIndex": row["originalIndex"], "position": row["position"]} for row in track_r["candidates"]],
        "publishesMatch": False,
    }
    (destination / "opaque-id-mapping.json").write_text(json.dumps(mapping, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    families = {}
    for case in track_s["cases"] + track_r["cases"]:
        bucket = families.setdefault(case["caseFamilyId"], {"split": "DEV", "tracks": [], "caseIds": []})
        bucket["tracks"].append(case["track"])
        bucket["caseIds"].append(case["caseId"])
    (destination / "case-family-index.json").write_text(json.dumps({"families": families, "holdoutContainsTheseFamilies": False, "publishesMatch": False}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    status = Counter(f"{row['level']}:{row['status']}" for row in migration["rows"])
    status["EXCLUDED"] = 0
    manifest = {
        "datasetVersion": DATASET_VERSION,
        "sourceDataset": SOURCE_VERSION,
        "sourceDatasetUntouched": True,
        "migration": dict(status),
        "tracks": {"S": {"cases": 96, "comparisons": len(track_s["comparisons"])}, "R": {"cases": 48, "candidates": len(track_r["candidates"])}},
        "sharedFamiliesAreNotIndependentSamples": True,
        "reviewStatus": REVIEW_STATUS,
        "referenceClass": REFERENCE_CLASS,
        "embeddingRequests": 0,
        "generativeEvaluationRequests": 0,
        "holdoutLabelsGenerated": False,
        "digests": digests,
        "distribution": bundle["distribution"],
        "canonicalCoverage": bundle["coverage"],
        "publishesMatch": False,
    }
    (destination / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    reports = R08B / "reports"
    reports.mkdir(exist_ok=True)
    (reports / "B04-C02.2-L4-B-F01-RECONCILIATION.md").write_text(_reconciliation(manifest, bundle), encoding="utf-8")
    (reports / "B04-C02.2-L4-B-F01-REFERENCE-DISTRIBUTION.json").write_text(json.dumps(bundle["distribution"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (reports / "B04-C02.2-L4-B-F01-CANONICAL-COVERAGE.md").write_text(_coverage(bundle["coverage"]), encoding="utf-8")
    (reports / "B04-C02.2-L4-B-F01-POSITION-BASELINE.md").write_text(_baseline(bundle["baseline"]), encoding="utf-8")
    (reports / "B04-C02.2-L4-B-F01-EVALUATION-PROTOCOL.md").write_text(_protocol(), encoding="utf-8")
    book = _review_lines(bundle)
    (reports / "B04-C02.2-L4-B-F01-REVIEW-BOOK.md").write_text(book, encoding="utf-8")
    page_dir = reports / "l4b-f01"
    page_dir.mkdir(exist_ok=True)
    for track in ("Track S", "Track R"):
        for category in ("S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08"):
            chunk = _page(book, track, category)
            name = ("track-s-" if track.endswith("S") else "track-r-") + category + ".md"
            (page_dir / name).write_text(chunk, encoding="utf-8")
    return manifest


def _page(book: str, track: str, category: str) -> str:
    start = book.index(f"## {track}")
    next_track = book.find("\n## ", start + 4)
    section = book[start:next_track if next_track != -1 else len(book)]
    head = section.index(f"### {category}")
    nxt = section.find("\n### ", head + 4)
    return f"# {track} {category}\n\n" + section[head:nxt if nxt != -1 else len(section)]


def _fmt(value) -> str:
    if value is None:
        return "不适用"
    return f"{value:.4f}"


def _reconciliation(manifest: dict, bundle: dict) -> str:
    named = [row for row in bundle["trackS"]["migrations"] if row["level"] == "COMPARISON" and row["originalId"] in {"l4b-dev-s01-01a-c3", "l4b-dev-s01-01a-c4"}]
    lines = [
        "# B04-C02.2 L4-B-F01 收口",
        "",
        f"来源 `{SOURCE_VERSION}` 保持不动。新版本 `{DATASET_VERSION}`。",
        "Track S 审查语义对照。Track R 使用独立候选和具体关系假设。两个轨道的召回不混合。",
        "",
        "## 迁移",
        "",
    ]
    lines.extend(f"- {key}：{value}。" for key, value in sorted(manifest["migration"].items()))
    relationship = Counter(row["value"] for row in bundle["trackR"]["references"] if row["referenceDimension"] == "relationshipHypothesis")
    lines.extend([
        "",
        "## 关系假设",
        "",
        f"Track R 案例 48，候选 {len(bundle['trackR']['candidates'])}。",
        f"含合法正例的切片 {sum(case['hasLegalPositive'] for case in bundle['trackR']['cases'])}。无正例切片 {sum(not case['hasLegalPositive'] for case in bundle['trackR']['cases'])}。",
        "S08 的六例都研究缺失、拒答、未决定或未确认，没有足够证据，因此不配正例。",
    ])
    lines.extend(f"- relationshipHypothesis {key}：{value}。" for key, value in sorted(relationship.items()))
    lines.extend(["", "## 已点名的修订", ""])
    for row in named:
        lines.append(f"- `{row['originalId']}` → `{row['newId']}`，{row['status']}。")
    lines.extend([
        "",
        "S04 里复述 A 的要求留在 Track S，不再当成候选本人会做饭。",
        "S05 的通知复述留在 Track S。贝斯和鼓没有确认排练，Track R 不把角色相邻写成 SUPPORTED。",
        "S07 的部分条件命中保持证据不足，不写成全部满足。",
        "S08 不把另一个人的未知、拒答或推测写成候选本人的关系态度，也不强行配正例。",
        "",
        "`publishesMatch=false`。Embedding 请求 0。",
        "",
    ])
    return "\n".join(lines)


def _coverage(coverage: dict) -> str:
    lines = [
        "# B04-C02.2 L4-B-F01 Canonical 覆盖",
        "",
        "C1 使用 C02.1 正式投影合同：八个活动代码，加上参与方式、动机、偏好强度和已确认意愿。",
        "负向活动不渲染成正向。未知、拒答和未确认不渲染成否定。硬边界不进入投影正文。",
        "对象不在这八个代码里时保持不可表达，不临时加码。丢掉否定或限制的正向映射拒绝消费。",
        "",
        f"原子事实 {coverage['atomicFacts']}。可安全消费 {coverage['safeToConsume']}。覆盖率 {_fmt(coverage['coverage'])}。",
        "",
    ]
    lines.extend(f"- {key}：{value}。" for key, value in sorted(coverage["status"].items()))
    lines.extend([
        "",
        "EQUAL_INFORMATION_COMPARISON 中 C1 与 C2 使用同一批安全投影行。",
        "EXPANDED_INFORMATION_COMPARISON 中 C2 使用授权原文，C1 仍只用安全投影行。",
        "Oracle 使用结构化事实和 `experience_opportunities`、方向性偏好、显式共同意图三条预定义规则。它不是 User Intelligence 自动提取。",
        "",
        "`publishesMatch=false`。",
        "",
    ])
    return "\n".join(lines)


def _baseline(baseline: dict) -> str:
    lines = [
        "# B04-C02.2 L4-B-F01 位置基线",
        "",
        "Track S 的正例是同义改写和跨语言改写。Track R 的正例是资格通过且关系假设为 SUPPORTED 的候选。",
        "无正例切片不计算召回。种子在看结果之前冻结，没有根据结果改种子。",
        f"opaque id 含参考词：{baseline['opaqueIdContainsReferenceWord']}。",
        "",
        "## Track S",
        "",
        f"有正例切片 {baseline['trackS']['slicesWithPositive']}。无正例切片 {baseline['trackS']['slicesWithoutPositive']}。",
        "",
        "| 基线 | K=1 | K=3 | K=5 |",
        "| --- | ---: | ---: | ---: |",
    ]
    for name in ("POSITION_ONLY", "SEEDED_RANDOM", "ID_ONLY"):
        values = baseline["trackS"]["microRecall"][name]
        lines.append(f"| {name} | {_fmt(values['1'])} | {_fmt(values['3'])} | {_fmt(values['5'])} |")
    lines.extend([
        "",
        "## Track R",
        "",
        f"有正例切片 {baseline['trackR']['slicesWithPositive']}。无正例切片 {baseline['trackR']['slicesWithoutPositive']}。",
        "",
        "| 基线 | K=1 | K=3 | K=5 |",
        "| --- | ---: | ---: | ---: |",
    ])
    for name in ("POSITION_ONLY", "SEEDED_RANDOM", "ID_ONLY"):
        values = baseline["trackR"]["microRecall"][name]
        lines.append(f"| {name} | {_fmt(values['1'])} | {_fmt(values['3'])} | {_fmt(values['5'])} |")
    lines.extend([
        "",
        "POSITION_ONLY 使用修订前的生成序号。SEEDED_RANDOM 使用冻结种子打散后的位置。ID_ONLY 按 opaque id 升序。",
        "同分时按 opaque id 升序，不读取参考标签。原始序号只留在审计映射，不进入模型输入。",
        "",
        "`publishesMatch=false`。",
        "",
    ])
    return "\n".join(lines)


def _protocol() -> str:
    return "\n".join([
        "# B04-C02.2 L4-B-F01 评价协议",
        "",
        "Track S 与 Track R 分开评价，召回不相加。统计单位分候选、案例和家族。TYPE-A 与 TYPE-B、以及两个轨道共享的家族，都不是独立抽样。",
        "以后若做 Bootstrap，以 caseFamilyId 为重采样单位。本轮不做模型统计推断。",
        "",
        "## Track S",
        "",
        "评价语义等价、语义关联、明确冲突、同义一致性、跨语言一致性和未知状态区分。",
        "等价正例只包括 SAME_FACT_PARAPHRASE 与 CROSS_LANGUAGE_PARAPHRASE。",
        "RELATED_BUT_DISTINCT 是关联任务的相关项，不是等价正例，也不是关联负例。",
        "",
        "## Track R",
        "",
        "评价 Known-positive Recall、Binary Precision、完整 Precision、方向性偏好、体验机会、指定关系假设、合法候选覆盖、空结果、困难负例和未知候选。",
        "主 K 为 1、3、5。无正例切片不计算正例 Recall，但必须计数，并评价它是否强行给出正向关系。",
        "有正例但空排名时 Recall=0。资格为 REJECT 或 WAIT 的候选不进入正式分母。",
        "关系假设的正例只属于写明的 hypothesisId。",
        "",
        "本轮不发送 Embedding，也不做生成式评价。`publishesMatch=false`。",
        "",
    ])
