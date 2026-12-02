# R09 Learning Platform Design — 个人环、全局环与 DMM

版本：`r09-learning-platform-design-0.1`  
日期：`2026-12-02`  
状态：`DESIGN_FOR_REVIEW`  
本文件把 B06 合成机制收成平台合同。不训练模型，不重跑 B06-02，不把 `researchDatasetEligible=true` 写成可训练，不改冻结报告。

门禁：

| Gate | Status |
| --- | --- |
| Semantic Accuracy | `UNRESOLVED` |
| Product Effectiveness | `NOT_RUN` |
| Production Release | `NO-GO` |
| 正式训练 | `NOT_RUN` |
| `usableAsTrainingData` | `false` |
| `publishesMatch` | `false` |
| `finalRecommendation` | `false` |

来源：`research/product-first/r08-b/reports/V5-LEARNING-FLYWHEEL-RESEARCH-ROADMAP.md`，`research/product-first/r08-b/reports/B06-LEARNING-INTELLIGENCE-CLOSE.md`，`research/product-first/r08-b/reports/B06-02-DITTO-MATCHING-MODEL-ROADMAP.md`，`research/product-first/r08-b/reports/R09-ENGINEERING-REQUIREMENTS-AND-BACKLOG.md`。

---

## 1. 两条飞轮

```mermaid
flowchart TB
  subgraph personal [Personal 个人环]
    PK[本人已确认知识快照] --> PM[个性化匹配特征]
    PM --> PF[真实个人反馈与事件记忆]
    PF --> PH[偏好假设 待确认]
    PH --> PC[用户确认或拒绝]
    PC --> PK
  end
  subgraph global [Global 全局环]
    GP[MatchingPolicyVersion / ModelVersion] --> GM[池级匹配与完整候选历史]
    GM --> GR[授权后的时点样本]
    GR --> GE[离线切分与评价]
    GE --> GD[DeploymentDecision]
    GD --> GP
  end
  personal -.->|不自动进入| global
```

| 闭环 | 可更新 | 不可更新 |
| --- | --- | --- |
| Personal | 本人已确认知识；本人策略权重提案 | 对方画像；用户声明的硬边界 |
| Global | 离线评估通过后的排序/效用模型与全局策略版本 | 在线自动改写默认策略；未授权样本 |

一次匹配失败只产生待确认假设。确认前不删除已有偏好，不写成「用户不喜欢某类人」。个人环输出可以成为下一轮特征。全局环只有离线评估通过后才成为下一轮 `MatchingPolicyVersion`。两条环不共用同意，不共用训练集版本。

第一天就可以按合同积累：决策时知识、关系特征、策略、候选集、选择与未选择原因、曝光、接受/拒绝、约会结果、反馈、窗口、版本（`research/product-first/r08-b/reports/R08-B-TO-R09-ARCHITECTURE-HANDOFF.md`）。真实训练另需 `GLOBAL_MODEL_TRAINING` 与成熟门禁。S3/S4 不微调 LLM，不上复杂强化学习。

合成反馈只证明机制可运行（`research/product-first/r08-b/reports/V5-LEARNING-FLYWHEEL-RESEARCH-ROADMAP.md`）。B06-02 合成规模（用户 160、周期 4、样本 5760、研究可入选 4167）是 `DESIGNED_SYNTHETIC_DATA`，`usableAsTrainingData=false`（`research/product-first/r08-b/reports/B06-02-MATCHING-LEARNING-DATASET-REPORT.md`）。

---

## 2. 三种同意

`MATCH`、`PERSONAL_LEARNING`、`GLOBAL_MODEL_TRAINING` 分键、分回执、分用途（`research/product-first/r08-b/reports/B06-02-CONSENT-REVOCATION-AND-REPLAY.md`，`research/product-first/r08-b/reports/B05-03-EVENT-AND-FEEDBACK-DATA-REPORT.md`）。

| 用途 | 允许 | 不允许 |
| --- | --- | --- |
| `MATCH` | 进入候选、匹配与邀请 | 自动进入个人学习或训练集 |
| `PERSONAL_LEARNING` | 本人已确认路径上的记忆、假设与策略提案 | 改写对方画像；覆盖硬边界 |
| `GLOBAL_MODEL_TRAINING` | 在双方必要授权下进入全局样本 | 用匹配同意顶替；用调用方 `consentAllowed` 顶替回执 |

