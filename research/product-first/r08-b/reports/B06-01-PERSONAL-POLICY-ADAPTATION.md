# B06-01 Personal Policy Adaptation

runId：`b06-01-20261202T100000Z`

## 原则

复用 B05-01 P1–P4 研究模板权重（`ILLUSTRATIVE_NOT_LOCKED`）。  
**不把用户永久分类为 P1/P2/P3/P4。**

正式启用新个人策略需要独立确认；本轮模拟批准不写生产。

## 研究约束（非生产值）

| 约束 | 值 |
| --- | --- |
| 单轮 L1 总变化 | ≤ 10 pp |
| 单维变化 | ≤ 5 pp |
| 权重和 | = 100 |
| 非负有限 | 强制 |
| 突破硬边界 | 禁止 |

超限提案 → `REJECTED_CONSTRAINT`（污染套件已实测）。

## 本轮结果

| 项 | 值 |
| --- | --- |
| 策略提案 | 1 |
| 合成批准 | 1（`traj_comm_pref` 周期 4） |
| 写入生产 | false |

记录字段：`oldPolicyVersion`、`proposedPolicyVersion`、`oldWeights`、`proposedWeights`、`changeReason`、`sourceConfirmationRefs`、`approvalStatus`、`replayDigest`。

## 知识与策略解耦（A/B/C/D）

同一合成候选集、同一资格与效用合同：

| 臂 | 设置 | 观察 |
| --- | --- | --- |
| A | 固定知识 + 固定策略 | 基线 |
| B | 更新知识 + 固定策略 | `knowledgeEffectWithoutPolicy=true` |
| C | 固定知识 + 新策略 | `policyEffectWithoutKnowledge=true` |
| D | 更新知识 + 新策略 | `combinedEffect=true` |

标记：`REFERENCE_RULE_OVERLAP=true`，`DESIGNED_SYNTHETIC_TARGET=true`。  
**不得将合成排序变化称为真实匹配质量提升。**

`publishesMatch=false` · `finalRecommendation=false`
