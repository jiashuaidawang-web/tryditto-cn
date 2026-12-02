# R09 Matching Engine Design — 关系引擎与决策引擎

版本：`r09-matching-engine-design-0.1`  
日期：`2026-12-02`  
状态：`DESIGN_FOR_REVIEW`  
范围：Relationship Intelligence 与 Decision Intelligence。User / Learning 只定义交接合同。  
本文件不执行匹配、不改 `WeekRunner` / `Scorer` / `MatchingSolver` / `Blossom`、不改冻结 R08-B 报告、不把合成分数写成生产概率。

门禁（本轮不变）：

| Gate | Status |
| --- | --- |
| Semantic Accuracy | `UNRESOLVED` |
| Product Effectiveness | `NOT_RUN` |
| Production Release | `NO-GO` |
| `publishesMatch` | `false` |
| `finalRecommendation` | `false` |

证据等级：漏斗与效用公式为 `RESEARCH_CONTRACT` / `UNVERIFIED`；B05 规模结果为 `RUN_EXPERIMENT`（合成）。生产配额、聚合臂、质量阈值均为 `OPEN_DECISION`。

---

## 0. 引擎位置

四引擎交接（`research/product-first/r08-b/reports/R08-B-TO-R09-ARCHITECTURE-HANDOFF.md`）：

`User → Relationship → Decision → Learning →（用户确认后）User`

跨引擎只传递版本化可信知识与合同对象。User Agent 是持久化知识与服务策略，不是常驻 LLM 进程（`research/product-first/r08-b/reports/V5-MATCHING-FUNNEL-CONTRACT.md`）。

| 引擎 | 本文件职责 | 研究收口 |
| --- | --- | --- |
| User | 提供已确认快照、硬边界、用途授权指针 | 语义门 `UNRESOLVED` |
| Relationship | L0–L4：资格、多路发现、双向关系推理 | B04 `CLOSED_WITH_LIMITATIONS` |
| Decision | 方向效用、个人策略、L5 全局分配、L6 交付与约会 | B05 合成机制；万用户全图未验证 |
| Learning | 消费决策时快照、候选去留、曝光与结果 | 训练后置；见学习设计 |

Eligibility Gate 与 Evidence Validator 独立于模型。模型假设保持 `MODEL_INFERENCE_NOT_USER_EVIDENCE`。硬边界冲突由资格门否决，效用、权重与惩罚项不能把被否决边加回候选集（`research/product-first/r08-b/reports/B05-DECISION-INPUT-CONTRACT.md`，`research/product-first/r08-b/reports/B04-CLOSE-ARCHITECTURE-DECISIONS.md`）。

---

## 1. 漏斗 L0–L6

```mermaid
flowchart TD
  L0[L0 用户池<br/>城市 活跃 服务资格] --> L1[L1 硬过滤<br/>年龄 授权 目的 明确边界]
  L1 --> L2[L2 多路召回<br/>C1+C3 默认 C2 可选 C4 融合]
  L2 --> L3[L3 低成本排序<br/>已知双向价值 历史反馈]
  L3 --> L4[L4 精细关系推理<br/>E0 必经 E1 默认 LLM]
  L4 --> L5[L5 全局匹配<br/>允许空匹配]
  L5 --> L6[L6 交付<br/>解释 邀请 约会建议]
  L1 -.->|资格失败| DROP[保留去留记录 dropReason]
  L3 -.->|预算耗尽| DROP
  L4 -.->|证据未过| DROP
  L5 -.->|无合法边或分配为空| EMPTY[emptyReason 必填]
```

| 层 | 名称 | 机制 | 生成式模型 | 必须留下的记录 |
| --- | --- | --- | --- | --- |
| L0 | 用户池 | 城市、活跃、当前服务资格 | 否 | 入池与排除原因 |
| L1 | 硬过滤 | 年龄资格、授权、关系目的、明确边界 | 否 | 资格收据；失败不进效用 |
| L2 | 多路召回 | C1 结构化、可选 C2、C3 互补体验、C4 融合 | 通常否；Embedding 按知识变化增量更新 | 通道来源与融合配置 |
| L3 | 初步排序 | 双向已知价值、历史反馈 | 否 | 排序特征时点 |
| L4 | 精细关系推理 | E0 规则 + E1；E2/E3/E4 可选 | 部分 | 任务预算、缓存键、证据状态 |
| L5 | 全局匹配 | 方向效用、个人策略、容量与质量 | 否 | 合法边、目标、求解完整性 |
| L6 | 匹配交付 | 解释、邀请、共同体验与约会建议 | 按需 | 交付收据；本设计不授予发布权 |

