# R09 Existing Asset Audit

版本：`r09-existing-asset-audit-0.1`  
日期：`2026-12-02`  
方法：远端 `git ls-remote` + 本地分支 + `feature/v5-engineering` worktree 实查；**不靠 README 推测**。  
禁止：合并 / 强推 / 改生产代码。

## 1. 分支与 SHA

| 分支 | 本地 SHA | 远端 | 关系 |
| --- | --- | --- | --- |
| `research/r08-b-model-validation` | `71f0c3dbd7594b7de6a06882655c6a66bb9d7030` | `origin/...` 同 SHA | 本轮写作分支；R08-B 收口 |
| `feature/v5-engineering` | `5e2f0e23a01995908a1ee68d0f6decdfde72410b` | **存在** `origin/feature/v5-engineering` 同 SHA | 历史自 `master_agent_v4`；多 1 commit（M00/M01） |
| `master_agent_v4` | `c101a04bbc5b75c5ca255297e92a7271ebdc8dce` | 存在 | V5 工程切出点 |
| `master_agent_v3` | `c74921b527166bdef9e3577cf55338170377cdde` | 存在 | 更早 Agent/匹配资产 |
| `master` | `11d3c170987a4125caefd893eeec971a26dc84fc` | `origin/HEAD` | 生产主线指针（本轮不合并） |

`feature/v5-engineering` 相对 `master_agent_v4` 唯一超前提交：

`5e2f0e2 feat(v5): establish M00 control plane and M01 foundation scaffold`

## 2. 工程结构（v5-engineering）

### 2.1 顶层

- `api/` — Maven 多模块（在 `api/` 下执行）
- `web/` — Vite H5
- `plans/v5/` — 控制面（M00/M01、ADR、状态）
- `.cursor/rules/v5-*.mdc` — 安全/架构/研究保护
- `.github/workflows/v4-ci.yml` — CI
- 研究资产主要在 research 分支的 `research/product-first/`（工程分支切出时研究可能不同步；R09 以 research 分支为准）

### 2.2 Maven

| 项 | 实查 |
| --- | --- |
| Parent | `aiditto-parent` |
| Modules | `aiditto-domain`, `aiditto-app` |
| Java | **17**（`api/pom.xml` `<java.version>17</java.version>`） |
| Spring Boot | **4.1.1** parent |
| ORM | MyBatis-Plus `mybatis-plus-spring-boot4-starter` |
| DB | PostgreSQL + Flyway |
| 图 | `jgrapht-core`（domain） |
| LLM 依赖 | langchain4j / langgraph4j 在 BOM/依赖管理中；**plans 标注勿随意启用** |

### 2.3 Flyway（`api/aiditto-app/.../db/migration/`）

V1 auth → V2 onboarding/profile → V3 photo/place → V4 block → V5 week_match → V6 ai_taste_recall → … → V13 matching_consent → V14–V17 relationship_profile* → V18–V21 feedback/learning → V22–V23 group_evaluation → V24–V25 erasure → **V26 v5_knowledge_foundation（draft）**。

V26 表：`v5_evidence`, `v5_claim`, `v5_knowledge_snapshot`。注释明确：**Consumers are empty in M01**；向量不得作为已确认事实唯一来源。

**不改历史 migration。**

### 2.4 冻结匹配核心

| 类 | 路径 | 备注 |
| --- | --- | --- |
| `MatchingSolver` | `aiditto-domain/.../matching/MatchingSolver.java` | 冻结 |
| `Scorer` | `.../matching/Scorer.java` | 冻结 |
| `BlossomMatcher` | `.../matching/BlossomMatcher.java` | 冻结 |
| `WeekRunner` | `aiditto-app/.../match/WeekRunner.java` | 冻结 |
| `RecallPipeline` | `aiditto-app/.../recall/RecallPipeline.java` | 存在；与 WeekRunner 接线需单独审计 |

### 2.5 Controllers（实查）

`AccountController`, `AuthController`, `BlockController`, `MatchingConsentController`, `AdminMatchController`, `DemoController`, `MatchController`, `MatchLabController`, `OnboardingController`, `PhotoController`, `PlaceController`, `ProfileController`, `ProfileDiagnosticController`, `VoiceController`。

**未见** 生产级 V5 Message Ditto / Invitation / Date / Personal Learning / Evaluation 专用 Controller。

### 2.6 M01 已落地代码

| 资产 | 路径 | 状态 |
| --- | --- | --- |
| `ModelGateway` | `cn.aiditto.gateway` | facade；paid kill switch |
| `KnowledgeTrust` / `KnowledgeDimension` | `domain.knowledge` | stub + 单测 |
| `ProductIntegrationMode` V5 stubs | domain.integration | V5_PILOT/SHADOW fail-closed |
| H5 consent | `web/src/app/MatchingConsentPage.tsx` | 对接既有 consent API |
| V26 SQL | 见上 | draft |

