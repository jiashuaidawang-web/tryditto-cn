# R09 Existing Asset Audit

版本：`r09-existing-asset-audit-0.2`  
日期：`2026-12-02`  
状态：`DESIGN_FOR_REVIEW`  
写作分支：`research/r08-b-model-validation` @ `71f0c3dbd7594b7de6a06882655c6a66bb9d7030`  
证据类说明见 [README.md](README.md)。本文件只审计已存在的仓库事实，不改生产代码，不合并，不推送，不改冻结的 R08-B 报告。

方法：在研究分支工作区执行 `git rev-parse` / `git log` / `git ls-tree` / `git show` / `git grep`，对照 `feature/v5-engineering` 提交内容与研究分支工作区。本地 `origin/feature/v5-engineering` 引用与给定 SHA 一致。本轮没有再发起网络 `ls-remote`，也没有把 README 里的计划句当成代码已经完成。

---

## 0. 审计结论（先读）

1. M00 控制面已经交付。M01 是基础脚手架：Model Gateway facade、匹配授权 H5、知识信任 stub、集成模式 stub、Flyway 草案。对应表的 Java 消费者是空的。
2. `plans/v5/PROJECT-STATUS.md` 写着 M01 complete、ready for M02。该句写于 R08-B 收口之前。R09 不把它当成下一执行项。R10 首包应是架构同步与安全再基线。
3. 生产门禁保持 R08-B 收口值：Semantic Accuracy `UNRESOLVED`，Product Effectiveness `NOT_RUN`，Production Release `NO-GO`，`publishesMatch=false`，`finalRecommendation=false`。
4. 冻结类 `MatchingSolver`、`WeekRunner`、`Scorer`、`BlossomMatcher` 仍在，分类 `REUSE_AS_IS`。V5 决策图若需要不同的求解合同，走新的可隔离求解设计，不改这四个类。
5. 研究分支与工程分支各自占用了版本号 V26，文件内容不同。历史 migration 不改。合并线必须使用新版本号。这是 `OPEN_DECISION` OD-08。

---

## 1. 分支与提交

| 分支 | SHA | 证据类 | 说明 |
| --- | --- | --- | --- |
| `research/r08-b-model-validation` | `71f0c3dbd7594b7de6a06882655c6a66bb9d7030` | 仓库事实 | 本轮写作分支。`71f0c3d research: implement B06-02 global learning and close R08-B`。本地与 `origin/research/r08-b-model-validation` 跟踪一致 |
| `feature/v5-engineering` | `5e2f0e23a01995908a1ee68d0f6decdfde72410b` | 仓库事实 | 本地与 `origin/feature/v5-engineering` 同 SHA。`5e2f0e2 feat(v5): establish M00 control plane and M01 foundation scaffold`（2026-12-01） |
| `master_agent_v4` | `c101a04bbc5b75c5ca255297e92a7271ebdc8dce` | 仓库事实 | 存在。`c101a04 fix: leave the optional voice page through its own home button`。工程分支相对它超前 **1** 个提交 |
| `master_agent_v3` | `c74921b527166bdef9e3577cf55338170377cdde` | 仓库事实 | 存在。本地与 `origin/master_agent_v3` 引用都在 |
| `master` | `11d3c170987a4125caefd893eeec971a26dc84fc` | 仓库事实 | `origin/HEAD` 指向 `origin/master`。本轮不合并 |

`git rev-list --count master_agent_v4..feature/v5-engineering` = 1。超前提交只包含 `plans/v5`、`.cursor/rules/v5-*.mdc`、`cn.aiditto.gateway`、知识领域 stub、`ProductIntegrationMode` 的 V5 枚举、`V26__v5_knowledge_foundation.sql`、`MatchingConsentPage` 及相关前端接线。提交说明写明生产保持 `LEGACY_ONLY`。

研究分支含 R08-B Python 与报告，工程分支从 `master_agent_v4` 切出，二者不是快进关系。R09 文档写在研究分支；工程资产以 `5e2f0e2` 实查为准。

---

## 2. 运行时与模块

实查对象：`5e2f0e2:api/pom.xml`，以及研究分支工作区的 `api/pom.xml`（同一组版本号）。