事件发生时的授权与数据集构建时的当前授权分开检查。缺失、撤回、过期一律 fail-closed。双方个人数据入样时需要双方当时有效的训练授权。回执绑定 `trustedReceiptDigest`，摘要必须来自权威同意存储的再计算，不能只信任样本自带的摘要字段（审计项 G，见 §6）。

撤回影响链：`User → SourceEvent → FeatureSnapshot → LearningSample → DatasetVersion → ModelVersion`。受影响数据集标记 `REBUILD_REQUIRED`。重建剔除该用户样本。旧版本不可作为新训练输入。算法回滚不恢复已撤授权。本设计不声称生产删除已经完成，也不声称模型遗忘（积压 R09-21）。调用方传入的成功标志不能当成外部存储已删除。

现有 `matching_consent` 只覆盖匹配用途，缺行表示 `UNKNOWN`，历史行不回填为 granted（见数据库设计）。个人学习与全局训练是新的用途回执。

`OPEN_DECISION`：三种同意的产品文案、撤回后的法定保留期，以及已部署模型的影响评估流程（R09/R10，不在本文件宣布完成）。

---

## 3. 两套 S 阶梯（禁止合并编号）

研究资产里有**两套互不替代的 S0–S4**：

| 阶梯 | 来源 | 含义 |
| --- | --- | --- |
| **Flywheel S0–S4** | `V5-LEARNING-FLYWHEEL-RESEARCH-ROADMAP.md` | 个人/全局学习成熟度：静态策略 → 事件记忆 → 确认个人偏好 → 离线全局模型 → 受控 bandit |
| **DMM S0–S4** | `B06-02-DITTO-MATCHING-MODEL-ROADMAP.md` | 专属匹配模型路线：规则+召回+LLM+优化器服务链候选 → 真实数据积累 → 表格/LTR → 多任务专属模型 → 受控探索 |

下文先列 Flywheel，再列 DMM 任务。同名阶段号**不得**混写成一个梯子。

### 3.1 Flywheel S0–S4

| 阶段 | 能力 | 数据条件 | 状态 |
| --- | --- | --- | --- |
| S0 | 规则、人工策略、明确偏好 | 无反馈也可运行 | 研究默认服务链候选；权重仍 `ILLUSTRATIVE_NOT_LOCKED` |
| S1 | 保存匹配、拒绝、约会、反馈 | 事件可积累；合成不进真实训练 | 机制已在 B06-01 合成跑通；无生产记忆 |
| S2 | 确认后更新个人知识与个人权重 | 仅 `loop=PERSONAL` 且已确认 | 合成确认已跑；写入生产为 false |
| S3 | 离线轻量模型 | 仅 `loop=GLOBAL` 且训练同意有效 | 数据合同已有；正式训练 `NOT_RUN` |
| S4 | 用户允许范围内的探索与策略对照 | 预注册、固定测试、时间切分 | `NOT_RUN`；不是默认服务 |

没有证据的策略版本不进入默认服务。离线提升不等于自动上线。新模型不得绕过确定性资格门禁。

### 3.2 DMM 任务与模型阶梯

DMM 阶梯 S0–S4 见 `B06-02-DITTO-MATCHING-MODEL-ROADMAP.md`（与上表同号不同义）。S3 研究顺序未分胜负：Logistic Regression、LightGBM、Learning to Rank、Multitask。Contextual Bandit 只属于 **Flywheel/DMM 的 S4**，且非默认服务。目标是联合分布，不把方向接受率乘成约会概率：

| 任务 | 预测 | 方向 |
| --- | --- | --- |
| DMM-01 | `P(A accepts B)` 或反向 | 单方向 |
| DMM-02 | 双方接受 | 成对，且与两方向不拆成独立乘积 |
| DMM-03 | 约会发生 | 成对 |
| DMM-04 | 再见面 / 继续了解 | 按观察到的方向；缺侧保持删失 |
| DMM-05 | 个性化候选排序 | 保留未曝光集合 |

