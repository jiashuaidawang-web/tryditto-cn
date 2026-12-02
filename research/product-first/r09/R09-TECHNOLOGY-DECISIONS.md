# R09 Technology Decisions

版本：`r09-technology-decisions-0.1`  
日期：`2026-12-02`  
状态：`DESIGN_FOR_REVIEW`（架构决定，不是生产放行）  
研究基线：`research/r08-b-model-validation` @ `71f0c3dbd7594b7de6a06882655c6a66bb9d7030`  
工程基线：`feature/v5-engineering` @ `5e2f0e23a01995908a1ee68d0f6decdfde72410b`  
R08-B：`CLOSED_WITH_LIMITATIONS`。Semantic Accuracy `UNRESOLVED`。Product Effectiveness `NOT_RUN`。Production `NO-GO`。`publishesMatch=false`。`finalRecommendation=false`。

本文件吸收 `plans/v5/adr/ADR-001` … `ADR-005` 的方向，并在 R08-B 收口之后改写其效力。那些 ADR 是 2026-12-01 的暂行工程计划。下文 ADR 编号使用 `ADR-R09-*`，避免和旧编号混成同一次决议。

尚未关闭的选择写为 `OPEN_DECISION`。未验证的模型、阈值、聚合臂和求解规模不在本文件锁死。

---

## 1. 决定一览

| ID | 标题 | 状态 |
| --- | --- | --- |
| ADR-R09-001 | 模块化单体，重计算以后可拆隔离 worker | 接受 |
| ADR-R09-002 | 维持 Java 17，升级另立迁移 ADR | 接受 |
| ADR-R09-003 | Spring Boot 4.1.1 为现行 parent | 接受 |
| ADR-R09-004 | PostgreSQL 为权威；Flyway 不改历史 | 接受 |
| ADR-R09-005 | Qdrant 只做可重建派生索引 | 接受 |
| ADR-R09-006 | Redis 不是权威，当前也不是运行时 | 接受 |
| ADR-R09-007 | Model Gateway 从 `cn.aiditto.gateway` 演进 | 接受 |
| ADR-R09-008 | 不锁定未经验证的 LLM | 接受 |
| ADR-R09-009 | 不锁定未经验证的求解器；NetworkX ≠ 生产 | 接受 |
| ADR-R09-010 | 保持 MyBatis-Plus Boot 4 starter | 接受 |
| ADR-R09-011 | 现行客户端是 Vite H5 | 接受 |
| ADR-R09-012 | 集成模式 fail-closed，生产 `LEGACY_ONLY` | 接受 |
| ADR-R09-013 | 默认不部署多 Agent 运行时 | 接受 |
| ADR-R09-014 | Python 研究栈不是生产栈 | 接受 |
| ADR-R09-015 | 发布事务与模型调用分开 | 接受 |
| ADR-R09-016 | `plans/v5` 的 M02 就绪声明被本轮取代 | 接受 |

---

## ADR-R09-001 模块化单体，可选隔离计算 worker

- 状态：接受
- 证据类：`V5_AUTONOMOUS_DESIGN`，依据是仓库现状与团队约束，不是规模实验结论

### 上下文

生产代码是一个 Spring Boot 应用：`api/aiditto-domain` 与 `api/aiditto-app`。同意、快照、匹配发布需要同一数据库里的事务。`AGENTS.md` 禁止在未验收时打开生产 V4/V5 匹配。R08-B 的万用户求解没有在完整稀疏图上跑完（B05-02：N=10000 的 G2 使用 top-800 截断，`notCompletePoolOptimum=true`，`RUN_EXPERIMENT`）。

### 决定

V5 MVP 与早期增长保持模块化单体。领域规则放在 `aiditto-domain`，应用服务、HTTP、Flyway、网关适配放在 `aiditto-app`。包按限界上下文划分，见领域文档。不把知识、关系、匹配拆成多个必须同时上线的微服务。

重计算（池级求解、批量 embedding 重建、离线评价）在设计上与请求线程分开：同步 HTTP 只接受命令和查询；长任务通过作业边界执行。作业可以先在同一进程内的调度器中运行。当超时、内存或故障隔离有了实测压力，再把求解或 embedding 移到独立进程的 worker。worker 仍使用 PostgreSQL 中的作业行与结果行，不另建一套业务权威。

