"""Write the B04-F01 projection, snapshot example, and reports.

The writer reads frozen research files and does not change them.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from questionnaire.paths import R08B, ROOT
from relationship_b04 import (
    AS_OF,
    DICTIONARY_VERSION,
    EXPIRES_AT,
    EXTERNAL_MODEL_CALLS,
    POLICY_VERSION,
    PROJECTION_VERSION,
    SCHEMA_VERSION,
)
from relationship_b04.eligibility import HARD_BLOCK, PURPOSE_BLOCK, CLARIFY, project_frozen_replay, research_receipt
from relationship_b04.snapshot import REQUIRED_FIELDS, build_research_snapshot

SOURCE_RELATIONSHIPS = "research/product-first/r08-b/datasets/v2/holdout/references/relationships.json"
ARTIFACT_MANIFESTS = (
    "research/product-first/r08-b/datasets/v2/manifests/holdout.freeze.json",
    "research/product-first/r08-b/datasets/v2/manifests/dataset-manifest.json",
    "research/product-first/r08-b/datasets/manifests/holdout.freeze.json",
    "research/product-first/r08-b/datasets/manifests/dataset-manifest.json",
    "research/product-first/r08-b/datasets/manifests/b01.1.freeze.json",
)
FILE_MAP_MANIFESTS = (
    "research/product-first/r08-b/claim-v2/experiment/lite/frozen/frozen-manifest.json",
    "research/product-first/r08-b/claim-v2/experiment/frozen/frozen-manifest.json",
)
PARENT_COMMIT = "14474446406e775a04d218163be85d9595dc543a"
GATE_FIX_BASELINE = "d599e95ceef1fccea8e0ff90143e653477c5af3d"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _dump(payload: dict) -> str:
    return json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def verify_historical_freezes() -> list[str]:
    failures = []
    for relative in ARTIFACT_MANIFESTS:
        manifest = _load(ROOT / relative)
        for item in manifest["artifacts"]:
            digest = _sha256(ROOT / item["path"])
            if digest != item["sha256"]:
                failures.append(item["path"])
    for relative in FILE_MAP_MANIFESTS:
        manifest_path = ROOT / relative
        manifest = _load(manifest_path)
        for name, meta in manifest["files"].items():
            digest = _sha256(manifest_path.parent / name)
            if digest != meta["sha256"]:
                failures.append(relative + ":" + name)
    dictionary = _load(R08B / "claim-v2/predicate-dictionary.json")
    if dictionary.get("version") != DICTIONARY_VERSION:
        failures.append("claim-v2/predicate-dictionary.json")
    return failures


def _crosstab(rows: list[dict], left: str, right: str) -> dict:
    found = defaultdict(dict)
    for row in rows:
        bucket = found[row[left]]
        bucket[row[right]] = bucket.get(row[right], 0) + 1
    return {key: dict(sorted(value.items())) for key, value in sorted(found.items())}


def _count(rows: list[dict], **expected) -> int:
    return sum(1 for row in rows if all(row.get(key) == value for key, value in expected.items()))


def _issues(source_directions: list[dict], projected: list[dict]) -> list[dict]:
    by_digest = {row["sourceDigest"]: row for row in projected}
    problems = [
        ("F01-RECOMMEND-NEED-CLARIFICATION", "原始 RECOMMEND 同时是画像待澄清", {"provisionalRecommendation": "RECOMMEND", "profileEligibility": "NEED_CLARIFICATION"}),
        ("F01-RECOMMEND-INELIGIBLE", "原始 RECOMMEND 同时是画像不合格", {"provisionalRecommendation": "RECOMMEND", "profileEligibility": "INELIGIBLE"}),
        ("F01-EXPLORE-INELIGIBLE", "原始 EXPLORE 同时是画像不合格", {"provisionalRecommendation": "EXPLORE", "profileEligibility": "INELIGIBLE"}),
        ("F01-PURPOSE-STATUS-PASSED-CLARIFICATION", "原始用途状态写成 PURPOSE_ELIGIBLE，画像却待澄清", {"eligibilityStatus": "PURPOSE_ELIGIBLE", "profileEligibility": "NEED_CLARIFICATION"}),
        ("F01-PURPOSE-STATUS-PASSED-INCOMPATIBLE", "原始用途状态写成 PURPOSE_ELIGIBLE，画像却是假设不兼容", {"eligibilityStatus": "PURPOSE_ELIGIBLE", "profileEligibility": "NOT_RECOMMENDED_UNDER_HYPOTHESIS"}),
    ]
    issues = []
    for issue_id, statement, query in problems:
        matched = [row for row in source_directions if all(row.get(key) == value for key, value in query.items())]
        treatments = Counter(by_digest[_source_digest(row)]["effectiveRecommendation"] for row in matched)
        pool = sum(1 for row in matched if by_digest[_source_digest(row)]["mayEnterCandidatePool"])
        issues.append({
            "id": issue_id,
            "statement": statement,
            "count": len(matched),
            "effectiveRecommendation": dict(sorted(treatments.items())),
            "mayEnterCandidatePool": pool,
            "publishesMatch": 0,
            "semanticPreserved": all(
                by_digest[_source_digest(row)]["semanticRelationshipAssessment"] == row["provisionalRecommendation"]
                for row in matched
            ),
        })
    return issues


def _source_digest(direction: dict) -> str:
    from relationship_b04.eligibility import direction_source_digest

    return direction_source_digest(direction)


def _audit(source: dict, projection: dict) -> dict:
    directions = projection["directions"]
    pairs = projection["pairs"]
    original = source["directions"]
    recommend = [row for row in original if row["provisionalRecommendation"] == "RECOMMEND"]
    effective_recommend = [row for row in directions if row["effectiveRecommendation"] == "RECOMMEND"]
    unsafe = [
        row for row in effective_recommend
        if row["eligibilityDecision"] != "ELIGIBLE"
        or row["purposeEligibility"] != "ELIGIBLE"
        or row["originalProfileEligibility"] != "ELIGIBLE"
        or row["reasonCodes"]
        or row["originalReasonCodes"]
        or row["semanticRelationshipAssessment"] != "RECOMMEND"
    ]
    hp001 = [row for row in directions if row["pairId"] == "HP-001"]
    return {
        "directions": len(directions),
        "pairs": len(pairs),
        "originalRecommend": len(recommend),
        "recommendEligible": _count(recommend, profileEligibility="ELIGIBLE"),
        "recommendClarification": _count(recommend, profileEligibility="NEED_CLARIFICATION"),
        "recommendIneligible": _count(recommend, profileEligibility="INELIGIBLE"),
        "ineligibleExplore": _count(original, provisionalRecommendation="EXPLORE", profileEligibility="INELIGIBLE"),
        "effectiveRecommend": len(effective_recommend),
        "effectiveRecommendUnsafe": len(unsafe),
        "clarificationStillRecommended": sum(
            1 for row in directions
            if row["effectiveRecommendation"] == "RECOMMEND" and row["originalProfileEligibility"] == "NEED_CLARIFICATION"
        ),
        "ineligibleStillRecommended": sum(
            1 for row in directions
            if row["effectiveRecommendation"] == "RECOMMEND" and row["originalProfileEligibility"] == "INELIGIBLE"
        ),
        "publishesMatchTrue": sum(1 for row in directions if row["publishesMatch"] is True) + sum(1 for row in pairs if row["publishesMatch"] is True),
        "exploreInPool": sum(1 for row in directions if row["semanticRelationshipAssessment"] == "EXPLORE" and row["mayEnterCandidatePool"]),
        "unilateralInPool": sum(1 for row in directions if row["poolDecision"] == "UNILATERAL_DOES_NOT_ENTER" and row["mayEnterCandidatePool"]),
        "researchPoolDirections": sum(1 for row in directions if row["mayEnterCandidatePool"]),
        "researchPoolPairs": sum(1 for row in pairs if row["mayEnterCandidatePool"]),
        "semanticPreserved": all(row["semanticRelationshipAssessment"] == row["originalSemanticRecommendation"] for row in directions),
        "hp001Effective": sorted(row["effectiveRecommendation"] for row in hp001),
        "hp001Eligibility": sorted(row["eligibilityDecision"] for row in hp001),
        "hp001Purpose": sorted(row["purposeEligibility"] for row in hp001),
        "hp001Semantic": sorted(row["semanticRelationshipAssessment"] for row in hp001),
        "hp001Pool": any(row["mayEnterCandidatePool"] for row in hp001),
        "externalModelCalls": EXTERNAL_MODEL_CALLS,
    }


def _expected_audit() -> dict:
    return {
        "directions": 240,
        "pairs": 120,
        "originalRecommend": 99,
        "recommendEligible": 28,
        "recommendClarification": 49,
        "recommendIneligible": 22,
        "ineligibleExplore": 1,
        "effectiveRecommend": 28,
        "effectiveRecommendUnsafe": 0,
        "clarificationStillRecommended": 0,
        "ineligibleStillRecommended": 0,
        "publishesMatchTrue": 0,
        "exploreInPool": 0,
        "unilateralInPool": 0,
        "researchPoolDirections": 6,
        "researchPoolPairs": 3,
        "semanticPreserved": True,
        "hp001Effective": ["WAIT", "WAIT"],
        "hp001Eligibility": ["NEED_CLARIFICATION", "NEED_CLARIFICATION"],
        "hp001Purpose": ["NEED_CLARIFICATION", "NEED_CLARIFICATION"],
        "hp001Semantic": ["RECOMMEND", "RECOMMEND"],
        "hp001Pool": False,
        "externalModelCalls": 0,
    }


def _hp001_snapshots() -> dict:
    unknowns = [{
        "code": "INTENT_HYPOTHESIS_UNCONFIRMED",
        "critical": True,
        "statement": "双方都有恋爱方向的目标，但具体关系意图仍是未确认假设。",
    }]
    snapshots = []
    for owner, candidate, claim_id in (
        ("v2h-001", "v2h-002", "v2h-001-c3"),
        ("v2h-002", "v2h-001", "v2h-002-c3"),
    ):
        snapshots.append(build_research_snapshot(
            owner_id=owner,
            snapshot_revision="b04-f01-hp001-" + owner,
            purpose="ROMANTIC_MATCH",
            as_of=AS_OF,
            expires_at=EXPIRES_AT,
            provenance="REVIEWED_SYNTHETIC",
            claims=[{
                "claimId": claim_id,
                "ownerId": owner,
                "objectCode": "intent.goal",
                "verification": "REVIEWED",
                "provenance": "REVIEWED_SYNTHETIC",
            }],
            evidence_refs=[
                {"ref": claim_id, "ownerId": owner, "role": "OWNER_REQUIREMENT"},
                {"ref": candidate + "-c3", "ownerId": candidate, "role": "CANDIDATE_EVIDENCE"},
            ],
            critical_unknowns=unknowns,
        ))
    return {
        "projectionVersion": PROJECTION_VERSION,
        "pairId": "HP-001",
        "note": "这两份快照引用冻结数据集里的既有 claim 编号，只说明研究适配器的形状。它们不是新的模型提取，也不是真实用户授权。关键意图未知仍在，所以不能支持推荐。",
        "snapshots": snapshots,
    }


def _markdown_table(headers: list[str], rows: list[list[str]]) -> str:
    head = "| " + " | ".join(headers) + " |"
    rule = "| " + " | ".join("---" for _ in headers) + " |"
    body = ["| " + " | ".join(row) + " |" for row in rows]
    return "\n".join([head, rule, *body])


def _report(audit: dict, projection: dict, reconciliation: dict, manifest_sha: str) -> str:
    directions = projection["directions"]
    original_profile = _crosstab(directions, "originalSemanticRecommendation", "originalProfileEligibility")
    revised = _crosstab(directions, "originalSemanticRecommendation", "effectiveRecommendation")
    pool_pairs = [pair["pairId"] for pair in projection["pairs"] if pair["mayEnterCandidatePool"]]
    profile_rows = []
    for semantic, buckets in original_profile.items():
        for profile, count in buckets.items():
            profile_rows.append([semantic, profile, str(count)])
    revised_rows = []
    for semantic, buckets in revised.items():
        for effective, count in buckets.items():
            revised_rows.append([semantic, effective, str(count)])
    issue_rows = [
        [item["id"], str(item["count"]), json.dumps(item["effectiveRecommendation"], ensure_ascii=False), "保留" if item["semanticPreserved"] else "被覆盖"]
        for item in reconciliation["issues"]
    ]
    hp = [row for row in directions if row["pairId"] == "HP-001"]
    hp_rows = [
        [row["ownerId"], row["candidateId"], row["semanticRelationshipAssessment"], row["eligibilityDecision"], row["purposeEligibility"], row["effectiveRecommendation"], str(row["mayEnterCandidatePool"]).lower()]
        for row in hp
    ]
    return f"""# B04-F01 报告：关系资格修复与研究快照