| 项 | 实查 | 证据类 |
| --- | --- | --- |
| Parent | `aiditto-parent` `0.1.0-SNAPSHOT` | 仓库事实 |
| Modules | `aiditto-domain`、`aiditto-app` | 仓库事实 |
| Java | `17`（`<java.version>` 与 `<maven.compiler.release>`） | 仓库事实 |
| Spring Boot parent | `4.1.1` | 仓库事实 |
| ORM | `mybatis-plus-spring-boot4-starter` `3.5.18` | 仓库事实 |
| 数据库 | `application.yml` 注释写 PostgreSQL 16；JDBC 默认 `jdbc:postgresql://127.0.0.1:5432/aiditto` | 仓库事实 |
| Migration | Flyway，`schemas: public,sim` | 仓库事实 |
| 图算法依赖 | `jgrapht-core` `1.5.3`。`BlossomMatcher` 使用 JGraphT Blossom V | 仓库事实 |
| LLM BOM | `langchain4j` `1.23.0`、`langgraph4j-core` `1.9.9` 只出现在 `api/pom.xml` 依赖管理。Java 源码无对应 import | 仓库事实 |
| 测试 | `jqwik` `1.10.2` | 仓库事实 |
| Maven 工作目录 | `api/`。应用层测试需 `-am`（`AGENTS.md`） | 仓库约束 |

`spring.threads.virtual.enabled` 在 `application.yml` 中为 `false`。这只说明当前配置，不构成升级 Java 的决定。

路线图 `research/product-first/V5-RELATIONSHIP-INTELLIGENCE-ROADMAP.md` 第 4 节把 Java 21 + Spring Boot 写成待 R09 的候选（`UNVERIFIED_SUGGESTION` / 早期候选）。R08-B 交接同样说 Java 21 + Spring Boot 仍为候选。R09 的现行基线是仓库里的 Java 17 与 Boot 4.1.1。升级另立迁移 ADR，见技术决策 OD-01。

---

## 3. Flyway：两条线的 V26 不是同一个文件

`master_agent_v4` @ `c101a04` 的版本化 migration 止于 `V25__erasure_task_identity.sql`。

### 3.1 工程分支（给定事实所在处）

`5e2f0e2` 新增 `V26__v5_knowledge_foundation.sql`。表：

| 表 | 角色 | 消费者 |
| --- | --- | --- |
| `v5_evidence` | 证据摘要、`content_digest` CHAR(64)、`revoked_at` | 空 |
| `v5_claim` | 维度、主谓对象、极性、认识状态、确认状态、生命周期、`evidence_ids` JSONB、`revision` | 空 |
| `v5_knowledge_snapshot` | `claim_ids`、`consent_version`、`content_digest`、按用户+修订唯一 | 空 |

SQL 注释写明：M01 消费者为空；向量不得作为已确认事实的唯一来源；未确认 claim 不是可信匹配输入。

Java 侧只有 `KnowledgeTrust.trustedForMatching` 与枚举 `EpistemicState`、`ConfirmationState`、`KnowledgeDimension`，另有 `KnowledgeTrustTest`。`git grep` 在 `5e2f0e2` 的 Java 中找不到 `v5_evidence` / `v5_claim` / `v5_knowledge_snapshot` 的读取或写入。证据类：仓库事实。

`plans/v5/milestones/M01-foundation.md` 任务 V5-M01-T004 的标题写成 “Flyway V27 knowledge tables draft”。实际落地文件是 V26。这是计划文本与提交的漂移，R09 以 SQL 文件为准。证据类：仓库事实。

V26 列上的检查约束是草案，不是已验收的领域模型：

- epistemic：`OBSERVED` / `INFERRED` / `UNKNOWN` / `CONFLICTED`
- confirmation：`UNCONFIRMED` / `USER_CONFIRMED` / `USER_REJECTED`
- lifecycle：`ACTIVE` / `SUPERSEDED` / `REVOKED` / `EXPIRED`

`KnowledgeTrust` 要求 `USER_CONFIRMED` 且 epistemic 为 `OBSERVED` 或 `INFERRED`。模型不能把自由文本候选写成可信匹配输入。这条规则是 stub 单测覆盖的领域断言，尚未被任何匹配读取路径调用。

### 3.2 研究分支（本写作工作区）

同一版本号是另一个文件：`api/aiditto-app/src/main/resources/db/migration/V26__shadow_match_run.sql`。它创建隔离的 `shadow_run` / `shadow_pair` 等影子表，注释写明这些行不是生产匹配、没有发布状态。证据类：仓库事实。

两条 V26 不能互相覆盖，也不能改已落地的 checksum。R09 的知识草案继续以工程分支那份 SQL 为设计输入；落到含影子 V26 的历史上时，知识表必须使用新的 Flyway 版本号。`OPEN_DECISION` OD-08。