未校准分数保持 `RESEARCH_RELATIVE_UTILITY` 或未校准 logit。写成生产概率之前需要单独校准报告。本路线不产生该报告。

DMM-01…05 已定义预测时点、合法特征、样本范围、标签、窗口、成熟度、删失、评价与训练授权。不设未经验证的固定样本量门槛（路线图原文）。

个人策略提案沿用 B06-01 研究约束，它们不是生产值：单轮 L1 总变化 ≤ 10 个百分点，单维 ≤ 5 个百分点，权重和为 100，非负有限，不得突破硬边界。超限为 `REJECTED_CONSTRAINT`。正式启用新个人策略需要独立用户确认。知识更新与策略更新分开记录，避免把合成排序变化称为质量提升。

主动澄清用确定性模板，来源是关键未知、未知反馈原因、待确认假设与知识冲突。已询问或已拒答的问题要抑制重复。澄清不把未校准分值称为信息增益概率（`research/product-first/r08-b/reports/B06-01-ACTIVE-CLARIFICATION-REPORT.md`）。

---

## 4. 时点、标签与选择偏差

Point-in-time 要求：`availableAt` / `featureAsOf` ≤ `decisionAt`。禁止事后知识回填。缺决策时快照标记 `TIME_TRAVEL_BLOCKED`，不进训练（`research/product-first/r08-b/reports/V5-MATCHING-LEARNING-DATASET-CONTRACT.md`）。

标签状态分开计数，禁止用统一 SUCCESS/FAILURE 覆盖多目标（`research/product-first/r08-b/reports/B06-02-LABEL-MATURITY-AND-CENSORING.md`，`research/product-first/r08-b/reports/V5-FEEDBACK-EVENT-AND-LABEL-CONTRACT.md`）：

| 状态 | 合同含义 |
| --- | --- |
| `POSITIVE` / `NEGATIVE` | 该任务、该方向上的成熟观察 |
| `UNKNOWN` | 无回复、超时、缺观察；保持未知 |
| `NOT_EXPOSED` | 未曝光或未入选；不是负样本 |
| `NOT_APPLICABLE` | 前置条件不成立，例如未约会却评再见面 |
| `IMMATURE` | 窗口未关 |
| `CENSORED` | 授权撤回或窗口被截断 |

成熟度：`MATURE` / `IMMATURE` / `CENSORED`。单侧拒绝只作用于该方向的接受任务，不自动污染全部后续目标。时间取消进入可行性，不进入关系效用负样本。`UNKNOWN` 不填成拒绝，也不填成 0。

观察窗口的合成参数（邀请 72h、约会 336h、再见面 48h）不锁定生产时长。`OPEN_DECISION`。

选择偏差（`research/product-first/r08-b/reports/B06-02-SELECTION-BIAS-AND-EVALUATION.md`）：

- 保存完整候选集、入选与未入选、曝光、策略版本。  
- `selected=true` 不等于 `exposed=true`。  
- 未选择不得作为负样本。  
- `selectionProbability` 缺失保持 null，禁止补造。  
- 确定性历史不伪装成随机实验。无有效 propensity 时效果标记 `OFF_POLICY_EFFECT_UNRESOLVED`。

评价器对预构造分数做 ROC-AUC / Brier / LogLoss / NDCG 只证明计算可运行，`claimsRealModelPerformance=false`。产品层双向接受率、约会完成率、再见面意愿、负面体验率、覆盖、等待与单位成本保持 `NOT_RUN`。

切分三类不合并指标（`research/product-first/r08-b/reports/B06-02-TEMPORAL-AND-USER-SPLIT-REPORT.md`）：`TEMPORAL` 按 `decisionAt`；`USER_DISJOINT` 共享用户样本丢弃；`PAIR_DISJOINT` 关系对不跨集合。B06-02 报告的 `futureKnowledgeLeakCount=0` 是该次合成实测，不是可以硬编码的常量（积压 R09-25）。时间切分还必须校验标签在切分时点是否已经可用，见审计项 B、C。

---

## 5. 证据门与版本