### 2.7 配置门禁

- `application.yml`：`INTEGRATION_MODE` 默认 `LEGACY_ONLY`；注释写明 V4/V5 SHADOW/PILOT fail startup。
- `application-prod.yml`：`mode: LEGACY_ONLY`。
- Qdrant URL 可配；权威仍为 PG。

### 2.8 前端

Vite + TS；e2e/Playwright；onboarding 相关页面与 consent 页存在。Message Ditto 产品页 **未形成闭环**（scope 中为 NEW）。

### 2.9 CI / 部署

- CI：`.github/workflows/v4-ci.yml`
- 仓库内未见完整 k8s 清单作为本轮审计重点；部署细节见运维文档（OPEN 项保留）

## 3. M00 / M01 状态判定

| 里程碑 | plans 自称 | 实查结论 |
| --- | --- | --- |
| M00 | complete | **成立**：`plans/v5`、规则、分支策略、研究暂停指针 |
| M01 | complete；ready for M02 | **脚手架成立，产品能力未成立**：Gateway/Consent UX/V26/知识 stub 在；**无知识消费者、无确认闭环、无 V5 匹配** |
| M02 | PROJECT-STATUS 指向下一步 | **R09 否决盲目续作**：R08-B 已在 M01 之后收口，R10 须先架构同步与安全再基线 |

不默认 M00/M01「达标可上线」。仅默认：控制面与脚手架可作为 R10 起点资产。

## 4. 研究资产（research 分支）

| 区域 | 内容 |
| --- | --- |
| `research/product-first/` | R01–R07、V5 roadmap、conversations |
| `research/product-first/r08-b/` | Python 研究运行时、datasets、reports、schemas |
| `r08-b/src/decision_b05` | B05 合成决策（RESEARCH_ONLY） |
| `r08-b/src/learning_b06` | B06 合成学习（RESEARCH_ONLY） |
| Reports | B03–B06 收口、漏斗/数据集/反馈合同、R09 backlog |

付费实验本轮：0；训练：0；不重跑 R08-B。

## 5. V3 / V4 历史要点

- V3：taste recall、embedding、部分反馈学习表（V6–V21）— 可参考，不可静默写入 V5 权威知识。
- V4：domain 下 `*/v4` 包、Match Lab、离线里程碑文档 `docs/v4/*` — **RESEARCH_ONLY / 模式库**；生产集成保持 LEGACY_ONLY。
- 账户擦除任务表存在，但外部 DONE 语义曾标 NOT_READY（见工程 REUSE-MATRIX）— 规模化前必修。

## 6. 缺口对照 V5 生产产品

| 能力 | 工程现状 |
| --- | --- |
| 注册身份/资格 | 部分 REUSE |
| 隐私多用途授权 | MATCH consent 有；PERSONAL/GLOBAL 训练同意 **缺** |
| Onboarding→可信 Claim 确认 | NOT_READY（V26 空消费者） |
| Message Ditto | NOT_READY |
| 漏斗 L0–L6 生产 | NOT_READY（研究 Python 有合成） |
| 全局匹配生产隔离求解 | NOT_READY（冻结 Blossom 不可改作 V5 主链默认） |
| 邀请/约会状态机 | NOT_READY（研究有合成状态机） |
| 个人/全局学习平台 | NOT_READY |
| 成本账本/任务预算 | Gateway 初级；完整账本 NOT_READY |
| 评价门禁自动化 | NOT_READY |

## 7. OPEN_AUDIT

| ID | 项 |
| --- | --- |
| OA-01 | `RecallPipeline` 与生产 WeekRunner 的实际接线覆盖率需 IT 证据补强 |
| OA-02 | 生产部署拓扑（主机/容器/备份）文档与实机一致性未在本轮逐主机核验 |
| OA-03 | SMS 运营商路径可用性 |
| OA-04 | langchain4j/langgraph4j 是否被任何生产路径反射引用 |
| OA-05 | master 与 master_agent_v4 功能差集对 LEGACY 演示的影响 |

## 8. 审计结论

1. 远端工程分支真实存在，M00/M01 是**控制面 + 脚手架**，不是 V5 产品完成。  
2. 冻结求解器与 LEGACY_ONLY 仍是正确安全默认。  
3. R08-B 研究合同足以驱动 R09 设计，但不可把合成机制写成生产效果。  
4. R10 起点应为 **架构同步与再基线**，而非默认 `plans/v5` 旧 M02 文案。
