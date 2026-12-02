# R09 Agent and Workflow Architecture

版本：`r09-agent-workflow-0.1`  
日期：`2026-12-02`  
状态：`DESIGN_FOR_REVIEW`  
相关决定：ADR-R09-007、ADR-R09-008、ADR-R09-013、ADR-R09-014、ADR-R09-015  
领域边界：[R09-DOMAIN-ARCHITECTURE.md](R09-DOMAIN-ARCHITECTURE.md)

R08-B 交接写明：跨引擎传递版本化可信知识，而不是无边界 Agent 聊天。Java 21 与具体编排框架在交接时仍是候选。R09 把编排落在现行 Java 17 单体上：工作流、状态机、有界模型节点。不部署每人一个常驻 LLM，不启用 langgraph4j。

---

## 1. 名称约定

仓库和路线图里的 “User Agent”“Date Agent” 容易被实现成一组互相聊天的进程。R09 固定用法：

| 说法 | 在本架构中的含义 | 不是 |
| --- | --- | --- |
| 逻辑 User Agent | 某个 `userId` 的知识快照、确认历史、以及匹配上下文里生效的 `PolicyVersion` 引用 | 常驻模型进程、线程或 WebSocket 机器人 |
| User / Relationship / Decision / Learning Intelligence | 四台引擎：一组应用服务与作业 | 四个 Agent 类 |
| Message Ditto | Conversation 上下文里的有界工作流，任务键 `ditto.chat` | 拥有发布权的助手 |
| 工具 | 网关任务或确定性查询（地点、日历约束、同意回执） | 模型自行选择并直接写库的函数调用循环 |

不新增 `UserAgent`、`RelationshipAgent`、`MatchingAgent`、`DateAgent`、`LearningAgent` 作为并行运行时。若代码需要类型名，用工作流、状态机和作业：`OnboardingConfirmFlow`、`DiscoveryJob`、`AssessmentJob`、`SolveJob`、`InvitationState`、`DatePlanState`、`LearningProposalFlow`。

证据类：命名约束是 `V5_AUTONOMOUS_DESIGN`。M01 的 `ModelTask` 枚举是仓库事实，它没有 Agent 类型。

---

## 2. 为什么默认不是多 Agent

B04 在冻结开发样本上比较过单模型双向（E1）与独立两方向（E2）。收口候选是 E1 作为默认 LLM 形态，E2 可选：Hy4 上没有稳定优势，成本更高；Claude 开发对照是 E1 32/48、E2 31/48。参照为 `REFERENCE_RULE_OVERLAP`，不是人工金标，Semantic Accuracy 仍是 `UNRESOLVED`。因此“E2 没有胜出”只说明没有理由为了默认路径支付双倍编排，不说明 E1 已经是生产模型（ADR-R09-008）。证据类：`RUN_EXPERIMENT`。

E3 场景与 E4 反例审查在同一开发样本上相对已完成档位的严格增益为 0，且伴随模式脆弱和超预算复算。它们不进入默认工作流。可保留为约会阶段的可选诊断作业，输出不进记忆、不发布匹配。

`api/pom.xml` 里的 langgraph4j 没有 Java 引用。启用它会把未验证的编排框架放进发布路径。ADR-R09-013 拒绝这个默认。

确定性组件拥有最终动作：

- 同意与拉黑
- 知识确认与快照 CAS
- 资格门与证据验证器
- 求解端口与交付回执
- 邀请与约会确认的主体必须是用户

模型节点只产生候选文本或结构化候选。候选带 `modelRunRef`、prompt 版本和输入快照修订。

---

## 3. 逻辑 User Agent 的持久状态

一个用户的“代理状态”是下列行的组合，全部已有所有者：

| 状态 | 所有者 | 更新方式 |
| --- | --- | --- |
| 账号是否可用 | Identity | 认证与限制 |
| 展示资料版本 | User Profile | 用户编辑 |
| 引导进度与原始回答 | Onboarding | 用户提交 |
| 对话与未确认草稿 | Conversation | 工作流追加 |
| Evidence、Claim、Snapshot | User Knowledge | 确认与 CAS |
| 三项用途的回执 | Consent and Privacy | 用户授予或撤回 |
| 生效的匹配策略版本 | Matching | 接受策略提案之后 |
| 个人记忆与未应用提案 | Personal Learning | 只在个人学习授权下 |