V1–V25 在两条线上同名，视为已冻结历史：auth、onboarding/profile、photo/place、block、week match、taste/recall、sim、feedback、voice、matching consent、relationship profile、learning、group evaluation、erasure。不改历史 migration（`AGENTS.md`）。

---

## 4. 冻结匹配核心

| 类 | 路径（`5e2f0e2` 与研究分支均在） | 分类 |
| --- | --- | --- |
| `MatchingSolver` | `api/aiditto-domain/.../matching/MatchingSolver.java` | `REUSE_AS_IS` |
| `Scorer` | `.../matching/Scorer.java` | `REUSE_AS_IS` |
| `BlossomMatcher` | `.../matching/BlossomMatcher.java` | `REUSE_AS_IS` |
| `WeekRunner` | `api/aiditto-app/.../match/WeekRunner.java` | `REUSE_AS_IS` |

`WeekRunner.solve` 调用 `new MatchingSolver().solve(input)`。`WeekRunner.java` 中没有 `RecallPipeline` 引用。`RecallPipeline`、`QdrantRecallService`、`VectorSyncService` 存在于 `cn.aiditto.recall`，与周任务求解是两条代码路径。`docs/v4/risk-register.md` 已记录召回未进入周三发布链。这是源码与既有文档的一致观察，不是新的生产遥测。线上覆盖率仍属 OA-01。

`BlossomMatcher` 的类注释写明：JGraphT Blossom V 解的是最大权完美匹配，实现用倍图（复制点、零权配对边）把它变成一般图最大权匹配。该类因此已经表达“允许不配对”的遗留合同。它仍然是冻结实现。R08-B 的 G2 是 Python NetworkX `max_weight_matching(maxcardinality=False)`，报告写明不是生产 Blossom。两套实现的规模、超时、多用途容量与审计字段没有被证明等价。V5 决策图的求解器是新的可隔离设计，见技术决策 ADR-R09-009。证据类：仓库事实 + `RUN_EXPERIMENT`（G2 合成规模实验）。

---

## 5. 已有 HTTP 表面

`5e2f0e2` 上的 Controller：

| Controller | 包 |
| --- | --- |
| `AccountController` | `cn.aiditto.account` |
| `AuthController` | `cn.aiditto.auth` |
| `BlockController` | `cn.aiditto.block` |
| `MatchingConsentController` | `cn.aiditto.consent` |
| `AdminMatchController` | `cn.aiditto.match` |
| `DemoController` | `cn.aiditto.match` |
| `MatchController` | `cn.aiditto.match` |
| `MatchLabController` | `cn.aiditto.matchlab` |
| `OnboardingController` | `cn.aiditto.onboarding` |
| `PhotoController` | `cn.aiditto.photo` |
| `PlaceController` | `cn.aiditto.place` |
| `ProfileController` | `cn.aiditto.profile` |
| `ProfileDiagnosticController` | `cn.aiditto.relationship` |
| `VoiceController` | `cn.aiditto.voice` |

`MatchingConsentController` 提供 `GET/POST /api/me/matching-consent`。H5 `web/src/app/MatchingConsentPage.tsx` 在 M01 提交中新增，对接这条既有 API。

同一提交的 Java 树中没有 Message Ditto、Invitation、Date、V5 Feedback learning 的 Controller。这些不是“接口已齐、只差前端”。证据类：仓库事实。

领域包（`cn.aiditto.domain`）已有：`common`、`compatibility`、`consent`、`copy`、`feedback`、`geo`、`integration`、`knowledge`、`match`、`matching`、`matchlab`、`questionnaire`、`reasoning`、`recall`、`relationship`、`sim`、`slot`、`taste`、`voice`、`week`。其中 `knowledge` 是 M01 stub。`feedback` / `relationship` / `reasoning` / `recall` 是 V3/V4 资产，不是 V5 四引擎的生产实现。

应用包在 domain 之外还有 `ai`（`LlmGateway`）、`gateway`（M01）、`infra`、`integration`、`taste`。

---

## 6. M00 与 M01

### 6.1 M00 控制面：已交付