### 后果

- 部署单元维持一个 API。CI 仍从 `api/` 跑 Maven。
- 新增上下文时用包和模块边界阻止循环依赖，而不是用网络调用假装解耦。
- `OPEN_DECISION` OD-02：第一个拆出进程的组件是求解器还是向量重建，现在不指定日期。设计要求是“可以拆”，不是“已经拆”。

### 放弃的方案

按引擎拆四个服务。运维和分布式事务成本在产品效果尚未运行时没有对等收益。该方案来自早期路线图里的候选表述，R09 不采用。

---

## ADR-R09-002 维持 Java 17

- 状态：接受
- 证据类：仓库事实。Java 21 是历史候选（路线图第 4 节、R08-B 交接），属 `UNVERIFIED_SUGGESTION`

### 上下文

`api/pom.xml` 在研究分支工作区与 `5e2f0e2` 上都是 `<java.version>17</java.version>`。`v4-ci.yml` 的 `setup-java` 也是 17。虚拟线程在 `application.yml` 中关闭。

### 决定

在没有单独的迁移 ADR 之前，生产与工程分支继续编译、测试、运行在 Java 17。语言升级不夹带在知识模型或匹配功能的提交里。

### 后果

- 新代码只用 Java 17 已有的语言特性。
- `OPEN_DECISION` OD-01：何时评估 Java 21。触发条件应是工具链或库的硬需求，而不是路线图里的候选句子。评估 ADR 需要写明 Boot、MyBatis-Plus starter、JGraphT、CI 镜像和冻结类字节码的兼容结果。

---

## ADR-R09-003 Spring Boot 4.1.1 为现行 parent

- 状态：接受
- 证据类：仓库事实

### 上下文

Parent 是 `spring-boot-starter-parent` `4.1.1`。MyBatis-Plus 使用 `mybatis-plus-spring-boot4-starter`，与该 parent 配套。

### 决定

现行框架版本就是 4.1.1。R09 不另选一套 Web 框架，也不为了研究脚本改 Python 服务来承载产品事务。

### 后果

- 升级 Boot 必须单独证明 starter 坐标仍然成立，尤其是 Boot 4 专用的 MyBatis starter。
- 业务规则仍放在 domain 模块，避免只能通过启动应用来测试不变量。

---

## ADR-R09-004 PostgreSQL 权威与 Flyway 历史

- 状态：接受
- 证据类：仓库事实 + `V5_AUTONOMOUS_DESIGN`

### 上下文

数据源、Flyway 和 V1–V25 都在 PostgreSQL 上。`application.yml` 注释写 PostgreSQL 16。`deploy/docker-compose.v3.yml` 构建 `aiditto-pg16:16`，且默认不把 API profile 当作已切流的生产（文件头说明）。权威业务状态包括身份、同意、资料、遗留周匹配、以及将来的 V5 知识、决策、邀请、反馈和学习。

工程分支 V26 是 `v5_evidence` / `v5_claim` / `v5_knowledge_snapshot` 草案，消费者为空。研究分支 V26 是 `shadow_match_run`。两边都已占用版本号。

### 决定

PostgreSQL 是唯一业务权威。确认后的知识、同意回执、匹配决策、邀请接受、约会确认、反馈原文和学习提案的生效，都以库内事务提交为准。

已应用或已提交的 Flyway 文件不修改、不重排、不改 checksum。知识草案的下一张表结构用新的 migration。`OPEN_DECISION` OD-08 只决定新文件的版本号应避开哪条历史，不决定去编辑 V26。

`public` 与 `sim` 继续分开。仿真 schema 中的行不能作为真实关系质量或训练正样本。

### 后果

- 需要审计、撤回和 CAS 的对象使用关系行，而不是只存在于模型上下文或向量 payload。
- 影子匹配继续写隔离影子表，不写生产 `match`。

---

## ADR-R09-005 Qdrant 是派生索引

- 状态：接受
- 证据类：仓库事实 + 暂行 ADR-004 的方向

### 上下文

仓库已有 `QdrantRestClient`、`VectorSyncService`、`V4QdrantStore`。compose 中的镜像标签是 `aiditto-qdrant:1.12.5`。V4 风险登记记录：向量同步状态 `pending` 不会被周任务消费；Qdrant 删除执行器 NOT_RUN；调用方的成功标志不能使 `fullyErased` 为真。

