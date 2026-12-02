# R09 Architecture Review Decision

版本：`r09-architecture-review-decision-1.0`  
日期：`2026-12-02`  
状态：**`ARCHITECTURE_V1.0_LOCKED`**  
研究分支：`research/r08-b-model-validation`  
评审输入 HEAD：`b4382b00d3129aac865fbf898ff048e2fd58e9a8`  
R09-FINAL 待批准基线：`f9fff8b4f88df9492df4fa8b373aa95ce2e613b2`  
R08-B 冻结：`71f0c3dbd7594b7de6a06882655c6a66bb9d7030`  
批准记录：`R09-V1.0-OWNER-APPROVAL.md`

本文件记录 ChatGPT 已同意、并由 **Project Owner** 正式批准的长期架构决议。  
决议成立 ≠ 风险已修复 ≠ 生产能力已实现 ≠ 生产发布批准。

门禁（不变）：

| Gate | Status |
| --- | --- |
| Semantic Accuracy | `UNRESOLVED` |
| Product Effectiveness | `NOT_RUN` |
| Production Release | `NO-GO` |
| `publishesMatch` | `false` |
| `finalRecommendation` | `false` |
| `usableAsTrainingData` | `false` |

---

## 1. 产品定位决议

**采纳**：Ditto V5 是 AI Relationship Intelligence Engine——持续理解用户、发现双向关系价值、在约束下做全局匹配、促成真实互动，并用授权反馈学习。

**拒绝**：纯聊天机器人；纯相似度排行；把合成机制效果写成真实关系质量；把未验证模型散文当作匹配依据。

不重新讨论或推翻四大智能引擎划分。

---

## 2. 四大引擎与六维知识（锁定原则）

| 引擎 | 原则 |
| --- | --- |
| User Intelligence | Evidence→Claim→Verification→Confirm→Snapshot；六维 Persona / Taste / Boundary / Intent / Voice / Memory |
| Relationship Intelligence | L0–L4；五维关系价值；双向独立证据；E0 必经；E1 默认 LLM 候选；E2/E3/E4 可选 |
| Decision Intelligence | 个人策略、方向/双向效用、全局优化、空匹配合法、硬边界不可覆盖、质量优先 |
| Learning Intelligence | Personal 与 Global 双飞轮；第一天沉淀训练所需数据；正式训练后置 |

**User Agent** = 持久化知识状态与服务策略，**不是**常驻 LLM 进程。

跨引擎只传递版本化可信合同对象，禁止直操作对方 DB 内部结构。

---

## 3. 匹配与决策原则（锁定）

- L0–L6 多阶段漏斗；动态预算；不降硬边界换覆盖。  
- 五维关系价值 + 双向关系效用；UNKNOWN 永不赋 0/50。  
- 全局匹配优化；允许空匹配；公平性与原始效用分报。  
- HARMONIC、40/60、P1–P4、Base/Compact/Wide、Top-800 截断 = **研究事实/候选**，非生产锁定参数。  
- 不把稀疏图局部最优写成全池绝对最优。  
- 模型不得代用户接受；约会方案变更须重确认。

---

## 4. Agent / Workflow / 确定性控制（锁定）

三层：

1. **Agent Runtime**（有界）：Message Ditto。  
2. **Workflow Runtime**（受控智能）：知识提取、关系推理、反馈理解、可选约会建议。  
3. **Deterministic Business Control**：授权、资格、知识确认、事务、发布、学习数据治理、安全门禁。

保留十条核心工作流（见 `R09-AGENT-AND-WORKFLOW-ARCHITECTURE.md` @ `b4382b0`）：

| 引擎 | 工作流 / 作业 |
| --- | --- |
| User | `OnboardingConfirmFlow` · `DittoConversationFlow` · `ConfirmProposalFlow` |
| Relationship | `DiscoveryJob` · `AssessmentJob` |
| Decision | `SolveJob` · `InvitationFlow` · `DatePlanFlow` |
| Learning | `LearningProposalFlow` · `DatasetAccrualJob` |

不为追求 Agent 数量再拆。工作流设计完成 ≠ 生产能力已实现。