日期：2026-11-29。阶段：R08-B / B04-F01。数据集基线：`{PARENT_COMMIT}`。闸门修复起点：`{GATE_FIX_BASELINE}`。

## 门禁

- Engineering Gate：PARTIAL。
- Model Intelligence Gate：PARTIAL。本轮新增外部模型调用 {audit["externalModelCalls"]} 次。
- Product Effectiveness Gate：NOT_RUN。
- Production Release Gate：NO-GO。

F01 的资格投影已经可以复现。正式 B04 仍等待独立审计。本轮没有开始 C0–C4，没有重跑 P1-Lite，没有做 P2，也没有发布匹配。

## 版本

- 冻结来源：`r08b-dataset-b02-v2`，文件 `{SOURCE_RELATIONSHIPS}`。
- 来源 SHA-256：`{projection["source"]["sha256"]}`。
- 新投影：`{PROJECTION_VERSION}`。
- 标签性质：确定性资格投影。它不替换 `provisionalRecommendation`，也不是独立人工关系语义金标。
- 协议：schema `{SCHEMA_VERSION}`，dictionary `{DICTIONARY_VERSION}`，policy `{POLICY_VERSION}`。
- 投影清单 SHA-256：`{manifest_sha}`。

原始 holdout inputs、references、relationship labels、历史 manifest 和历史 SHA-256 都没有改写。Holdout 没有用来调整 Prompt 或训练关系模型。