B04 的 C2 开放语义召回在等量信息对照里没有显示出相对 C1 的独立增益（路线图与 B04-CLOSE，`RUN_EXPERIMENT`，参照不是人工金标）。C2 因此不是默认发现通道。

### 决定

Qdrant 只保存可由 PostgreSQL 与版本化 embedding 作业重建的点。点的 payload 可以加速过滤，但同意、拉黑、已确认 Claim、快照修订和匹配结果以 PostgreSQL 为准。召回结果进入关系评估或匹配之前，必须用权威行重新检查资格。

C2 / 向量通道默认关闭，直到有预注册的增益与成本验收。`OPEN_DECISION` OD-03。

### 后果

- 索引损坏时的行为是降级到结构化候选或暂停发现，而不是用过期向量发布匹配。
- 擦除完成的定义包含派生索引的删除证据。在执行器验收前，账户规模化保持 `NOT_READY`。

---

## ADR-R09-006 Redis 不是权威

- 状态：接受
- 证据类：仓库事实。把 Redis 用作缓存是早期路线图候选（`UNVERIFIED_SUGGESTION`），`plans/v5` 产品范围将 Redis 放在 P1

### 上下文

`api/` 没有 Redis 客户端。`deploy/docker-compose.v3.yml` 没有 Redis 服务。现行协调手段是数据库行、Flyway 和进程内调度。

### 决定

匹配资格、同意、知识快照、候选集、求解结果、邀请接受、反馈和学习授权的权威都不放在 Redis。当前架构不引入 Redis。若以后用它做缓存、限流或短锁，缓存丢失必须只导致重算或回源，不能导致一次发布或一次同意被“记住”成唯一记录。

`OPEN_DECISION` OD-09：是否在 P1 引入 Redis。引入本身不改变本 ADR 的权威边界。

---

## ADR-R09-007 Model Gateway 从现有 facade 演进

- 状态：接受
- 证据类：仓库事实 + `V5_AUTONOMOUS_DESIGN`

### 上下文

`LlmGateway` 位于 `cn.aiditto.ai`。M01 增加 `cn.aiditto.gateway.ModelGateway`，按 `ModelTask` 改写 call point 后调用 `LlmGateway`。付费开关默认关闭：`aiditto.model-gateway.paid-calls-enabled` 默认 false，生产 yml 同样为 false。live 模式且未放行时抛错。`ModelTask` 的路由键是 `knowledge.extract`、`ditto.chat`、`relationship.assess`、`date.suggest`、`feedback.understand`、`evidence.review`。这些键没有产品消费者。

langchain4j 与 langgraph4j 只出现在 Maven 依赖管理，Java 源码未 import。

### 决定

生产模型调用继续走这条 facade，不并行引入第二套 LLM SDK。Gateway 的目标形态是：

- 任务允许列表与付费总闸（已有）
- 模型注册与 purpose 到供应商模型名的配置，配置变更可审计
- prompt 版本、模型版本、请求摘要、响应摘要、token 与费用
- 超时、并发、熔断（能复用 `LlmGateway` 的部分就复用）
- 跨运行累计的任务预算账本。新的 run id 不能把同一逻辑任务的预算清零（R09-05）
- mock 模式供 `local` / `ci` 使用

Gateway 返回模型输出。它不写 Claim、不写匹配、不写邀请接受、不写训练样本。那些写入发生在各自限界上下文，并且只在确定性门通过之后。

### 后果

- 缺预算账本和版本审计之前，Gateway 仍是脚手架。`REFACTOR`，不是完成。
- 激活 langchain4j 需要新的 ADR，并先证明现有客户端无法表达的具体缺口。现在没有这个缺口的证据。

---

## ADR-R09-008 不锁定 LLM

- 状态：接受
- 证据类：`RUN_EXPERIMENT`（有限制）+ 收口门禁

### 上下文

已记录的开发对照包括：E0 27/48；Claude 请求名 `claude-sonnet-4-6` 的 E1 32/48、E2 31/48；Hy4 Flash E1/E2 30/48。参照是 `REFERENCE_RULE_OVERLAP`，不是独立人工金标。提供方身份在研究记录中是 `PROVIDER_DECLARED` / `BACKEND_UNVERIFIED`。E3/E4 在该开发样本上相对已完成档位的严格四状态增益为 0。正式 Holdout 未做。Semantic Accuracy `UNRESOLVED`。国内 D02–D18 在停止回执后进入 backlog。

