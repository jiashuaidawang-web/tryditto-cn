# Ditto V5 Production Architecture V1.0（候选）

版本：`v5-production-architecture-1.0`  
日期：`2026-12-02`  
状态：**`ARCHITECTURE_V1.0_LOCKED`**  
基线文档集 HEAD：`b4382b00d3129aac865fbf898ff048e2fd58e9a8`  
R09-FINAL 基线：`f9fff8b4f88df9492df4fa8b373aa95ce2e613b2`  
决议文件：[R09-ARCHITECTURE-REVIEW-DECISION.md](R09-ARCHITECTURE-REVIEW-DECISION.md)  
清单文件：[R09-V1.0-BASELINE-MANIFEST.md](R09-V1.0-BASELINE-MANIFEST.md)  
批准记录：[R09-V1.0-OWNER-APPROVAL.md](R09-V1.0-OWNER-APPROVAL.md)

本文是 **Ditto V5 正式架构总纲 V1.0**：引用既有深化设计，不重复展开全部细节。  
架构锁定 ≠ 生产发布；门禁仍为 NO-GO。

门禁：Semantic Accuracy=`UNRESOLVED` · Product Effectiveness=`NOT_RUN` · Production Release=`NO-GO` · `publishesMatch=false` · `finalRecommendation=false` · `usableAsTrainingData=false`

---

## 1. 一句话

Ditto V5 = 理解用户 → 发现双向关系 → 约束下全局匹配 → 真实互动 → 授权学习的关系智能闭环；专属匹配模型数据从第一天沉淀，训练后置。

---

## 2. 系统全景

```mermaid
flowchart TB
  subgraph control [Deterministic Control]
    Cons[Consent and Eligibility]
    Know[Knowledge Confirm CAS]
    Tx[Transactions and Outbox]
    Pub[Publish Gates]
  end
  subgraph intel [Intelligence]
    U[User Intelligence]
    R[Relationship Intelligence]
    D[Decision Intelligence]
    L[Learning Intelligence]
  end
  subgraph runtime [Runtimes]
    AR[Bounded Agent Runtime]
    WR[Controlled Workflow Runtime]
    GW[Model Gateway]
  end
  U --> R --> D --> L --> U
  AR --> GW
  WR --> GW
  control --> intel
  GW --> Prov[Providers]
  intel --> PG[(PostgreSQL authority)]
  intel --> Q[(Qdrant derived)]
```

详图与状态机见：`R09-MASTER-BLUEPRINT.md`、`R09-MATCHING-ENGINE-DESIGN.md`、`R09-AGENT-AND-WORKFLOW-ARCHITECTURE.md`、`R09-DOMAIN-ARCHITECTURE.md`。

---

## 3. 文档地图（24 份深化稿 + 本轮收口）

### 3.1 既有深化稿（保留，不重写）

| 文档 | 职责 |
| --- | --- |
| `R09-MASTER-BLUEPRINT.md` | 负责人总览 |
| `R09-PRODUCT-ARCHITECTURE.md` | 产品范围与旅程 |
| `R09-EXISTING-ASSET-AUDIT.md` | 分支与工程实查 |
| `R09-REUSE-MATRIX.md` | 复用分类 |
| `R09-TECHNOLOGY-DECISIONS.md` | ADR / 选型 |
| `R09-DOMAIN-ARCHITECTURE.md` | 业务边界 |
| `R09-AGENT-AND-WORKFLOW-ARCHITECTURE.md` | 十条工作流与运行时 |
| `R09-MATCHING-ENGINE-DESIGN.md` | 漏斗 / 效用 / 全局匹配 / 交付 |
| `R09-LEARNING-PLATFORM-DESIGN.md` | 双飞轮 / DMM / A–L |
| `R09-DATABASE-ARCHITECTURE.md` | 八域 + DDL 草案 |
| `R09-DATA-DICTIONARY.md` | 字段合同 |
| `R09-API-CONTRACTS.md` | API / OpenAPI 草案 |
| `R09-FRONTEND-PAGE-MAP.md` | 页面地图 |
| `R09-EVENT-AND-TRANSACTION-DESIGN.md` | 事件与事务 |
| `R09-SECURITY-AND-PRIVACY.md` | 安全隐私 |
| `R09-MODEL-GATEWAY-AND-COST.md` | 网关与成本 |
| `R09-DEPLOYMENT-AND-OPERATIONS.md` | 部署运维 |
| `R09-EVALUATION-AND-ACCEPTANCE.md` | 评价验收 |
| `R09-RISK-AND-REQUIREMENTS-MATRIX.md` | 风险 R09-01… |
| `R09-CONSISTENCY-REVIEW.md` | 一致性评审 |
| `R10-ENGINEERING-ROADMAP.md` | M0–M13 |
| `R10-MILESTONE-DEPENDENCIES.md` | 依赖图 |
| `R10-FIRST-EXECUTION-PACKAGE.md` | 首包合同（未执行） |
| `README.md` | 索引 |