来源：`research/product-first/r08-b/reports/V5-MATCHING-FUNNEL-CONTRACT.md`。档案示例 `FUNNEL-CONFIG-ILLUSTRATIVE-100K-CITY`（10 万 → 5,000 → 300 → 30 → 10 → 0–1）状态为 `CANDIDATE_CONFIG_NOT_LOCKED`，不是生产配额，也不是 B05 已测规模。

每一层的 `CandidateDecision` 同时保留入选与未入选（`kept` + `dropReason`）。未入选集合是学习与审计资产（`research/product-first/r08-b/reports/V5-MATCHING-LEARNING-DATASET-CONTRACT.md`，积压 R09-10）。

### 1.1 研究配置与动态预算

B05-02 冻结的三档只用于合成对照（`research/product-first/r08-b/reports/B05-02-EXPERIMENT-PROTOCOL.md`，`research/product-first/r08-b/reports/B05-02-MATCHING-FUNNEL-SCALE-REPORT.md`）：

| 配置 | L2 / L3 / L4 保留 | 研究角色 |
| --- | --- | --- |
| Funnel-Base | 100 / 30 / 10 | 主研究图 |
| Funnel-Compact | 60 / 20 / 5 | 更少 L4 任务的对照；N=100 目标相对 Base 约低 66.3 |
| Funnel-Wide | 150 / 50 / 20 | 离线对照；N=100 目标相对 Base 约高 17.4，仍非全池最优 |

生产默认链使用**动态预算**：按池规模、缓存命中、剩余逻辑任务预算、延迟 SLO 与证据缺口决定各层保留数。预算决策写入 `funnelConfigId` + `budgetDecisionDigest`。研究三档与 10 万城市示例可以注册为对照配置，不能作为生产缺省截断。

禁止事项写进验收：不得为了覆盖率静默抬高配额；不得用放宽硬边界换召回；不得把 L4 合成特征与 L2/L3 分数的相关当成精度提升（B05-02 标记 `L4_SYNTHETIC_REASONING_REPLAY`，存在乐观偏差）。

`OPEN_DECISION`：动态预算的具体函数、每层延迟 SLO、以及 Base 是否保留为离线回归夹具。

---

## 2. 双向关系推理

```mermaid
flowchart LR
  SNAP[双方已确认快照修订] --> GATE[Eligibility Gate]
  GATE --> EV[Evidence Validator]
  EV --> E0[E0 确定性规则 必经]
  E0 --> ROUTE{路由}
  ROUTE -->|默认| E1[E1 单模型双向]
  ROUTE -->|显式开启且过预算门| OPT[E2 或 E4 可选]
  E1 --> OUT[方向评估 + 未知保持未知]
  OPT --> OUT
  OUT --> CACHE[关系缓存 决策前重查资格]
  E3[E3 场景] -.->|默认不进 L4 调用链| L6S[L6 体验建议研究位]
```

架构候选（`research/product-first/r08-b/reports/B04-CLOSE-ARCHITECTURE-DECISIONS.md`，`research/product-first/r08-b/reports/B04-TO-B05-HANDOFF.md`）：

