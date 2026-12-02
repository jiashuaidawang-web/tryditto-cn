# R09 Unified Production Architecture

状态：**`ARCHITECTURE_V1.0_LOCKED`**  
研究分支：`research/r08-b-model-validation`  
工程分支：`feature/v5-engineering` @ `5e2f0e2`（R10-M0 工作分支另建；开工重核）  
研究基线：`71f0c3dbd7594b7de6a06882655c6a66bb9d7030`  
深化包冻结点：`b4382b00d3129aac865fbf898ff048e2fd58e9a8`  
R09-FINAL 基线：`f9fff8b4f88df9492df4fa8b373aa95ce2e613b2`  
批准记录：[R09-V1.0-OWNER-APPROVAL.md](R09-V1.0-OWNER-APPROVAL.md)  
R08-B：`CLOSED_WITH_LIMITATIONS`  
门禁：Semantic Accuracy=`UNRESOLVED` · Product Effectiveness=`NOT_RUN` · Production Release=`NO-GO` · `publishesMatch=false` · `finalRecommendation=false` · `usableAsTrainingData=false`

本目录为正式架构合同与资产审计。**不**启用生产匹配，**不**训练，**不**重跑 B03–B06。R09 自主扩写已停止。R10-M0 在工程工作分支执行；审计前不得进 R10-M1。

## 证据等级

| 标签 | 含义 |
| --- | --- |
| `ORIGINAL_PRODUCT_EVIDENCE` | 原版产品可观察事实（R01 等） |
| `MECHANISM_HYPOTHESIS` | 机制假设，待工程/实验验证 |
| `V5_AUTONOMOUS_DESIGN` | V5 自主设计，非已证实原版内部算法 |
| `RUN_EXPERIMENT` | 已跑研究/合成实验（有限制） |
| `UNVERIFIED_SUGGESTION` | 未验证建议 |

## V1.0 收口（R09-FINAL）

| 文件 | 用途 |
| --- | --- |
| [R09-ARCHITECTURE-REVIEW-DECISION.md](R09-ARCHITECTURE-REVIEW-DECISION.md) | 核心架构评审决议 |
| [R09-PRODUCTION-ARCHITECTURE-V1.0.md](R09-PRODUCTION-ARCHITECTURE-V1.0.md) | 生产架构总纲候选 |
| [R09-V1.0-BASELINE-MANIFEST.md](R09-V1.0-BASELINE-MANIFEST.md) | 文档摘要与锁定清单 |
| [R09-V1.0-OWNER-APPROVAL.md](R09-V1.0-OWNER-APPROVAL.md) | 负责人正式批准记录 |

## 交付索引（24 份深化稿，保留）

| 文件 | 用途 |
| --- | --- |
| [R09-MASTER-BLUEPRINT.md](R09-MASTER-BLUEPRINT.md) | 负责人总览 |
| [R09-PRODUCT-ARCHITECTURE.md](R09-PRODUCT-ARCHITECTURE.md) | 产品范围与旅程 |
| [R09-EXISTING-ASSET-AUDIT.md](R09-EXISTING-ASSET-AUDIT.md) | 三分支与工程实查 |
| [R09-REUSE-MATRIX.md](R09-REUSE-MATRIX.md) | 复用矩阵 |
| [R09-TECHNOLOGY-DECISIONS.md](R09-TECHNOLOGY-DECISIONS.md) | 技术选型与 ADR |
| [R09-DOMAIN-ARCHITECTURE.md](R09-DOMAIN-ARCHITECTURE.md) | 业务领域边界 |
| [R09-AGENT-AND-WORKFLOW-ARCHITECTURE.md](R09-AGENT-AND-WORKFLOW-ARCHITECTURE.md) | Agent / Workflow |
| [R09-MATCHING-ENGINE-DESIGN.md](R09-MATCHING-ENGINE-DESIGN.md) | 漏斗 / 关系 / 决策 / 交付 |
| [R09-LEARNING-PLATFORM-DESIGN.md](R09-LEARNING-PLATFORM-DESIGN.md) | 个人/全局学习与 DMM |
| [R09-DATABASE-ARCHITECTURE.md](R09-DATABASE-ARCHITECTURE.md) | 八域库设计 + DDL 草案 |
| [R09-DATA-DICTIONARY.md](R09-DATA-DICTIONARY.md) | 数据字典 |
| [R09-API-CONTRACTS.md](R09-API-CONTRACTS.md) | API / OpenAPI 草案 |
| [R09-FRONTEND-PAGE-MAP.md](R09-FRONTEND-PAGE-MAP.md) | 页面地图 |
| [R09-EVENT-AND-TRANSACTION-DESIGN.md](R09-EVENT-AND-TRANSACTION-DESIGN.md) | 事件与事务 |
| [R09-SECURITY-AND-PRIVACY.md](R09-SECURITY-AND-PRIVACY.md) | 安全与隐私 |
| [R09-MODEL-GATEWAY-AND-COST.md](R09-MODEL-GATEWAY-AND-COST.md) | 模型网关与成本 |
| [R09-DEPLOYMENT-AND-OPERATIONS.md](R09-DEPLOYMENT-AND-OPERATIONS.md) | 部署运维 |
| [R09-EVALUATION-AND-ACCEPTANCE.md](R09-EVALUATION-AND-ACCEPTANCE.md) | 评价与门禁 |
| [R09-RISK-AND-REQUIREMENTS-MATRIX.md](R09-RISK-AND-REQUIREMENTS-MATRIX.md) | 风险与 R09-01… 矩阵 |
| [R09-CONSISTENCY-REVIEW.md](R09-CONSISTENCY-REVIEW.md) | 跨文档一致性评审 |
| [R10-ENGINEERING-ROADMAP.md](R10-ENGINEERING-ROADMAP.md) | R10 纵向路线 |
| [R10-MILESTONE-DEPENDENCIES.md](R10-MILESTONE-DEPENDENCIES.md) | 里程碑依赖 |
| [R10-FIRST-EXECUTION-PACKAGE.md](R10-FIRST-EXECUTION-PACKAGE.md) | 首个执行包（未执行） |

## 强制研究输入

见 `../r08-b/reports/R08-B-TO-R09-ARCHITECTURE-HANDOFF.md`、`R09-ENGINEERING-REQUIREMENTS-AND-BACKLOG.md`、漏斗/数据集/反馈/学习飞轮合同，以及 `../conversations/2026-12-02-ditto-v5-matching-learning-flywheel-original-reply.md`。
