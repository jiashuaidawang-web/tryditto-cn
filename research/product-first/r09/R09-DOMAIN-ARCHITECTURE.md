# R09 Domain Architecture

版本：`r09-domain-architecture-0.1`  
日期：`2026-12-02`  
状态：`DESIGN_FOR_REVIEW`  
证据类见文中标注。现有 Java 包是资产，不是这十五个上下文已经实现的证明。包与类的实查见 [R09-EXISTING-ASSET-AUDIT.md](R09-EXISTING-ASSET-AUDIT.md)。

本文件定义限界上下文、聚合、所有权，以及它们和四台智能引擎的对应。引擎不是上下文的别名。上下文拥有数据与不变量；引擎是跨上下文的能力，只消费已发布的版本化对象。

---

## 1. 设计规则

1. 每个业务事实只有一个写入所有者。其他上下文保存引用和修订号，不复制可被单独修改的第二份真相。
2. 依赖只能朝上游的已发布语言：标识、修订、摘要、回执。禁止上下文之间的命令环。业务闭环靠事件完成：匹配发布事实被学习读到，学习提交提案，知识上下文自己决定是否生效。
3. 未知保持未知。不得把 `UNKNOWN` 写成 0、50 或“中性偏好”（R09-06、R09-19）。`UNVERIFIED_SUGGESTION` 不能进入聚合不变量。
4. 模型输出是候选。`USER_CONFIRMED` 只能由带提案摘要的用户动作写入（R09-17）。
5. 遗留周匹配是匹配上下文里的冻结子域，不是 V5 决策聚合。

存储上的八个权威域（身份与同意、用户知识、关系、匹配决策、互动与约会、个人学习、全局学习、智能基础设施）是物理分组。下面十五个上下文比这更细：身份与同意分开，邀请、约会与反馈分开，评价与运营独立于基础设施。物理表可以同库，所有权不能合并。

---

## 2. 上下文图

实线是“只依赖对方已发布的引用”。没有回路。

```mermaid
flowchart TD
  identity[Identity]
  profile[User Profile]
  onboard[Onboarding]
  conversation[Conversation]
  knowledge[User Knowledge]
  consent[Consent and Privacy]
  relationship[Relationship]
  matching[Matching]
  invitation[Invitation]
  dateplan[Date Planning]
  feedback[Feedback]
  personal[Personal Learning]
  global[Global Learning]
  intel[Intelligence Infrastructure]
  evals[Evaluation and Operations]

  identity --> profile
  identity --> onboard
  identity --> conversation
  identity --> knowledge
  identity --> consent
  onboard --> knowledge
  conversation --> knowledge
  consent --> relationship
  consent --> matching
  consent --> personal
  consent --> global
  knowledge --> relationship
  knowledge --> matching
  knowledge --> dateplan
  profile --> matching
  relationship --> matching
  matching --> invitation
  invitation --> dateplan
  dateplan --> feedback
  feedback --> personal
  feedback --> global
  personal --> knowledge
  personal --> matching
  intel --> conversation
  intel --> relationship
  intel --> matching
  intel --> dateplan
  intel --> personal
  matching --> evals
  relationship --> evals
  knowledge --> evals
  feedback --> evals
```

读图时的所有权方向：箭头从下游指向它读取的上游，或从基础设施指向它服务的上下文（基础设施不拥有那些业务行）。个人学习指向用户知识，表示学习向知识提交提案，知识不依赖学习包。个人学习指向匹配，表示它向匹配的策略收件箱提交提案，匹配不依赖学习包。全局学习没有箭头回到匹配：MVP 不把训练结果写进在线权重。

评价与运营只接收已发布事实的副本，不向匹配发发布命令。

---

## 3. 十五个限界上下文

### 3.1 Identity 身份

| 项 | 内容 |
| --- | --- |
| 职责 | 发行 `userId`，保存认证因子、会话、账号状态与擦除请求的身份锚点 |
| 聚合 | `Account`（根）、`Credential`、`Session`、`ErasureRequest`（身份部分） |
| 已有资产 | `AuthController`、`AccountController`、V1、V24–V25。分类见复用矩阵 |
| 不拥有 | 匹配同意、知识 Claim、资料展示文案、擦除是否已清掉 Qdrant |