没有单独的 Agent 文档库。对话历史不是匹配输入；匹配输入是快照引用。策略不是模型权重；在训练验收之前，策略版本是显式的、可回放的规则与特征选择，权重若来自研究示例则标记为未锁定（B05 的 P1–P4 是 `ILLUSTRATIVE_NOT_LOCKED`，`RUN_EXPERIMENT`）。

事件驱动：用户提交、授权变化、作业完成、对方的邀请响应、反馈到达。不存在每用户常驻循环去“思考下一步”。下一步由工作流在事件进入时决定，没有事件就没有模型调用。

---

## 4. 工作流目录

每条工作流写明触发、模型任务、确定性门、写入聚合、失败行为。模型列为空表示全程无 LLM。

### 4.1 引导确认 `OnboardingConfirmFlow`

| 项 | 内容 |
| --- | --- |
| 触发 | 用户提交一题或完成一段引导 |
| 模型 | 默认定性映射，无 LLM。仅当题目允许自由文本时，可选 `knowledge.extract` 产生候选 |
| 门 | 映射版本可复现；候选保持 `UNCONFIRMED`；`KnowledgeTrust` 拒绝未确认项进入匹配 |
| 写入 | Onboarding 的 `Answer`；User Knowledge 的 `Evidence` 与候选 `Claim` |
| 失败 | 映射失败则该题保持未投影，不发明 Claim。模型失败则只保留原文 Evidence |
| 现状 | 引导 API 已在；本工作流未接。空 V26 不是本工作流已完成 |

自由文本映射的语义质量受 R09-01 约束。工作流可以先上线“结构化题直接成为可确认观察”的路径，同时把语义抽取标成关闭。这不是宣称 B03 已通过。

### 4.2 对话 `DittoConversationFlow`

| 项 | 内容 |
| --- | --- |
| 触发 | 用户发送一条消息 |
| 模型 | `ditto.chat`，有界回合与 token 上限 |
| 门 | 系统提示固定任务：澄清与提案，不发布匹配，不代为确认。输出若含知识变更，必须拆成 `ProposalDraft` |
| 写入 | `Message`、可选 `ProposalDraft` |
| 失败 | 模型不可用时回复固定的“暂时不能继续对话”，不把空响应写成记忆 |
| 现状 | `NEW`。路由键已在枚举中 |

预算来自 `BudgetLedger`（尚未实现，R09-05）。同一对话的累计用量不因作业 id 变化而清零。

### 4.3 确认提案 `ConfirmProposalFlow`

| 项 | 内容 |
| --- | --- |
| 触发 | 用户对一条提案选择确认或拒绝 |
| 模型 | 无 |
| 门 | 请求中的提案摘要等于服务端 `contentDigest`（R09-17）。目标修订是当前修订（R09-16）。主体是该用户 |
| 写入 | `Confirmation`；成功则新的 `KnowledgeSnapshot` 或拒绝记录 |
| 失败 | 摘要不符返回冲突，不部分写入 |

这是用户智能里最重要的状态机，比对话模型更优先。M01 没有这个应用服务。

### 4.4 发现 `DiscoveryJob`

| 项 | 内容 |
| --- | --- |
| 触发 | 周期边界或受控的手动重跑；仅隔离环境可对 V5 测试模式触发 |
| 模型 | 默认无。C2 关闭（OD-03）时不调用 embedding 作为发现主路径 |
| 门 | 重读 `ConsentReceipt`、`Block`、快照修订、账号状态。`UNKNOWN` 与 `REVOKED` 不入池。遗留 `legacy-allow-unknown` 不是 V5 路径 |
| 写入 | Matching 的 `PoolMembership` 与初始 `CandidateSet`；Relationship 尚未写评估 |
| 失败 | Qdrant 不可用只影响可选向量通道。权威过滤失败则整次发现中止，不用陈旧点集顶上 |
| 现状 | `RecallPipeline` 存在但 `WeekRunner` 不调用它。V5 作业是 `NEW`，可以参考召回代码，不能把周任务当成该作业 |

研究候选通道是 C1 结构化与 C3 共同/互补经验，C4 融合权重未锁定（`RUN_EXPERIMENT`）。作业配置要带通道版本，以便重放。

### 4.5 关系评估 `AssessmentJob`

