# B04-F01 报告：关系资格修复与研究快照

日期：2026-11-29。阶段：R08-B / B04-F01。数据集基线：`14474446406e775a04d218163be85d9595dc543a`。闸门修复起点：`d599e95ceef1fccea8e0ff90143e653477c5af3d`。

## 门禁

- Engineering Gate：PARTIAL。
- Model Intelligence Gate：PARTIAL。本轮新增外部模型调用 0 次。
- Product Effectiveness Gate：NOT_RUN。
- Production Release Gate：NO-GO。

F01 的资格投影已经可以复现。正式 B04 仍等待独立审计。本轮没有开始 C0–C4，没有重跑 P1-Lite，没有做 P2，也没有发布匹配。

## 版本

- 冻结来源：`r08b-dataset-b02-v2`，文件 `research/product-first/r08-b/datasets/v2/holdout/references/relationships.json`。
- 来源 SHA-256：`b7da5cfc0c4b2a73fbe990f0528da1e078f8f89872ac4f698ac7a71f6d5acf3c`。
- 新投影：`r08b-relationship-eligibility-b04-f01`。
- 标签性质：确定性资格投影。它不替换 `provisionalRecommendation`，也不是独立人工关系语义金标。
- 协议：schema `r08b-research-snapshot-b04-f01`，dictionary `claim-v2-dict-0.2`，policy `r08b-eligibility-policy-b04-f01`。
- 投影清单 SHA-256：`dc40aeb02e3cc72d745de0aed5ea15599561150819972f01a107d987fc7713e4`。

原始 holdout inputs、references、relationship labels、历史 manifest 和历史 SHA-256 都没有改写。Holdout 没有用来调整 Prompt 或训练关系模型。

## 原始分布

240 个方向、120 个无序关系对。原始语义标签保持为冻结文件里的 `provisionalRecommendation`。

| 原始语义 | 原始画像资格 | 方向数 |
| --- | --- | --- |
| EXPLORE | ELIGIBLE | 40 |
| EXPLORE | INELIGIBLE | 1 |
| RECOMMEND | ELIGIBLE | 28 |
| RECOMMEND | INELIGIBLE | 22 |
| RECOMMEND | NEED_CLARIFICATION | 49 |
| REJECT | INELIGIBLE | 23 |
| REJECT | NOT_RECOMMENDED_UNDER_HYPOTHESIS | 56 |
| WAIT | NEED_CLARIFICATION | 21 |

其中原始 RECOMMEND 99 条：ELIGIBLE 28，NEED_CLARIFICATION 49，INELIGIBLE 22。另有 INELIGIBLE + EXPLORE 1 条，pair 是 HP-069。

## 修订后的有效推荐

语义标签原样保留。有效推荐只在硬闸门、用途闸门和关键未知都允许时才留下 RECOMMEND 或 EXPLORE。EXPLORE 不进入研究候选池。研究候选池还要求两个方向都是有效 RECOMMEND。任何记录都不发布。

| 原始语义 | 有效推荐 | 方向数 |
| --- | --- | --- |
| EXPLORE | EXPLORE | 40 |
| EXPLORE | REJECT | 1 |
| RECOMMEND | RECOMMEND | 28 |
| RECOMMEND | REJECT | 22 |
| RECOMMEND | WAIT | 49 |
| REJECT | REJECT | 79 |
| WAIT | WAIT | 21 |

有效 RECOMMEND 28 条。其中进入研究候选池的方向 6 条，对应 3 对：HP-055, HP-084, HP-101。这 3 对仍是 `publishesMatch=false`。其余合格 RECOMMEND 是单方向，对方方向为 EXPLORE，研究候选池为 false。

## 原始问题与处理

| 问题 | 条数 | 有效推荐 | 语义 |
| --- | --- | --- | --- |
| F01-RECOMMEND-NEED-CLARIFICATION | 49 | {"WAIT": 49} | 保留 |
| F01-RECOMMEND-INELIGIBLE | 22 | {"REJECT": 22} | 保留 |
| F01-EXPLORE-INELIGIBLE | 1 | {"REJECT": 1} | 保留 |
| F01-PURPOSE-STATUS-PASSED-CLARIFICATION | 49 | {"WAIT": 49} | 保留 |
| F01-PURPOSE-STATUS-PASSED-INCOMPATIBLE | 28 | {"REJECT": 28} | 保留 |

HP-001 的场景名是 `mutual_fit`。场景名没有绕过闸门。两个方向的语义仍是 RECOMMEND，资格和用途都是 NEED_CLARIFICATION，原因是 `INTENT_HYPOTHESIS_UNCONFIRMED`。有效推荐是 WAIT，不进入研究候选池，不发布。