不变量：`userId` 稳定。账号关闭后，下游只看到关闭事实，不能继续创建邀请或训练样本。擦除请求由身份发起，派生索引的删除证据由同意与隐私上下文汇总，调用方传入的成功标志不能把请求标成外部已完成。

证据类：壳是仓库事实。擦除完成语义是 `NOT_READY`（审计）。

### 3.2 User Profile 用户资料

| 项 | 内容 |
| --- | --- |
| 职责 | 用户主动编辑的展示资料、照片引用、城市与公开介绍 |
| 聚合 | `Profile`（根，带 `profileVersion`）、`Photo`、`PlacePreference`（展示用） |
| 已有资产 | `ProfileController`、`PhotoController`、`PlaceController`、V2–V3 |
| 不拥有 | 六维可信知识、关系判断、匹配分数 |

不变量：资料版本只描述展示。匹配若读取年龄、城市等硬字段，读的是资料上的具体字段快照，不把整份资料 JSON 当成 KnowledgeSnapshot。照片至少数量等产品规则来自 R01 的可观察交互（`ORIGINAL_PRODUCT_EVIDENCE`，且 R01 声明索引未逐张复核），具体阈值在国内产品是否保留属 OD-06 邻近的产品决定，不在本上下文里写成已冻结原版算法。

### 3.3 Onboarding 引导

| 项 | 内容 |
| --- | --- |
| 职责 | 一次或分步的采集过程、题目版本、原始回答 |
| 聚合 | `OnboardingProgress`（根）、`Answer` |
| 已有资产 | `OnboardingController`、`domain.questionnaire` |
| 不拥有 | Claim 与快照。回答提交后变成知识上下文的 Evidence |

不变量：问卷进度完成不等于知识已确认。确定性映射可以生成待确认 Claim；自由文本只生成 `UNCONFIRMED` 候选。引导过程不调用匹配。

证据类：现有问卷是仓库事实。映射到 Claim 是 `V5_AUTONOMOUS_DESIGN`，B03 实验未过语义门（`RUN_EXPERIMENT`，Semantic Accuracy `UNRESOLVED`）。

### 3.4 Conversation 对话

| 项 | 内容 |
| --- | --- |
| 职责 | Message Ditto：有界对话、澄清问题、提案草稿 |
| 聚合 | `Conversation`（根）、`Message`、`ProposalDraft` |
| 已有资产 | 无产品 Controller。`ModelTask.DITTO_CHAT` 只是路由键 |
| 不拥有 | 用户确认、快照生效、匹配发布 |

不变量：对话可以引用当前快照修订，不能在同一回合里改写快照。模型消息落在 `Message`。若要形成知识，必须产生 `ProposalDraft`，其 `contentDigest` 交给用户知识上下文。对话不读取“本轮匹配是否选中”来编造已发生的关系。

证据类：产品能力 `NEW`（仓库事实）。有界对话是 `V5_AUTONOMOUS_DESIGN`。

### 3.5 User Knowledge 用户知识

| 项 | 内容 |
| --- | --- |
| 职责 | Evidence、Claim、确认、生命周期、按用途的 KnowledgeSnapshot |
| 聚合 | `Evidence`、`Claim`（根，含修订）、`KnowledgeSnapshot`（根，含修订与同意版本）、`Confirmation` |
| 已有资产 | 工程分支 V26 草案三表；`KnowledgeTrust` stub。消费者为空。研究分支同号文件是影子表，不能当成这三张表已在研究库执行 |
| 不拥有 | 谁与谁匹配、训练样本是否可用 |

六维是这个上下文的核心分区：`PERSONA`、`TASTE`、`BOUNDARY`、`INTENT`、`VOICE`、`MEMORY`。外围分区（匹配策略偏好、约会可行性、教练需求、安全）可以存在，但是独立命名空间，不塞进人格维度。M01 的 `KnowledgeDimension` 已列出一批名字，落地时以本列表为准；多出来的枚举值在没有消费者之前不构成已验收模型。证据类：六维划分是 `V5_AUTONOMOUS_DESIGN`（路线图与 B03）。V26 检查约束是仓库事实。

