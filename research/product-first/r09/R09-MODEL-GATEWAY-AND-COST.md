# R09 Model Gateway and Cost

版本：`r09-model-gateway-and-cost-0.1`  
日期：`2026-12-02`  
状态：`DESIGN_FOR_REVIEW`  
范围：模型网关、路由、预算、弹性与成本账本。不新增供应商调用，不宣布模型胜者，不把档案成本模拟写成测量值。

门禁：Semantic Accuracy=`UNRESOLVED`；Product Effectiveness=`NOT_RUN`；Production Release=`NO-GO`；`publishesMatch=false`；`finalRecommendation=false`。

依据：`research/product-first/r08-b/reports/V5-MATCHING-FUNNEL-CONTRACT.md` §6，`research/product-first/r08-b/reports/V5-LEARNING-FLYWHEEL-RESEARCH-ROADMAP.md` §5，`research/product-first/r08-b/reports/B05-02-COST-AND-PERFORMANCE-REPORT.md`，`research/product-first/r08-b/reports/B04-CLOSE-ARCHITECTURE-DECISIONS.md`，`research/product-first/r08-b/reports/R08-B-TO-R09-ARCHITECTURE-HANDOFF.md`。积压 R09-05。

工程起点：`feature/v5-engineering` 上的 `ModelGateway` facade 与付费 kill switch（见 `research/product-first/r09/R09-EXISTING-ASSET-AUDIT.md`）。V6 `llm_call_log` 保留为历史调用流水。二者都还不是完整预算账本。

---

## 1. 网关对象

| 对象 | 职责 |
| --- | --- |
| `Provider` | 供应方账户、区域、凭据引用（凭据不进研究文档、不进日志正文） |
| `Model` | 模型族。候选包括 Hy4、Claude、LongCat、DeepSeek。候选不是胜者 |
| `ModelVersion` | 可复现的具体版本或快照。评估行绑定它 |
| `TaskRouting` | 哪类任务可以走哪条路由。默认链与可选链分开 |
| `PromptVersion` | 提示与输出模式的版本。缓存键的一部分 |
| `LogicalTaskBudget` | 一次逻辑任务的累计 token 与金额上限 |
| `Invocation` | 一次尝试：成功、重试、降级、失败、缓存命中、被熔断 |
| `CostLedger` | 金额分录。没有报价时 `price_status=UNAVAILABLE`，不填虚构单价 |
| `KillSwitch` | 按供应商、模型、任务类型停止新的付费调用 |

Java 21 与 Spring Boot 仍是候选运行时。当前工程审计记录的运行时是 Java 17 与 Spring Boot 4.1.1。升级是 `OPEN_DECISION`，不在本文件决定。Python 研究脚本不是生产网关。

---

## 2. 路由 R0–R4

| 层 | 任务 | 生成式费用 | 默认 |
| --- | --- | --- | --- |
| R0 确定性 | 资格、边界、状态机、全局匹配、澄清模板 | 无 | 必经路径可只停留在这里 |
| R1 Embedding | 向量召回 | 基础设施成本；知识变化才增量更新 | C1 不依赖它；C2 可选才可能用到 |
| R2 轻量生成 | 增量知识草稿、E1 双向关系、简单反馈理解 | 主要生成层 | E1 是默认 LLM **候选** |
| R3 高能力 | 冲突知识、困难关系 | 按需 | 需单独预算与开关 |
| R4 专项 | E2、E3、E4、策略评价 | 少量 | 不在默认链 |

默认关系链是 E0 然后可选的 E1。E2/E3/E4 需要显式路由，并且 E3 优先作为匹配之后的体验建议研究，而不是 L4 证据（`research/product-first/r08-b/reports/B04-CLOSE-ARCHITECTURE-DECISIONS.md`）。拒绝把 E0→E1→E2→E3→E4 配成默认全串行。

开发样本只说明候选表现，分母 48，对照类 `REFERENCE_RULE_OVERLAP`：E0 为 27/48；Hy4 Flash 的 E1、E2、E1+E3、E1+E3+E4 均为 30/48。Claude 在架构决策表中作为另一次 E1 对照出现过 32/48，身份仍未锁定为生产模型。LongCat-2.5 与 deepseek-flash 属于更早的提取对照，不是匹配胜者。Semantic Accuracy 保持 `UNRESOLVED`。

`OPEN_DECISION`：R2 的第一候选供应商；R3 是否在首个真实周期关闭；Embedding 模型版本。

---

## 3. 逻辑任务预算

预算键 `logical_task_key` 由任务类型、用户或关系、用途、输入摘要、`promptVersion` 与路由策略组成。

**新的 `runId` 不得重置该键上的已消耗预算。** 研究运行 id（如 `b05-02-20261202T060000Z`、`b06-02-20261202T120000Z`）标识一次实验，不是钱包。重放、重试、换进程、换日志目录，都累加到同一逻辑任务。若业务确实要重新授权一笔预算，必须写入新的预算版本与原因，而不是更换 runId。

预留协议：

1. 事务内增加 `consumed_tokens` 的预留，若将超过 `budget_limit_tokens` 则拒绝调用。  
2. 调用返回后把预留调整为实际 token。  
3. 缓存命中记 `CACHED`，token 增量可以为 0，但仍写 invocation，避免漏计次数。  
4. `KILLED` 或 `EXHAUSTED` 之后的新尝试直接失败，不排队偷偷调用。