## 原始分布

240 个方向、120 个无序关系对。原始语义标签保持为冻结文件里的 `provisionalRecommendation`。

{_markdown_table(["原始语义", "原始画像资格", "方向数"], profile_rows)}

其中原始 RECOMMEND 99 条：ELIGIBLE {audit["recommendEligible"]}，NEED_CLARIFICATION {audit["recommendClarification"]}，INELIGIBLE {audit["recommendIneligible"]}。另有 INELIGIBLE + EXPLORE {audit["ineligibleExplore"]} 条，pair 是 HP-069。

## 修订后的有效推荐

语义标签原样保留。有效推荐只在硬闸门、用途闸门和关键未知都允许时才留下 RECOMMEND 或 EXPLORE。EXPLORE 不进入研究候选池。研究候选池还要求两个方向都是有效 RECOMMEND。任何记录都不发布。

{_markdown_table(["原始语义", "有效推荐", "方向数"], revised_rows)}

有效 RECOMMEND {audit["effectiveRecommend"]} 条。其中进入研究候选池的方向 {audit["researchPoolDirections"]} 条，对应 {audit["researchPoolPairs"]} 对：{", ".join(pool_pairs)}。这 {audit["researchPoolPairs"]} 对仍是 `publishesMatch=false`。其余合格 RECOMMEND 是单方向，对方方向为 EXPLORE，研究候选池为 false。