`plans/v5/` 含 `MASTER-PLAN.md`、`ARCHITECTURE.md`、`PRODUCT-SCOPE.md`、`MODEL-STRATEGY.md`、`REUSE-MATRIX.md`、`PROJECT-STATUS.md`、`DECISION-LOG.md`、`TASK-DEPENDENCIES.md`、`ACCEPTANCE-MATRIX.md`、`RISK-REGISTER.md`、`RESEARCH-BACKLOG.md`、`GIT-BRANCH-POLICY.md`，以及 ADR-001 至 ADR-005、M00/M01 里程碑与执行记录。`.cursor/rules/v5-architecture.mdc`、`v5-git-and-status.mdc`、`v5-research-protection.mdc`、`v5-safety-gates.mdc` 随同一提交进入工程分支。

这些文件是 **2026-12-01 的暂行工程计划**。R08-B 在 `71f0c3d`（2026-12-02）才收口。R09 在收口之后重定架构，暂行计划被沿用、收紧或替换，而不是自动升级为生产架构定稿。证据类：仓库事实；计划文本本身是当时的 `V5_AUTONOMOUS_DESIGN`。

### 6.2 M01 脚手架：已交付，消费者为空

| 资产 | 位置 | 实查状态 |
| --- | --- | --- |
| `ModelGateway` | `cn.aiditto.gateway.ModelGateway` | 按 `ModelTask` 路由到 `LlmGateway`。`paid-calls-enabled` 默认 false；live 且未放行则拒绝。不选择生产模型胜者 |
| `ModelTask` | 同包 | `knowledge.extract`、`ditto.chat`、`relationship.assess`、`date.suggest`、`feedback.understand`、`evidence.review`。枚举存在不等于这些任务已有产品调用方 |
| `KnowledgeTrust` 等 | `cn.aiditto.domain.knowledge` | stub + 单测 |
| `ProductIntegrationMode` | `cn.aiditto.domain.integration` | 见第 7 节 |
| 授权页 | `web/src/app/MatchingConsentPage.tsx` | 对接既有 consent API |
| V26 知识 SQL | 仅工程分支 | 草案，无消费者 |

`plans/v5/PROJECT-STATUS.md` 的 “ready for M02 / deterministic knowledge confirm loop” 描述的是 M01 提交当下的下一步愿望。R08-B 之后，知识确认闭环必须按 R09 的领域边界、授权绑定和 R09-01…25 再基线。盲目按旧 M02 文案开工，会把空表和 stub 当成已经对齐 B03/B06 的生产知识模型。

M00/M01 的工程验收在 `plans/v5/ACCEPTANCE-MATRIX.md` 里仍写 “In progress”。该矩阵同时写明 Model Intelligence `PARTIAL`、Product Effectiveness `NOT_RUN`、Production Release `NO-GO`。脚手架绿色测试（若有）只证明 facade 能加载，不证明语义准确或产品有效。

---

## 7. 集成、Match Lab 与生产配置

`ProductIntegrationMode`（`5e2f0e2`）枚举：

- `LEGACY_ONLY`（`parse` 对空值的默认）
- `V4_INTEGRATION_TEST`、`V4_SHADOW_TEST`
- `V5_INTEGRATION_TEST`、`V5_SHADOW_TEST`（注释：隔离工程测试，不发布匹配）

`V4_SHADOW`、`V4_PILOT`、`V5_SHADOW`、`V5_PILOT` 在 `parse` 中直接抛 `IllegalStateException`。`allowsProductionV4()` 与 `allowsProductionV5()` 恒为 false。`grantsFeedbackLearning()` 恒为 false。

`application.yml` 默认 `aiditto.integration.mode=${INTEGRATION_MODE:LEGACY_ONLY}`。`application-prod.yml` 把 `mode` 写成 `LEGACY_ONLY`，`environment: production`，`model-gateway.paid-calls-enabled: false`，`relationship-profile.processing-enabled: false`。

Match Lab：`aiditto.match-lab.enabled` 默认 false；注释写明生产 profile 即使开关为 true 也保持关闭，且需要 `local` / `ci` / `isolated`。与 `AGENTS.md` 一致。演示验证码 `demo-login-code` 不是生产管理员认证。

`aiditto.learning.enabled` 在本地 yml 默认 true，这是既有 V3/V4 口味学习开关，不是 V5 全局训练，也不是 `usableAsTrainingData=true`。V5 学习平台尚未存在。

---

## 8. 数据存储与派生索引