训练证据门不信任：`confirmed=true`、`synthetic=true`、`usableAsTrainingData`、历史 PASS、裸事件 ID、调用方 `consentAllowed`（`research/product-first/r08-b/reports/B06-02-TRAINING-EVIDENCE-GATE-REPORT.md`，`research/product-first/r08-b/reports/B06-01-LEARNING-EVIDENCE-GATE-REPORT.md`）。

必须同时具备：可信注册表中的 eventId 与冻结内容摘要、已提交状态、匹配决策、候选集成员、双方身份、方向、用途、特征快照、决策版本、曝光关联、时间、观察窗口、当前训练用途授权。同一 ID 同一内容幂等。同一 ID 不同内容为 `ID_CONTENT_CONFLICT`。

B05-03 的 108 条事件与 4 条反馈、B06-01 的记忆与假设，在 B06-02 中全局训练接受数为 0，全部隔离。不改写历史运行，不补造真实授权。

`TrainingDatasetVersion` 状态默认 `RESEARCH_ONLY`。相同输入 digest 稳定。旧版本不可覆盖。`ModelVersion` / `TrainingRun` / `EvaluationRun` / `FeatureDefinitionVersion` / `DeploymentDecision` 分开。部署决定记录离线指标与未通过项，不把离线提升写成上线。

个人学习的提交状态与训练门一致：`COMMITTED_EVENT` 才可能成为证据；`REJECTED_ATTEMPT` 与未提交历史不得入账（积压 R09-12、R09-22、R09-23、R09-24）。

---

## 6. B06-02 审计项 A–L：R09/R10 必修

**来源说明（证据边界）**：字母 A–L **不是**冻结报告 `B06-02-*.md` / `R09-ENGINEERING-REQUIREMENTS-AND-BACKLOG.md` 里已经排好的官方编号。它们来自 R09 统一提示词吸收的独立审计条目（与 R09-01…25 并行）。对 `r08-b/reports` 的全文检索未找到「B06-02 缺陷 A–L」专节；B06-02 `contamination-audit.json` 的 13 条是**已处理对照**，不是这张残差表。R09 仍把 A–L 当作**强制工程要求**写入 R09-26…37，但不伪造「报告原文已字母化」。本轮**不重跑实验**。治理上允许保留原始状态；默认训练路径必须收紧。验收落在 R09 设计与 R10 实现，生产放行前未关闭则保持 `NO-GO`。