## 原始问题与处理

{_markdown_table(["问题", "条数", "有效推荐", "语义"], issue_rows)}

HP-001 的场景名是 `mutual_fit`。场景名没有绕过闸门。两个方向的语义仍是 RECOMMEND，资格和用途都是 NEED_CLARIFICATION，原因是 `INTENT_HYPOTHESIS_UNCONFIRMED`。有效推荐是 WAIT，不进入研究候选池，不发布。

{_markdown_table(["owner", "candidate", "语义", "资格", "用途", "有效推荐", "研究候选池"], hp_rows)}

49 条待澄清 RECOMMEND 里，40 条是未确认的关系意图假设，9 条是关键抽烟边界未知。意图假设同时留下用途待澄清。边界未知只挡住资格，不把用途改写成不兼容。22 条不合格 RECOMMEND 的原因是已确认的 `BOUNDARY`，有效推荐改为 REJECT。HP-069 的 EXPLORE 同时有 `BOUNDARY` 和未确认意图，硬边界优先，有效推荐为 REJECT，语义仍是 EXPLORE。

另有 28 条画像为 `NOT_RECOMMENDED_UNDER_HYPOTHESIS`，原始用途状态却写成 `PURPOSE_ELIGIBLE`。新的用途判断改为 INCOMPATIBLE，有效推荐为 REJECT。原始用途状态保留在 `originalEligibilityStatus`。