B04-CLOSE 的架构候选是：E0 必经，E1 风格单次双向为默认 LLM 候选，E2/E3/E4 可选，拒绝默认全串行。这是研究候选，`finalRecommendation=false`。

### 决定

R09 不指定生产模型供应商、模型名或温度。允许的产品设计是：

- 确定性映射与规则（E0 一类）可以在没有 LLM 时形成基线输出
- LLM 只生成候选：知识候选、关系评估候选、约会建议候选、反馈理解候选
- 服务端验证器决定候选能否进入下一步
- 任一模型失败时，系统保持未发布，不用中位数或 0 分填上“看起来完整”的效用（R09-06 / R09-19）

`OPEN_DECISION` OD-05：供应商与身份核验标准（合同主体、后端是否可核验、数据是否出境）。在该决定之前，生产付费开关保持关闭。

### 后果

- `ModelTask` 可以保留。默认模型配置保持空或 mock。
- 研究分数可以写进评价档案，不能写进发布说明当成准确率。

---

## ADR-R09-009 不锁定求解器；研究 NetworkX 不是生产实现

- 状态：接受
- 证据类：仓库事实 + `RUN_EXPERIMENT` + `V5_AUTONOMOUS_DESIGN`

### 上下文

生产遗留路径：`WeekRunner` → `MatchingSolver` → `Scorer` / `BlossomMatcher`。`BlossomMatcher` 使用 JGraphT `KolmogorovWeightedPerfectMatching`，并用倍图构造一般图最大权匹配（类注释，技术方案 §7.4）。这四个类冻结，`REUSE_AS_IS`。

研究路径：`decision_b05` 使用 NetworkX `max_weight_matching(maxcardinality=False)`，报告版本 3.4.2。协议写明不改生产 Blossom。N=10000 未做完整稀疏图最优。研究 `requirements.txt` 尚未钉住 NetworkX（OA-06）。

V5 决策图还要表达研究里已经出现、冻结类没有作为产品合同承接的约束：连通分量、可终止与超时、多用途边与共享容量、完整候选去留、空匹配作为合法结果、公平性与原始效用分报（R09-07、R09-08、R09-09、R09-10）。即便倍图技巧在数学上允许“不配对”，也不能据此把冻结 Blossom 改成 V5 主链，或宣称它已经满足这些约束。

### 决定

1. 遗留周匹配继续调用冻结实现。分类 `REUSE_AS_IS`。
2. V5 全局分配使用新的求解端口，输入是已经过资格门的带权一般图，输出是选择边、未选择边、空匹配、截断/超时标记和版本。端口实现必须可放到隔离 worker（ADR-R09-001），以便超时杀死计算而不拖垮 API 进程。
3. 在 R09-07/R09-08 验收前，不宣布某种算法为生产最优，也不把 G2 的合成选边数当作容量上限。
4. NetworkX 留在研究环境。生产服务不通过内嵌 CPython 调用研究脚本完成发布。

`OPEN_DECISION` OD-02：第一版端口实现是进程内 Java（可继续使用已有 JGraphT 依赖的新类，或另一种有终止证明的算法）还是独立 worker。两种都是新代码。OD-04：聚合臂（研究里的 HARMONIC 只是设计偏好）不在求解器 ADR 里锁定。

### 后果

- 新求解器的正确性要用冻结的小图 oracle 与不变量测试证明，测试夹具来自研究结论的重新表达，而不是把 Python 进程当成生产依赖。
- 近似或截断必须持久化 `notCompletePoolOptimum` 一类标志。带这个标志的结果不能说成全池最优，默认也不可进入生产发布，直到验收标准允许有界近似。

### 放弃的方案

直接改 `BlossomMatcher` 增加容量与超时。被长期约束拒绝。

把 NetworkX 服务化后当成生产求解器，因为它“已经跑过 N=10000”。那次运行不是全图最优，也没有生产事务、权限和可重复构建。拒绝。

---

## ADR-R09-010 MyBatis-Plus 保持为现行持久化方式