不变量：

- `trustedForMatching` 仅当确认状态为 `USER_CONFIRMED` 且认识状态为 `OBSERVED` 或 `INFERRED`。`UNKNOWN` 与 `CONFLICTED` 不可当作支持证据。
- 快照绑定 `consent_version` 与 `content_digest`（R09-02）。用途不同则快照不同，至少区分匹配用途。
- 旧修订不能覆盖新修订（R09-16）。
- 确认动作绑定提案摘要（R09-17）。模型角色不能把确认状态写成已确认。
- 撤回的 Evidence 使依赖它且未重新确认的 Claim 离开 `ACTIVE`。

个人学习的提案是本上下文的输入 DTO，不是学习包的内部类被知识域引用。

### 3.6 Consent and Privacy 同意与隐私

| 项 | 内容 |
| --- | --- |
| 职责 | 分用途授权、拉黑、举报所需的限制标志、派生数据删除的汇总结论 |
| 聚合 | `PurposeGrant`（根：主体、用途、版本、状态）、`Block`、`Restriction`、`ErasureProgress` |
| 已有资产 | 匹配同意 API 与 H5；`BlockController`；擦除任务表 `NOT_READY` |
| 不拥有 | 知识正文、匹配边、训练文件本身 |

用途至少三分：`MATCH`、`PERSONAL_LEARNING`、`GLOBAL_MODEL_TRAINING`。现有产品只实现了匹配同意的授予/撤回。另外两项是 `NEW`。证据类：三分来自 B06 合同与收口（`V5_AUTONOMOUS_DESIGN` + 合成 `RUN_EXPERIMENT`）。

不变量：

- 状态是 `UNKNOWN`、`GRANTED`、`REVOKED`。空记录保持 `UNKNOWN`，不自动写成 `GRANTED`。`REVOKED` 在任何遗留逃生口下都拒绝进入匹配池。这与现行 `application.yml` 注释一致（仓库事实）。
- 授权是逐用户逐用途，不是一个聚合布尔值（R09-15）。双方数据进入全局训练需要双方各自的 `GLOBAL_MODEL_TRAINING` 回执。
- 匹配、关系、学习只消费带版本号的 `ConsentReceipt`。缓存不得延长已撤回的授权（R09-24）。
- 拉黑是硬边界。任何效用分数不能把它加回来。

### 3.7 Relationship 关系

| 项 | 内容 |
| --- | --- |
| 职责 | 在已合格的有向对上记录关系证据：支持、冲突、未知、不适用、共同机会、澄清项 |
| 聚合 | `RelationshipAssessment`（根，按无序对 + 双方快照修订 + 政策版本）、`DirectionalJudgement`（A→B 与 B→A 各一）、`EvidenceLink` |
| 已有资产 | V14–V17 关系画像与诊断 Controller，生产加工关闭，`NOT_READY`。B04 研究是 `RESEARCH_ONLY` |
| 不拥有 | 入池资格的最终裁决（那是匹配在读同意与硬边界之后做的）、全局分配、邀请 |

五类关系信息：相似性、互补性、偏好满足、兼容性、共同可能。它们不是人格诊断、吸引力预测或“对方会答应”。证据类：`V5_AUTONOMOUS_DESIGN`。C1+C3 默认、C2 可选、E0 必经、E1 为 LLM 候选、E2/E3/E4 可选，来自 B04-CLOSE（`RUN_EXPERIMENT`，`finalRecommendation=false`）。

不变量：

- A→B 与 B→A 独立存储。共享兴趣不等于互相喜欢；差异不等于冲突。
- 资格门、证据验证器、推荐发布者三者不是同一个判断（B04-CLOSE）。
- 评估不读取本轮求解是否选中该边。选中是匹配的发布事实，若将来影响澄清，只能作为新的 Evidence 进入下一修订，不能改写已经发出的评估。
- 硬边界冲突使方向判断为不可能，而不是低分。

