# V5 Architecture Baseline (Engineering Index)

状态：指向已锁定的研究合同；本文件是工程入口索引，不是第二套架构。  
正式架构版本：`Ditto V5 Production Architecture V1.0`  
正式状态：`ARCHITECTURE_V1.0_LOCKED`

## 固定引用（不可用漂浮 HEAD）

| 项 | 固定值 |
| --- | --- |
| 研究分支 | `research/r08-b-model-validation` |
| 架构锁定 Commit | `98dea7abe36c993a94f17c40b77567fad0da7b5e` |
| Tag | `ditto-v5-architecture-v1.0` |
| R09-FINAL 基线 | `f9fff8b4f88df9492df4fa8b373aa95ce2e613b2` |
| 深化包 | `b4382b00d3129aac865fbf898ff048e2fd58e9a8` |
| R08-B 冻结 | `71f0c3dbd7594b7de6a06882655c6a66bb9d7030` |
| 工程父提交 | `b31f01fd51b161852926e80b52524746b42e3588` (`feature/v5-engineering`) |
| 本工作分支 | `feature/v5-r10-m2-trusted-user-knowledge` |

GitHub（锁定 commit）：  
https://github.com/jiashuaidawang-web/tryditto-cn/tree/98dea7abe36c993a94f17c40b77567fad0da7b5e/research/product-first/r09

## 批准与 27 份合同入口

路径前缀：`research/product-first/r09/` @ `98dea7a` / tag `ditto-v5-architecture-v1.0`。

| 文档 | 用途 |
| --- | --- |
| `R09-V1.0-OWNER-APPROVAL.md` | Owner 批准原文与范围 |
| `R09-ARCHITECTURE-REVIEW-DECISION.md` | 长期决议 |
| `R09-PRODUCTION-ARCHITECTURE-V1.0.md` | V1.0 总纲 |
| `R09-V1.0-BASELINE-MANIFEST.md` | 24+收口摘要 |
| `R09-RISK-AND-REQUIREMENTS-MATRIX.md` | R09-01…50 |
| `R10-ENGINEERING-ROADMAP.md` | M0–M13 |
| `R10-FIRST-EXECUTION-PACKAGE.md` | M0 双出口合同 |
| `R09-AGENT-AND-WORKFLOW-ARCHITECTURE.md` | 十条工作流 |
| 其余深化文档 | 见 Manifest @ `b4382b0` 冻结摘要 |

## 生产门禁（不得因 V1.0 锁定而翻转）

Semantic Accuracy=`UNRESOLVED` · Product Effectiveness=`NOT_RUN` · Production Release=`NO-GO` · `publishesMatch=false` · `finalRecommendation=false` · `usableAsTrainingData=false`

## 当前执行

| 项 | 值 |
| --- | --- |
| 当前任务 | **R10-M2** |
| 下一候选 | R10-M3（须 M2 独立审计 + 开工许可） |
| 禁止 | 盲续旧 M02；自动进 M3；生产匹配；付费模型；生产迁移；自封 ACCEPTED |

## M00 / M01 诚实表述

- M00：控制面已交付。
- M01：脚手架已交付（Gateway facade、Consent 页、KnowledgeTrust stub、V26 空消费者）。
- **不等于**可信知识闭环 / Message Ditto / V5 匹配 / 全局学习上线。

## R10 路线与学习数据贯穿

见 `ACCEPTANCE-MATRIX.md`：M2–M9 分阶段沉淀；M10 做授权/时点/标签/版本/评价，**不是**开始收集。禁止事后伪造历史特征、只存成功匹配、未曝光当负样本、匹配授权冒充训练授权。

## 架构变更治理

四引擎职责、数据权威、训练用途、安全门禁降低、匹配发布、运行时重大替换、Java/Boot 大版本、核心匹配机制、新正式供应商、生产拓扑重大调整 → ADR + 相应批准。日常细化不重复完整架构评审。

## 智能工程规则（摘要）

统一 Model Gateway；模型不得代授权/确认/写可信知识/发布匹配/覆盖硬边界/改生产策略/绕过预算；禁止新 runId 重置逻辑任务预算；UNKNOWN≠0/50；向量非权威；三用途同意独立；合成数据不可直接训练；业务域与第三方 Agent 框架解耦。

## 工程证据

`plans/v5/execution/r10-m0/` · `plans/v5/execution/r10-m1/` · `plans/v5/execution/r10-m2/`