- 状态：接受
- 证据类：仓库事实

### 上下文

依赖管理使用 `mybatis-plus-spring-boot4-starter` `3.5.18`。现有表访问已经按这个栈编写。

### 决定

新的 V5 表继续用 MyBatis-Plus，与现有风格一致。领域不变量放在 domain 对象和数据库约束中，不放在 XML 动态 SQL 的隐式约定里。JSON 列（草案里的 `evidence_ids`、`claim_ids`）只保存本聚合拥有的标识列表；跨聚合的权威状态仍是被引用方的行。

### 后果

- 不引入第二套 ORM。
- 乐观锁 / CAS 使用显式修订列，与 V26 草案中的 `revision` 方向一致。消费者落地时如果发现草案缺列，加新 migration。

---

## ADR-R09-011 Vite H5 为现行客户端

- 状态：接受
- 证据类：仓库事实

### 上下文

`web/package.json` 是 Vite 6、React 19、React Router 7。M01 已把匹配授权页放进这个应用。产品范围里的小程序是 P1/P2 候选。

### 决定

V5 的第一套完整闭环做在现有 H5 上。页面是上下文的投影，不在浏览器里执行资格判断、求解或确认代签。浏览器提交的“我确认”必须绑定服务端提案摘要；只上传一段模型文本不能把确认状态写成 `USER_CONFIRMED`（R09-17）。

### 后果

- 小程序、管理端 SPA 不阻塞知识与匹配的领域模型。
- 前端可以展示空匹配、单方拒绝、授权过期和撤回。这些是产品状态，不是异常页脚注。

---

## ADR-R09-012 集成模式保持 fail-closed

- 状态：接受
- 证据类：仓库事实；与 `AGENTS.md` 一致

### 上下文

`ProductIntegrationMode.parse` 对空配置返回 `LEGACY_ONLY`，对 `V4_SHADOW`、`V4_PILOT`、`V5_SHADOW`、`V5_PILOT` 抛错。`allowsProductionV4/V5` 与 `grantsFeedbackLearning` 为 false。生产 yml 写死 `LEGACY_ONLY`。Match Lab 默认关闭，且生产 profile 不能靠打开开关启用。

### 决定

这套语义保持。`V4_INTEGRATION_TEST`、`V4_SHADOW_TEST`、`V5_INTEGRATION_TEST`、`V5_SHADOW_TEST` 只允许 `local`、`ci` 或 `isolated` 环境、非生产 profile、隔离数据库。影子结果只进影子表。测试模式不授予反馈学习、个人学习或群体学习同意，也不把操作者传入的成功当成外部索引已删除。

在 Production Release Acceptance 之前，不存在一种配置能让 V5 匹配对真实用户发布。

### 后果

- 新的模式名如果含有 PILOT 或生产 SHADOW 的含义，必须在 `parse` 里失败，直到有新的验收 ADR 显式加入枚举并保持默认关闭。
- `OPEN_DECISION` OD-07：演示用户继续走遗留周匹配的时间表。在该决定之前，遗留路径与 V5 草稿路径用模式和表隔离，不共用发布行。

---

## ADR-R09-013 默认没有多 Agent 运行时

- 状态：接受
- 证据类：`V5_AUTONOMOUS_DESIGN`；E2 相对 E1 在冻结开发集上没有稳定优势（`RUN_EXPERIMENT`，有限制）

### 决定摘要

逻辑上的 User Agent 是按用户保存的知识快照与服务策略，不是每人一个常驻 LLM 进程。关系、决策、学习同理：工作流、状态机和有界模型节点。确定性门拥有发布与同意。细节见 [R09-AGENT-AND-WORKFLOW-ARCHITECTURE.md](R09-AGENT-AND-WORKFLOW-ARCHITECTURE.md)。

不把 langgraph4j 从 BOM 里启用。

---

## ADR-R09-014 Python 研究栈不是生产栈

- 状态：接受
- 证据类：仓库事实 + 收口报告

### 决定

`research/product-first/r08-b` 的 Python 3.14.5 记录、`decision_b05`、`learning_b06`、数据集和报告保持研究资产。生产运行时是 Java 模块化单体。研究合同里的不变量要在 Java 领域测试中重新表达后才算工程实现。禁止 API 进程在发布路径上 shell 到研究脚本。