| ID | 研究缺口 | R09/R10 要求 | 验收 |
| --- | --- | --- | --- |
| A | `researchDatasetEligible` 在成熟且门禁通过时可以包含 `UNKNOWN` / `NOT_APPLICABLE` / `NOT_EXPOSED` | 这三态可以进入治理数据集，用于覆盖、删失与曝光审计。默认训练集排除它们，除非该 DMM 任务的预注册标签定义显式允许，并单独标记 `trainingRole` | 默认构建的 `usableForTrainingCandidate` 对这三态为 false；治理报表仍能计数 |
| B | 时间切分主要按 `decisionAt`，训练侧标签可用性检查为空操作 | `TEMPORAL` 必须拒绝「决策在切分时点之前、标签 `labelAvailableAt` 在切分时点之后」的训练样本 | 泄漏用例失败；`futureInformationLeak` 由夹具实测，禁止常量 0 |
| C | 样本合同未强制每条标签都有 `labelAvailableAt` | 每条 `LabelObservation` 必填 `labelAvailableAt`。缺失则 `LABEL_TIME_MISSING`，不得入切分 | 缺字段样本进入隔离，不进入 train/test |
| D | `frozenPayload` 未完全绑定外层业务字段 | 注册表摘要覆盖外层业务字段：双方身份、方向、用途、`pairId`、候选集、特征快照摘要、`decisionAt`、选择与曝光。摘要与外层不一致为 `ID_CONTENT_CONFLICT` | 篡改任一外层字段后校验失败 |
| E | 方向检查只确认枚举值，未验证用户顺序 | `A_TO_B` 必须满足 subject=userA、counterpart=userB，且与决策记录的有序身份一致；`B_TO_A` 相反。集合相等不足以通过 | 对调方向的样本被拒绝 |
| F | 特征快照摘要未从权威特征存储再验证 | 样本只保存引用。构建与重放时向权威特征存储取回 `featureSnapshotId` 并重算 digest，与样本记录比对 | 改样本内 digest 或改存储内容都会失败 |
| G | 同意回执摘要由回执对象自行计算后写回 | `trustedReceiptDigest` 由同意权威存储签发。消费时用存储中的规范字段重算，忽略调用方自带摘要 | 自签摘要无法单独通过 |
| H | 部分 `sourceEventRefs` 只放了 `matchingDecisionId` | 引用必须区分类型：决策、曝光、邀请、约会、反馈。每条引用含 id、类型与内容摘要。仅有决策 ID 的标签标记 `LINEAGE_PARTIAL`，不能进入默认训练 | 接受类标签若无对应已提交用户动作则不合格 |
| I | B→A 样本可能统一写成 `policyVersionA` | 方向样本绑定该方向主体的 `policyVersion`。A→B 用 A 的版本，B→A 用 B 的版本。两侧都写入，禁止用 A 的版本覆盖 B | 两侧版本不同的夹具在 B→A 样本上保持 B 的版本 |
| J | 双向任务缺少完整的双方特征合同 | 成对任务（DMM-02、DMM-03）同时绑定两侧特征快照、两侧同意与两侧策略版本。单侧快照不能代表成对任务 | 缺一侧快照则 `PAIR_FEATURE_INCOMPLETE` |
| K | 重放覆盖有限 | 重放从冻结原始事件重跑：门禁、时点特征、标签、样本、三种切分。比较样本 ID、标签分布、排除原因、切分成员与 digest。覆盖须包括未知标签、未曝光、方向对调、摘要冲突、撤回与迟到期标签 | 协议中的反例全部出现在重放报告；禁止只比较计数 |
| L | 血缘审计只保留前 500 行 | 血缘全量可分页持久化。审计导出记录总行数与截断水位。任何「只导出前 N 行」必须同时给出 `truncated=true` 与总数，且不能作为完整性证明 | 超过 500 行的运行仍能按键查到末行 |

这些要求同时覆盖积压 R09-02、R09-15、R09-20、R09-22、R09-23、R09-24、R09-25。B06-01 的注册表若只有 ID，R09 要求 ID 加内容摘要，并且不把 B06-01 的历史 PASS 当作 B06-02 已具备生产能力。

---

## 7. 重放、隔离与上线

端到端重放的研究结论 `replayOk=true` 只覆盖该次合成管道（`research/product-first/r08-b/reports/B06-02-CONSENT-REVOCATION-AND-REPLAY.md`）。R10 在审计项 K 补齐之前，不得把该标志当作生产重放门禁。

数据集构建记录 `datasetBuildAsOf`。特征 `featureAsOf` 不得晚于 `decisionAt`。标签 `labelAvailableAt` 不得早于产生该标签的已提交事件的 `occurredAt`。构建时点早于标签可用时点的样本保持 `IMMATURE` 或排除。

模型注册：

| 对象 | 作用 |
| --- | --- |
| `FeatureDefinitionVersion` | 特征字典与时点规则 |
| `TrainingDatasetVersion` | 样本成员、同意截止、合成标记、重建状态 |
| `TrainingRun` | 训练代码版本、数据版本、超参；本阶段不创建真实运行 |
| `EvaluationRun` | 预注册指标；预构造分数与真实模型分开 |
| `ModelVersion` | 工件摘要；无部署权 |
| `MatchingPolicyVersion` | 范围、权重状态、父版本 |
| `DeploymentDecision` | 显式批准；默认 `NOT_APPROVED` |

`OPEN_DECISION`：特征存储的物理形态（PostgreSQL 权威列加上可重建派生）；S3 的第一候选是否从逻辑回归开始；S4 探索预算的产品开关。默认全部保持关闭。

## Gate

正式训练 `NOT_RUN`。`usableAsTrainingData=false`。Semantic Accuracy=`UNRESOLVED`。Product Effectiveness=`NOT_RUN`。Production Release=`NO-GO`。`publishesMatch=false`。`finalRecommendation=false`。
