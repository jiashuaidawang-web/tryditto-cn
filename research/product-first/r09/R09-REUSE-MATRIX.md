# R09 Reuse Matrix

版本：`r09-reuse-matrix-0.1`  
日期：`2026-12-02`  
状态：`DESIGN_FOR_REVIEW`  
输入审计：[R09-EXISTING-ASSET-AUDIT.md](R09-EXISTING-ASSET-AUDIT.md)  
对照：`feature/v5-engineering` @ `5e2f0e23a01995908a1ee68d0f6decdfde72410b` 的 `plans/v5/REUSE-MATRIX.md`（暂行，2026-12-01）。R09 在 R08-B `CLOSED_WITH_LIMITATIONS` 之后重分类。研究基线 `71f0c3dbd7594b7de6a06882655c6a66bb9d7030`。

分类词只使用下面几个，避免把“文件存在”写成“可以进入旧 M02”：

| 分类 | 含义 |
| --- | --- |
| `REUSE_AS_IS` | 保持实现。V5 调用或包装，不改源码 |
| `REFACTOR` | 允许在新边界内演进调用方式或适配器。不改冻结类，不改历史 Flyway |
| `RESEARCH_ONLY` | 研究、影子、实验或 Match Lab。不进入生产发布、通知或生产 `match` |
| `NOT_READY` | 有缺口或门未过。不能当成已交付能力 |
| `NEW` | V5 产品需要、仓库中尚无产品实现 |
| `DEPRECATED` | 不作为 V5 主干。保留只为对照或回滚 |

证据类：`ORIGINAL_PRODUCT_EVIDENCE` / `MECHANISM_HYPOTHESIS` / `V5_AUTONOMOUS_DESIGN` / `RUN_EXPERIMENT` / 仓库事实。仓库事实不单列成第六类；表中写“仓库事实”。

---

## 1. 总原则

1. 冻结匹配实现 `REUSE_AS_IS`：`MatchingSolver`、`WeekRunner`、`Scorer`、`BlossomMatcher`。`AGENTS.md` 同时要求不降低 S01 安全门槛。
2. 产品集成默认 `LEGACY_ONLY`。生产 profile 保持 `LEGACY_ONLY`。`V4_PILOT`、`V4_SHADOW`、`V5_PILOT`、`V5_SHADOW` 启动失败。测试模式不打开真实模型、生产匹配或真实反馈学习。
3. M00 控制面可复用为工程工作方式。M01 脚手架可复用为包名、facade 和草案表的起点。M01 的空消费者 **不是** 旧 M02（确定性知识确认闭环）的开工许可。R08-B 收口后的知识模型、授权绑定和 R09-01…25 尚未并入该脚手架。
4. Python `decision_b05` / `learning_b06` 整包 `RESEARCH_ONLY`。合成跑通不是生产模块。
5. `plans/v5` ADR-001…005 的方向多数被 R09 吸收，但其 “ready for M02”、里程碑文案中的 V27、以及研究尚未收口时的模型默认，都由 R09 替换或降为 `OPEN_DECISION`。

---

## 2. 矩阵

### 2.1 身份、壳与客户端

| 资产 | 分类 | 证据 | 用法 |
| --- | --- | --- | --- |
| `AuthController` / `AccountController` / 用户表 V1 | `REUSE_AS_IS` | 仓库事实 | 身份上下文的现有壳。擦除外部 DONE 另项 `NOT_READY` |
| 短信运营商通道 | `NOT_READY` | `plans/v5` 自述；本轮未拨测（OA-03） | 不把演示验证码写成生产认证 |
| `demo-login-code` / `DemoController` | `REUSE_AS_IS` 为演示 | 仓库事实；`AGENTS.md` | 只服务演示。不是管理员认证，不打开 V5 匹配 |
| `OnboardingController` / 问卷领域 `questionnaire` / V2 | `REFACTOR` | 仓库事实 | 保留采集流程。确认后的可信知识写入用户知识上下文，而不是把问卷 JSON 直接当 Claim |
| `ProfileController` / 照片 / 地点 V3 | `REUSE_AS_IS` 壳 | 仓库事实 | 用户资料与地点主数据。资料展示不等于六维知识快照 |
| `PhotoController` 与本地/accel 存储 | `REUSE_AS_IS` | 仓库事实 | 媒体不进向量权威。删除要走擦除任务，不由调用方成功标志代替 |
| `PlaceController` / `R__seed_places.sql` | `REUSE_AS_IS` | 仓库事实 | 地点种子可作约会可行性的候选数据。V5 约会状态机仍是 `NEW` |
| `BlockController` / V4 block | `REUSE_AS_IS` | 仓库事实 | 拉黑是同意与隐私上下文的硬输入。匹配与关系评估只读 |
| `VoiceController` / V12 | `REUSE_AS_IS` 为可选页 | 仓库事实（`c101a04` 仍在修语音页回家按钮） | 不升格为 V5 Message Ditto |
| `web/` Vite + React H5 | `REUSE_AS_IS` 壳 | 仓库事实；ADR-005 方向被 R09 吸收（`V5_AUTONOMOUS_DESIGN`） | 现行客户端。微信小程序不是 MVP 前置 |
| `MatchingConsentPage` + `GET/POST /api/me/matching-consent` | `REUSE_AS_IS` 匹配用途 | 仓库事实 | 只覆盖匹配同意。个人学习与全局训练的分用途授权是 `NEW` |
| 微信小程序 | `NEW` / 非 MVP | `plans/v5` ADR-005（暂行） | P1/P2。不在 R09 锁定工期 |