研究依赖（包括未钉版本的 NetworkX）不进入 `api/pom.xml`。

---

## ADR-R09-015 发布事务不包含一次未检查的模型调用

- 状态：接受
- 证据类：`V5_AUTONOMOUS_DESIGN`；对应 R09-12、R09-13、R09-14，以及暂行架构里的同类原则

### 决定

一次用户可见的匹配发布、邀请创建或知识快照生效，是数据库事务：比较并交换修订、写入回执、然后通过 outbox 发事件。模型调用发生在事务之外。事务提交失败则事件不入账，调用方看到的成功不能来自模型 HTTP 200。

同一幂等键的两次请求若正文摘要不同，拒绝第二次，而不是覆盖（R09-14）。

### 后果

- 长模型调用不占着行锁。
- 缓存的关系评估在使用前重读同意、拉黑和快照修订。修订不符则缓存失效。

---

## ADR-R09-016 暂行计划里的 “ready for M02” 失效

- 状态：接受
- 证据类：仓库事实（M01 空消费者；R08-B 收口日期晚于 M01）

### 上下文

`plans/v5/PROJECT-STATUS.md` 写 M01 complete、下一任务是 V5-M02 确定性知识确认。`plans/v5/milestones/M01-foundation.md` 把知识表写成 V27，提交里却是 V26。R08-B 在次日收口，并留下 R09-01…25。

### 决定

`plans/v5` 继续作为 M00 控制面的历史与工程分支上的工作协议来源，但产品架构、领域边界、技术基线和下一步工程顺序以 `research/product-first/r09/` 为准。下一步不是按旧 M02 文案在空表上接一个确认接口就算用户智能完成。R10 首包是把本套设计同步到工程分支的再基线：分支差异、V26 冲突、fail-closed 回归、以及哪些 stub 可以留。

### 后果

- 工程分支上的 PROJECT-STATUS 在被允许修改之前，仍是过时句子。R09 不回头改那个文件（它不在研究分支工作区，且本轮不改生产/工程代码）。
- 里程碑重新编号由 R10 路线文档承担。本 ADR 只取消“脚手架完成等于可以开工旧 M02”这一点。

---

## 2. OPEN_DECISION 索引

| ID | 议题 | 相关 ADR | 临时默认 |
| --- | --- | --- | --- |
| OD-01 | Java 17 还是以后升到 21 | 002 | 保持 17 |
| OD-02 | 求解/重建的进程内与 worker 切分点 | 001、009 | 端口可隔离；第一版位置未定 |
| OD-03 | C2 向量召回的默认开关 | 005 | 默认关 |
| OD-04 | 双向效用聚合臂与任何数值阈值 | 008、009 | 不锁定。研究 HARMONIC、40/60 只是合成压力参数 |
| OD-05 | 模型供应商与后端身份核验 | 007、008 | 生产付费关 |
| OD-06 | 敏感字段（族裔、政治、宗教等）在国内产品中的保留与展示 | 004、011 | 未决。R01 记录原版采集过这些字段；不自动成为国内 V5 的必采项 |
| OD-07 | 遗留周匹配的退役时间 | 012 | `LEGACY_ONLY` 继续 |
| OD-08 | 知识 migration 的新版本号 | 004 | 不编辑任一 V26 |
| OD-09 | 是否引入 Redis | 006 | 不引入 |
| OD-10 | `v4-ci.yml` 是否纳入 `feature/v5-engineering` | 003 | 本轮不改 workflow。文件存在但不触发该分支 |

---

## 3. 明确未决定、且禁止写成已决定的事项

| 事项 | 原因 |
| --- | --- |
| 生产模型胜者 | ADR-R09-008 |
| 效用公式、P1–P4 权重 | B05-01 标记 `ILLUSTRATIVE_NOT_LOCKED` |
| 漏斗候选配额 Base/Compact/Wide 的生产数字 | 研究配置，`UNVERIFIED_SUGGESTION` 若被写成最优配额 |
| 图数据库 | 无仓库证据，无研究增益证据 |
| 微服务网格 | ADR-R09-001 拒绝为 MVP 采用 |
| 正式训练框架与特征仓库产品选型 | B06 只证明了合成门禁。训练次数为 0 |
