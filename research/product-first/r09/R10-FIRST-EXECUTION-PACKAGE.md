# R10 首个执行包

状态：**未执行**。本文只定义包。等待 ChatGPT 审查与负责人确认之后，才能在工程分支上开工。  
R09 写作不包含本包的执行，不改 `plans/v5`，不改应用代码，不推送。

包名：R10-M0「R09 架构同步与安全基线」  
英文标识：`R10-M0 R09 Architecture Sync & Safety Rebaseline`

## 1. 为什么不是直接做 M02，也不是「M01 复核 + 知识确认切片」

`feature/v5-engineering` @ `5e2f0e23a01995908a1ee68d0f6decdfde72410b` 的 `plans/v5/PROJECT-STATUS.md` 写着：M01 Foundation 已完成，下一任务是 V5-M02，确定性知识确认环。该判断成立于 R08-B 收口之前。

已核对的事实：

| 事实 | 含义 |
| --- | --- |
| M00 | 计划、分支政策、研究暂停指针已在 | 控制面可复用 |
| M01 | 包骨架、`ModelGateway` 门面、`/matching-consent` 页面调用现成 `/api/me/matching-consent`、V26 知识表 | 消费者为空。`KnowledgeTrust` 只是纯函数 |
| 提交说明 | `feat(v5): establish M00 control plane and M01 foundation scaffold` | 脚手架，不是知识产品 |
| 研究收口 | `71f0c3d`，三门分别为 `UNRESOLVED` / `NOT_RUN` / `NO-GO` | 计划文件里没有 R09-01…37，也没有 B06-02 A–L |
| 网关 | 付费默认关，无成本账本 | R09-05 未满足 |

若直接做旧 M02 的知识确认切片，确认路径会在验收矩阵写入 R09-16（过期修订）和 R09-17（提案摘要）之前落地，V26 的空表会被说成已经接线。那比「先同步计划」更早把未审计的语义冻进数据库。

因此首包是计划与安全基线，不是知识功能。知识确认留在 R10-M2，且排在 R10-M1 同意版本之后。

## 2. 起点

| 项 | 值 |
| --- | --- |
| 开工分支 | `feature/v5-engineering` |
| 起点提交 | `5e2f0e23a01995908a1ee68d0f6decdfde72410b` |
| 只读研究 | `research/r08-b-model-validation` @ `71f0c3dbd7594b7de6a06882655c6a66bb9d7030` |
| 禁止 | 从研究分支改生产代码；合并时启用匹配；推送由本设计轮次代做 |

执行者在开工时再次 `git rev-parse HEAD`，若工程分支已前进，先阅读增量再决定是否仍以该提交为父。不静默换基线。

## 3. 复用

- `plans/v5/*` 的控制面结构（状态、验收、风险、任务依赖、ADR-001…005）。
- M01 已有文件保持行为：同意页、网关、`KnowledgeTrust`、V26。本包不「修」它们。
- `AGENTS.md` 的长期约束原文不搬进计划后改写，只加指针。
- `.github/workflows/v4-ci.yml` 只引用：它不覆盖本分支。本包默认不修改该工作流。`OPEN_DECISION-CI-SCOPE`。

## 4. 安全同步（写进计划，不改运行时）

执行 diff 必须能向审查者展示下列句子已经出现在 `plans/v5` 的状态或验收里：

1. 集成默认 `LEGACY_ONLY`；生产 profile 写死该模式；`V4_SHADOW` 与 `V4_PILOT` 不能启动。
2. Semantic Accuracy=`UNRESOLVED`，Product Effectiveness=`NOT_RUN`，Production Release=`NO-GO`。
3. `publishesMatch=false`，`finalRecommendation=false`，`usableAsTrainingData=false`。
4. 不修改 `WeekRunner`、`Scorer`、`MatchingSolver`、`Blossom`，不降低 S01。
5. 不调用生产数据库与生产 Qdrant，不做真实反馈学习。
6. 模型网关付费默认关闭。账本未实现前不得打开付费。
7. 下一步不是盲 M02。下一步在 M0 出口之后才是 R10-M1。
8. V26 消费者仍为空，直到 R10-M2 的单独出口。

## 5. 执行时允许改动的文件

只限计划。不新增 Flyway，不改 `api/`、`web/`、研究运行目录。

