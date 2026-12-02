# R09 Master Blueprint — Ditto V5 统一生产架构总览

版本：`r09-master-blueprint-0.1`  
日期：`2026-12-02`  
作者角色：Cursor（技术负责人 / 架构）  
状态：**`ARCHITECTURE_V1.0_LOCKED`**  
研究基线 commit：`71f0c3dbd7594b7de6a06882655c6a66bb9d7030`  
深化包冻结点：`b4382b00d3129aac865fbf898ff048e2fd58e9a8`  
R09-FINAL：`f9fff8b4f88df9492df4fa8b373aa95ce2e613b2`  
工程基线：`feature/v5-engineering` @ `5e2f0e23a01995908a1ee68d0f6decdfde72410b`  
R08-B：`CLOSED_WITH_LIMITATIONS`  
正式总纲：[R09-PRODUCTION-ARCHITECTURE-V1.0.md](R09-PRODUCTION-ARCHITECTURE-V1.0.md) · 决议：[R09-ARCHITECTURE-REVIEW-DECISION.md](R09-ARCHITECTURE-REVIEW-DECISION.md) · 清单：[R09-V1.0-BASELINE-MANIFEST.md](R09-V1.0-BASELINE-MANIFEST.md) · 批准：[R09-V1.0-OWNER-APPROVAL.md](R09-V1.0-OWNER-APPROVAL.md)

门禁（本轮不变）：

| Gate | Status |
| --- | --- |
| Semantic Accuracy | `UNRESOLVED` |
| Product Effectiveness | `NOT_RUN` |
| Production Release | `NO-GO` |
| `publishesMatch` | `false` |
| `finalRecommendation` | `false` |

---

## 0. 一句话

Ditto V5 要做的不是聊天机器人或相似度推荐，而是：**持续理解用户 → 发现双向关系价值 → 在约束下做全局匹配 → 促成真实互动 → 用授权反馈学习** 的关系智能闭环；专属匹配模型的数据飞轮从第一天沉淀，训练后置。

证据类：`V5_AUTONOMOUS_DESIGN`（战略来自负责人确认的学习飞轮档案）；机制细节大量仍为 `RUN_EXPERIMENT`（合成）或 `UNVERIFIED_SUGGESTION`。

---

## 1. Ditto 是什么 / 不是什么

| 是 | 不是 |
| --- | --- |
| AI Relationship Intelligence Engine | 纯 LLM 多 Agent 闲聊 |
| 双向关系效用 + 多阶段漏斗 + 全局分配 | 单向「你喜欢什么样的人」检索 |
| 用户确认后的可信知识驱动匹配 | 未验证模型散文直接入匹配 |
| 真实反馈驱动个人/全局学习 | 合成结果冒充真实关系质量 |
| 成本可控的混合智能 | 全池两两 LLM 对话 |

原版 Onboarding / 周期文化 / 邀请等可观察事实见 `R01-original-product-evidence.md`（`ORIGINAL_PRODUCT_EVIDENCE`）。原版内部算法未证实，禁止写成「已证实 TryDitto 内部算法」。

---

## 2. 用户怎么用（主旅程）

```mermaid
flowchart TD
  A[注册/身份/资格] --> B[Onboarding]
  B --> C[知识确认]
  C --> D[匹配用途授权]
  D --> E[进入周期池]
  E --> F[多路发现 L0-L3]
  F --> G[双向关系推理 L4]
  G --> H[方向效用+个人策略]
  H --> I[全局匹配 L5]
  I --> J{有合法匹配?}
  J -->|否| K[空匹配/等待说明]
  J -->|是| L[匹配交付 L6]
  L --> M[邀请]
  M --> N[双方独立接受]
  N --> O[约会建议与重确认]
  O --> P[真实互动]
  P --> Q[分别反馈]
  Q --> R[个人学习提案+确认]
  R --> S[全局训练数据沉淀]
  S --> E
```

