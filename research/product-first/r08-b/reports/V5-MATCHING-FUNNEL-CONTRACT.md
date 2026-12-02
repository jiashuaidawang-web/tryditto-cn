# V5 Matching Funnel Contract

版本：`v5-matching-funnel-contract-0.1`  
日期：`2026-12-02`  
状态：`RESEARCH_CONTRACT` / 公式与候选数量 `UNVERIFIED`  
来源：`research/product-first/conversations/2026-12-02-ditto-v5-matching-learning-flywheel-original-reply.md` @ `fad3acb`  
本轮外部模型调用：`0`。未执行 B05 优化器、B06 实验或模型训练。

## 1. 闭环

研究基线是一条混合智能闭环，不是纯 LLM 多 Agent 对话：

`User understanding → candidate discovery → bidirectional relationship reasoning → global matching → real interaction → feedback → personal knowledge update + global strategy learning`

| 步骤 | 引擎 | 本阶段角色 |
| --- | --- | --- |
| 01 用户理解 | User Intelligence | 读取已授权、已版本化的知识快照 |
| 02 候选发现 | Relationship Intelligence | L0–L3 低成本筛选 |
| 03 双向关系推理 | Relationship Intelligence | L4；E0 必经，E1 为默认 LLM 候选 |
| 04 全局匹配 | Decision Intelligence | L5；允许空匹配 |
| 05 真实互动 | Decision Intelligence | L6 交付只到研究合同，不发布匹配 |
| 06 学习 | Learning Intelligence | 个人环与全局环分开；见学习路线 |

User Agent 是持久化知识与服务策略，不是常驻 LLM 进程。

## 2. 漏斗 L0–L6

| 层 | 名称 | 机制 | LLM |
| --- | --- | --- | --- |
| L0 | 用户池 | 城市、活跃、当前服务资格 | 否 |
| L1 | 硬过滤 | 年龄资格、授权、关系目的、明确边界 | 否 |
| L2 | 多路召回 | C1 结构化、可选 C2 语义、C3 互补体验；C4 融合 | 通常否；Embedding 按知识变化增量更新 |
| L3 | 初步排序 | 双向偏好、已知关系价值、历史反馈 | 否 |
| L4 | 精细关系推理 | E0 规则 + E1 单模型双向分析；E2/E3/E4 可选 | 部分 |
| L5 | 全局匹配 | 方向效用、个人策略、容量与质量约束 | 否 |
| L6 | 匹配交付 | 解释、共同体验、约会建议 | 按需；本轮不交付 |

LLM 只处理漏斗后部的有限关系。Eligibility Gate 与 Evidence Validator 是独立强制组件，不并入模型输出。

## 3. 候选数量配置（未锁定）

档案中的 10 万城市池示例只登记为候选配置 `FUNNEL-CONFIG-ILLUSTRATIVE-100K-CITY`。

| 层 | 示例保留数 | 状态 |
| --- | ---: | --- |
| L0 | 100,000 | `CANDIDATE_CONFIG_NOT_LOCKED` |
| L1 | 5,000 | `CANDIDATE_CONFIG_NOT_LOCKED` |
| L2 | 300 | `CANDIDATE_CONFIG_NOT_LOCKED` |
| L3 | 30 | `CANDIDATE_CONFIG_NOT_LOCKED` |
| L4 | 10 | `CANDIDATE_CONFIG_NOT_LOCKED` |
| L5 | 0–1 / 用户 | `CANDIDATE_CONFIG_NOT_LOCKED`；允许 0 |

该列不是生产配额，也不是 B05 已测规模。B05-02 的合成规模另见实验协议：100 / 1,000 / 10,000。

## 4. B04 架构候选（带限制移交）

| 组件 | 合同角色 |
| --- | --- |
| C1 + C3 | 默认召回候选 |
| C2 | 可选；等量信息下未观察到相对 C1 的独立召回增益 |
| C4 | 融合候选；历史开发融合为冻结等权 RRF，决策 K 未扩大 |
| E0 | 确定性规则，必经 |
| E1 | 默认 LLM 关系推理候选（Hy4 Flash 开发样本） |
| E2 / E3 / E4 | 可选研究/诊断，不进入默认调用链 |
| Eligibility Gate | 强制，独立于模型 |
| Evidence Validator | 强制，独立于模型 |

开发样本严格完全一致（分母 48，对照类 `REFERENCE_RULE_OVERLAP`，非独立人工金标）：

| 策略 | exact | 相对前一已完成档增益 |
| --- | ---: | ---: |
| E0 | 27/48 | — |
| Hy4 Flash E1 | 30/48 | 见历史运行，不另计为产品效果 |
| Hy4 Flash E2 | 30/48 | 0 |
| E1+E3 | 30/48 | 0 |
| E1+E3+E4 | 30/48 | 0 |

未宣布胜者。Semantic Accuracy 仍为 `UNRESOLVED`。

## 5. 关系缓存与去重（研究要求）

缓存键至少包含：`pairId`、`purpose`、`snapshotRevisionA`、`snapshotRevisionB`、`contextDigest`、`promptVersion`、`modelVersion`、`policyVersion`。任一关键字段变化则失效。实时授权、撤回、边界、活动状态与资格在每次决策前重查，不从缓存继承。

E1 单模型双向模式下，双方用途、授权与上下文一致时，A→B 与 B→A 合并为一次推理任务。合并只减少调用，不复制方向标签。

## 6. 成本分级（待测）

| 路由层 | 任务 | 生成式模型费用 |
| --- | --- | --- |
| R0 确定性 | 资格、边界、状态机、全局匹配 | 无 |
| R1 Embedding | 向量召回 | 基础设施成本 |
| R2 轻量生成 | 增量知识、双向关系、简单反馈理解 | 主要调用层；Hy4 Flash 为待验候选 |
| R3 高能力 | 冲突知识、困难关系 | 按需；Claude 为待验候选，身份仍 `BACKEND_UNVERIFIED` |
| R4 专项 | E2/E3/E4、策略评价 | 少量，非默认链 |

档案成本模拟器默认（1 万参与、每人 10 名进 LLM、去重 40%、复用 50%、输入/输出 2200/1800 token、价格 1/4 元每百万）算出 30,000 次调用与 ¥282/周。该结果是控件算术，`UNVERIFIED`，不含聊天、知识提取、约会建议、思考 token 与服务器费用。

## Gate

| gate | status |
| --- | --- |
| publishesMatch | false |
| finalRecommendation | false |
| Semantic Accuracy | UNRESOLVED |
| Product Effectiveness | NOT_RUN |
| Production Release | NO-GO |
| B04 Development Research | CLOSED_WITH_LIMITATIONS |

`publishesMatch=false`. `finalRecommendation=false`.