### 3.8 Matching 匹配

| 项 | 内容 |
| --- | --- |
| 职责 | 活跃池、硬过滤、候选集、方向效用的消费、全局分配、交付回执、空匹配 |
| 聚合 | `PoolMembership`、`CandidateSet`（根：完整去留）、`MatchRun`、`MatchDecision`、`DeliveryReceipt`、`PolicyVersion`（匹配运行时使用的策略版本） |
| 冻结子域 | `WeekRunner`、`MatchingSolver`、`Scorer`、`BlossomMatcher` 与周表。只服务 `LEGACY_ONLY`。V5 聚合不写入这些类 |
| 不拥有 | 关系五维正文、邀请接受、反馈标签、在线训练 |

不变量：

- 候选集持久化被选与未被选的边及原因（R09-10）。只存赢家不足以学习。
- 交付回执在用户可见之前绑定预期决策摘要（R09-11）。历史研究回执若只有 ID、没有内容摘要，fail-closed。
- 空匹配是合法的 `MatchDecision`，不是异常。
- 求解输出若标记为非全池最优，决策上必须带着该标记。生产发布默认不接受未验收的截断结果（R09-07、R09-08）。
- 多用途图的容量在同一次 `MatchRun` 内约束（R09-09）。遗留周匹配的“每人一条”不自动等于 V5 的全部容量规则。
- 效用未知保持未知，不参与被当成 0 的求和（R09-06）。
- `PolicyVersion` 只由匹配上下文在校验提案修订后生效。个人学习不能直接更新这个聚合。

方向效用与个人策略的计算步骤属于决策智能引擎，写入位置在本上下文的 `CandidateSet` 与 `PolicyVersion`。引擎不另建一套平行的“决策库”。

### 3.9 Invitation 邀请

| 项 | 内容 |
| --- | --- |
| 职责 | 把一份交付变成双方各自的邀请与接受 |
| 聚合 | `Invitation`（根，绑定 `DeliveryReceipt`）、`DirectionalResponse` |
| 已有资产 | 无 V5 API。R01 截图索引含“邀请”（`ORIGINAL_PRODUCT_EVIDENCE` 的索引级线索，文件未逐张复核）。B05-03 合成状态机是 `RUN_EXPERIMENT` |
| 不拥有 | 重新求解、对方的接受、约会时间与地点的确认 |

不变量：

- 两个方向的接受互相独立。单方接受不是互相接受。
- `AI_MODEL` 与 `SYSTEM` 不能作为接受动作的主体。研究夹具已把这一点做成 fail-closed（`RUN_EXPERIMENT`），生产保持同一不变量（`V5_AUTONOMOUS_DESIGN`）。
- 邀请过期、撤回、无回复是终态或显式等待态，不默认成拒绝人格。
- 匹配决策、邀请、接受、曝光是不同事实。

### 3.10 Date Planning 约会计划

| 项 | 内容 |
| --- | --- |
| 职责 | 在互相接受之后提出可执行的见面方案，并取得双方对方案的确认 |
| 聚合 | `DatePlan`（根）、`FeasibilityCheck`、`PlanConfirmation` |
| 已有资产 | `date.suggest` 路由键；`Place` 主数据可被读取。无计划状态机产品 |
| 不拥有 | 邀请是否成立、见面是否真实发生、反馈评分 |

不变量：方案变化（时间、地点、预算、形式）使既有 `PlanConfirmation` 失效，需要重新确认。可行性检查可以引用资料与知识快照中的边界，不能用模型散文覆盖 `BOUNDARY` 里已确认的限制。工具或地点查询若来自模拟，结果标记为合成，不能写成已核验。证据类：`V5_AUTONOMOUS_DESIGN`；B05-03 有合成约会对象（`RUN_EXPERIMENT`）。

### 3.11 Feedback 反馈

| 项 | 内容 |
| --- | --- |
| 职责 | 保存某个人对某次互动的原始反馈事件 |
| 聚合 | `FeedbackEvent`（根：主体、对象、方向、关联的决策/邀请/计划引用、发生时间、原文摘要） |
| 已有资产 | V10、V18–V21 旧学习链，必须隔离。V5 事件合同是 `NEW` |
| 不拥有 | 如何修改 Claim、如何修改全局模型 |