| 组件 | 实查 | R09 立场 |
| --- | --- | --- |
| PostgreSQL | 应用数据源与 Flyway 权威。`deploy/docker-compose.v3.yml` 描述 `aiditto-pg16:16`，文件头写明默认 compose 不拿它切走线上演示 | 权威 |
| Qdrant | `QdrantRestClient`、`V4QdrantStore`、`VectorSyncService` 存在。compose 中为 `aiditto-qdrant:1.12.5`，API 服务在 `cutover` profile 内，默认 `up` 不启动该 API | 派生索引，可重建 |
| Redis | `api/` 的 Java 与 yml 没有 Redis 客户端。compose 无 Redis 服务。字符串 “redis” 的检索命中来自 `cookingSignatureDish` 一类标识，不是运行时 | 不是权威；当前也不是依赖 |
| MySQL | `plans/v5/REUSE-MATRIX.md` 将 MySQL compose + mysqldump 标为 `DEPRECATED`。应用 yml 注释保留 MySQL migration 目录作对照 | 不是现行权威 |

compose 里的 `MATCH_AGENT_ENABLED`、`LEARNING_ENABLED`、`RECALL_ENABLED` 属于 v3 切流草稿环境，不是 V5 生产放行，也不是本轮已执行的部署。OA-02：本轮没有登录主机核对 `/opt/aiditto` 实机。

---

## 9. 前端与 CI

前端 `web/package.json`（`5e2f0e2`）：Vite 6、React 19、React Router 7、Zustand、Tailwind 4、TypeScript 5.7。脚本含 `dev` / `build` / Playwright 在 devDependencies。产品壳、onboarding 与 M01 授权页存在。Message Ditto 产品闭环不存在。证据类：仓库事实。ADR-005 将微信小程序放在 P1/P2，R09 维持 H5 为现行客户端，小程序时机仍是产品决策而不是已开工范围。

CI 文件：`.github/workflows/v4-ci.yml`，workflow 名 `V4 CI`，`setup-java` 为 Temurin 17，领域测试在 `api/` 执行 `mvn -B -pl aiditto-domain test`。`on.push.branches` 列出的是 `master_agent_v4` 与一组 `feature/v4-*`。文件中没有 `feature/v5-engineering`，也没有 `research/r08-b-model-validation`。因此“CI 文件存在”不等于“M01 提交已进入该 workflow 的推送触发器”。是否把工程分支纳入质量门，是后续工程决策，不在本轮改 workflow。

---

## 10. 研究资产（只读，RESEARCH_ONLY）

位置：`research/product-first/r08-b/` @ `71f0c3d`。

| 区域 | 内容 | 不得解读为 |
| --- | --- | --- |
| `src/decision_b05` | B05 合成决策、漏斗、NetworkX G2、交付/邀请/约会状态机研究 | 生产求解器或生产 API |
| `src/learning_b06` | B06 个人学习与全局训练数据合同的合成运行 | 已训练模型或可训练样本库 |
| `reports/R08-B-INTELLIGENCE-RESEARCH-CLOSE.md` | 四引擎收口 | 产品效果已运行 |
| `reports/R09-ENGINEERING-REQUIREMENTS-AND-BACKLOG.md` | R09-01…25 | 已验收 |
| `reports/B04-CLOSE-ARCHITECTURE-DECISIONS.md` | C1+C3、E0、E1 候选、E2/E3/E4 可选 | 生产模型胜者 |
| `requirements.txt` | 仍写 B01 不安装第三方包；解释器记录 Python 3.14.5 | NetworkX 已作为生产依赖锁定。B05 报告另记 NetworkX 3.4.2，与该文件未钉版本并存 |

R08-B 统一门禁（收口报告，不改写）：

| Gate | Status |
| --- | --- |
| Semantic Accuracy | `UNRESOLVED` |
| Product Effectiveness | `NOT_RUN` |
| Production Release | `NO-GO` |
| `publishesMatch` | `false` |
| `finalRecommendation` | `false` |
| R08-B Development Research | `CLOSED_WITH_LIMITATIONS` |

B05-02 合成规模（`RUN_EXPERIMENT`，外部模型调用 0）：N=10000 的 G2 在预冻结 top-800 子图上求解，`notCompletePoolOptimum=true`。这是 R09-07/R09-08 的输入，不是生产容量证明。B06 `usableAsTrainingData=false`。

原版产品可观察事实的索引在 `research/product-first/R01-original-product-evidence.md`（基线 `2b845abc85822cd33fe3df51556ad49a610dfa5e`）。该文件声明截图索引尚未逐文件复核，真实反馈与内部算法未确认。审计不把 R01 索引升级成算法证据。

---

## 11. V3 / V4 与现行产品的关系

