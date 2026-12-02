# B06-01 → B06-02 Handoff

## B06-02 是 Global Learning

本轮只交接，不执行 B06-02。

## 可消费资产

runId：`b06-01-20261202T100000Z`  
合同：`datasets/b06-01/runs/b06-01-20261202T100000Z/b06-02-input-contract.json`

提供：

- 可治理事件与知识版本合同
- 个人学习事件（MemoryEvent）
- 明确反馈作用域 / 反馈分类
- 逐用户、逐用途学习授权回执
- 历史匹配快照修订指针
- 观察窗口与时间字段
- 成熟度预留（样本未作真实训练成熟判定）
- 历史策略变化提案
- 合成反馈来源及限制
- LearningLineage

关联既有实体：MatchingRun、MatchingDecision、RelationshipFeatureSnapshot、DirectionalUtility、FeedbackEvent。

## 明确禁止

| 禁止 | 原因 |
| --- | --- |
| 将个人学习记录直接当真实训练语料 | 需独立 `GLOBAL_MODEL_TRAINING` 授权 |
| 回填未来知识到过去匹配特征 | 时间穿越 |
| 混用原始事件 / 确认事实 / 候选偏好 / 派生策略为同一训练标签 | 合同分离 |
| 信任 B05-03 历史 `confirmed=true` | 审计限制未解除 |

## 下阶段前置

1. 独立训练用途授权检查  
2. 样本成熟度与删失规则落地  
3. 离线评估协议（非本轮）  
4. 仍保持 `usableAsTrainingData=false` 直到授权与成熟门禁通过  

`publishesMatch=false`  
`finalRecommendation=false`  
`usableAsTrainingData=false`