### 2.2 遗留匹配、召回、学习

| 资产 | 分类 | 证据 | 用法 |
| --- | --- | --- | --- |
| `WeekRunner` | `REUSE_AS_IS` | 仓库事实；`AGENTS.md` | 遗留周任务编排。V5 新流程不改这个类 |
| `MatchingSolver` | `REUSE_AS_IS` | 同上 | 遗留求解入口。`WeekRunner.solve` 直接调用它 |
| `Scorer` | `REUSE_AS_IS` | 同上 | 遗留打分。不把 V5 方向效用塞进这个类 |
| `BlossomMatcher`（JGraphT Blossom V + 倍图） | `REUSE_AS_IS` | 源码注释 | 遗留一般图最大权匹配实现。V5 决策图求解器另设计，即使数学目标相近也不改这个类 |
| `domain.week` / `domain.match` / 周表 V5（migration 号，不是产品 V5） | `REFACTOR` | 仓库事实 | 遗留周状态继续服务 `LEGACY_ONLY`。V5 的 CandidateSet、DeliveryReceipt 用新聚合，不复用周表当邀请或反馈 |
| `MatchController` / `AdminMatchController` | `REFACTOR` | 仓库事实 | 保留遗留运营入口。V5 发布、邀请、空匹配说明走新应用服务，避免一个 Controller 同时写两套真相 |
| `RecallPipeline` 与 `cn.aiditto.recall` | `REFACTOR` | 源码：周任务不引用它；`docs/v4/risk-register.md` | 可作结构化/向量召回的实现参考。接入 V5 L2 前要单独接线设计。当前对生产周发布是未接入 |
| Qdrant 客户端与 `V4QdrantStore` | `REFACTOR` | 仓库事实 | 派生索引。可删除可重建。不是同意、Claim 或匹配结果的权威 |
| V6–V9 embedding / taste hash / sim | `RESEARCH_ONLY` 或隔离 | 仓库事实 | `sim` schema 保持实验。不得把仿真用户写成真实关系质量 |
| V3 口味学习 V10、V18–V21 与 `TasteWriter` | `REFACTOR` 且隔离 | 仓库事实；本地 yml `learning.enabled` 默认 true | 这是旧反馈学习链。禁止静默写 `v5_claim` 或 V5 快照。V5 个人学习是 `NEW` |
| V22–V23 group evaluation | `RESEARCH_ONLY` | 仓库事实 | 不是 `GLOBAL_MODEL_TRAINING` 授权下的训练集 |
| 关系画像 V14–V17 与 `ProfileDiagnosticController` | `NOT_READY` | 生产 yml `processing-enabled: false` | 诊断与抽取租约可作参考。V5 关系评估聚合是 `NEW`，默认加工保持关闭 |
| `domain.reasoning` / `domain.compatibility` / `domain.copy` | `RESEARCH_ONLY` | 仓库事实；match copy 与 match agent 默认关闭 | 文案与精排实验不发布 V5 匹配。模型生成文案不是关系证据 |
| Match Lab 与 `docs/v4/*` | `RESEARCH_ONLY` | 仓库事实；`AGENTS.md` | 默认关闭。隔离环境才允许测试模式。不进入生产 `match` |
| 研究分支 `V26__shadow_match_run.sql` | `RESEARCH_ONLY` | 仓库事实 @ `71f0c3d` | 影子表不是生产匹配。不改这个已存在文件 |
| V24–V25 `account_erasure_task` | `NOT_READY` | 表已在；外部 DONE / Qdrant 删除执行器未完成（`docs/v4` 风险登记与 plans 复用矩阵） | 任务行可复用为擦除流程骨架。`fullyErased` 仍须执行器证据 |

### 2.3 M00 / M01 与模型入口

