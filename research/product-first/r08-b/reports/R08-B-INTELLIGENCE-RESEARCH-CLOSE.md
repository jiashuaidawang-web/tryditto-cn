# R08-B Intelligence Research Close

状态：**CLOSED_WITH_LIMITATIONS**  
日期：`2026-12-02`  
分支：`research/r08-b-model-validation`

研究代码跑通 ≠ 完整产品实现。证据等级区分：已完成 / 已执行但有限制 / 未验证 / 未执行 / 设计建议。

## 1. User Intelligence（B03）

| 项 | 内容 |
| --- | --- |
| 目标 | Evidence→Claim→Verification→Governance→Snapshot；六维 User Agent |
| 资产 | claim-v2、B03-A/A4 实验、B03-CLOSE |
| 真实实验 | B03-A 40 + A4 48 次语义调用；候选 Claim 审查 |
| 结论 | Engineering PARTIAL；映射/验证未达接受；完整 P1 不作默认 |
| 证据等级 | 已执行有限制 |
| 生产门禁 | Semantic Accuracy UNRESOLVED；正式 Holdout 未做 |

## 2. Relationship Intelligence（B04）

| 项 | 内容 |
| --- | --- |
| 目标 | 资格→召回→双向证据；五维关系信息 |
| 资产 | C0–C4、E0–E4、F01、CLOSE 合同 |
| 真实/半真实 | E1/E2 国内 Hy4；E3/E4 有界；无独立人工金标 |
| 结论 | C1+C3 为主；E1 默认候选；E2/E3/E4 可选；CLOSED_WITH_LIMITATIONS |
| 生产门禁 | 效果 NOT_RUN；publishesMatch=false |

## 3. Decision Intelligence（B05）

| 项 | 内容 |
| --- | --- |
| 目标 | 双向效用、漏斗、全局匹配、交付与事件 |
| 资产 | decision_b05；B05-01/02/03 runs |
| 合成机制 | 效用/策略/漏斗/G2/交付状态机均跑通 |
| 限制 | 历史回执绑定、万用户全图、审计闸门缺口 → R09 |
| 生产门禁 | NO-GO |

## 4. Learning Intelligence（B06）

| 项 | 内容 |
| --- | --- |
| 目标 | 个人学习闭环 + 全局训练数据飞轮合同 |
| 资产 | learning_b06；b06-01/b06-02 runs |
| 合成机制 | 记忆/确认/策略/训练门禁/标签/切分/版本/重放 |
| 限制 | B06-01 审计项；真实训练/隐私删除未做 |
| 生产门禁 | NO-GO；usableAsTrainingData=false |

## 统一门禁

| Gate | Status |
| --- | --- |
| Semantic Accuracy | UNRESOLVED |
| Product Effectiveness | NOT_RUN |
| Production Release | NO-GO |
| publishesMatch | false |
| finalRecommendation | false |
| R08-B Development Research | CLOSED_WITH_LIMITATIONS |

下一阶段：**R09 Unified Production Architecture**。不再开启新的智能引擎开发研究分支。