- V3 壳：账号、问卷、照片、地点、拉黑、周匹配表、口味召回与部分反馈表。可复用为产品壳。口味学习与向量同步不得静默写入 `v5_claim`。
- V4：`docs/v4/*`、Match Lab、影子运行、领域中的 v4 模式。集成默认 `LEGACY_ONLY`。`V4_SHADOW` / `V4_PILOT` 不能启动。研究模式只允许在 `local` / `ci` / `isolated`、非生产 profile、隔离库。调用方传入的成功标志不等于外部存储已删除（`AGENTS.md`）。
- 关系画像加工：`relationship-profile.processing-enabled` 生产为 false。`ProfileDiagnosticController` 存在不等于 V5 关系引擎已交付。
- 账户擦除：V24/V25 有任务表。`plans/v5/REUSE-MATRIX.md` 将外部擦除 DONE 标为 `NOT_READY`。`docs/v4/risk-register.md` 记录 Qdrant 删除执行器 NOT_RUN，且 `fullyErased` 不因调用方成功标志而成立。规模化前仍是阻塞项。

---

## 12. 相对 V5 产品闭环的缺口

| 能力 | 工程现状 | 证据类 |
| --- | --- | --- |
| 手机号身份与账号壳 | Controller 与表已在 | 仓库事实。短信通道 OA-03，`NOT_READY` |
| 匹配用途授权 | API + H5 已在；fail-closed | 仓库事实 |
| `PERSONAL_LEARNING` / `GLOBAL_MODEL_TRAINING` 分用途授权 | 未见产品 API | 仓库事实。研究合同要求三分授权（`V5_AUTONOMOUS_DESIGN` + B06 `RUN_EXPERIMENT`） |
| Onboarding → 用户确认 → KnowledgeSnapshot | 表草案与信任函数在，无消费者 | 仓库事实 |
| Message Ditto | 无 Controller | 仓库事实 |
| 漏斗 L0–L6 | Python 合成研究有；生产包无 | `RUN_EXPERIMENT` vs 仓库事实 |
| 邀请双确认、约会方案、真实反馈学习 | 研究状态机有；产品 API 无 | 同上 |
| 模型预算账本 | Gateway 有任务允许列表与付费开关；无跨 run 预算账本 | 仓库事实。R09-05 未验收 |
| 万用户可终止全图求解 | B05-02 截断子图 | `RUN_EXPERIMENT`。R09-07/08 未验收 |

---

## 13. OPEN_AUDIT

| ID | 项 | 本轮已知 |
| --- | --- | --- |
| OA-01 | `RecallPipeline` 与生产周任务的流量关系 | 源码上 `WeekRunner` 不引用它。缺生产遥测 |
| OA-02 | 部署拓扑与主机一致性 | 只审计了仓库内 compose 与 yml，未登录主机 |
| OA-03 | 短信通道 | `plans/v5/REUSE-MATRIX.md` 写 SMS carrier `NOT_READY`。本轮未拨测 |
| OA-04 | langchain4j / langgraph4j | Java import 仅 pom 依赖管理。未做运行时反射扫描，结论维持“源码未引用，勿启用” |
| OA-05 | `master` 与 `master_agent_v4` 的产品差 | 只记录 SHA，未做功能差集评审 |
| OA-06 | `requirements.txt` 与 NetworkX 实际导入 | 文件未钉版本；B05 报告写 3.4.2。研究可复现性缺口，不影响“NetworkX 非生产求解器” |

---

## 14. 对后续文档的约束

- 复用分类以 [R09-REUSE-MATRIX.md](R09-REUSE-MATRIX.md) 为准，工程分支那份 `plans/v5/REUSE-MATRIX.md` 只作 2026-12-01 输入。
- 技术基线以 [R09-TECHNOLOGY-DECISIONS.md](R09-TECHNOLOGY-DECISIONS.md) 为准。
- 领域边界以 [R09-DOMAIN-ARCHITECTURE.md](R09-DOMAIN-ARCHITECTURE.md) 为准。空的 `domain.knowledge` 包不是十五个限界上下文已经落地。
- 产品旅程以 [R09-PRODUCT-ARCHITECTURE.md](R09-PRODUCT-ARCHITECTURE.md) 为准。已有 Controller 列表是旅程里“已有表面”的上限。
- Agent 形态以 [R09-AGENT-AND-WORKFLOW-ARCHITECTURE.md](R09-AGENT-AND-WORKFLOW-ARCHITECTURE.md) 为准。`ModelTask.DITTO_CHAT` 不是常驻 Agent 进程。