| 资产 | 分类 | 证据 | 用法 |
| --- | --- | --- | --- |
| `plans/v5` 控制面与 v5 Cursor rules | `REFACTOR`（工作方式可留，结论被 R09 取代） | 提交 `5e2f0e2` | M00 已交付。状态页中的 “ready for M02” 作废为执行信号 |
| ADR-001 模块化单体 | 方向吸收 | 暂行 ADR；R09 ADR-R09-001 | 保持 `aiditto-domain` + `aiditto-app`。允许以后把重计算拆到隔离 worker，而不是现在拆微服务 |
| ADR-002 默认无多 Agent | 方向吸收 | 暂行 ADR；B04 E1/E2 `RUN_EXPERIMENT` 有限制 | 见 Agent 文档。不启用 langgraph4j |
| ADR-003 Model Gateway | 方向吸收，实现未完成 | facade 已在 | 从 `cn.aiditto.gateway` 演进，不换框架 |
| ADR-004 PG 权威 / 向量派生 | 方向吸收 | 暂行 ADR + 现有库边界 | Redis 不在该 ADR 里，R09 单独写明 Redis 不是权威 |
| ADR-005 H5 优先 | 方向吸收 | 仓库事实 | 见上 |
| `LlmGateway`（`cn.aiditto.ai`） | `REFACTOR` | 仓库事实 | 唯一的模型传输适配。重试、熔断、mock 若已在该类，由 Gateway 复用而不是平行再写一套客户端 |
| `ModelGateway` / `ModelTask` / `ModelGatewayProperties` | `REFACTOR` | M01 源码 | 保留 facade 与付费开关。补预算账本、版本号、审计时改 Gateway 周围，不把业务发布写进 `call()` |
| `KnowledgeTrust` 与知识枚举 | `REFACTOR` | stub + 单测 | 信任谓词可留。维度枚举是否等于最终六维加外围，要在领域文档落地时核对，缺字段用新 migration，不改 V26 文件 |
| 工程分支 `V26__v5_knowledge_foundation.sql` | `REFACTOR` 的草案，文件本身冻结 | SQL 注释：consumers empty | 不改该文件。消费者按 R09 领域模型新写。若目标历史已有另一个 V26，草案改用新版本号（OD-08） |
| `ProductIntegrationMode` 含 V5 测试枚举 | `REUSE_AS_IS` 安全语义 | 源码：生产允许恒 false，PILOT/SHADOW 名字抛错 | 保持 fail-closed。新增模式必须同样拒绝生产放行，直到另有发布验收 ADR |
| `ProductIntegrationSettings` | `REUSE_AS_IS` | M01 提交中的小改动 | 配置绑定。生产 yml 固定 `LEGACY_ONLY` |
| langchain4j / langgraph4j BOM | `DEPRECATED` 未使用 | 仅 `api/pom.xml` | 不激活。OA-04 不做反射级绝对声明，源码未引用已足够禁止开工时顺手启用 |
| MySQL 部署路径 | `DEPRECATED` | plans 复用矩阵；应用 yml 注释 | PostgreSQL 是权威 |

### 2.4 研究栈与尚未存在的产品

| 资产 | 分类 | 证据 | 用法 |
| --- | --- | --- | --- |
| `r08-b/src/decision_b05` | `RESEARCH_ONLY` | R08-B 收口；`publishesMatch=false` | 合同、状态名、失败模式可翻译成生产不变量。代码不搬进 `api/` |
| `r08-b/src/learning_b06` | `RESEARCH_ONLY` | `usableAsTrainingData=false` | 训练门禁与切分合同是设计输入。不开始训练 |
| NetworkX 3.4.2 G2 | `RESEARCH_ONLY` | B05-02 报告 | 不是生产求解器。见 ADR-R09-009 |
| B03 claim-v2 / 语义实验 | `RESEARCH_ONLY` | 收口：Engineering PARTIAL；语义门 `UNRESOLVED` | 不把 40+48 次调用写成生产抽取器已验收 |
| B04 C1+C3、E0、E1 候选 | `RESEARCH_ONLY` 的架构候选 | `B04-CLOSE-ARCHITECTURE-DECISIONS.md`；对照是 `REFERENCE_RULE_OVERLAP` 不是人工金标 | 生产默认链可以按这个候选设计，但模型身份与效果门未过 |
| E2 / E3 / E4 | `RESEARCH_ONLY` 可选 | 开发样本上没有观察到必须进入默认链的严格增益 | 默认产品链路不串行这三档 |
| Message Ditto 产品 | `NEW` | 无 Controller。R01 未把内部对话算法列为已证实 | `ModelTask.DITTO_CHAT` 只是路由键 |
| 邀请 / 双方接受 | `NEW` | 无 API。R01 截图索引有“邀请”，索引本身未逐张复核；内部状态机未证实 | 研究 B05-03 合成状态机是 `RUN_EXPERIMENT`，可作不变量来源 |
| 约会计划 | `NEW` | 无 Date Controller。`date.suggest` 只是枚举 | 建议必须经人确认 |
| V5 反馈事件与个人学习 | `NEW` | 旧 feedback 表不是 B06 合同 | 旧表 `REFACTOR` 隔离；新平台另建 |
| 全局训练数据飞轮的生产存储 | `NEW` | B06-02 合成队列；正式训练 0 | 第一天可设计沉淀表。`usableAsTrainingData` 保持 false，直到授权、成熟度与撤回门验收 |
| 评价与运营（V5 审计台） | `NEW` 为主，Match Lab `RESEARCH_ONLY` | Match Lab 已在但默认关 | 不把 Match Lab 当成生产运营后台 |
| 独立求解 worker | `NEW` | 当前求解在应用进程内的冻结类 | 见 OD-02。未决定第一天就拆进程 |
| Redis | 不引入为权威 | 仓库无客户端 | 若以后作缓存，分类将是派生协调，现在没有可复用实现 |

