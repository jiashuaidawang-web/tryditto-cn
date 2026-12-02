# R09 Learning Platform Design

版本：`r09-learning-platform-design-0.1`  
来源：`V5-LEARNING-FLYWHEEL-RESEARCH-ROADMAP.md`、`V5-MATCHING-LEARNING-DATASET-CONTRACT.md`、`V5-FEEDBACK-EVENT-AND-LABEL-CONTRACT.md`、B06-*。  
正式训练：`0`（设计允许沉淀，不启动训练）。

---

## 1. 双环

```mermaid
flowchart TB
  subgraph P[Personal Learning Flywheel]
    S1[Knowledge Snapshot] --> S2[Personalized Match]
    S2 --> S3[Real Feedback]
    S3 --> S4[Hypothesis / Proposal]
    S4 --> S5[User Confirm]
    S5 --> S1
  end
  subgraph G[Global Learning Data Flywheel]
    T1[Policy / Model Version] --> T2[Pool Match]
    T2 --> T3[Authorized Outcomes]
    T3 --> T4[Dataset Version]
    T4 --> T5[Offline Eval]
    T5 --> T1
  end
```

个人环可更新：本人已确认知识、本人策略权重**提案**。  
不可更新：对方画像、硬边界自动放松。  
全局环仅离线评价通过后晋升 `MatchingPolicyVersion`；**在线不自动改默认策略**。

同意：`MATCH` ≠ `PERSONAL_LEARNING` ≠ `GLOBAL_MODEL_TRAINING`。

---

## 2. Personal Learning

组件：Episodic Memory、Preference Hypothesis、Knowledge Confirmation/Revision、Policy Adaptation、Active Clarification、增量更新计划、Evidence Gate、旧版本保护、确认绑定提案。

不变量：
- 真实身份 + 当前用途授权 + 同事件 ID 异内容拒绝。  
- 特征基于真实双方证据重算。  
- 新知识只影响合法新决策。  
- 一次拒绝 ≠ 永久偏好；硬边界不自动覆盖。  
- registry：`eventId ↔ contentDigest`（R09-22）。

B06-01 审计限制全部工程化进 R09-16…25。

---

## 3. Global Learning & Ditto Matching Model

### 3.1 阶段 S0–S4

| 阶段 | 能力 | R09/R10 |
| --- | --- | --- |
| S0 | 静态策略 | MVP 可运行 |
| S1 | 事件记忆 | MVP 沉淀 |
| S2 | 确认后个人偏好 | MVP |
| S3 | 全局轻量模型 | 数据就绪后；训练另批 |
| S4 | 受控 bandit | 未来；非默认 |

### 3.2 DMM 任务

DMM-01 Directional Acceptance · DMM-02 Mutual Acceptance · DMM-03 Date Conversion · DMM-04 Relationship Continuation · DMM-05 Personalized Candidate Ranker。

候选算法（未排序胜出）：LR / LightGBM / LTR / Multitask；S4 Contextual Bandit。  
未校准分数不得写生产概率。

### 3.3 必记字段族

历史特征、实际决策、候选集合与去留、曝光、双向接受、约会、反馈、成熟度、删失、授权、样本、数据集版本、独立评价、模型注册、未来训练部署。

分层：业务 / 治理 / 训练 / 评价。不把全部历史直接变监督标签。未曝光 → `NOT_EXPOSED`，不作默认负样本。

---

## 4. B06-02 审计必修项 → 工程要求

| ID | 缺陷 | R09 设计要求 | R10 验收 |
| --- | --- | --- | --- |
| A | `researchDatasetEligible` 含 UNKNOWN/NOT_APPLICABLE/NOT_EXPOSED | 可入治理集；**默认训练过滤器排除**；显式 allowlist | 单测 + 构建报告计数 |
| B | `temporal_split` 未校验切分时标签可用性 | split 构建必须 `labelAvailableAt ≤ splitBoundary` | 泄漏套件 |
| C | 缺 `labelAvailableAt` | 标签表强制字段；空则不可训练 | schema + gate |
| D | `frozenPayload` 与外层业务字段未全绑定 | 注册表存 payload digest；外层字段纳管校验 | 篡改拒绝 |
| E | 方向检查未全验用户顺序 | `(subject,counterpart,direction)` 与 A/B 顺序一致 | 属性测试 |
| F | 特征快照摘要未权威重验 | 从 Feature Store 重算 digest 比对 | 重放测试 |
| G | 授权回执摘要自计算 | 回执由 Consent 权威签发；学习侧只校验 | 伪造回执失败 |
| H | 部分 `sourceEventRefs` 仅绑 matchingDecisionId | 强制曝光/邀请/反馈链完整 ref | 合同测试 |
| I | B→A 样本可能统一 `policyVersionA` | 方向绑定 `policyVersionSubject` | 双向夹具 |
| J | 双向任务缺完整双方特征合同 | 联合预测必须双快照 ref | schema |
| K | 重放覆盖有限 | e2e 重放清单扩至关键状态机 | 重放门禁 |
| L | `lineage-audit` 仅留前 500 条 | 全量 lineage 或分片索引；禁止默认可丢 | 计数=应审计数 |

映射建议编号：`R09-26`…`R09-37`（见风险矩阵）。不重开 B06-02 实验、不改冻结数据集。

证据：lineage-audit.json `rows=500` 而 `count=4167`（实查）。

---

## 5. Point-in-Time 与 Feature Store

区分：`occurredAt` / `recordedAt` / `availableAt` / `validFrom` / `validTo` / `decisionAt` / `featureAsOf` / `labelAvailableAt` / `datasetBuildAsOf`。

- 特征与标签分管。  
- 历史特征不被最新知识覆盖。  
- 方向特征独立。  
- 联合预测用完整双方特征。  
- 观察窗口重叠隔离。  
- 训练数据须可信事件源（Committed + digest registry）。

---

## 6. 授权与生命周期

构建 / 导出 / 启动训练 / 部署 各设检查。撤回后阻止新消费；数据集重建、旧集停用、模型影响评估、保留期、删除流程。  
不默认全量私聊作语料；不无限期保留。

---

## 7. 与引擎/BC 接口

Learning 只消费 Committed 事件合同；写回 Knowledge 必须经用户确认应用服务。  
禁止跨引擎直操作 Matching 内部表拼标签。

---

## 8. OPEN_DECISION

OD-L01 GLOBAL 同意是否 MVP 强制采集（建议：采集 UI 必备，训练仍关）。  
OD-L02 保留期默认月数（合规）。  
OD-L03 特征存储物理模型（同 PG 宽表 vs 专用 store）。