| 项 | 内容 |
| --- | --- |
| 触发 | 候选集中一条边需要评估，且双方快照与政策版本尚无有效评估 |
| 模型 | E0 规则必跑。E1 风格单次调用使用 `relationship.assess`，可选，且生产模型未锁定。不默认再跑 E2/E3/E4 |
| 门 | 资格门与证据验证器独立于模型。硬边界失败则方向为不可能。未知保持未知。输入快照修订必须仍是当前授权下的修订，否则丢弃缓存 |
| 写入 | `RelationshipAssessment` 与两条 `DirectionalJudgement` |
| 失败 | 模型失败时保留 E0 结果与“LLM 未完成”标志。不允许用 E0 分数冒充已完成的模型评估，也不允许因此发布 |
| 现状 | 研究 Python 有合成/开发运行。生产作业 `NEW`。关系画像加工开关在生产为 false |

一次 E1 调用可以同时产出两个方向，条件是提示与记录显式区分 A→B 与 B→A，且不把同一段话复制成两个方向。这是成本设计（`V5_AUTONOMOUS_DESIGN`），不是已测量的生产节省。

### 4.6 求解与交付 `SolveJob`

| 项 | 内容 |
| --- | --- |
| 触发 | 本轮候选与必需评估已冻结为输入快照 |
| 模型 | 无。求解器不是 LLM |
| 门 | 只接受合法边。容量、拉黑、授权、空匹配、超时与是否全池最优都写入 `MatchRun`。非全池最优默认不能发布（R09-07、R09-08）。幂等键重复且正文不同则拒绝（R09-14） |
| 写入 | `MatchDecision`、完整 `CandidateSet` 去留、`DeliveryReceipt`。然后 outbox |
| 失败 | 超时杀死的是隔离计算（ADR-R09-009），API 事务回滚，不留下半份可见匹配 |
| 现状 | 遗留 `WeekRunner` 调用冻结 `MatchingSolver`，那是另一条工作流 `LegacyWeekFlow`，`REUSE_AS_IS`，不扩展 |

`LegacyWeekFlow` 与 `SolveJob` 不共用发布行。前者在 `LEGACY_ONLY` 下继续服务现有周介绍。后者只在未来通过发布验收的模式中对用户可见。当前任何模式的 `allowsProductionV5()` 都是 false。

研究 G2 使用 NetworkX，留在 `decision_b05`。`SolveJob` 调用的是新的求解端口，不 shell 到 Python。

### 4.7 邀请 `InvitationFlow`

| 项 | 内容 |
| --- | --- |
| 触发 | 一份可发布的 `DeliveryReceipt`；之后每次用户响应 |
| 模型 | 无。介绍文案若使用模型，也只装饰已绑定的事实，失败则用模板 |
| 门 | 回执摘要匹配（R09-11）。接受动作的主体类型是用户。系统与模型身份的接受请求直接拒绝 |
| 写入 | `Invitation`、`DirectionalResponse` |
| 失败 | 绑定失败则用户看不到人选 |

状态（`V5_AUTONOMOUS_DESIGN`，合成夹具已覆盖同类拒绝，`RUN_EXPERIMENT`）：

```mermaid
stateDiagram-v2
  [*] --> Offered: receiptBound
  Offered --> PartiallyAccepted: oneUserAccepts
  Offered --> Closed: declineOrExpireOrWithdraw
  PartiallyAccepted --> MutuallyAccepted: theOtherAccepts
  PartiallyAccepted --> Closed: declineOrExpireOrWithdraw
  MutuallyAccepted --> [*]
  Closed --> [*]
```

`PartiallyAccepted` 不是互相接受，不能进入约会确认。两个方向分属两条响应，图把它们收成邀请聚合的对外状态。

### 4.8 约会 `DatePlanFlow`

| 项 | 内容 |
| --- | --- |
| 触发 | 邀请进入 `MutuallyAccepted` |
| 模型 | 可选 `date.suggest`，输出方案候选 |
| 门 | 人确认具体方案摘要。任一字段变化则确认作废。边界 Claim 与拉黑优先于建议。模拟地点查询标记为合成 |
| 写入 | `DatePlan`、`FeasibilityCheck`、`PlanConfirmation` |
| 失败 | 无建议时仍可进入人工填写，不阻塞“已经互相接受”这一事实 |
| 现状 | `NEW` |

### 4.9 反馈进入个人学习 `LearningProposalFlow`