### 3.2 本轮收口（新增）

| 文档 | 职责 |
| --- | --- |
| `R09-ARCHITECTURE-REVIEW-DECISION.md` | 评审决议 |
| `R09-PRODUCTION-ARCHITECTURE-V1.0.md` | 本总纲 |
| `R09-V1.0-BASELINE-MANIFEST.md` | 版本冻结清单 |

---

## 4. 核心工作流合同（继承 b4382b0）

输入/输出/授权/失败处理的权威叙述在 `R09-AGENT-AND-WORKFLOW-ARCHITECTURE.md`。摘要：

| 名称 | 类型 | 控制要点 |
| --- | --- | --- |
| `OnboardingConfirmFlow` | Workflow | 结构化映射优先；未确认不进匹配 |
| `DittoConversationFlow` | Bounded Agent | 有界轮次；只出提案 |
| `ConfirmProposalFlow` | Deterministic + digest | 同键异内容拒绝；CAS 快照 |
| `DiscoveryJob` | Job | L0–L3；召回≠推荐 |
| `AssessmentJob` | Workflow | E0→可选 E1；Validator 独立 |
| `SolveJob` | Job | 可终止；空匹配；不改冻结 Blossom |
| `InvitationFlow` | SM | 仅 USER 可接受 |
| `DatePlanFlow` | SM | 方案变更重确认 |
| `LearningProposalFlow` | Workflow | 假设待确认；不自动改硬边界 |
| `DatasetAccrualJob` | Job | 治理/训练分轨；默认不可训练 |

---

## 5. 学习数据贯穿（强制架构约束）

| 里程碑 | 必须沉淀 |
| --- | --- |
| **M2** | 知识、证据、确认、修订、快照 |
| **M3** | 消息来源、增量知识、提案、确认 |
| **M4** | 候选集合、召回来源、候选去留、双向关系证据 |
| **M5** | 决策时特征、个人策略、方向效用、版本 |
| **M6** | MatchingRun、完整必要候选图、优化目标、选中与未选原因 |
| **M7** | 曝光、邀请、双方独立接受/拒绝 |
| **M8** | 约会版本、确认、发生、真实反馈 |
| **M9** | 个人学习事件、假设、确认、知识与策略演进 |
| **M10** | 独立训练授权检查、时点治理、多任务标签、数据集版本、评价（**非**开始收集） |

禁止：事后伪造历史；只存成功匹配；未曝光当明确负样本；在未过治理门时训练。

---

## 6. 技术栈与工程起点

- **栈**：Java 17 · Spring Boot 4.1.1 · MyBatis-Plus · Maven · PostgreSQL · Flyway · Qdrant · H5/Vite · Redis 按需 · Outbox · Worker · 隔离 Python。  
- **工程分支**：`feature/v5-engineering`（已知 `5e2f0e2`；开工重核）。  
- **V26**：工程知识草案 vs 研究影子表；新版本演进，不改 checksum（OD-08）。  
- **详情**：`R09-TECHNOLOGY-DECISIONS.md`、`R09-EXISTING-ASSET-AUDIT.md`、`R09-REUSE-MATRIX.md`。

---

## 7. R10 纵向与首包

M0…M13 见 `R10-ENGINEERING-ROADMAP.md`。  
首包 **R10-M0** 未执行；增强合同见更新后的 `R10-FIRST-EXECUTION-PACKAGE.md`（出口 A 文档再基线 + 出口 B 工程核验）。

---

## 8. 风险与门禁

完整编号对账见 Manifest 与 `R09-RISK-AND-REQUIREMENTS-MATRIX.md`。  
架构决议完成 **不等于** 风险关闭。Production Release 在关键项验收前保持 **NO-GO**。