| 组件 | 生产设计角色 | 开发样本限制 |
| --- | --- | --- |
| C1 结构化召回 | 默认 | 等量信息研究中的主通道 |
| C3 共同/互补体验 | 默认 | 与 C1 互补 |
| C2 开放语义 | 可选 | 未观察到相对 C1 的独立召回增益 |
| C4 融合 | 可配置 | 历史开发融合为冻结等权 RRF；决策 K 未扩大 |
| E0 | 必经 | 严格完全一致 27/48；对照类 `REFERENCE_RULE_OVERLAP` |
| E1 单模型双向 | 默认 LLM 候选 | Hy4 Flash 30/48；未宣布胜者 |
| E2 独立双向 | 可选 | Hy4 相对 E1 增益 0 |
| E3 场景 | 可选；优先放在匹配后的体验建议研究 | exact 增益 0；场景不等于关系证据 |
| E4 反例审查 | 可选诊断 | exact 增益 0；模式脆弱 |
| 全串行 E0→E1→E2→E3→E4 | 拒绝作为默认链 | 成本无已证 exact 增益 |

分母 48 的 exact 表只说明架构限制，不是效用，也不是 `P(success)`（`research/product-first/r08-b/reports/B05-DECISION-INPUT-CONTRACT.md`）。Semantic Accuracy 仍为 `UNRESOLVED`。

E1 在双方用途、授权与上下文一致时，把 A→B 与 B→A 合并为一次推理任务。合并只减少调用，不复制方向标签（漏斗合同 §5）。

关系缓存键至少包含：`pairId`、`purpose`、`snapshotRevisionA`、`snapshotRevisionB`、`contextDigest`、`promptVersion`、`modelVersion`、`policyVersion`。任一关键字段变化则失效。实时授权、撤回、边界、活动状态与资格在每次决策前重查，不从缓存继承。

E3/E4 默认不进入 L4 证据链（积压 R09-04）。若产品打开 E3，输出标记 `hypothetical=true`，不能写成已证实关系，也不能进入真实记忆。L6 可以消费通过 Evidence Validator 的体验建议，建议变化不自动成为约会确认。

`OPEN_DECISION`：C4 融合权重；E2/E3/E4 的产品开关默认值（设计建议：默认关）；E1 候选模型见网关文档，本文件不指定胜者。

---

## 3. 方向效用与个人策略

`U(A→B)` 与 `U(B→A)` 分开存储。`known=false` 时 `value=null`。未知、未定义方向在聚合前保持未知。禁止把 `UNKNOWN` 写成 0、50 或 100（`research/product-first/r08-b/reports/B05-01-BIDIRECTIONAL-AGGREGATION-COMPARISON.md`，`research/product-first/r08-b/reports/B05-DECISION-INPUT-CONTRACT.md`，积压 R09-06 / R09-19）。

| 臂 | 研究定义 | 任一侧未知或定义不满足 |
| --- | --- | --- |
| `ARITHMETIC` | `(u+v)/2` | `UNDEFINED` |
| `GEOMETRIC` | 两侧已知且非负时 `sqrt(u*v)` | `UNDEFINED` |
| `HARMONIC` | 两侧已知且非零时 `2uv/(u+v)` | `UNDEFINED` |
| `MIN` | `min(u,v)` | `UNDEFINED` |
| `IMBALANCE_PENALTY` | 某一聚合减去非负 `λ * abs(u-v)` | `UNDEFINED`；`λ` 未锁定 |

`HARMONIC` 是 B05-02 的**暂定研究默认臂**，理由是设计上更惩罚单侧低效用。这是设计偏好，不是产品效果证据（`research/product-first/r08-b/reports/B05-01-DECISION-CANDIDATE-EDGE-CONTRACT.md`）。档案控件在调和零和分支上显示 0，该控件默认不采纳。

合成压力阈值：方向 ≥ 40.0，成对 ≥ 60.0。在该阈值下研究合格边为 4。阈值是压力参数，不是生产质量保证（`research/product-first/r08-b/reports/B05-01-BIDIRECTIONAL-AGGREGATION-COMPARISON.md`，`research/product-first/r08-b/reports/B05-02-INPUT-GATE-SUPPLEMENT.md`）。

效用单位固定 `RESEARCH_RELATIVE_UTILITY`。它不是人格价值，不是生产分，不是成功概率。

个人策略 P1–P4 权重保持档案示意，状态 `ILLUSTRATIVE_NOT_LOCKED`（`research/product-first/r08-b/reports/B05-01-PERSONAL-MATCHING-POLICY-REPORT.md`）：