不变量：

- 一人一条事件。不能把一方的话写入另一方的画像。
- 事件绑定主体、方向和决策（R09-23）。缺绑定则个人学习拒绝消费。
- 原始事件一旦被引用，正文摘要不可变。更正是新事件。
- 未发生的见面、无回复、取消，是不同的事件类型，不自动生成负向人格 Claim。

证据类：旧表是仓库事实。新合同来自研究反馈合同（`V5_AUTONOMOUS_DESIGN`）及 B06 合成（`RUN_EXPERIMENT`）。

### 3.12 Personal Learning 个人学习

| 项 | 内容 |
| --- | --- |
| 职责 | 在个人授权下，把反馈变成记忆、偏好假设、知识更新提案和策略提案 |
| 聚合 | `LearningCase`（根）、`EpisodicMemory`、`PreferenceHypothesis`、`KnowledgeProposal`、`PolicyProposal` |
| 已有资产 | 无产品实现。`learning_b06` 为 `RESEARCH_ONLY`。B06-01 审计项（注册表仅 ID、事件绑定、授权时点、过期确认）在 R09-22…24 仍未验收 |
| 不拥有 | Claim 行、`PolicyVersion` 行、全局训练集 |

不变量：

- 没有有效的 `PERSONAL_LEARNING` 回执就不生成可应用提案。
- 提案带目标快照修订。知识上下文拒绝过期修订（R09-16）。
- 单次拒绝不能泛化成稳定人格。假设保持假设，直到用户确认。
- 模拟轨迹可以进入研究夹具，不能进入本聚合的生产行。
- 策略提案的生效权在匹配上下文。

业务环是：反馈事实 → 提案 → 用户确认 → 知识或策略的新版本 → 下一轮匹配读取新版本。依赖图没有环，因为知识与匹配不回调学习模块。

### 3.13 Global Learning 全局学习

| 项 | 内容 |
| --- | --- |
| 职责 | 在双方授权下沉淀可重建的训练样本、数据集版本、成熟度与切分；离线评价的输入 |
| 聚合 | `TrainingEligibility`、`DatasetVersion`（根）、`SamplePointer`（指向冻结内容摘要，不复制第二份可改正文） |
| 已有资产 | 无生产表。B06-02 合成 160 用户 / 720 决策，`usableAsTrainingData=false`，正式训练 0（`RUN_EXPERIMENT`） |
| 不拥有 | 在线匹配权重、个人 Claim、未授权事件 |

不变量：

- `GLOBAL_MODEL_TRAINING` 与 `MATCH`、`PERSONAL_LEARNING` 分开。缺任一方授权则样本不可用。
- 样本绑定事件 ID 与内容摘要（R09-22）。只有 ID 的注册表不够。
- 撤回后数据集必须能重建排除该主体的版本（R09-21）。未完成前不训练。
- 标签成熟度、时间切分、用户切分、对切分是数据集的属性。未成熟标签不得标成已观察结果。
- 选择偏差指标必须来自实测，禁止把 `futureInformationLeak` 一类检查常量写成 0（R09-25）。

全局环的产品形态是“沉淀与评价”，不是“在线改策略”。策略版本若要变更，走单独的发布验收，再由匹配上下文安装新的 `PolicyVersion`。该安装不是本上下文的写入权。

### 3.14 Intelligence Infrastructure 智能基础设施

| 项 | 内容 |
| --- | --- |
| 职责 | 模型网关、prompt/模型注册、预算账本、作业、outbox、幂等键 |
| 聚合 | `ModelRoute`、`BudgetLedger`、`ModelRun`、`Job`、`OutboxMessage` |
| 已有资产 | `LlmGateway`、`ModelGateway` facade、付费开关。无预算账本（R09-05 `NOT_READY`） |
| 不拥有 | 任何业务聚合的生效 |