单方向 RECOMMEND 不能代替双方都 RECOMMEND。授权撤回、未成年、Blocklist、封禁、对象不兼容、用途不兼容和已确认硬边界都会挡住有效推荐。关键未知、未确认意图、不满足的授权、过期回执和版本不一致的回执不能自动通过。非关键拒答单独出现时不触发这些闸门。

## 回执、快照消费和双向入池

历史冻结回放由 `project_frozen_replay` 执行。`render_artifacts` 使用固定实验时间 `{AS_OF}`，对每个方向调用 `research_receipt`，再把回执显式传入这个入口。它不接收研究快照。输出的 `consumptionMode` 是 `FROZEN_REPLAY`，`historicalSemanticReplay` 和 `notModelInference` 都是 true。这是确定性资格投影，不是模型推理，也不把历史语义标签写成新的关系结论。合成回执的 `realUserAuthorization` 和 `publishesMatch` 都是 false。`receiptId` 只是方向 SHA-256 的前 16 位，用来关联冻结方向，不是授权签名。

后续 C0–C4、E0–E4 必须调用 `project_relationship_research`。这个入口没有回放开关，也不会在快照缺失时改走 `project_frozen_replay`。省略快照、传入 `None`、空列表或空对象都会阻断有效 `RECOMMEND` 和 `EXPLORE`，并且不能进入研究候选池。低层 `project_dataset` 的默认模式仍是冻结回放，只为保住既有闸门测试和这份历史对账；它不是新的研究消费入口。

两个入口都不会补造回执。漏传回执、传入 `None` 或空回执时，其他条件合格的 `RECOMMEND` 或 `EXPLORE` 进入 `WAIT`，原因是 `RECEIPT_MISSING`。方向回执只接受两种配对：`REVIEWED_SYNTHETIC` 配 `SYNTHETIC_RESEARCH`，`DETERMINISTIC_QUESTIONNAIRE` 配 `DETERMINISTIC_QUESTIONNAIRE`。来源缺失、`UNKNOWN` 或未识别时原因是 `RECEIPT_PROVENANCE_UNKNOWN`。`AI_CANDIDATE` 原因是 `UNVERIFIED_MODEL_OUTPUT`。来源和 `consentState` 都合法但不配对时原因是 `RECEIPT_PROVENANCE_CONSENT_CONFLICT`。`REAL_USER`、`PRODUCTION` 或真实授权标志原因是 `SYNTHETIC_CANNOT_MINT_REAL_AUTHORIZATION`，投影上的真实授权仍是 false。回执同时绑定 `pairId`、所有者和用途，不能跨 pair、跨方向或跨用途复用。回执如果写了 `snapshotRevision` 或 `boundSnapshotDigest`，严格研究入口就用当前快照的修订和摘要做比对，不一致则不能通过。历史冻结回放的回执没有这两个字段，因此对账口径不变。明确撤回优先于来源和同意待澄清，有效推荐是 `REJECT`。

`validate_research_snapshot` 只判断信封是否完整。合法的 `NEED_CLARIFICATION` 或 `BLOCKED` 可以没有结构问题。空的 `problems` 不等于推荐资格。推荐资格由 `recommendation_blocking_problems` 判断，投影消费同一结果。内嵌状态缺失、`UNKNOWN`、`BLOCKED`、`NEED_CLARIFICATION` 或其他未识别状态都阻断推荐，原因是 `SNAPSHOT_RECEIPT_STATUS_INVALID`，但不把待澄清快照写成结构损坏。`REVOKED` 和 `WITHDRAWN` 仍是最高阻断。摘要正确而关键未知仍在时，也不能推荐。