| 策略 | 相似 | 互补 | 偏好 | 兼容 | 共同机会 |
| --- | ---: | ---: | ---: | ---: | ---: |
| P1 偏好满足 | 20 | 15 | 45 | 15 | 5 |
| P2 相似共鸣 | 40 | 10 | 20 | 20 | 10 |
| P3 互补成长 | 10 | 35 | 15 | 15 | 25 |
| P4 探索发现 | 15 | 20 | 15 | 20 | 30 |

非法权重直接拒绝，不做静默修复。用户声明的硬边界优先于学习权重。P4 的探索不扩大到未授权范围。不把用户永久分类为 P1/P2/P3/P4（`research/product-first/r08-b/reports/B06-01-PERSONAL-POLICY-ADAPTATION.md`）。B05-02 使用 `λ=0.25` 只作为该次研究配置，不锁定。

`OPEN_DECISION`：生产默认聚合臂；方向/成对阈值是否存在、由谁标定；个人策略是显式选择、确认后的权重提案，还是长期保持规则模板。

---

## 4. 全局匹配

```mermaid
flowchart TD
  IN[通过资格门的边] --> W[计算研究权重 W_ij]
  W --> UNK{任一侧 UNKNOWN?}
  UNK -->|是| DROP[不入可选边 保持 UNDEFINED]
  UNK -->|否| LEG[合法边集 + 容量 + 重复限制 + 等待]
  LEG --> COMP[按连通分量拆分]
  COMP --> SOLVE[分量内可终止求解]
  SOLVE --> PROOF{完整性}
  PROOF -->|完整或有近似界| REC[选择或空匹配]
  PROOF -->|超时或截断| INC[INCOMPLETE_NOT_OPTIMUM 不得当最优发布]
  REC --> OBJ[原始效用与公平性目标分报]
```

研究目标形式：在资格门通过的边集上最大化 `sum x_ij * W_ij`。`x_ij` 表示本轮是否选择。同时读入容量、最低质量、邀请状态、重复限制、等待时间与双方个人策略。`selected=false` 与「本轮暂无足够合适的匹配」是合法结果，`emptyReason` 必填（`research/product-first/r08-b/reports/B05-DECISION-INPUT-CONTRACT.md`）。

### 4.1 合成求解事实（不外推为生产最优）

来源：`research/product-first/r08-b/reports/B05-02-GLOBAL-MATCHING-REPORT.md`，`research/product-first/r08-b/reports/B05-02-STOP-RECEIPT.md`。

| 规模 | 观察 | 设计含义 |
| --- | --- | --- |
| 小图 | G2 与 Oracle 一致；档案无阈值 G1=135、G2=184 | 同图上最大权匹配可以优于边贪心 |
| N=100 | 合法边 187；G2 目标 3046.8，选 44；G2≥同图贪心 | 全图 G2 可完成 |
| N=1000 | 合法边 3548；G2 目标 35338.8，选 447 | 全图 G2 可完成 |
| N=10000 | 合法边 40016；G2 在 Top-800 上目标 57693.2，选 680 | **截断子图，不是全稀疏图最优**；全稀疏 G1 目标 335291.0 仍是覆盖基线 |

N=10000 的 Top-800 截断加 45 秒 blossom 时限是该次研究的计算限制（协议原文）。生产设计**不得**把 Top-800 写成默认截断，也不得把截断解标记为完整最优。

公平性等待奖励与 G3 是另一目标，和原始配对效用分报（`research/product-first/r08-b/reports/B05-02-FAIRNESS-AND-EMPTY-MATCH-REPORT.md`）。容量大于 1 在原版 blossom 探针中为 `UNSUPPORTED_CONSTRAINT`（积压 R09-09）。

生产 `MatchingSolver` / `Blossom` 保持冻结。V5 求解器是旁路隔离组件。NetworkX 只保留为研究对照。

### 4.2 生产求解合同

每个 `MatchingRun` 必须记录：