不变量：基础设施按上下文登记的任务类型执行，不决定业务成功。`ModelRun` 记录版本与用量。作业失败保持失败，不把下游事件标记为已提交（R09-12）。outbox 与业务事务同库提交（ADR-R09-015）。

本上下文被多个业务上下文调用。为避免环，业务包不依赖基础设施的具体 HTTP 客户端；领域只依赖端口。应用模块负责把端口接到 `ModelGateway`。领域模块之间仍然遵守第 2 节的箭头。

### 3.15 Evaluation and Operations 评价与运营

| 项 | 内容 |
| --- | --- |
| 职责 | 预注册评价、影子对照、审计查询、成本与安全告警、Match Lab 的隔离用例 |
| 聚合 | `EvaluationRun`、`ShadowComparison`、`AuditView`（读模型） |
| 已有资产 | Match Lab 默认关闭；研究分支影子 V26；`docs/v4` 里程碑。全部 `RESEARCH_ONLY` |
| 不拥有 | 生产发布开关。它不能把 `publishesMatch` 设为 true |

不变量：评价库使用隔离数据。影子行没有生产发布状态。Product Effectiveness 在受控真实用户方案被批准并执行之前保持 `NOT_RUN`。运营可以暂停付费开关和发现作业，暂停通过基础设施的闸门完成，不通过改写匹配决策历史完成。

---

## 4. 已发布语言（跨上下文唯一携带物）

| 对象 | 所有者 | 携带 |
| --- | --- | --- |
| `UserId` | Identity | 稳定标识与账号状态 |
| `ProfileVersionRef` | User Profile | 版本与硬字段摘要 |
| `EvidenceRef` / `ClaimRef` / `KnowledgeSnapshotRef` | User Knowledge | 标识、修订、用途、摘要、同意版本 |
| `ConsentReceipt` | Consent and Privacy | 用途、版本、状态、截止时点 |
| `AssessmentRef` | Relationship | 双方快照修订、政策版本、方向结论摘要 |
| `CandidateSetRef` / `DeliveryReceipt` | Matching | 运行标识、决策摘要、是否全池最优、空匹配标志 |
| `InvitationRef` | Invitation | 回执绑定、双方响应状态 |
| `DatePlanRef` | Date Planning | 方案摘要与确认修订 |
| `FeedbackEventRef` | Feedback | 主体、方向、决策绑定、正文摘要 |
| `KnowledgeProposalRef` / `PolicyProposalRef` | Personal Learning | 目标修订、提案摘要、授权回执 |
| `DatasetVersionRef` | Global Learning | 版本、是否允许训练、重建摘要 |
| `ModelRunRef` | Intelligence Infrastructure | 任务、prompt/模型版本、预算账本条目 |

下游持久化这些引用。下游不持久化一份可独立改写的对方聚合副本。需要展示文本时，按引用读取或保存当时的不可变摘要，摘要变更只能来自新修订。

---

## 5. 四台引擎如何使用上下文

引擎是能力，不是第五套聚合，也不替换上下文名字。

| 引擎 | 读取 | 写入（仅经该列上下文自己的应用服务） | 明确不替代 |
| --- | --- | --- | --- |
| User Intelligence 用户智能 | Onboarding 的回答、Conversation 的草稿、Consent 的用途回执 | User Knowledge 的 Evidence / Claim / Snapshot | 不替代 Identity，不授予同意，不发布匹配 |
| Relationship Intelligence 关系智能 | KnowledgeSnapshotRef、ConsentReceipt、Profile 的硬字段 | Relationship 的 Assessment | 不替代 Matching 的入池与分配，不把评估写成邀请 |
| Decision Intelligence 决策智能 | AssessmentRef、PolicyVersion、ConsentReceipt、Block | Matching 的 CandidateSet / MatchRun / DeliveryReceipt；之后 Invitation 与 Date Planning 只消费回执 | 不替代 Relationship 的五维证据，不把求解器输出当成用户接受 |
| Learning Intelligence 学习智能 | FeedbackEventRef、ConsentReceipt、已发布的决策与快照事实 | Personal Learning 的提案；Global Learning 的数据集指针 | 不替代 User Knowledge 的生效，不在线改 Matching 的冻结求解器，不把合成样本标成可训练 |