| 文件 | 动作 |
| --- | --- |
| `plans/v5/PROJECT-STATUS.md` | 当前任务改为 R10-M0；写明 M01 是脚手架；链到 r09 |
| `plans/v5/ACCEPTANCE-MATRIX.md` | 保留原四门，补上 R08-B 三门现值与 R09-01…37 未验收行 |
| `plans/v5/ARCHITECTURE.md` | 指向 r09 合同、页面、安全、部署，声明其取代「直接 M02」的叙述 |
| `plans/v5/RESEARCH-BACKLOG.md` | 收入 R09 需求指针，不复制冻结报告全文 |
| `plans/v5/RISK-REGISTER.md` | 收入 R09-38…43 与「盲 M02」风险 |
| `plans/v5/TASK-DEPENDENCIES.md` | M02 行改为阻塞于 R10-M0 出口，或标 DEFERRED 并指向 R10-M2 |
| `plans/v5/MASTER-PLAN.md` | 插入 R10 纵向里程碑索引 |
| `plans/v5/MODEL-STRATEGY.md` | 增加账本设计笔记（见下节），不改代码中的默认值 |

可选新文件：`plans/v5/R10-M0-SYNC.md`，只作索引。不新建 ADR，除非审查要求把「首包不做 M02」写成 ADR-006。`OPEN_DECISION-ADR-006`。

禁止文件：`research/product-first/r08-b/reports/**`（冻结）、历史迁移、`WeekRunner` 等生产求解类。

## 6. 账本设计笔记（只写在 MODEL-STRATEGY）

笔记须包含，且标明未实现：

- 每次 `ModelGateway.call` 先占额度，成功或失败都落一行：`routeKey`、`promptVersion`、token、费用微单位、结果码、`traceId`。
- 不存提示词全文、用户自由文本、密钥。
- 配置缺失或 `paid-calls-enabled=false` 时，付费路径失败关闭。现有开关保持默认 false。
- 无账本实现时，不允许为了 M0 把开关打开。
- 金额阈值留空，标 `OPEN_DECISION-BUDGET-NUMBERS`。
- 笔记不选择生产模型赢家，与 ADR-003 一致。

这是设计段落，不是 Java 补丁。

## 7. 业务目标与技术目标

业务：工程计划承认匹配未启用、语义未过、效果未跑，避免对负责人显示「可以做知识匹配了」。

技术：R09 合同进入 `plans/v5` 的索引与验收行；旧 M02 不再是默认下一任务；账本缺口被写成失败关闭，而不是口头提醒。

## 8. 数据库

无迁移，无草稿 SQL 进 `db/migration`。V26 保持 M01 原样。若有人在执行中提出「顺便加提案表」，该变更不属于本包，应拒绝并记入 R10-M2。

## 9. 测试

本包不新增产品测试。执行完成时：

| 检查 | 通过条件 |
| --- | --- |
| 范围 | `git diff --stat` 仅 `plans/v5/**` |
| 禁止类 | diff 为空：`WeekRunner`、`Scorer`、`MatchingSolver`、`Blossom`、Flyway 历史、r08-b 冻结报告 |
| 回归 | 在工程分支按仓库惯例跑已有 `ModelGatewayTest` 与领域测试，证明计划编辑未碰代码后测试仍与父提交相同。若未改 `api/`，可以只做 diff 证明而不必为文档重跑全量 IT。审查者若要求重跑，使用 `api/` 下带 `-am` 的命令，仍不打开付费 |
| 文案 | 计划中不出现「生产匹配已启用」「语义已通过」「M02 ready」作为当前状态 |

## 10. 完成标准

全部满足才叫 R10-M0 执行完毕：

1. 第 5 节文件已更新，第 4 节八条都能在计划中找到。
2. 验收矩阵列出 R09-01…37，状态为未验收，并指向 r09 矩阵。
3. 账本笔记在 `MODEL-STRATEGY.md`，且没有对应的生产代码变更。
4. 当前任务不是盲 M02。R10-M1 标为下一候选，但仍写「待 M0 审查出口」。
5. 匹配启用、真实学习、生产库、付费调用均为关闭。
6. 执行提交说明写明这是计划同步，不是产品功能。

然后再次等待审查。M0 的 git 提交（若负责人要求提交）不等于 R10-M1 开工许可。

## 11. 本轮（R09 文档轮）明确不做

- 不创建上述计划编辑。
- 不切换 git 分支，不提交，不推送。
- 不跑实验，不改冻结报告。
- 不把本文写成 M0 已完成。

Production Release 保持 **NO-GO**。
