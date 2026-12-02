# R09 部署与运维

状态：`ARCHITECTURE_DESIGN`（待 ChatGPT 审查 + 负责人确认）  
门禁：Semantic Accuracy=`UNRESOLVED` · Product Effectiveness=`NOT_RUN` · Production Release=`NO-GO`  
集成默认：`LEGACY_ONLY`（`application.yml` 的 `aiditto.integration.mode`，环境变量 `INTEGRATION_MODE`；生产 `application-prod.yml` 写死 `LEGACY_ONLY`，环境名 `production`）

原则：MVP 用已经在跑的单进程 API + PostgreSQL。缓存、向量、独立 worker、独立网关进程只在负载或隔离要求出现后增加。增加组件不能把派生存储变成同意、匹配或反馈的权威。

## 1. 环境

```mermaid
flowchart LR
  Local["local 开发"] --> CI["CI aiditto_s01_test"]
  CI --> Isolated["isolated 集成测试"]
  Research["research Python r08-b"] --> Isolated
  Isolated --> Staging["staging 未证实"]
  Staging --> Prod["prod LEGACY_ONLY"]
  Local -.->|"禁止"| Prod
  Research -.->|"禁止"| Prod
```

| 环境 | 证据 | 数据库 | 模型 | 匹配 |
| --- | --- | --- | --- | --- |
| local | 开发者机器 | 本地 PostgreSQL；若开测试模式，库名须符合隔离规则 | 网关 mock / `paid-calls-enabled=false` | 默认 `LEGACY_ONLY`。不连生产库 |
| CI | `.github/workflows/v4-ci.yml` | 作业内 Postgres 16，库 `aiditto_s01_test`，用户 `aiditto_ci`，密码为 `run_id-run_attempt` 并 mask | 测试不要求付费调用 | 跑发布安全与遗留 IT，不启用 V5 生产匹配 |
| integration | `V4_INTEGRATION_TEST` 或 `V4_SHADOW_TEST` | 仅 `local`/`ci`/`isolated` + 非 prod profile + 隔离库名 | 不打开真实模型 | 影子表不进生产 `match`、发布或通知 |
| research | `research/product-first/r08-b` | 运行目录 JSON，不写生产库 | B06-02 外部调用 0、训练 0 | `publishesMatch=false` |
| staging | **仓库内无现成定义** | `OPEN_DECISION-STAGING` | 默认仍不付费 | 即使拓扑像生产，V5 发布仍 NO-GO |
| prod | `application-prod.yml` | `DB_URL` 必填，Flyway `clean-disabled: true` | `LLM_MODE` 默认 live，但 V5 网关付费开关仍应保持 false，直到单独预算验收 | `LEGACY_ONLY`，`relationship-profile.processing-enabled: false` |

`V4_SHADOW` 与 `V4_PILOT` 不能启动。缺省和空白模式都是 `LEGACY_ONLY`。

研究进程与生产进程不共享数据源配置。研究文档中的合成 cohort（160 用户等）不是预发数据。

## 2. 现有 CI 在约束什么

`v4-ci.yml` 名称即 V4 质量门，触发分支是 `master_agent_v4` 与一系列 `feature/v4-*`，以及针对 `master_agent_v4` 的 PR。**不包含** `feature/v5-engineering`，也不包含 `research/r08-b-model-validation`。

作业要点（`ORIGINAL_PRODUCT_EVIDENCE`）：

| 项 | 事实 |
| --- | --- |
| 权限 | `contents: read`。集成作业另写 step summary |
| 并发 | 同 ref 不取消进行中的运行 |
| 领域测试 | `api` 下 `mvn -B -pl aiditto-domain test`，Java 17 Temurin |
| 集成测试 | `mvn -B -pl aiditto-app -am verify`，指定 `PublishSafetyIT`、`ConsentLegacyIT`、`LegacyProductModeIT`、`ShadowRunnerClosedTest` 等 |
| 数据库 | 仅作业生命周期内的 Postgres 16。无生产凭据 |
| 日志 | 失败摘录丢弃含 password、jdbc、api-key、bearer 的行 |
| 完成条件 | 必需 IT 方法没跑也失败 |

因此：CI 绿不能证明 V5 产品有效，也不能证明 `feature/v5-engineering` 已被此工作流覆盖。`OPEN_DECISION-CI-SCOPE`：R10 执行期应另建 v5 工作流或扩展触发分支；首个执行包默认不改 `v4-ci.yml`，避免把 V4 门禁和 V5 启用绑在同一次编辑里。

应用层测试在 `api/` 下执行并带 `-am`，避免用旧的已安装领域包（`AGENTS.md`）。

## 3. 组件

### 3.1 MVP（现在就够用的形态）

| 组件 | MVP | 权威？ |
| --- | --- | --- |
| API | 现有 Spring Boot 单体（ADR-001 模块化单体，工程计划） | 业务事务在这里提交 |
| PostgreSQL | 用户、同意、问卷、遗留匹配、V26 知识草案 | **是**。同意、匹配、反馈、知识以库为准 |
| 模型网关 | 进程内 `ModelGateway` 包装 `LlmGateway`。默认拒绝付费 | 否。调用记录将来以库内账本为准 |
| 管理 | 同一 API 的 `/api/admin` 与 H5 `/ops`、`/match-lab` | 否 |
| 日志 | 生产文件 `/logs/aiditto-api.log`，单文件 20MB，保留 7 份 | 否。日志不是审计原件 |