异常路径必须产品化：无匹配、单侧拒绝、无回复、取消、撤回、知识纠正、账号限制、授权过期、删除请求。详见 [R09-PRODUCT-ARCHITECTURE.md](R09-PRODUCT-ARCHITECTURE.md)。

---

## 3. 三战略与完整闭环

1. **V5 核心智能闭环**  
2. **多阶段匹配漏斗**  
3. **专属匹配模型数据飞轮**

闭环（研究基线，`V5_AUTONOMOUS_DESIGN`）：

`Onboarding → Message Ditto → 可信知识 → 候选发现 → 双向推理 → 双向效用 → 全局匹配 → 邀请 → 双方确认 → 约会 → 真实互动 → 反馈 → 个人/全局学习 → 下一轮`

---

## 4. 四大智能引擎如何协作

```mermaid
flowchart LR
  U[User Intelligence<br/>可信知识快照] --> R[Relationship Intelligence<br/>发现+五维证据]
  R --> D[Decision Intelligence<br/>效用+全局分配+交付]
  D --> L[Learning Intelligence<br/>个人环+全局数据]
  L -->|确认后的新快照/策略提案| U
```

| 引擎 | 生产职责摘要 | 研究收口 |
| --- | --- | --- |
| User | Evidence→Claim→Verification→Confirm→Snapshot；六维 Persona/Taste/Boundary/Intent/Voice/Memory | B03 PARTIAL；语义门 UNRESOLVED |
| Relationship | L0–L4；C1+C3 默认；E0 必经；E1 默认 LLM 候选；E2/E3/E4 可选 | B04 CLOSED_WITH_LIMITATIONS |
| Decision | 个人策略、方向/双向效用、全局优化、空匹配、邀请/约会状态机 | B05 合成机制跑通；万用户全图未验证 |
| Learning | 个人确认学习 + 全局训练数据治理；前期不训练 | B06 合成机制；usableAsTrainingData=false |

跨引擎只传**版本化可信知识与合同对象**，禁止直操作对方 DB 内部结构。业务领域边界见 [R09-DOMAIN-ARCHITECTURE.md](R09-DOMAIN-ARCHITECTURE.md)；引擎细节见匹配/学习设计文档。

User Agent = **持久化知识状态 + 服务策略**，非常驻 LLM 进程。

---

## 5. 匹配算法（生产设计立场）

### 5.1 漏斗 L0–L6

| 层 | 名称 | LLM |
| --- | --- | --- |
| L0 | 活跃池 | 否 |
| L1 | 资格/授权/边界硬过滤 | 否 |
| L2 | 多路发现（C1/C3，C2 可选） | Embedding 按需 |
| L3 | 低成本排序 | 否 |
| L4 | 精细双向推理（E0+E1…） | 部分 |
| L5 | 全局优化 | 否 |
| L6 | 交付 | 按需 |

候选配额 Base/Compact/Wide = **研究配置**，生产用动态预算；不默认扩搜换覆盖，不降硬边界。合同：`V5-MATCHING-FUNNEL-CONTRACT.md`（`RESEARCH_CONTRACT`）。

### 5.2 决策侧关键未锁定项

| 项 | 状态 | 禁止说法 |
| --- | --- | --- |
| P1–P4 个人策略权重 | `ILLUSTRATIVE_NOT_LOCKED` / `RUN_EXPERIMENT` 合成 | 「生产最佳策略」 |
| HARMONIC 聚合 | 研究暂定候选（设计偏好） | 「已验证最优」 |
| 方向≥40 / 对≥60 | 合成压力参数 | 「生产质量阈值」 |
| N=10000 Top-800 G2 | 截断子图，非全稀疏最优 | 「万用户绝对最优」 |

生产全局匹配设计要求：连通分量拆分、可终止隔离执行、超时预算、合法边校验、空匹配、多用途/容量、公平性与原始效用分报。**本轮不重跑 B05-02。**

### 5.3 交付