协作顺序与研究交接一致，证据类 `V5_AUTONOMOUS_DESIGN`：

User Intelligence 产出快照 → Relationship Intelligence 产出评估 → Decision Intelligence 产出分配与交付 → Learning Intelligence 产出提案或数据版本 → 用户确认后的新快照再次进入 User Intelligence 的存储。

跨引擎传递上表中的引用。不传递无边界的对话记录当匹配输入，不让一个引擎直接 `UPDATE` 另一个引擎所属的表。

```mermaid
flowchart LR
  u[User Intelligence]
  r[Relationship Intelligence]
  d[Decision Intelligence]
  l[Learning Intelligence]
  u -->|KnowledgeSnapshotRef| r
  r -->|AssessmentRef| d
  d -->|DeliveryReceipt 与后续反馈事实| l
  l -->|ProposalRef 经用户确认| u
```

这张图是能力流。它不增加第 2 节上下文图之外的写入权。学习回到用户智能，落地时仍是个人学习提案进入用户知识上下文。

---

## 6. 包依赖（目标，不是现状）

现状里 `knowledge` 只有 stub，`feedback` 与 `relationship` 是旧实现。目标依赖：

- `domain.knowledge` 不依赖 `domain.learning`、`domain.matching`、`domain.relationship`
- `domain.relationship` 不依赖 `domain.matching`
- `domain.matching` 不依赖 `domain.learning`；它接受的策略提案使用 published language 类型，类型放在 `domain.common` 或专门的 `domain.contracts`，由两边共同依赖
- `domain.invitation` 不依赖求解器类
- `domain.learning` 不依赖 `WeekRunner` 或 `BlossomMatcher`
- 冻结四类保持在现有包，只有遗留应用服务可以调用

M01 没有这些包的消费者。新建包是 R10 再基线之后的事，本文件不要求现在改 `api/`。

---

## 7. 与研究缺口的对应

| 缺口 | 由哪个上下文的不变量承接 |
| --- | --- |
| R09-01 语义金标 / Holdout | User Knowledge 的生效门；Evaluation 记录未过 |
| R09-02 证据与授权绑定 | KnowledgeSnapshot + ConsentReceipt |
| R09-03 多作用域特征 | Relationship 与 Matching 按快照用途取特征，不共用一个扁平加分 |
| R09-06 / R09-19 未知赋值 | Matching 的效用字段允许未知 |
| R09-07…10 求解与候选历史 | Matching |
| R09-11…14 回执、事务、幂等 | Matching、Invitation、Intelligence Infrastructure |
| R09-15…18、R09-22…24 | Consent、User Knowledge、Personal Learning |
| R09-21 撤回删除 | Consent 的擦除进度 + Global Learning 的数据集重建 |
| R09-25 禁止假安全常量 | Evaluation |

这些对应是设计分配（`V5_AUTONOMOUS_DESIGN`）。分配本身不是验收。Production Release 在关键项未验收前保持 `NO-GO`。

---

## 8. 现状对照

| 上下文 | 今天有什么 | 今天没有什么 |
| --- | --- | --- |
| Identity、User Profile、Onboarding | Controller 与表 | 与知识快照的强制绑定 |
| Conversation、Invitation、Date Planning | 无 V5 产品 API | 聚合与状态机 |
| User Knowledge | 工程分支空表 + 信任函数 | 消费者、确认 API、CAS 应用服务 |
| Consent and Privacy | 匹配同意与拉黑 | 三分用途、擦除执行器 |
| Relationship | 关闭的画像加工；研究 Python | 生产评估聚合 |
| Matching | 冻结遗留周匹配；Match Lab 默认关 | V5 CandidateSet 与新求解端口 |
| Feedback | 旧学习表 | V5 事件合同的产品写入 |
| Personal / Global Learning | 研究模块 | 生产聚合；训练保持 0 |
| Intelligence Infrastructure | Gateway facade | 预算账本与 outbox 业务接线 |
| Evaluation and Operations | V4 文档与 Match Lab | 产品效果运行 |
