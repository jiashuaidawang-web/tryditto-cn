# B04-F01-FINAL：研究资格与快照消费契约收口

日期：2026-11-30。阶段：R08-B / B04-F01-FINAL。正式 B04 不放行，等待独立审计。

## 基线

- 仓库：`jiashuaidawang-web/tryditto-cn`
- 分支：`research/r08-b-model-validation`
- 起始 Commit：`6094f844e22167c6237662f5bad83b440cbafcb4`
- 执行前 `HEAD`、`origin/research/r08-b-model-validation` 与该 Commit 相同，工作区干净。没有覆盖其他提交。
- 本轮新增外部模型调用：0。未执行 C0–C4、E0–E4、P2。未改 P1-Lite Prompt，未改原始冻结语义标签，未改生产代码，未部署，未发布匹配。
- 全部实验输出保持 `publishesMatch=false`。

## 复现结论

反例先写进 `tests/test_b04_f01.py` 的 `ResearchConsumptionContractTests`，在修改前运行。9 项里 2 项通过、7 项失败。通过的两项说明投影路径已经挡住对应输入，失败的七项是实际缺口。

| 项 | 修复前 | 是否复现 |
| --- | --- | --- |
| F01-A 投影对缺失、`UNKNOWN`、`BLOCKED`、`NEED_CLARIFICATION`、非法状态 | 通过。结构校验返回空 `problems`，投影仍是 `WAIT` / `SNAPSHOT_RECEIPT_STATUS_INVALID`；`REVOKED` 与 `WITHDRAWN` 已是 `REJECT` | 投影路径未复现为放行 |
| F01-A 合法摘要加关键未知 | 通过。结构问题为空，投影是 `WAIT` / `CRITICAL_UNKNOWN` | 投影路径未复现为放行 |
| F01-A 结构校验与推荐资格共用判断 | 失败。上述状态的结构问题为空，但没有独立的推荐资格函数 | 复现。空 `problems` 会被误读成可推荐 |
| F01-B 省略快照 | 失败。`project_directions` 不传快照时双方 `RECOMMEND` 且入池。没有分开的回放入口和研究入口 | 复现 |
| F01-C 来源与同意 | 失败。缺失来源时仍是 `RECOMMEND`。同一次探测里，`UNKNOWN`、`AI_CANDIDATE`、未识别来源，以及两种来源/同意错配，也都是 `RECOMMEND` | 复现 |
| F01-C `REAL_USER`、`PRODUCTION`、真实授权标志 | 修复前已经 `REJECT`，投影 `realUserAuthorization=false` | 决策未复现为放行 |
| F01-C 明确撤回 | 决策已是 `REJECT`，但原因里仍同时有 `RECEIPT_CONSENT_UNKNOWN` | 决策优先级已成立；待澄清原因仍被并列记录 |
| F01-C 跨 pair | 失败。同一对主体换 `pairId` 后仍是 `RECOMMEND` | 复现 |
| F01-C 跨方向、跨用途 | 修复前已经 `WAIT` / `RECEIPT_INVALID` | 未复现为放行 |
| F01-C SHA-256 被写成授权签名 | 回执没有 signature 字段，源码也没有这样的描述 | 未复现。合同现在明确写出它不是授权签名 |
| F01-D `pairs=None` | 失败。不传 pair 元数据时双方入池。空 `pairId` 和空用途同样入池 | 复现 |
| 组合契约 | 失败。严格研究入口不存在 | 复现 |

## 修改

结构完整性和推荐资格分开。`validate_research_snapshot` 仍只检查信封。`NEED_CLARIFICATION` 和 `BLOCKED` 可以没有结构问题。`recommendation_blocking_problems` 才判断能不能推荐，`_snapshot_reasons` 消费它的结果。状态分类是 `embedded_receipt_status_class`：`RECOMMENDABLE`、`REVOKED`、`HELD`、`UNRECOGNIZED`。空的结构问题、存储的 `usableForRecommendation=true` 和空 `problems` 都不能授予推荐资格。明确撤回仍是 `REJECT`，不会被改写成待澄清。

两个入口分开，避免研究消费偷偷退回历史回放：

- `project_frozen_replay` 只回放历史冻结标签。它不接收快照参数。`render_artifacts` 改走这个入口。输出 `consumptionMode=FROZEN_REPLAY`、`historicalSemanticReplay=true`、`notModelInference=true`。
- `project_relationship_research` 没有模式参数，也不能调用冻结回放。省略快照、`None`、空列表、`[None, None]` 和空对象都阻断有效 `RECOMMEND`、`EXPLORE` 和研究候选池。

低层 `project_dataset` 和 `project_directions` 的默认值仍是 `FROZEN_REPLAY`。这是为了让既有闸门测试和 240 个方向的历史对账保持原口径。它们不是后续 C0–C4、E0–E4 的消费入口。

方向回执只接受两对来源和同意：`REVIEWED_SYNTHETIC` / `SYNTHETIC_RESEARCH`，`DETERMINISTIC_QUESTIONNAIRE` / `DETERMINISTIC_QUESTIONNAIRE`。回执新增 `pairId`，并与所有者、候选人和用途一起核对。`receiptId` 仍是方向 SHA-256 的前 16 位，只用于关联，不是授权签名。明确撤回时不再追加来源或同意待澄清原因。

