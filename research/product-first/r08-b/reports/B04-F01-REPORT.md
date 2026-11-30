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
- 投影清单 SHA-256：`52e47c31c11a8a25761fab9db5ddd2387911d2f81a5f85bd07cb99de9f72a5cb`。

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

历史冻结回放由 `project_frozen_replay` 执行。`render_artifacts` 使用固定实验时间 `2026-11-29T00:00:00`，对每个方向调用 `research_receipt`，再把回执显式传入这个入口。它不接收研究快照。输出的 `consumptionMode` 是 `FROZEN_REPLAY`，`historicalSemanticReplay` 和 `notModelInference` 都是 true。这是确定性资格投影，不是模型推理，也不把历史语义标签写成新的关系结论。合成回执的 `realUserAuthorization` 和 `publishesMatch` 都是 false。`receiptId` 只是方向 SHA-256 的前 16 位，用来关联冻结方向，不是授权签名。

后续 C0–C4、E0–E4 必须调用 `project_relationship_research`。这个入口没有回放开关，也不会在快照缺失时改走 `project_frozen_replay`。省略快照、传入 `None`、空列表或空对象都会阻断有效 `RECOMMEND` 和 `EXPLORE`，并且不能进入研究候选池。低层 `project_dataset` 的默认模式仍是冻结回放，只为保住既有闸门测试和这份历史对账；它不是新的研究消费入口。

两个入口都不会补造回执。漏传回执、传入 `None` 或空回执时，其他条件合格的 `RECOMMEND` 或 `EXPLORE` 进入 `WAIT`，原因是 `RECEIPT_MISSING`。方向回执只接受两种配对：`REVIEWED_SYNTHETIC` 配 `SYNTHETIC_RESEARCH`，`DETERMINISTIC_QUESTIONNAIRE` 配 `DETERMINISTIC_QUESTIONNAIRE`。来源缺失、`UNKNOWN` 或未识别时原因是 `RECEIPT_PROVENANCE_UNKNOWN`。`AI_CANDIDATE` 原因是 `UNVERIFIED_MODEL_OUTPUT`。来源和 `consentState` 都合法但不配对时原因是 `RECEIPT_PROVENANCE_CONSENT_CONFLICT`。`REAL_USER`、`PRODUCTION` 或真实授权标志原因是 `SYNTHETIC_CANNOT_MINT_REAL_AUTHORIZATION`，投影上的真实授权仍是 false。回执同时绑定 `pairId`、所有者和用途，不能跨 pair、跨方向或跨用途复用。回执如果写了 `snapshotRevision` 或 `boundSnapshotDigest`，严格研究入口就用当前快照的修订和摘要做比对，不一致则不能通过。历史冻结回放的回执没有这两个字段，因此对账口径不变。明确撤回优先于来源和同意待澄清，有效推荐是 `REJECT`。

`validate_research_snapshot` 只判断信封是否完整。合法的 `NEED_CLARIFICATION` 或 `BLOCKED` 可以没有结构问题。空的 `problems` 不等于推荐资格。推荐资格由 `recommendation_blocking_problems` 判断，投影消费同一结果。内嵌状态缺失、`UNKNOWN`、`BLOCKED`、`NEED_CLARIFICATION` 或其他未识别状态都阻断推荐，原因是 `SNAPSHOT_RECEIPT_STATUS_INVALID`，但不把待澄清快照写成结构损坏。`REVOKED` 和 `WITHDRAWN` 仍是最高阻断。摘要正确而关键未知仍在时，也不能推荐。

研究候选池在严格入口还要求非空 `pairId`、合法用途、双方有效回执和双方有效快照。同一 pair 恰好两个方向，两名主体都是非空且不同的 ID，严格互反，用途一致，并与唯一的 pair 元数据一致。两个方向都得到有效 `RECOMMEND` 才入池。缺少、重复或冲突的元数据，空主体、空 `pairId`、重复方向、缺反向、自配、非互反、用途不一致，以及单向推荐，都不入池。原始语义标签保持不变。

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
