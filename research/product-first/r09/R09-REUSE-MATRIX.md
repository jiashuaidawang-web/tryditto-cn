# R09 Reuse Matrix

版本：`r09-reuse-matrix-0.1`  
工程证据基线：`feature/v5-engineering` @ `5e2f0e2`  
研究证据基线：`71f0c3d`  
分类：`REUSE_AS_IS` | `REFACTOR` | `REPLACE` | `RESEARCH_ONLY` | `DEPRECATED` | `NOT_READY` | `NEW`

不默认 V3/V4 全废；不默认 M00/M01 生产达标。

## 1. 核心匹配与周期

| 资产 | 路径 | 分类 | 现状 | V5 职责 | 安全/兼容 | 改造 | 里程碑 | 验收 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MatchingSolver | `api/.../domain/matching/MatchingSolver.java` | REUSE_AS_IS | 生产 LEGACY 求解 | 不改；LEGACY 继续 | 禁止编辑 | 无 | 全程 | 文件 hash/规则门禁 |
| Scorer | `.../matching/Scorer.java` | REUSE_AS_IS | LEGACY 打分 | 同上 | 同上 | 无 | 全程 | 同上 |
| BlossomMatcher | `.../matching/BlossomMatcher.java` | REUSE_AS_IS | LEGACY 图匹配 | 同上 | 同上 | 无 | 全程 | 同上 |
| WeekRunner | `api/.../match/WeekRunner.java` | REUSE_AS_IS | 周期编排 | LEGACY 演示路径 | 同上 | 无 | 全程 | 同上 |
| week / match 表 (V5) | Flyway V5 | REFACTOR | 周匹配权威 | 过渡期并存；V5 决策表新域 | 双写禁默认 | 新 matching_* 表演进 | R10 全局匹配后 | 双路径隔离测试 |
| MatchController / AdminMatch / Demo | `match/*Controller` | REFACTOR | LEGACY API | 保留演示；V5 API 新前缀 | LEGACY_ONLY | 新 `/api/v5/...` | R10 交付阶段 | 契约测试 |
| RecallPipeline | `recall/RecallPipeline.java` | REFACTOR | 存在；接线待证 | V5 L2 可借鉴通道思想 | 不得绕过资格 | 包一层 Eligibility | R10 发现 | 召回≠推荐 |

## 2. 账户、Onboarding、资料

| 资产 | 路径 | 分类 | 现状 | V5 职责 | 改造 | 里程碑 |
| --- | --- | --- | --- | --- | --- | --- |
| Auth / Account | `auth/`, `account/` | REUSE_AS_IS | 手机登录等 | 身份边界 | 资格字段补强 | R10 账户 |
| Onboarding | `onboarding/` | REFACTOR | 流程可用 | Evidence 源 | 映射到 Claim 管线 | R10 知识 |
| Profile / Photo / Place | `profile/`, `photo/`, `place/` | REUSE_AS_IS | CRUD | 展示与硬约束输入 | 敏感字段合规 OD-06 | 并行 |
| Block | `block/` | REUSE_AS_IS | 拉黑 | L1 硬过滤输入 | 事件化 | R10 发现 |
| Voice | `voice/` | REFACTOR / 可选 | 场景页 | Voice 维弱相关 | 不阻塞 MVP | P1+ |
| SMS 运营商 | 配置/集成 | NOT_READY | 工程矩阵已标 | 生产通知 | 供应商验收 | 上线前 |

## 3. 授权与安全

| 资产 | 路径 | 分类 | 现状 | V5 职责 | 改造 | 里程碑 |
| --- | --- | --- | --- | --- | --- | --- |
| MatchingConsent* | `consent/` + V13 | REFACTOR | MATCH 用途 | 匹配授权权威之一 | 扩展 PERSONAL/GLOBAL；回执摘要权威化 | R10-M0/账户 |
| ConsentPolicy / domain | `domain/consent` | REFACTOR | fail-closed | 多用途策略 | 分键同意 | 同上 |
| MatchingConsentPage | `web/.../MatchingConsentPage.tsx` | REFACTOR | H5 已有 | 授权 UX 起点 | 多用途面板 | R10 FE |
| Account erasure V24–25 | migrations | REFACTOR | 任务表有 | 删除/撤回 | 外部 DONE 语义补齐 | 合规里程碑 |
| S01 年龄/安全门槛 | 规则 + 代码 | REUSE_AS_IS | 强制 | 不降低 | 无 | 全程 |

## 4. AI / Gateway / 研究引擎