| 字段 | 要求 |
| --- | --- |
| `aggregationArm` | 五臂之一，或显式 `UNDEFINED` |
| `policyVersion` | 权重仍为示意时必须标明 `ILLUSTRATIVE_NOT_LOCKED` |
| `funnelConfigId` | 指向具体预算决策，不把示例配额写成锁定值 |
| `graphMode` | 主图为 Union；Mutual 只作离线对照 |
| `objectivePolicy` | 例如研究中的 `G2_RAW_PAIR_UTILITY`；公平性权重另字段 |
| `completeness` | `COMPLETE` / `BOUNDED_APPROXIMATION` / `INCOMPLETE_NOT_OPTIMUM` |
| `componentCount` | 连通分量数 |
| `terminationReason` | 最优证明、近似界、超时、人工停止 |
| `emptyReason` | 空匹配必填：如 `NO_ELIGIBLE_CANDIDATE`、`GLOBAL_ALLOCATION`、`WITHDRAWN` |
| `publishesMatch` | 单独放行前保持 false |

分量拆分：合法稀疏图按连通分量独立求解，分量之间不共享容量。每个分量有截止时间。求解器必须可终止：返回最优证明、事先声明的近似界，或 `INCOMPLETE_NOT_OPTIMUM`。超时后禁止把部分解写成完整最优（积压 R09-07、R09-08）。

多用途：同一用户对在不同 `purpose` 上是不同边，容量不自动共享。重复限制与未关闭邀请占用容量，占用在拒绝、超时、撤回时释放。B05-03 的容量=1 预留是研究夹具，不是已锁定的产品容量。

`OPEN_DECISION`：生产求解器实现（Java 隔离执行，候选包括有时限的一般图匹配或显式 b-matching）；容量默认值；公平性是否进入主目标；近似界的可接受阈值。在这些决定之前，全局匹配保持研究能力，`Production Release` 保持 `NO-GO`。

---

## 5. 交付、邀请与约会

选择、邀请、曝光、单侧接受、双方接受、约会方案、双方确认、发生、反馈是不同对象（`research/product-first/r08-b/reports/B05-02-TO-B05-03-HANDOFF.md`）。

交付门只允许 `READY_FOR_RESEARCH_DELIVERY` 进入状态机。硬否决优先于澄清。效用不能覆盖资格。仅有收据 ID 的历史选择 fail-closed，直到绑定完整交付收据（`research/product-first/r08-b/reports/B05-03-MATCH-DELIVERY-REPORT.md`，积压 R09-11）。

### 5.1 邀请状态机

每侧独立。一侧接受不改写另一侧；一侧拒绝不发明对侧拒绝。`MUTUAL_ACCEPTED` 只在两条独立的用户接受都存在时成立。`AI_MODEL` / `SYSTEM_JOB` 不能替用户接受（`research/product-first/r08-b/reports/B05-03-INVITATION-AND-MUTUAL-ACCEPTANCE.md`，积压 R09-17）。

```mermaid
stateDiagram-v2
  [*] --> NOT_EXPOSED
  NOT_EXPOSED --> PENDING: 用户可见曝光 EXPOSED
  PENDING --> ACCEPTED: actorType=USER 且提案摘要一致
  PENDING --> DECLINED: actorType=USER
  PENDING --> EXPIRED: 窗口结束
  PENDING --> WITHDRAWN: 撤回或系统撤回
  ACCEPTED --> WITHDRAWN: 在双方成立前撤回
  DECLINED --> [*]
  EXPIRED --> [*]
  WITHDRAWN --> [*]
  note right of ACCEPTED
    模型代接受拒绝
    超时后接受不重开
    同键同摘要幂等
    同键异摘要拒绝
  end note
```

系统邀请不等于用户看见。曝光不等于接受。容量在邀请打开时预留，在拒绝、超时、撤回时释放。并发接受顺序 AB 与 BA 的最终不变量必须相同。幂等重放不额外改变状态。迟到接受不重开已关闭邀请（`research/product-first/r08-b/reports/B05-03-REPLAY-AND-CONCURRENCY-REPORT.md`）。

研究中的内存 CAS 不是生产数据库事务证明。生产路径要求：数据库行版本 CAS、幂等键、事务内写出 Outbox。失败尝试记 `REJECTED_ATTEMPT`，不记 `COMMITTED_EVENT`（积压 R09-12、R09-13、R09-14）。细节见 `R09-EVENT-AND-TRANSACTION-DESIGN.md`。