严格研究入池要求非空 `pairId`、两名不同的非空主体、严格互反、合法且一致的用途、唯一 pair 元数据、双方有效回执、双方有效快照，以及双向有效 `RECOMMEND`。缺少、重复或两份不一致的元数据都不入池。两份元数据沿用既有代码，记为 `PAIR_METADATA_DUPLICATE`，无论两份内容是否相同。原始 `semanticRelationshipAssessment` 仍抄自冻结的 `provisionalRecommendation`。

## 修复后的反例

```bash
cd research/product-first/r08-b
PYTHONPATH=src python3 -m unittest tests.test_b04_f01.ResearchConsumptionContractTests -v
```

9 项全部通过。严格研究入口的负向结果：一侧快照缺失、一侧来源非法、一侧撤回另一侧关键未知、非法状态加来源冲突、合法摘要但不满足语义资格、省略或空快照、缺少或重复或冲突元数据、空 `pairId`、空用途、单向 `EXPLORE`，都不进入研究候选池。正向结果：双方有效快照和有效回执进入研究候选池，`publishesMatch=false`，`externalModelCalls=0`，`consumptionMode=RELATIONSHIP_RESEARCH`。同一输入的冻结回放仍是 `FROZEN_REPLAY`，两条入口的有效推荐不相同。

## 全量回归

```bash
cd research/product-first/r08-b
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

73 项全部通过，耗时 3.414 秒。其中 B01、B01.1、B02、B02.1、B03-A、B03-A.1、B03-A4、B03-A4.1 和 B04-F01 都在这次运行里。

## 历史冻结与投影对账

```bash
cd research/product-first/r08-b
PYTHONPATH=src python3 -m relationship_b04.build_f01
```

生成器先复核历史冻结清单，失败数为 0，然后才写投影。B02 V2 关系文件 SHA-256 仍是 `b7da5cfc0c4b2a73fbe990f0528da1e078f8f89872ac4f698ac7a71f6d5acf3c`。原始输入、参考答案、关系标签和历史 manifest 没有改。

历史回放口径保持不变：

- 240 个方向，120 个关系对。
- 原始 RECOMMEND 99。有效 RECOMMEND 28。
- RECOMMEND 转 WAIT 49。RECOMMEND 转 REJECT 22。
- HP-069 的 `v2h-017` 由 EXPLORE 转为 REJECT，语义仍是 EXPLORE。
- HP-001 两个方向都是 WAIT，语义仍是 RECOMMEND，不入池。
- 研究候选池仍是 3 对：HP-055、HP-084、HP-101。方向 6 条。
- `publishesMatch=true` 的数量是 0。外部模型调用是 0。语义标签保持。

这些数字只说明历史冻结回放的对账没有漂移，不是新候选发现实验的效果。投影文件增加了消费模式字段，所以投影清单 SHA-256 变为 `ba37e412feebeb0dcfa3111629d6dfb5933d19b204f042e0eb016bc0e62d5bc7`。HP-001 示例快照文件没有改。

## 修改文件

- `research/product-first/r08-b/src/relationship_b04/snapshot.py`
- `research/product-first/r08-b/src/relationship_b04/eligibility.py`
- `research/product-first/r08-b/src/relationship_b04/build_f01.py`
- `research/product-first/r08-b/tests/test_b04_f01.py`
- `research/product-first/r08-b/datasets/b04-f01/eligibility-projection.json`
- `research/product-first/r08-b/datasets/b04-f01/manifest.json`
- `research/product-first/r08-b/reports/B04-F01-LABEL-RECONCILIATION.json`
- `research/product-first/r08-b/reports/B04-F01-GATE-MATRIX.json`
- `research/product-first/r08-b/reports/B04-F01-SNAPSHOT-CONTRACT.md`
- `research/product-first/r08-b/reports/B04-F01-REPORT.md`
- `research/product-first/r08-b/reports/B04-F01-FINAL-REPORT.md`

## 未解决问题

- 正式 B04 不放行。C0–C4、E0–E4、P2 都没有执行。
- 低层 `project_dataset` 默认仍是冻结回放。研究消费必须显式调用 `project_relationship_research`。本轮没有把低层默认改成严格模式，否则既有闸门测试会和历史对账一起改变。
- 两份 pair 元数据只要同时存在，就按既有规则记为 `PAIR_METADATA_DUPLICATE`，没有再拆一个单独的冲突码。入池结果已经阻断。

本轮在此停止，等待独立审计。

## C01 最小衔接

B04-C01 没有重开 F01 重构。发现回执如果写了 `snapshotRevision` 或 `boundSnapshotDigest`，`project_relationship_research` 现在用当前快照比对；历史回执没有这两个字段，240 个方向的回放口径不变。澄清原因集合因此多了两个代码，闸门矩阵和投影清单被重新生成。投影清单 SHA-256 从本报告上文的 `ba37e412feebeb0dcfa3111629d6dfb5933d19b204f042e0eb016bc0e62d5bc7` 变为 `52e47c31c11a8a25761fab9db5ddd2387911d2f81a5f85bd07cb99de9f72a5cb`。历史对账仍是 240 个方向、120 对、原始 RECOMMEND 99、有效 RECOMMEND 28、RECOMMEND 转 WAIT 49、RECOMMEND 转 REJECT 22，研究候选池仍是 HP-055、HP-084、HP-101。上文的审计结论保持原样。
