# R09 Domain Architecture

版本：`r09-domain-architecture-0.1`  
类型：业务边界（Bounded Context）；**不等于**四大智能引擎，但必须映射。

```mermaid
flowchart TB
  ID[Identity] --> UP[User Profile]
  ID --> CP[Consent and Privacy]
  UP --> OB[Onboarding]
  OB --> UK[User Knowledge]
  CV[Conversation] --> UK
  UK --> REL[Relationship]
  CP --> MAT[Matching]
  REL --> MAT
  MAT --> INV[Invitation]
  INV --> DP[Date Planning]
  DP --> FB[Feedback]
  FB --> PL[Personal Learning]
  FB --> GL[Global Learning]
  PL --> UK
  II[Intelligence Infrastructure] --- UK
  II --- REL
  II --- MAT
  II --- PL
  EO[Evaluation and Operations] --- MAT
  EO --- GL
  EO --- II
```

禁止循环依赖：Learning → Knowledge 仅经 **确认应用服务** 写入口；Knowledge 不依赖 Matching 内部表。

---

## 1. 上下文一览

| BC | 聚合根（核心） | 数据所有权 | 依赖 |
| --- | --- | --- | --- |
| Identity | Account/User | user 身份、资格、会话 | — |
| User Profile | Profile | 展示资料、照片元数据 | Identity |
| Onboarding | OnboardingSession | 问卷进度与原始答案 | Identity, Profile |
| Conversation | DittoThread | Message Ditto 消息 | Identity, UK(读) |
| User Knowledge | KnowledgeSnapshot / Claim | Evidence/Claim/Snapshot | Identity, Consent(读) |
| Consent & Privacy | ConsentGrant | 分用途授权、撤回、擦除任务 | Identity |
| Relationship | RelationshipAssessment | 五维证据、特征快照 | UK, Consent |
| Matching | MatchingRun / MatchingDecision | 漏斗、效用、全局解 | Rel, Consent, Identity |
| Invitation | Invitation | 邀请状态 | Matching |
| Date Planning | DatePlan | 方案与确认 | Invitation |
| Feedback | FeedbackEvent | 真实反馈 | Date/Invitation |
| Personal Learning | PreferenceHypothesis | 记忆、假设、提案 | Feedback, UK |
| Global Learning | TrainingDatasetVersion | 样本、切分、模型注册 | Feedback, Matching（只读合同） |
| Intelligence Infrastructure | ModelRun / PromptRelease | 路由、预算、工具 | 被多 BC 调用 |
| Evaluation & Operations | EvalRun / OpsCase | 门禁、举报、审计 | 只读多 BC |

---

## 2. 与四大引擎映射

| 引擎 | 主要 BC | 不替代的业务点 |
| --- | --- | --- |
| User Intelligence | Onboarding, Conversation, User Knowledge | 身份/资料仍属 Identity/Profile |
| Relationship Intelligence | Relationship | 资格硬过滤部分在 Matching L1 + Consent |
| Decision Intelligence | Matching, Invitation, Date Planning | 不等于运营评价 |
| Learning Intelligence | Personal Learning, Global Learning, Feedback | Feedback 事件权威可先属 Interaction |

Intelligence Infrastructure 与 Evaluation 为横切，不并入单一引擎。

---

## 3. 关键聚合与不变量（摘录）

### User Knowledge
- 未确认 Claim ≠ 匹配依据。  
- Snapshot 不可变；更新 = 新 revision + CAS。  
- UNKNOWN / 未表达 / 不适用 / 拒绝 / 无偏好 分枚举，禁止上抬。

### Consent & Privacy
- `MATCH` / `PERSONAL_LEARNING` / `GLOBAL_MODEL_TRAINING` 分键。  
- 撤回立即阻止**新**消费；历史审计保留策略另定。  
- 双方数据用于训练需双方授权独立校验。

### Relationship
- A→B 与 B→A 证据独立。  
- 多作用域特征不后写覆盖。  
- 特征基于双方知识 **重算**，禁统一加分捷径。

### Matching
- 仅合法候选边入解。  
- 允许空匹配。  
- 完整 CandidateSet/Decision 历史可学习。  
- 发布前重验资格与授权。

### Invitation / Date
- 模型/系统不可代用户 ACCEPT。  
- 方案变更 → 重确认。  
- 容量预留与释放在事务内。

### Personal Learning
- 提案绑定 digest；用户确认后才写 Knowledge。  
- 同事件 ID 异内容 → 拒绝。  
- 单次拒绝不扩成永久偏好；硬边界不自动覆盖。

### Global Learning
- `researchDatasetEligible` ≠ `usableAsTrainingData`。  
- 特征/标签分管；`labelAvailableAt` 强制。  
- 数据集版本不可覆盖。

---

## 4. 应用服务 vs 领域服务

| 类型 | 例子 |
| --- | --- |
| 应用服务 | `ConfirmClaimAppService`, `RunMatchingCycleAppService`, `AcceptInvitationAppService` |
| 领域服务 | `EligibilityGate`, `EvidenceValidator`, `BidirectionalUtilityCalculator`, `GlobalMatchingOptimizer`, `LearningEvidenceGate`, `TrainingEvidenceGate` |
| 领域事件 | `KnowledgeSnapshotCommitted`, `MatchingDecisionCommitted`, `InvitationAccepted`, `FeedbackCommitted`, `ConsentRevoked` |

事务边界：单聚合默认；跨聚合用 Outbox 最终一致，**用户可见关键态以权威表 CAS 为准**。

---

## 5. 跨模块接口（合同对象，非表穿透）

- Knowledge → Relationship：`KnowledgeSnapshotRef{userId, revision, digest, consentVersion}`  
- Relationship → Matching：`RelationshipFeatureSnapshotRef` + 方向证据状态  
- Matching → Invitation：`MatchDeliveryReceipt`（强制 expected bind）  
- Feedback → Learning：`CommittedFeedbackRef{eventId, contentDigest, ...}`  
- Learning → Knowledge：`KnowledgeUpdateProposal` + 用户确认令牌  

禁止：Matching 直接 UPDATE `v5_claim`；Learning 直接写对方 Persona。

---

## 6. 模块包建议（Java）

在单体中按包落地（可与现 `cn.aiditto.*` 演进对齐）：

`identity`, `profile`, `onboarding`, `conversation`, `knowledge`, `consent`, `relationship`, `decision`, `invitation`, `dating`, `feedback`, `learning.personal`, `learning.global`, `gateway`, `eval`, `ops`

现有 `match` 包保留 LEGACY；V5 decision 新包，避免循环。

---

## 7. OPEN_DECISION

| ID | 项 |
| --- | --- |
| OD-D01 | Feedback 权威归属 Interaction BC vs 独立 BC 命名 |
| OD-D02 | Conversation 消息是否物理分表/归档策略 |
| OD-D03 | LEGACY week 域与 V5 Matching 共存期的反腐层位置 |