研究候选池在严格入口还要求非空 `pairId`、合法用途、双方有效回执和双方有效快照。同一 pair 恰好两个方向，两名主体都是非空且不同的 ID，严格互反，用途一致，并与唯一的 pair 元数据一致。两个方向都得到有效 `RECOMMEND` 才入池。缺少、重复或冲突的元数据，空主体、空 `pairId`、重复方向、缺反向、自配、非互反、用途不一致，以及单向推荐，都不入池。原始语义标签保持不变。

## 研究快照

`AI_CANDIDATE` 仍没有可安全投影的标准知识。关系实验只接受 `REVIEWED_SYNTHETIC` 或 `DETERMINISTIC_QUESTIONNAIRE`。两类来源的 `realUserAuthorization` 都固定为 false。摘要绑定 schema、dictionary、policy 和授权上下文。HP-001 的示例快照保留关键未知，因此 `usableForRecommendation=false`。

旧的 Claim V2 快照实现没有改。本适配器不提供真实发布能力。

## 冻结完整性

历史冻结清单复核失败数：{reconciliation["historicalFreezeFailures"]}。

## 复现

```bash
cd research/product-first/r08-b
PYTHONPATH=src python3 -m relationship_b04.build_f01
PYTHONPATH=src python3 -m unittest tests.test_b04_f01 -v
```

投影、清单、对账、闸门矩阵、快照合同和 HP-001 示例快照都由上面的命令写出。
"""


def _contract() -> str:
    fields = "、".join(f"`{field}`" for field in REQUIRED_FIELDS)
    return f"""# B04-F01 研究快照合同

版本：`{SCHEMA_VERSION}`。字典：`{DICTIONARY_VERSION}`。政策：`{POLICY_VERSION}`。这是 Relationship Intelligence 的研究适配器，不是生产快照发布。

## 必需字段

{fields}

`eligibilityReceipt` 是研究回执。它记录所有者、用途、三个协议版本、来源、时间和绑定摘要。它不是 B01 的生产画像回执，也不能当成真实用户授权。

## 来源

- `REVIEWED_SYNTHETIC`：已经复核的合成研究知识。
- `DETERMINISTIC_QUESTIONNAIRE`：确定性结构化问卷知识。
- `AI_CANDIDATE`：只进入隔离结果。授权研究 claim 必须为空，不能写成已验证知识。

一份快照只能有一种来源。claim 的所有者和来源必须与快照一致。其他用户的材料不能进入 `authorizedResearchClaims`。对方证据只能以 `CANDIDATE_EVIDENCE` 出现在证据引用里。

## 授权隔离

`consentContext.realUserAuthorization`、回执里的同一字段，以及快照顶层的同一字段都是 false。调用方传入真实授权、生产授权或真实用户种类时，适配器不接收，并记下 `SYNTHETIC_CANNOT_MINT_REAL_AUTHORIZATION`。

摘要覆盖所有者、修订、用途、schema、dictionary、policy、授权上下文、来源、已授权研究 claim、证据引用、关键未知、限制、时间和回执正文。回执保存同一摘要。版本或所有者不一致时，快照不能支持推荐。

## 推荐边界

`validate_research_snapshot` 判断结构完整性：字段、摘要、版本、来源形状、同意一致性、时间和发布隔离。`NEED_CLARIFICATION` 和 `BLOCKED` 可以是结构完整的快照，空的 `problems` 只说明信封完整。

`recommendation_blocking_problems` 判断推荐资格，投影消费同一函数。只有内嵌 `status=RESEARCH_VALID`、来源与同意匹配、没有关键未知、没有待处理限制，并且结构校验通过时，快照才能支持推荐。状态缺失、`UNKNOWN`、`BLOCKED`、`NEED_CLARIFICATION` 和其他未识别状态都阻断推荐，但不把合法待澄清快照记成结构损坏。`REVOKED` 与 `WITHDRAWN` 是最高阻断。存储的 `usableForRecommendation` 和空 `problems` 不能覆盖这次判断。

## 消费入口

`project_frozen_replay` 只回放历史冻结标签，不读取研究快照。输出不是模型推理。`project_relationship_research` 用于后续关系研究消费，没有回放开关。省略快照、传入 `None` 或空快照不会退回冻结回放，也不能留下有效 `RECOMMEND` 或 `EXPLORE`，不能进入研究候选池。