| owner | candidate | 语义 | 资格 | 用途 | 有效推荐 | 研究候选池 |
| --- | --- | --- | --- | --- | --- | --- |
| v2h-001 | v2h-002 | RECOMMEND | NEED_CLARIFICATION | NEED_CLARIFICATION | WAIT | false |
| v2h-002 | v2h-001 | RECOMMEND | NEED_CLARIFICATION | NEED_CLARIFICATION | WAIT | false |

49 条待澄清 RECOMMEND 里，40 条是未确认的关系意图假设，9 条是关键抽烟边界未知。意图假设同时留下用途待澄清。边界未知只挡住资格，不把用途改写成不兼容。22 条不合格 RECOMMEND 的原因是已确认的 `BOUNDARY`，有效推荐改为 REJECT。HP-069 的 EXPLORE 同时有 `BOUNDARY` 和未确认意图，硬边界优先，有效推荐为 REJECT，语义仍是 EXPLORE。

另有 28 条画像为 `NOT_RECOMMENDED_UNDER_HYPOTHESIS`，原始用途状态却写成 `PURPOSE_ELIGIBLE`。新的用途判断改为 INCOMPATIBLE，有效推荐为 REJECT。原始用途状态保留在 `originalEligibilityStatus`。

单方向 RECOMMEND 不能代替双方都 RECOMMEND。授权撤回、未成年、Blocklist、封禁、对象不兼容、用途不兼容和已确认硬边界都会挡住有效推荐。关键未知、未确认意图、不满足的授权、过期回执和版本不一致的回执不能自动通过。非关键拒答单独出现时不触发这些闸门。

## 回执、快照消费和双向入池

冻结回放的方向回执由 `relationship_b04.build_f01.render_artifacts` 创建。它使用固定实验时间 `2026-11-29T00:00:00`，对每个方向调用 `research_receipt`，再把该回执显式传入 `project_dataset`。合成回执的 `realUserAuthorization` 和 `publishesMatch` 都是 false。回放不附带快照。

`project_direction`、`project_directions` 和 `project_dataset` 不会补造回执。下游漏传回执、传入 `None` 或空回执时，其他条件合格的 `RECOMMEND` 或 `EXPLORE` 进入 `WAIT`，原因是 `RECEIPT_MISSING`。同意缺失、`UNKNOWN` 或无法识别时原因是 `RECEIPT_CONSENT_UNKNOWN`。明确撤回仍优先返回 `REJECT`。

传入快照时，消费入口按本次 `as_of` 重新调用 `validate_research_snapshot`。校验所有者、用途、来源、协议版本、绑定摘要、内嵌回执和解析后的生效时间。尚未生效、恰好到期、已过期和无效时间都会阻断。快照上已有的 `usableForRecommendation=true` 或空 `problems` 不能覆盖当次失败。方向回执和快照内嵌回执分开校验。外层方向回执有效时，内嵌同意缺失、`UNKNOWN` 或不符合协议仍使有效推荐成为 `WAIT`，原因是 `SNAPSHOT_CONSENT_UNKNOWN`。同意上下文和内嵌回执不一致时原因是 `SNAPSHOT_CONSENT_MISMATCH`。内嵌 `status` 缺失、`UNKNOWN`、`BLOCKED`、`NEED_CLARIFICATION` 或其他非 `RESEARCH_VALID` 状态原因是 `SNAPSHOT_RECEIPT_STATUS_INVALID`。内嵌回执 `provenance` 与快照不一致时原因是 `SNAPSHOT_MISMATCH`。这些状态和来源冲突都不能留下 `RECOMMEND` 或 `EXPLORE`，也不能双向进入研究候选池。`consentKind` 与 `consentState` 冲突时，只要其中一项是 `REVOKED` 或 `WITHDRAWN`，就优先返回 `REJECT`。

研究候选池要求同一 pair 恰好两个方向，两名主体都是非空且不同的 ID，严格互反，用途一致，并与唯一的 pair 元数据一致。两个方向都得到有效 `RECOMMEND` 才入池。空主体、重复方向、缺反向、自配、非互反、用途不一致、重复或互相冲突的 pair 元数据，以及单向 `EXPLORE`，都使方向和 pair 不可入池。

## 研究快照

`AI_CANDIDATE` 仍没有可安全投影的标准知识。关系实验只接受 `REVIEWED_SYNTHETIC` 或 `DETERMINISTIC_QUESTIONNAIRE`。两类来源的 `realUserAuthorization` 都固定为 false。摘要绑定 schema、dictionary、policy 和授权上下文。HP-001 的示例快照保留关键未知，因此 `usableForRecommendation=false`。

旧的 Claim V2 快照实现没有改。本适配器不提供真实发布能力。

## 冻结完整性

历史冻结清单复核失败数：0。

## 复现

```bash
cd research/product-first/r08-b
PYTHONPATH=src python3 -m relationship_b04.build_f01
PYTHONPATH=src python3 -m unittest tests.test_b04_f01 -v
```

投影、清单、对账、闸门矩阵、快照合同和 HP-001 示例快照都由上面的命令写出。