不在 MVP 默认启动：Redis、Qdrant、独立 worker、独立模型网关进程、独立训练器。

### 3.2 何时才加

| 信号 | 才考虑 | 仍然禁止 |
| --- | --- | --- |
| 读多写少的热点页延迟 | Redis 作缓存 | 用 Redis 存同意、匹配结果、反馈的唯一副本 |
| 召回需要相似检索 | 向量索引，由 PostgreSQL 快照派生 | 向量命中当作已确认事实；调用生产 Qdrant |
| 抽取或 Ditto 超时拖垮请求线程 | 异步 worker + 租约（可复用 V17 抽取租约模式） | worker 在事务外先记成功 |
| 模型费用需要硬顶 | 网关账本表 + 告警 | 无账本仍放行 |
| 求解超时 | 连通分量与可终止求解（R09-08），先算法后扩容 | 用 Top-K 截断假装完整最优 |

`OPEN_DECISION-JDK`：CI 与现工程是 Java 17。R08-B 移交写 Java 21 + Spring Boot 为候选。升级不在首包，也不因升级打开匹配。

## 4. 数据与备份

- Flyway 历史迁移 V1–V26 不改。V26 是知识草案且消费者为空。新表用新版本号，在对应里程碑评审后才添加。
- 生产 `clean-disabled: true`。禁止用 clean 修数据。
- 账号删除在 `LEGACY_ONLY` 不擦 V4 行。运维不能手工把「行还在」改成「已删除」的成功标记。
- 备份：仓库没有生产备份作业的证据。`OPEN_DECISION-BACKUP`：在任何新的真实用户知识写入（晚于首包，见 R10-M2）之前，要有 PostgreSQL 的可恢复备份与恢复演练记录。研究 JSON 目录用 git 冻结，不代替数据库备份。
- 备份与 `DATA_KEY` 分开保管。恢复演练使用隔离库，不指向生产应用。

## 5. 可观测

MVP 保留现有日志滚动。R10 在运维里程碑补齐，而不是第一天上一套平台。

| 需要看见的事 | MVP | 规模化时 |
| --- | --- | --- |
| 请求失败 | 应用日志 + 问题码 | 按 `code` 聚合 |
| 遗留跑批 | `db.audit` 与周指标 | 仍不作为 V5 发布证据 |
| 任务追踪 | 抽取租约已有；V5 尚无 | 每个网关调用一个 `traceId`，账本与审计共用 |
| 模型成本 | **无账本** | 日累计超阈值告警；告警只读账本 |
| 匹配质量 | 不能用合成分冒充 | 评价运行单独仪表，三类指标不合并 |
| 安全门 | 启动日志打印集成模式 | `/ops` 读 `safety-gates`。模式若不是 `LEGACY_ONLY` 且环境像生产，启动失败 |

成本告警的金额阈值是 `OPEN_DECISION-BUDGET-NUMBERS`。未填阈值时，设计取失败关闭（不允许付费），而不是默认一个大额度。

日志字段：时间、级别、traceId、userId 哈希或内部 id、动作、结果码。不包含令牌、验证码、提示词、自由文本反馈。

## 6. 发布与回滚

| 动作 | 规则 |
| --- | --- |
| 配置 | 生产模式只能源自 `application-prod.yml` 的 `LEGACY_ONLY`。环境变量不能在生产把模式改成影子或试点 |
| 迁移 | 向前兼容的新版本。不改已发布迁移。失败则停止应用，不 clean |
| 应用回滚 | 回滚二进制。不回滚已撤回的同意，不把旧数据集重新标成可训练 |
| 模型 | 没有生产模型赢家。网关路由变更要有账本与允许表差异。关闭付费是默认回滚 |
| 功能开关 | V5 匹配发布开关默认不存在。研究 `publishesMatch` 不能由请求参数打开 |

演示重置、合成装载只在非生产。生产镜像不包含默认演示码。

## 7. 值班时怎么判断「没有发生产匹配」

同时为真才算 V5 未发布：

1. 生产配置模式是 `LEGACY_ONLY`；
2. `publishesMatch=false`（研究与 V5 运行记录）；
3. 没有新的生产 `match` 行来自 V5 运行 id；
4. 通知通道没有 V5 文案；
5. 网关账本付费次数为 0，或付费开关为 false 且拒绝次数可解释。

遗留周匹配若仍由管理员 `POST /api/admin/match-runs` 发布，那是遗留产品路径，要在值班记录里与 V5 分开写。`OPEN_DECISION-LEGACY-ADMIN-PUBLISH`：是否在预发禁用该按钮，不在本文改代码。

## 8. 与研究运行的边界

B06-02 命令在 `research/product-first/r08-b` 用 `PYTHONPATH=src` 执行，产物在 `datasets/b06-02/runs/`。运维不把这些命令放进生产 cron，不把运行目录挂到生产容器当库。

重跑研究不是部署步骤。R09 架构轮次不重跑 B03–B06。

## 9. 本轮明确不做

- 不改工作流，不配生产主机，不写备份脚本，不打开付费。
- 不增加 Redis / 向量 / worker 的生产依赖。
- Production Release 保持 **NO-GO**。