匹配决策 ≠ 邀请状态 ≠ 各方向接受 ≠ 曝光 ≠ 约会方案 ≠ 双方确认 ≠ 发生结果 ≠ 反馈。模型不得代用户接受；约会建议变化需重确认。

---

## 6. 学习闭环与模型数据

```mermaid
flowchart TB
  subgraph personal [Personal Loop]
    PK[知识快照] --> PM[个性化匹配]
    PM --> PF[真实个人反馈]
    PF --> PH[偏好假设/提案]
    PH --> PC[用户确认]
    PC --> PK
  end
  subgraph global [Global Loop]
    GP[策略/模型版本] --> GM[池级匹配]
    GM --> GR[授权结果沉淀]
    GR --> GE[离线评价]
    GE --> GP
  end
```

- 第一天建数据沉淀；**正式训练后置**（S3/S4）。  
- 同意三分：`MATCH` / `PERSONAL_LEARNING` / `GLOBAL_MODEL_TRAINING`。  
- DMM-01…05 与 S0–S4：见 [R09-LEARNING-PLATFORM-DESIGN.md](R09-LEARNING-PLATFORM-DESIGN.md)。  
- B06-02 审计缺口 A–L 进入 R09/R10 验收，不重开实验。

---

## 7. 成本控制原则

- R0 确定性 / R1 Embedding / R2 轻量生成 / R3 高能力按需 / R4 专项诊断。  
- 增量知识与增量 Embedding；关系缓存键含双方快照修订与 prompt/model/policy 版本；决策前重查资格。  
- E1 在上下文一致时可合并双向为一次任务（不复制方向标签）。  
- Model Gateway：任务路由、预算账本、Kill Switch、失败/缓存计量；**禁止新 runId 重置逻辑任务预算**。  
- Hy4 / Claude / LongCat / DeepSeek = 候选证据，非既定生产模型。  
- 档案成本模拟器结果 = `UNVERIFIED` 控件算术。

---

## 8. 数据库如何沉淀

八域权威在 PostgreSQL：

1. Identity & Consent  
2. User Knowledge  
3. Relationship Intelligence  
4. Matching Decision（含完整候选去留历史）  
5. Interaction & Date  
6. Personal Learning  
7. Global Learning  
8. AI Infrastructure（prompt/model/run/cost/outbox）

向量索引非知识权威；Redis 非匹配/授权/反馈唯一权威。Point-in-time 字段与特征/标签分管见数据库与学习文档。现有 Flyway **V1–V26 不改历史**；V26 知识表为草案、消费者为空，后续以演进 migration 扩展。

---

## 9. 如何复用 V3/V4 / M00/M01

| 资产 | 判定（摘要） |
| --- | --- |
| `MatchingSolver` / `Scorer` / `BlossomMatcher` / `WeekRunner` | `REUSE_AS_IS`（冻结；V5 旁路包装，不改） |
| Auth / Onboarding / Profile / Photo / Place / Block / MatchingConsent | `REUSE_AS_IS` → 局部 `REFACTOR` |
| `MatchMachine` / week 表 | `REFACTOR` 演进双状态机 |
| `LlmGateway` → `ModelGateway` | `REFACTOR`（M01 已有 facade） |
| V3 recall/Qdrant/taste learning | `REFACTOR` / 隔离；不得静默写 V5 claim |
| V4 engines / Match Lab / shadow | `RESEARCH_ONLY` |
| R08-B Python `decision_b05` / `learning_b06` | `RESEARCH_ONLY` |
| Message Ditto / Invitation/Date V5 / 学习平台 | `NOT_READY` / `NEW` |
| M00 控制面 | 已交付 |
| M01 脚手架 | 已交付但 **consumers empty**；**不盲目续旧 M02** |

远端 `origin/feature/v5-engineering` **存在**。详见审计与复用矩阵。

---

## 10. 技术栈建议（摘要）

