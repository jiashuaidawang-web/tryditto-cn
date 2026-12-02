# R09 Technology Decisions

版本：`r09-technology-decisions-0.1`  
状态：`DESIGN_FOR_REVIEW`  
继承并扩展 `plans/v5/adr/ADR-001`…`005`（engineering @ `5e2f0e2`）。

核验原则：版本以仓库 pom/实查为准；官方兼容性未在本轮逐一联网复验的标 `OPEN_DECISION` / `PENDING_OFFICIAL_VERIFY`。

---

## ADR-R09-001 模块化单体（确认）

**决策**：MVP 与早期增长保持 **单可部署 Spring Boot 模块化单体**（`aiditto-domain` + `aiditto-app`），包边界按领域划分。

**备选**：
1. 微服务拆分知识/匹配/学习 — 拒绝：团队规模、事务一致性、现有 CI、部署成本。  
2. 单体 + 独立计算服务（匹配求解 / Embedding）— **保留为负载触发的迁移路径**。

**理由**：共享事务（授权/容量/邀请）、现有 Java 工程、AGENTS 约束、MVP 速度。

**不选微服务原因**：无证明的百万用户负载；跨服务 sag a 对邀请/容量过高。

**迁移条件**：全局求解 P95 超时、Embedding 回压、或团队/发布独立性需求出现时，先拆 **Matching Worker** 与 **Model Worker**，DB 仍先共享或 CDC。

**长期拆分边界**：Intelligence Infrastructure 异步执行、Global Learning 训练作业（永远离线）、向量索引重建。

---

## ADR-R09-002 语言与框架版本

| 项 | 决策 | 证据 |
| --- | --- | --- |
| Java | **维持 17** | `api/pom.xml` |
| Spring Boot | **维持 4.1.1** | parent version |
| 构建 | Maven，在 `api/` 执行；应用测试带 `-am` | AGENTS.md |

**OPEN_DECISION OD-01**：升 Java 21 — 仅当依赖与 Boot 4.1 官方矩阵确认且有回归窗口；非 R10-M0 必需。

路线图曾写 Java21 候选（`V5-RELATIONSHIP-INTELLIGENCE-ROADMAP.md`）= `UNVERIFIED_SUGGESTION` 相对当前工程。

---

## ADR-R09-003 数据权威

| 存储 | 角色 |
| --- | --- |
| PostgreSQL | **唯一业务/知识/匹配/授权/反馈权威** |
| Flyway | 迁移；**禁止改历史**；新变更 V27+ |
| Qdrant | 派生向量索引，可重建 |
| Redis（若引入） | 缓存/限流/租约；**非**匹配/授权/反馈权威 |
| 对象存储 | 照片/导出制品；元数据在 PG |

确认 ADR-004（plans）：PG authority / vector derived。

ORM：MyBatis-Plus — `REUSE_AS_IS`。

---

## ADR-R09-004 异步与事件

| 项 | 决策 |
| --- | --- |
| 用户动作 | 同步 HTTP + 明确业务状态 |
| 发现/评估/求解/Embedding | 异步 Job（先应用内 Executor/队列表） |
| 跨聚合副作用 | **Transactional Outbox** → Committed Event |
| 消息中间件 | MVP 可用 DB outbox + worker；Kafka 等 `OPEN_DECISION` 待负载 |

---

## ADR-R09-005 模型网关与 LLM SDK

| 项 | 决策 |
| --- | --- |
| 入口 | 演进 `cn.aiditto.gateway.ModelGateway` |
| 底层 | 现有 `LlmGateway` OpenAI 兼容 |
| langchain4j / langgraph4j | **不默认启用**（DEPRECATED unused） |
| 结构化输出 | JSON Schema + 服务端校验；失败不入权威 |
| 生产模型 | **未选定**；Hy4/Claude/LongCat/DeepSeek = 候选证据 |

---

## ADR-R09-006 Agent / Workflow

默认：**工作流 + 状态机 + 工具**，非多 Agent 网状对话（ADR-002 plans）。  
可选框架：自研状态机（优先） / 轻量工作流库（需许可证与维护验收）。  
**不强行全 Agent**；User Agent ≠ 常驻 LLM。

---

## ADR-R09-007 图求解器

| 环境 | 方案 |
| --- | --- |
| 研究 | NetworkX max_weight_matching（B05-02）`RESEARCH_ONLY` |
| LEGACY 生产 | 冻结 `BlossomMatcher`/`MatchingSolver` |
| V5 生产设计 | **隔离的确定性求解组件**（Java）；支持分量拆分、超时终止、解校验 |

不把稀疏图局部最优写成全池绝对最优。高性能求解器具体库 = `OPEN_DECISION OD-02`（JGraphT 扩展 / 自研 / 未来 Worker）。

---

## ADR-R09-008 前端

H5-first（ADR-005）：Vite + 现有 `web/`。  
运营端 MVP：扩展有限 Admin 页；完整 SPA = P1。  
小程序 = 未来。

---

## ADR-R09-009 离线 Python / 训练

- 研究与未来训练作业：隔离 Python 环境（现 `r08-b`）。  
- 生产在线路径：**不**依赖 research venv。  
- 训练部署：离线批处理 + 模型注册；S3/S4 后置。

---

## ADR-R09-010 可观测 / 测试 / CI / CD

| 项 | 决策 |
| --- | --- |
| 指标/日志 | Actuator + 结构化日志 + 任务/成本 ledger |
| 测试 | domain 单测 + app IT（`-am`）+ web Playwright |
| CI | 演进现有 `v4-ci.yml` → 含 V5 包与门禁检查 |
| 部署 | MVP 单服务 + PG +（可选）Qdrant；扩展由负载触发 |

---

## 选型总表

| 类别 | 选型 | 状态 |
| --- | --- | --- |
| 架构 | 模块化单体 | 采纳 |
| Java | 17 | 采纳（现状） |
| Spring Boot | 4.1.1 | 采纳（现状） |
| ORM | MyBatis-Plus | 采纳 |
| DB | PostgreSQL | 采纳 |
| 迁移 | Flyway | 采纳 |
| 向量 | Qdrant | 采纳（派生） |
| 缓存 | Redis 可选 | 暂定，非权威 |
| 异步 | DB outbox + worker | 采纳 MVP |
| 事件 | Outbox/Committed/Rejected | 采纳 |
| 模型网关 | ModelGateway 演进 | 采纳 |
| LLM SDK | LlmGateway；不锁 Agent 框架 | 采纳 |
| 结构化验证 | 服务端 schema | 采纳 |
| 图求解 | 隔离 Java 组件 | 设计；库 OPEN |
| 前端 | H5 Vite | 采纳 |
| 离线 ML | Python 隔离 | 采纳 |
| 对象存储 | 待供应商验收 | OPEN |
| 可观测 | Actuator+日志+ledger | 采纳 |
| CI/CD | 演进 v4-ci | 采纳 |

许可证：优先 Apache-2.0/MIT 等已用栈；新依赖需许可证检查清单（R10-M0）。