| 项 | 内容 |
| --- | --- |
| 触发 | 新的 `FeedbackEvent`，且该用户的 `PERSONAL_LEARNING` 回执在事件时点有效 |
| 模型 | 可选 `feedback.understand`，只产假设与提案草稿 |
| 门 | 事件绑定主体、方向、决策（R09-23）。授权时点包含回执与 as-of（R09-24）。单次拒绝不能生成稳定人格 Claim。提案指向具体快照修订 |
| 写入 | `EpisodicMemory`、`PreferenceHypothesis`、`KnowledgeProposal` 或 `PolicyProposal`。不写 Claim 行 |
| 失败 | 绑定或授权失败则事件留在反馈上下文，学习状态为拒绝消费，不补造确认 |
| 现状 | 旧 `learning.enabled` 口味链不是本工作流。研究 `learning_b06` 不是本工作流的运行时 |

用户稍后通过 `ConfirmProposalFlow` 或匹配上下文的策略接受动作，提案才生效。

### 4.10 全局沉淀 `DatasetAccrualJob`

| 项 | 内容 |
| --- | --- |
| 触发 | 决策、曝光、响应、约会与反馈的不可变事实已提交 |
| 模型 | 无 |
| 门 | 双方 `GLOBAL_MODEL_TRAINING`。内容摘要齐全（R09-22）。成熟度未到则样本指针存在但 `usableAsTrainingData` 为 false |
| 写入 | `DatasetVersion` 的指针。撤回时新建排除后的版本，不改旧版本字节（R09-21） |
| 失败 | 缺授权则不出现在可用集。禁止用常数填充泄漏检查（R09-25） |
| 现状 | 合成作业在研究分支跑过；生产作业 `NEW`；训练次数保持 0 |

本作业没有箭头去安装在线模型。那是未来的发布工作流，需要 Product Effectiveness 以外的单独训练验收，本架构不定义其自动触发。

---

## 5. 模型节点的统一合同

所有可选 LLM 步骤都调用 `ModelGateway.call(ModelTask, LlmRequest)`，不直接 new 一个供应商客户端。

| 任务键 | 工作流 | 允许的输出 | 禁止的输出 |
| --- | --- | --- | --- |
| `knowledge.extract` | 引导、对话之后的抽取 | 未确认 Claim 候选 | `USER_CONFIRMED`、快照 |
| `ditto.chat` | 对话 | 助手消息、提案草稿 | 匹配、接受、同意 |
| `relationship.assess` | 评估作业 | 方向判断候选 | 资格最终裁决、发布 |
| `date.suggest` | 约会 | 方案候选 | 已确认的计划 |
| `feedback.understand` | 个人学习 | 假设与提案草稿 | 已应用的知识修订 |
| `evidence.review` | 评估或确认前的辅助 | 验证意见 | 替代证据验证器 |

现行 facade 已检查任务允许列表与付费总闸（仓库事实）。下列仍是缺口，因此节点即使被枚举也不能在生产打开：

- 预算账本与跨 run 累计（R09-05）
- prompt/模型版本进入业务行
- 生产供应商（OD-05）
- 语义验收（R09-01）

mock 模式用于 `local` 与 `ci`。mock 输出必须带合成标记，不能进入全局可用训练集。

---

## 6. 作业、事务与并发

```mermaid
sequenceDiagram
  participant User
  participant Api
  participant Job
  participant Gateway
  participant Db
  User->>Api: 命令
  Api->>Db: 受理与幂等键
  Api->>Job: 调度
  Job->>Db: 读快照与回执
  Job->>Gateway: 可选模型调用
  Gateway-->>Job: 候选或失败
  Job->>Db: 门通过后 CAS 与 outbox
  Db-->>User: 仅提交成功后可见
```

规则（ADR-R09-015，`V5_AUTONOMOUS_DESIGN`）：

- 模型调用在持有业务行锁的事务之外。
- outbox 与 CAS 同一事务。事务失败则不向用户显示成功，也不记一条“已发布”事件（R09-12）。
- 求解作业的计算进程可被超时杀掉。杀掉之后由作业状态写成失败，不由进程退出码被调用方改写成成功。
- 同意撤回与作业完成竞赛时，以提交瞬间重读到的回执为准。
- 遗留 `WeekRunner` 的调度器继续只跑遗留链。V5 作业用新的 `Job` 类型，避免一个调度循环里混写两套发布。

基础设施上下文拥有 `Job` 与 `OutboxMessage`。业务成功与否由各工作流的门决定。

---

## 7. 引擎与工作流的对应