### 5.2 约会状态机

约会机会是双方接受之后的服务对象。可行性 `FEASIBLE_CANDIDATE` 不等于双方计划确认。方案版本变化使先前确认失效，双方重新确认（`research/product-first/r08-b/reports/B05-03-DATE-INTELLIGENCE-REPORT.md`）。

```mermaid
stateDiagram-v2
  [*] --> DRAFT: 双方 MUTUAL_ACCEPTED 后
  DRAFT --> NEEDS_CONFIRMATION: 模板或经验证建议
  NEEDS_CONFIRMATION --> USER_CONFIRMED: 该侧用户确认当前 planVersion
  USER_CONFIRMED --> MUTUALLY_CONFIRMED: 两侧均确认同一 planVersion
  MUTUALLY_CONFIRMED --> OCCURRED: 发生事实
  MUTUALLY_CONFIRMED --> CANCELLED: 取消且 reasonClass 必填
  NEEDS_CONFIRMATION --> INFEASIBLE: 硬性不可行
  USER_CONFIRMED --> NEEDS_CONFIRMATION: planVersion 变化 旧确认作废
  DRAFT --> CANCELLED: 取消
```

确定性模板可以零 LLM 运行。禁止编造场地、营业时间、价格、距离。可行性枚举：`FEASIBLE_CANDIDATE` / `NEEDS_CONFIRMATION` / `UNRESOLVED` / `INFEASIBLE`。取消原因类沿用反馈合同：`RELATIONSHIP` | `TIME_FEASIBILITY` | `USER_STATE` | `COMMUNICATION` | `EXTERNAL` | `UNKNOWN`。时间取消进入可行性，不自动成为关系效用负样本。

解释文本省略对方的私下拒绝与效用名次（B05-03 安全核对的研究观察）。正式约会缺少双方对同一方案版本的确认时不得进入 `OCCURRED`。

`OPEN_DECISION`：邀请窗口与约会窗口的生产时长（B06-02 合成参数 72h / 336h / 48h 不锁定）；容量默认是否为 1；约会建议是否在 E3 开关打开后接入 L6。

---

## 6. 与学习的交接

Decision 在决策当时冻结：双方快照修订、资格摘要、候选集全成员、各层去留、方向效用及 `known`、聚合臂、策略版本、选择、空原因、求解完整性。Learning 不得用三个月后的画像解释当时匹配。缺决策时快照的行标记 `TIME_TRAVEL_BLOCKED`。

匹配同意不自动成为学习或训练同意。见学习设计与 `research/product-first/r08-b/reports/B05-03-EVENT-AND-FEEDBACK-DATA-REPORT.md`。

---

## 7. 验收映射

| 积压 | 本设计对应 |
| --- | --- |
| R09-04 | E3/E4 默认不入 L4；可选路径有证据门 |
| R09-06 / R09-19 | UNKNOWN 保持空值与 `UNDEFINED` |
| R09-07 / R09-08 | 分量拆分 + 可终止；截断必须标明不完整 |
| R09-09 | 多用途边与容量分开约束 |
| R09-10 | CandidateSet 全量持久化 |
| R09-11 | 交付收据完整绑定，否则 fail-closed |
| R09-17 | 接受动作绑定用户与提案摘要 |

在 R09-07 的全图或近似界被单独验收前，不得宣布万用户全局最优。

---

## 8. OPEN_DECISION 清单

1. 动态预算函数与各层 SLO。  
2. 生产聚合臂与质量阈值（研究暂定 HARMONIC 与 40/60 不自动继承）。  
3. P1–P4 是否仅作解释模板。  
4. C4 权重与 C2 是否出现在默认召回。  
5. 隔离求解器与容量大于 1 的 b-matching。  
6. 邀请/约会生产窗口。  
7. L6 是否启用 E3 体验建议。

## Gate

`publishesMatch=false`。`finalRecommendation=false`。Semantic Accuracy=`UNRESOLVED`。Product Effectiveness=`NOT_RUN`。Production Release=`NO-GO`。