漏斗动态预算读取的是剩余逻辑预算与延迟 SLO，不是研究配置 Funnel-Base 的 100/30/10。Base、Compact、Wide 与档案里的 10 万城市示例保持研究配置。

E1 在双方上下文一致时合并为一次逻辑任务。合并减少调用次数，不把两个方向写成同一标签。缓存键包含 `pairId`、`purpose`、双方 `snapshotRevision`、`contextDigest`、`promptVersion`、`modelVersion`、`policyVersion`。资格与同意不进缓存结论，每次决策前重查数据库。

---

## 4. 重试、熔断、限流、降级

| 机制 | 合同 |
| --- | --- |
| 重试 | 只对明确的瞬时错误。每次尝试占同一 `logical_task_key` 的 `attempt_no`。有最大次数。不因重试重置预算 |
| 熔断 | 按供应商与模型统计失败率。打开时新调用走降级或失败，不继续冲击 |
| 限流 | 供应商限额与产品限额分开。Redis 计数器可丢，超限时失败关闭；不以缓存缺失为借口放行 |
| 缓存 | 命中必须键完全一致。关键字段变化即未命中 |
| Kill switch | 付费开关默认关闭，直到单独打开。关闭后 R2–R4 不发出新请求。R0 状态机继续工作 |
| 降级 | 顺序是：缓存、E0 规则、空结果或 `NEEDS_CLARIFICATION`。降级不编造关系证据，不代替用户接受 |
| 回退模型 | 回退是另一条已批准路由，不是失败后任意换模型。回退调用单独入账，并标记 `FALLBACK` |

超时的调用若供应商可能已经计费，按已发送入账，`price_status` 可以是 `UNAVAILABLE`。禁止把超时写成 `OK`。

B04 累计账本曾出现实际发送高于当时批准上限的情况（漏斗合同与 B04 移交：E3/E4 累计实际发送 62、批准上限 49）。网关要求批准上限是硬拒绝，不是事后报表。超出的请求在发出前失败。

---

## 5. 成本账本

每笔 `r09_cost_ledger` 指向 `logical_task_key`，可指向 `invocation_id`。字段：币种、金额、`price_status`、`recorded_at`。

已知的未测成本：

| 来源 | 处理 |
| --- | --- |
| 档案模拟：1 万参与、每人 10 人进 LLM、去重 40%、复用 50%、2200/1800 token、1/4 元每百万，得到 30,000 次与 ¥282/周 | `UNVERIFIED` 控件算术。不含聊天、提取、约会建议、思考 token 与服务器 |
| B05-02 假设 L4 任务量 | N=100 Base 唯一 pair-purpose 任务 484；N=10000 Base 54943。金额 `UNAVAILABLE`。实际 LLM 调用为 0 |
| N=100 Base 约 11 个 L4 任务 / 入选对（缓存前） | 场景参数，不是生产定额 |
| B05-02 进程耗时 | N=10000 优化约 6.8 秒是截断子图上的研究计时，不作为全图容量规划 |

账本分开展示：生成式 token、Embedding、求解 CPU、存储。公平性或覆盖指标不折算进金额来证明模型更优。

产品层「每次有效匹配成本」「每次有效约会成本」保持 `NOT_RUN`（`research/product-first/r08-b/reports/B06-02-SELECTION-BIAS-AND-EVALUATION.md`）。

---

## 6. 与四大引擎的接口

| 引擎 | 允许的网关用途 | 禁止 |
| --- | --- | --- |
| User | 把候选抽取放进草稿，等待确认 | 把模型 JSON 直接写成 `CONFIRMED` 快照 |
| Relationship | R0–R2 默认；R4 仅当开关与预算允许 | 用相似度覆盖硬边界；用缓存继承撤回 |
| Decision | 求解本身 R0。解释文案可按需生成 | 模型调用改变 `selected`；模型接受邀请 |
| Learning | 澄清模板默认 R0。训练不是网关聊天 | 把生成式输出当成 `FeedbackEvent` |

Kill switch 关闭时，匹配仍可以停在 E0 与空匹配。空匹配写 `emptyReason`，不调用模型填满名额。

---

## 7. 观测与验收

每次调用记录供应商、模型版本、提示版本、逻辑任务键、尝试序号、状态、token、缓存命中、延迟、预算剩余。日志正文不写聊天原文与凭据。

R10 验收最小集：

| 检查 | 通过标准 |
| --- | --- |
| 预算 | 更换 runId 后累计消耗不下降 |
| 上限 | 达到批准上限的下一调用被拒绝且无成功状态 |
| 幂等 | 同一缓存键不重复扣 token |
| 熔断 | 打开期间无新的成功付费调用 |
| Kill switch | 关闭后 R2–R4 计数增量为 0 |
| 降级 | 失败路径的关系状态不是已证实，邀请不是已接受 |
| 价格 | 无报价的行是 `UNAVAILABLE`，报表不把它们加总成 0 元冒充免费 |

`OPEN_DECISION`：币种与供应商合同；思考 token 是否允许（历史 E1/E3 请求记录曾禁用 thinking，本设计不把它恢复为默认）；预算按用户、按关系还是按周期池封顶的产品政策。

## Gate

本轮外部模型调用按研究收口为 0。不新增调用。Semantic Accuracy=`UNRESOLVED`。Product Effectiveness=`NOT_RUN`。Production Release=`NO-GO`。`publishesMatch=false`。`finalRecommendation=false`。