| 引擎 | 工作流 | 不包含 |
| --- | --- | --- |
| User Intelligence | `OnboardingConfirmFlow`、`DittoConversationFlow`、`ConfirmProposalFlow` | `SolveJob`、邀请接受 |
| Relationship Intelligence | `AssessmentJob` | 入池的最终资格写入（发现作业属于决策侧的池）、求解 |
| Decision Intelligence | `DiscoveryJob`、`SolveJob`、`InvitationFlow`、`DatePlanFlow`、`LegacyWeekFlow`（遗留，冻结） | 修改关系评估正文、代用户接受 |
| Learning Intelligence | `LearningProposalFlow`、`DatasetAccrualJob` | 直接 CAS 快照、在线改 Blossom |

`LegacyWeekFlow` 放在决策引擎的遗留栏，是为了说明它是分配与发布的旧路径。它不因此获得 V5 候选集或学习提案的写入权。冻结类不因“归属决策引擎”而被修改。

四引擎之间的运行时调用是工作流读取上一阶段的引用，不是 Agent 对话。评估作业不向对话工作流发“请帮我判断”的自由消息。需要澄清时，评估结果里的澄清项变成对话工作流的输入草稿，由用户看到并回答，再走确认流。

---

## 8. 研究运行时的边界

| 研究实现 | 生产对应 | 关系 |
| --- | --- | --- |
| `decision_b05` 漏斗与 NetworkX G2 | `DiscoveryJob` + `SolveJob` 的不变量 | 只迁移不变量与失败用例。不迁移解释器 |
| `decision_b05` 邀请/约会状态机 | `InvitationFlow`、`DatePlanFlow` | 合成状态名可对齐。历史回执不可直接当生产回执 |
| `learning_b06` | 两个学习作业 | 审计里失败的绑定方式在生产门里保持失败 |
| B03 语义调用 | `knowledge.extract` | 实验未过门。默认抽取可以关闭 |
| Match Lab | Evaluation 上下文 | 继续默认关闭，不调度上述对用户可见的工作流 |

Python 3.14.5 是研究记录里的解释器，不是 API 镜像的运行时（ADR-R09-014）。

---

## 9. 安全不变量（工作流层）

1. 没有 `DeliveryReceipt` 的人选不能出现在邀请页。
2. 没有用户主体的接受不能把状态推进到 `PartiallyAccepted`。
3. 未确认知识不能进入 `DiscoveryJob` 的特征。
4. 撤回之后提交的发布事务失败。
5. 影子模式的作业写入影子表，`executable` 与发布状态保持研究/V4 影子契约里的隔离语义；V5 测试模式同样不发布。
6. 付费总闸关闭时，工作流走确定性分支或显式失败，不静默切换到未登记的模型。
7. S01 安全门槛不因工作流重构而降低（`AGENTS.md`）。本文件不改该门槛的定义。

这些是设计中的断言（`V5_AUTONOMOUS_DESIGN`）。其中第 2、4 点在研究夹具中有 fail-closed 记录（`RUN_EXPERIMENT`）。它们还不是生产回归测试。

---

## 10. 实现顺序对工作流的约束

R09 不把旧 M02 当成“先写一个 Agent 把问卷送进模型”。对工作流而言，再基线之后的第一条产品工作流应是 `ConfirmProposalFlow` 加上结构化引导映射：没有模型也要能形成可审计快照。对话、评估和求解依赖快照与授权引用，排在后面。

在 OD-05 关闭前，`ditto.chat`、`relationship.assess`、`date.suggest`、`feedback.understand` 的生产允许列表应保持关闭。枚举里已经列出它们，只说明 facade 认识这些键。`ModelGatewayProperties` 的默认允许列表目前包含这些键（`application.yml` 仓库事实），但付费总闸为 false，且没有消费者。再基线时应把“键存在”和“环境允许调用”分成两层，避免默认字符串被当成产品已批准的任务清单。这一拆分是 `V5_AUTONOMOUS_DESIGN`，本轮不改 yml。

---

## 11. OPEN_DECISION

| ID | 与工作流的关系 |
| --- | --- |
| OD-02 | `SolveJob` 的计算在进程内还是 worker。工作流状态机两种都一样，超时杀死的对象不同 |
| OD-03 | `DiscoveryJob` 是否注册向量通道 |
| OD-04 | `SolveJob` 读取的聚合臂配置。未决前配置不能带“生产最优”标记 |
| OD-05 | 哪些任务键允许离开 mock |
| OD-07 | `LegacyWeekFlow` 与 `SolveJob` 并存的产品周期 |
| OD-10 | 工作流的领域测试何时进入 CI 触发分支。现行 `v4-ci.yml` 不包含 `feature/v5-engineering` |
