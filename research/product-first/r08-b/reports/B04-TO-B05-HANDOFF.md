# B04 to B05 Handoff

版本：`b04-to-b05-handoff-0.1`  
日期：`2026-12-02`  
状态：`HANDOFF` / B04 开发研究 `CLOSED_WITH_LIMITATIONS`  
来源档案：`research/product-first/conversations/2026-12-02-ditto-v5-matching-learning-flywheel-original-reply.md`  
来源提交：`fad3acb26e78044b66213ca021b8cb9d36ccab19`（短 id `fad3acb`）  
本轮外部模型调用：`0`。无正式 B05 优化器执行，无 B06，无训练，无生产代码变更。

## 1. 移交的产品基线

核心闭环：

`User understanding → candidate discovery → bidirectional relationship reasoning → global matching → real interaction → feedback → personal knowledge update + global strategy learning`

匹配漏斗为 L0–L6。个人策略研究集为 P1–P4。效用聚合研究集为算术 / 几何 / 调和 / 最小值，另加不平衡惩罚臂。这些公式、权重和候选数量均为 `UNVERIFIED`，状态 `NOT_LOCKED`。

## 2. 冻结的 B04 结果（不改写、不抬高）

开发样本分母 48。对照类是 `REFERENCE_RULE_OVERLAP`，不是独立人工金标。未宣布胜者。

| 策略 | exact | E3/E4 增益 |
| --- | ---: | ---: |
| E0 | 27/48 | — |
| Hy4 Flash E1 | 30/48 | — |
| Hy4 Flash E2 | 30/48 | 0 |
| E1+E3 | 30/48 | 0 |
| E1+E3+E4 | 30/48 | 0 |

架构候选：C1+C3，C2 可选，C4 融合；E0 规则必经；E1 为默认 LLM 候选；E2/E3/E4 可选。Eligibility Gate 与 Evidence Validator 强制且独立于模型。

已知限制（既有报告，非新实验）：等量信息下未观察到 C2 相对 C1 的独立召回增益；C4 开发融合为冻结等权 RRF，决策 K 未扩大。

E3/E4 累计聊天账（`B04-CLOSE-E3-E4-OFFLINE-SUPPLEMENT`）：实际发送 62，批准上限 49，超出 13。费用 `UNAVAILABLE`。离线补解析不替换上表 exact。

## 3. B05 收到什么

| 收到 | 用途 |
| --- | --- |
| 漏斗合同 | L0–L6 与未锁定的示例配额 |
| 数据集合同 | 十五条研究实体与决策时快照 |
| 标签合同 | 方向标签、删失、同意分离 |
| 学习路线 | S0–S4；B06 仍未执行 |
| 决策输入合同 | 效用五臂、P1–P4 示意权重、空匹配 |
| 实验协议草案 | B05-01 / B05-02 / B05-03，`approvedForExecution=false` |
| 合成输入清单 | 手写夹具，不可训练 |

## 4. 不移交为生产能力的事项

| 项 | 状态 |
| --- | --- |
| Semantic Accuracy | `UNRESOLVED` |
| Product Effectiveness | `NOT_RUN` |
| Production Release | `NO-GO` |
| 正式 Holdout | 未执行 |
| D02–D18 | 仍在研究积压，本移交不调用 |
| 真实反馈学习 | 关闭 |
| 生产 V4 匹配 / 生产库 / 生产 Qdrant | 不接触 |
| 档案成本模拟 ¥282/周、虚构运营漏斗 1000→240 | 说明数字，非测量 |

## 5. 本包文件

| 文件 | 作用 |
| --- | --- |
| `B04-CLOSE-RELATIONSHIP-INTELLIGENCE.md` | B04 全局收口 |
| `B04-CLOSE-EVIDENCE-MATRIX.md` | 证据矩阵 |
| `B04-CLOSE-E3-E4-OFFLINE-SUPPLEMENT.md` | 离线修订/场景门禁 |
| `B04-CLOSE-CUMULATIVE-CALL-LEDGER.json` | 累计调用账本 |
| `B04-CLOSE-ARCHITECTURE-DECISIONS.md` | 架构候选决策 |
| `B04-CLOSE-RELATIONSHIP-ASSESSMENT-CONTRACT.md` | 评估输出合同 |
| `V5-MATCHING-FUNNEL-CONTRACT.md` | 漏斗与架构候选 |
| `V5-MATCHING-LEARNING-DATASET-CONTRACT.md` | 学习数据实体 |
| `V5-FEEDBACK-EVENT-AND-LABEL-CONTRACT.md` | 反馈标签 |
| `V5-LEARNING-FLYWHEEL-RESEARCH-ROADMAP.md` | S0–S4 研究路线 |
| `B05-DECISION-INPUT-CONTRACT.md` | B05 可读输入 |
| `B05-EXPERIMENT-PROTOCOL-DRAFT.md` | 三臂草案，未执行 |
| `B04-TO-B05-HANDOFF.md` | 本移交 |
| `datasets/b05-inputs/B05-FROZEN-RESEARCH-INPUT-MANIFEST.json` | 合成夹具清单 |
| `datasets/b05-inputs/README.md` | 夹具说明 |

## 6. 写本包时的约定

| 约定 | 处理 |
| --- | --- |
| 档案学习等级是 L0–L3 | S0–S3 与之对齐；S4 单列档案中的受控 bandit |
| 调和平均控件在零和时显示 0 | 合同改为未知 → `UNDEFINED` |
| 不平衡惩罚没有档案公式 | 只登记 `λ * abs(u-v)` 研究臂，`λ` 未设 |
| 六人图与 95/30 等分值 | 保留为示意，不当作求解或实验 |
| 生产 Blossom | 只作为 B05-02 隔离研究候选的名字，不改代码 |

## Gate

| gate | status |
| --- | --- |
| publishesMatch | false |
| finalRecommendation | false |
| Semantic Accuracy | UNRESOLVED |
| Product Effectiveness | NOT_RUN |
| Production Release | NO-GO |
| B04 Development Research | CLOSED_WITH_LIMITATIONS |
| B05 execution | NOT_STARTED |

`publishesMatch=false`. `finalRecommendation=false`.