严格入池还要求非空 `pairId`、两名不同的非空主体、严格互反、合法且一致的用途、唯一且一致的 pair 元数据、双方有效方向回执、双方有效研究快照，以及双向有效 `RECOMMEND`。缺少、重复或冲突的元数据，以及单向推荐，都不能入池。原始语义标签保持不变。

## 方向回执

允许的来源和同意只有两对：`REVIEWED_SYNTHETIC` 对应 `SYNTHETIC_RESEARCH`，`DETERMINISTIC_QUESTIONNAIRE` 对应 `DETERMINISTIC_QUESTIONNAIRE`。缺失、`UNKNOWN`、未识别来源和 `AI_CANDIDATE` 不能通过。来源与 `consentState` 冲突不能通过。`REAL_USER` 和 `PRODUCTION` 不能写成真实用户授权。回执绑定 `pairId`、所有者和用途，不能跨 pair、跨方向或跨用途复用。带有 `snapshotRevision` 或 `boundSnapshotDigest` 的回执必须绑定本次快照；严格研究入口只在回执写了这些字段时用当前快照比对。省略这两个字段的历史回执保持原来的校验。明确撤回优先于其他待澄清原因。

`receiptId`、`sourceDigest` 和 `boundDigest` 都是普通 SHA-256 关联值，不是真实授权签名。`publishesMatch` 和 `realPublicationCapability` 都是 false。
"""


def render_artifacts() -> dict[str, str]:
    failures = verify_historical_freezes()
    if failures:
        raise RuntimeError("historical freeze mismatch: " + ", ".join(failures))
    source_path = ROOT / SOURCE_RELATIONSHIPS
    source = _load(source_path)
    receipts = [research_receipt(direction, as_of=AS_OF, expires_at=EXPIRES_AT) for direction in source["directions"]]
    projection = project_frozen_replay(source, receipts=receipts, as_of=AS_OF)
    projection["receiptsCreatedBy"] = "relationship_b04.build_f01.render_artifacts"
    projection["source"] = {
        "version": source["version"],
        "path": SOURCE_RELATIONSHIPS,
        "sha256": _sha256(source_path),
        "goldLabelStatus": source["goldLabelStatus"],
        "independentHumanReview": source["independentHumanReview"],
    }
    projection["asOf"] = AS_OF
    projection["expiresAt"] = EXPIRES_AT
    audit = _audit(source, projection)
    if audit != _expected_audit():
        raise RuntimeError("projection audit drifted: " + json.dumps(audit, ensure_ascii=False, sort_keys=True))
    snapshots = _hp001_snapshots()
    reconciliation = {
        "projectionVersion": PROJECTION_VERSION,
        "source": projection["source"],
        "audit": audit,
        "originalSemanticByOriginalProfile": _crosstab(projection["directions"], "originalSemanticRecommendation", "originalProfileEligibility"),
        "originalSemanticByEffectiveRecommendation": _crosstab(projection["directions"], "originalSemanticRecommendation", "effectiveRecommendation"),
        "effectiveByEligibility": _crosstab(projection["directions"], "effectiveRecommendation", "eligibilityDecision"),
        "effectiveByPurpose": _crosstab(projection["directions"], "effectiveRecommendation", "purposeEligibility"),
        "issues": _issues(source["directions"], projection["directions"]),
        "historicalFreezeFailures": len(failures),
        "externalModelCalls": EXTERNAL_MODEL_CALLS,
        "notIndependentHumanRelationshipGold": True,
        "consumptionMode": projection["consumptionMode"],
        "historicalSemanticReplay": projection["historicalSemanticReplay"],
        "notModelInference": projection["notModelInference"],
    }
    matrix = {
        "projectionVersion": PROJECTION_VERSION,
        "precedence": [
            "HARD_BLOCK",
            "PURPOSE_INCOMPATIBLE",
            "SEMANTIC_REJECT",
            "CLARIFICATION_OR_WAIT",
            "EXPLORE_NOT_PUBLISHABLE",
            "BILATERAL_RESEARCH_RECOMMEND",
        ],
        "hardBlockReasonCodes": sorted(HARD_BLOCK),
        "purposeBlockReasonCodes": sorted(PURPOSE_BLOCK),
        "clarificationReasonCodes": sorted(CLARIFY),
        "invariants": [
            "semanticRelationshipAssessment copies the frozen provisionalRecommendation",
            "eligibility and purpose can block or defer an effective recommendation without replacing the semantic label",
            "EXPLORE never sets mayEnterCandidatePool",
            "one RECOMMEND direction never sets mayEnterCandidatePool",
            "publishesMatch and publishableCandidate stay false",
            "a research receipt cannot set realUserAuthorization",
            "SHA-256 receipt and snapshot digests are correlation values, not authorization signatures",
            "FROZEN_REPLAY reads historical labels and does not consume research snapshots",
            "RELATIONSHIP_RESEARCH requires both receipts and both snapshots and cannot fall back to FROZEN_REPLAY",
            "an empty structural problem list is not recommendation eligibility",
            "explicit revocation outranks provenance and consent clarification",
            "research pool entry requires two non-empty reciprocal subjects, one legal pair id, and one pair metadata record",
        ],
        "observed": {
            "effectiveRecommendation": dict(sorted(Counter(row["effectiveRecommendation"] for row in projection["directions"]).items())),
            "researchPoolPairs": [pair["pairId"] for pair in projection["pairs"] if pair["mayEnterCandidatePool"]],
        },
    }
    projection_text = _dump(projection)
    snapshot_text = _dump(snapshots)
    reconciliation_text = _dump(reconciliation)
    matrix_text = _dump(matrix)
    contract_text = _contract()
    manifest = {
        "id": PROJECTION_VERSION,
        "parentCommit": PARENT_COMMIT,
        "gateFixBaseline": GATE_FIX_BASELINE,
        "receiptsCreatedBy": "relationship_b04.build_f01.render_artifacts",
        "sourceDataset": source["version"],
        "sourceRelationshipsSha256": projection["source"]["sha256"],
        "labelKind": "DETERMINISTIC_ELIGIBILITY_PROJECTION",
        "notIndependentHumanRelationshipGold": True,
        "externalModelCalls": EXTERNAL_MODEL_CALLS,
        "publishesMatch": False,
        "schemaVersion": SCHEMA_VERSION,
        "dictionaryVersion": DICTIONARY_VERSION,
        "policyVersion": POLICY_VERSION,
        "artifacts": [
            {"role": "eligibilityProjection", "path": "research/product-first/r08-b/datasets/b04-f01/eligibility-projection.json", "sha256": hashlib.sha256(projection_text.encode()).hexdigest()},
            {"role": "hp001ResearchSnapshots", "path": "research/product-first/r08-b/datasets/b04-f01/hp001-research-snapshots.json", "sha256": hashlib.sha256(snapshot_text.encode()).hexdigest()},
            {"role": "labelReconciliation", "path": "research/product-first/r08-b/reports/B04-F01-LABEL-RECONCILIATION.json", "sha256": hashlib.sha256(reconciliation_text.encode()).hexdigest()},
            {"role": "gateMatrix", "path": "research/product-first/r08-b/reports/B04-F01-GATE-MATRIX.json", "sha256": hashlib.sha256(matrix_text.encode()).hexdigest()},
            {"role": "snapshotContract", "path": "research/product-first/r08-b/reports/B04-F01-SNAPSHOT-CONTRACT.md", "sha256": hashlib.sha256(contract_text.encode()).hexdigest()},
        ],
    }
    manifest_text = _dump(manifest)
    report = _report(audit, projection, reconciliation, hashlib.sha256(manifest_text.encode()).hexdigest())
    return {
        "datasets/b04-f01/eligibility-projection.json": projection_text,
        "datasets/b04-f01/hp001-research-snapshots.json": snapshot_text,
        "datasets/b04-f01/manifest.json": manifest_text,
        "reports/B04-F01-LABEL-RECONCILIATION.json": reconciliation_text,
        "reports/B04-F01-GATE-MATRIX.json": matrix_text,
        "reports/B04-F01-SNAPSHOT-CONTRACT.md": contract_text,
        "reports/B04-F01-REPORT.md": report,
    }


def write_artifacts() -> dict[str, str]:
    files = render_artifacts()
    for relative, text in files.items():
        path = R08B / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return files


def main() -> None:
    write_artifacts()


if __name__ == "__main__":
    main()
