# B06-01 Active Clarification Report

runId：`b06-01-20261202T100000Z`

## 机制

确定性模板问题，**LLM 调用 = 0**。不把未校准分值称为信息增益概率。

来源：关键未知、反馈原因未知、待确认假设、知识冲突、影响排序的知识缺口。

## 优先级（研究启发式，非概率）

1. 关键未知  
2. 阻断合法候选  
3. 真实知识冲突  
4. 影响明确偏好  
5. 已询问 / 已拒答 → 抑制重复

## 本轮

| 项 | 值 |
| --- | --- |
| 澄清问题 | 9 |
| 模板 | 是 |
| LLM | 0 |
| 拒答后抑制重复 | 已测（首问 `DECLINED` 后不再无限追问） |

合同字段：`questionId`、`ownerId`、`targetKnowledge`、`sourceRefs`、`questionPurpose`、`estimatedDecisionImpact`、`sensitivityLevel`、`priority`、`questionText`、`status`、`askedAt`、`answeredAt`、拒答状态。

`publishesMatch=false`