---

## 3. 明确不复用的做法

| 做法 | 原因 |
| --- | --- |
| 修改四个冻结类以“顺便支持 V5 图” | 违反长期约束。遗留周匹配与 V5 决策图的发布对象不同 |
| 把 `plans/v5` 的 M02 当作 R10 第一张工单 | M01 无知识消费者；R08-B 的 R09-01…25 写在 M01 之后 |
| 把研究 exact 分数（E0 27/48、Hy4 30/48、Claude 32/48 等）写成产品效果 | 分母是开发对照，参照不是独立人工金标。Product Effectiveness `NOT_RUN` |
| 把合成 G2 选边数写成生产最优 | N=10000 是截断子图，`notCompletePoolOptimum=true` |
| 让 V3 `learning.enabled` 写 V5 快照 | 授权粒度、确认与 CAS 都不是同一条链 |
| 用 Qdrant payload 恢复同意或已确认事实 | 向量可丢。权威在 PostgreSQL |
| 把调用方的删除成功当成擦除完成 | `AGENTS.md` 与 V4 风险登记已禁止 |
| 启用 `V5_PILOT` 或把 `V5_SHADOW_TEST` 接到生产库 | 枚举已 fail-closed；测试模式还要求隔离环境 |

---

## 4. 复用成本（判断，不是排期承诺）

| 档 | 内容 | 证据类 |
| --- | --- | --- |
| 低 | 账号、授权页、H5 壳、Flyway 历史、冻结求解器原样留下 | 仓库事实 |
| 中 | Gateway 补审计与预算；问卷到 Evidence 的适配器；召回改为 L2 的可选通道；旧反馈表与新事件并存 | `V5_AUTONOMOUS_DESIGN` |
| 高 | 可信知识确认闭环、分用途授权、邀请/约会/学习的新聚合、可终止的池级求解、擦除执行器 | 研究缺口 R09-01…25 + 仓库缺口 |
| 禁止 | 重写 Blossom / WeekRunner 当高成本选项 | 不做。高成本求解需求用新隔离设计承担 |

---

## 5. 和暂行矩阵的差异

`plans/v5/REUSE-MATRIX.md` 写 “Migration cost: low for shell reuse; medium for knowledge + consent UX; high if rewriting frozen solver (forbidden)”。R09 同意后半句，并补充：

- 知识与授权的“中等成本”只覆盖 M01 已经碰到的 UX 与草案表。R08-B 要求的快照绑定、逐用户授权、撤回与重放使知识/学习成为高成本新平台，而不是草案表上加几个 Mapper。
- “Current milestone ready for M02” 不进入本矩阵的状态列。
- NetworkX、Python 包、研究分支影子 V26 在暂行矩阵里没有单列。这里明确 `RESEARCH_ONLY`。

---

## 6. OPEN_DECISION（复用相关）

| ID | 议题 | 在本矩阵中的临时立场 |
| --- | --- | --- |
| OD-02 | V5 求解器放在进程内新包，还是独立 worker | 两类都不得修改冻结 Blossom。默认设计成可隔离，首切分点未定 |
| OD-07 | 遗留周匹配何时对演示用户停用 | 停用时间表未定。停用前 `LEGACY_ONLY` 继续走冻结链 |
| OD-08 | 知识表 migration 版本号 | 工程分支草案占用 V26；研究分支 V26 是影子表。合并时新号，不编辑旧文件 |