| 资产 | 路径 | 分类 | 现状 | V5 职责 | 改造 | 里程碑 |
| --- | --- | --- | --- | --- | --- | --- |
| LlmGateway | `ai/LlmGateway.java` | REFACTOR | OpenAI 兼容调用 | 底层传输 | 经 ModelGateway | R10-M0+ |
| ModelGateway M01 | `gateway/*` | REFACTOR | purpose allowlist + paid kill | 演进为完整网关 | 预算账本/路由/熔断 | R10 成本 |
| langchain4j / langgraph4j | pom | DEPRECATED unused | 依赖管理存在 | 不默认启用 | 无激活则忽略 | OPEN |
| V4 reasoning/compatibility/recall packages | `domain/**/v4` | RESEARCH_ONLY | 模式/测试 | 合同参考 | 不进生产默认 | — |
| Match Lab | `matchlab/` | RESEARCH_ONLY | 需 env 隔离 | 评价沙箱 | 保持关闭默认 | 评价阶段 |
| R08-B decision_b05 | `research/.../decision_b05` | RESEARCH_ONLY | 合成机制 | 合同/算法参考 | Java 重实现 | R10 决策 |
| R08-B learning_b06 | `learning_b06` | RESEARCH_ONLY | 合成机制 | 学习门禁参考 | Java 重实现 | R10 学习 |
| NetworkX G2 实验 | B05-02 | RESEARCH_ONLY | 小/中图 | 性能对照 | 非生产运行时 | — |

## 5. 知识与关系（V3/V4/V5）

| 资产 | 路径 | 分类 | 现状 | V5 职责 | 改造 | 里程碑 |
| --- | --- | --- | --- | --- | --- | --- |
| V26 evidence/claim/snapshot | Flyway V26 | REFACTOR | draft 空消费者 | User Knowledge 权威起点 | 后续 migration 扩展字段/索引；不改 V26 文件 | R10 知识 |
| KnowledgeTrust | `domain/knowledge` | REFACTOR | stub | 信任门 | 接 Confirm/CAS | R10 知识 |
| relationship_profile V14–17 | migrations + services | RESEARCH_ONLY / NOT_READY | 生产 YAML 常关 | 勿直写 V5 claim | 隔离或映射层 | 评估后 |
| taste / embedding V6–V9 | recall/taste | REFACTOR | 派生索引 | L2 通道候选 | 增量重建；非权威 | R10 发现 |
| feedback_learning V10/V18–21 | feedback* | REFACTOR | 旧反馈 | 事件合同对齐 | 防错误学习 | R10 反馈 |
| group_evaluation V22–23 | — | RESEARCH_ONLY | 评价实验 | 运营评价参考 | 不自动改策略 | 评价 |

## 6. 前端与运营

| 资产 | 路径 | 分类 | 现状 | V5 职责 | 里程碑 |
| --- | --- | --- | --- | --- | --- |
| Onboarding H5 流 | `web/src` | REFACTOR | 有 e2e | Evidence 采集 UX | R10 知识 |
| Home / match 展示 | web | REFACTOR | LEGACY 周匹配 UX | 并存至 V5 交付 | R10 交付 |
| Message Ditto UI | `HomePage` alerts 片 | NEW | 菜单文案打开匹配 alerts，**不是**对话 API | 有界对话闭环 | R10-M3 |
| Invitation/Date/Feedback UX | — | NEW | 无 | 闭环 | R10 后段 |
| Ops Admin SPA | 弱 | NEW / P1 | AdminMatch 有限 | 审计/成本/举报 | MVP 最小 API+页 |

## 7. 计划与控制面

| 资产 | 路径 | 分类 | 说明 |
| --- | --- | --- | --- |
| plans/v5/* | engineering 分支 | REFACTOR | R09 **超集替换**其里程碑叙事；保留有用 ADR 思想 |
| ADR-001..005 | plans/v5/adr | REUSE_AS_IS→演进 | 纳入 R09-TECHNOLOGY-DECISIONS |
| PROJECT-STATUS「ready for M02」 | plans/v5 | REPLACE 叙事 | 以 R10-M0 为准 |
| AGENTS.md / v5-safety-gates | 根与 rules | REUSE_AS_IS | 长期约束 |

## 8. 汇总统计（设计用）

| 分类 | 含义 | 数量级 |
| --- | --- | --- |
| REUSE_AS_IS | 冻结或不改主逻辑 | 匹配四件套、S01、部分 CRUD |
| REFACTOR | 主路径 | consent、onboarding→knowledge、gateway、week 演进 |
| RESEARCH_ONLY | 只借合同/测试 | V4、R08-B Python、Match Lab |
| NOT_READY | 缺能力 | 训练同意、擦除外部 DONE、SMS |
| NEW | 从零建 | Message Ditto、V5 决策域、学习平台、多用途同意 |
| DEPRECATED | 勿激活 | 未使用 agent 框架、MySQL 旧路径（若残留） |

## 9. 改造原则

1. V5 智能主链**旁路**冻结求解器，不 fork 改 Blossom 源作默认。  
2. 旧 taste/relationship_profile 不得 `INSERT` 进 `v5_claim` 除非经 Evidence Gate + 用户确认。  
3. 研究 Python 合同 → Java 领域服务；禁止生产依赖 research venv。  
4. 每个 REFACTOR 项必须带：回滚开关、LEGACY 共存策略、验收测试名。