| 层 | 建议 | 备注 |
| --- | --- | --- |
| 语言/运行时 | **Java 17**（现状） | 路线曾提 Java 21 为候选；升级需单独 ADR/`OPEN_DECISION` |
| 框架 | Spring Boot **4.1.1**（现状） | 保持与工程分支一致 |
| 架构 | 模块化单体 + 可隔离异步 Worker | ADR-001；不过度微服务 |
| ORM | MyBatis-Plus | 现状 |
| DB | PostgreSQL + Flyway | 权威 |
| 向量 | Qdrant（派生） | 可重建 |
| 前端 | H5 / Vite（ADR-005） | 现状 `web/` |
| 研究 | 隔离 Python | 不代表生产栈 |
| 图求解 | 生产 Java 隔离求解器设计；NetworkX 仅研究 | 不把研究最优冒充生产 |

完整 ADR：[R09-TECHNOLOGY-DECISIONS.md](R09-TECHNOLOGY-DECISIONS.md)。

---

## 11. 研发阶段（R10 纵向）

按完整产品流程，不做几十个无业务价值小阶段：

1. R10-M0 架构同步与安全再基线（**首包推荐**，不盲目 M02）  
2. 账户 / 资格 / 授权  
3. Onboarding 可信知识  
4. Message Ditto 增量  
5. 候选发现 + 双向推理  
6. 方向效用 + 个人策略  
7. 全局匹配（含分量/可终止）  
8. 邀请双方确认  
9. 约会与互动  
10. 个人学习  
11. 全局数据沉淀（仍不默认训练）  
12. 运营评价  
13. 完整 MVP 验收  
14. 受控真实用户（另立门禁）

详见 [R10-ENGINEERING-ROADMAP.md](R10-ENGINEERING-ROADMAP.md) 与 [R10-FIRST-EXECUTION-PACKAGE.md](R10-FIRST-EXECUTION-PACKAGE.md)（**本轮不执行**）。

---

## 12. 每阶段交付与上线缺口

MVP 必须含完整闭环，且 **学习数据沉淀不可推迟**。上线前硬缺口包括但不限于：

- B03 独立语义参考 + Holdout（R09-01）  
- 证据/授权快照强制绑定（R09-02 等）  
- 万用户级求解与终止保证（R09-07/08）  
- 完整候选历史（R09-10）  
- 事件 CAS/Outbox/幂等（R09-12…14）  
- 训练撤回与删除（R09-21）  
- B06-02 A–L 工程化验收  
- Product Effectiveness 受控真实用户证据  

在缺口关闭前：`Production Release=NO-GO`。

---

## 13. 子设计索引

见 [README.md](README.md)。一致性检查见 [R09-CONSISTENCY-REVIEW.md](R09-CONSISTENCY-REVIEW.md)。

---

## 14. 本轮明确不做

不重启 B03–B06；无新增付费实验；不训练；不正式 Holdout；不写完整生产代码；不迁生产 DB；不部署；不合并分支；不强推；不改冻结研究结论；不降低 S01 安全门槛；不修改 `WeekRunner`/`Scorer`/`MatchingSolver`/`Blossom`。

---

## 15. OPEN_DECISION（摘录）

| ID | 议题 |
| --- | --- |
| OD-01 | Java 17 维持 vs 升级 21 时机 |
| OD-02 | 全局求解器：进程内 Java vs 独立 Worker 的首个实现切分点 |
| OD-03 | C2 语义召回默认开关策略与成本验收 |
| OD-04 | 生产默认聚合臂（HARMONIC 仅研究候选） |
| OD-05 | 国内模型供应商与身份核验标准 |
| OD-06 | 合规敏感字段（族裔/政治/宗教等）保留范围 |
| OD-07 | LEGACY 周匹配与 V5 并行退役时间表 |

---

*下一动作：执行 R10-M0（出口 A/B）→ ChatGPT 独立审计 → 另行许可后才可 R10-M1。架构锁定 ≠ 生产发布。*