第三方框架（含 LangChain4j / LangGraph4j）：**可插拔**；非首包强制，也不永久排除。  
一切模型调用必须经统一 **Model Gateway**（或其授权适配层）；不得绕过预算、隐私、审计、发布门禁。业务领域不依赖第三方 Agent 框架内部对象。

---

## 5. 技术与部署原则（锁定方向 / 版本待 M0 核验）

| 项 | 决议 |
| --- | --- |
| 架构 | 模块化单体 + 按需独立计算 Worker |
| 权威存储 | PostgreSQL |
| 向量 | Qdrant（派生，可重建） |
| 缓存 | Redis 按需；非匹配/授权/反馈权威 |
| 事件 | Transactional Outbox |
| 客户端 | H5 / Vite 优先 |
| 研究/训练 | 隔离 Python |
| 首期工程栈 | Java 17 · Spring Boot 4.1.1 · MyBatis-Plus · Maven · Flyway（仓库记载基线） |
| Java 21 | `OPEN_DECISION`；本轮不夹带升级 |

兼容性、编译、运行由 **R10-M0 出口 B** 实测；未测不得标 PASS。

---

## 6. 工程演进决议

- R10 从 `feature/v5-engineering` 演进；执行前重核远端 SHA（已知 M00/M01 @ `5e2f0e2`）。  
- 不盲目续旧 M02；不整支合并研究分支；研究 Python 隔离；冻结 `WeekRunner` / `Scorer` / `MatchingSolver` / `Blossom`。  
- 复用：`plans/v5`、`.cursor/rules`、ModelGateway、付费 Kill Switch、测试隔离、Consent 页、KnowledgeTrust、知识表脚手架。  
- Flyway：工程 V26=知识草案 vs 研究 V26=影子表；**不改已应用文件与 checksum**；新结构用后续合法版本（OD-08）。

---

## 7. 学习数据贯穿决议（强制）

R10-M10 **不是**开始收集历史的阶段。M2…M9 必须按阶段沉淀权威学习数据；M10 做授权检查、时点治理、多任务标签、数据集版本与评价。禁止事后伪造；不只存成功匹配；未曝光不作默认负样本；训练后置。

详见 `R09-PRODUCTION-ARCHITECTURE-V1.0.md` §学习沉淀表。

---

## 8. 明确未决（OPEN_DECISION，不阻塞全部工程，但阻塞对应发布宣称）

| ID | 议题 | 责任里程碑（最早） |
| --- | --- | --- |
| OD-MODEL | 真实模型供应商与身份核验 | M3/M4 前若启用生成 |
| OD-SEMANTICS | 独立语义金标与 Holdout | 语义门关闭前 |
| OD-C2 | C2 默认启用 | M4 |
| OD-PWEIGHT | P1–P4 最终权重 | M5 发布前 |
| OD-AGG | 双向效用聚合公式 | M5/M6 |
| OD-THRESH | 质量阈值 | M5/M6 |
| OD-BUDGET | 动态候选预算 | M4/M6 |
| OD-SOLVER | 生产求解器实现 | M6 |
| OD-SCALE | 万用户完整稀疏图 | M6 规模验收 |
| OD-CAP | 多用途与共享容量 | M6 |
| OD-FRAMEWORK | 第三方 Agent/Workflow 框架引入 | 按缺口 |
| OD-RETENTION | 数据保留期与法律评审 | M1/M10/合规 |
| OD-TRAIN | 正式训练框架 | 训练启动前 |
| OD-08 | V26 双历史和解编号 | M0 设计 / M2 落地前 |
| OD-01 | Java 21 升级 | 非首包 |

---

## 9. 评审结论

| 项 | 结论 |
| --- | --- |
| ChatGPT 架构原则 | **同意**（见 §1–7） |
| 负责人批准 V1.0 锁定 | **已批准**（见 `R09-V1.0-OWNER-APPROVAL.md`） |
| 本文件效力 | V1.0 正式决议 |
| 下一阶段 | R10-M0（出口 A/B）；审计通过前不得进 R10-M1 |

`ARCHITECTURE_V1.0_LOCKED`
