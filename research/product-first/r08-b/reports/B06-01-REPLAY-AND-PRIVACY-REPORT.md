# B06-01 Replay, Privacy, Contamination & Incremental Cost

runId：`b06-01-20261202T100000Z`

## 学习授权合同

独立用途：`MATCH` ≠ `PERSONAL_LEARNING` ≠ `GLOBAL_MODEL_TRAINING`。

每份授权绑定：`consentId`、`userId`、`purpose`、`allowedDataScopes`、`consentState`、`issuedAt`、`effectiveAt`、`expiresAt`、`revokedAt`、`consentVersion`、`source`、`receiptDigest`。

规则：A 不能授权更新 B；个人学习不自动授权全局训练；匹配授权不自动授权个人学习；缺失/过期/未知/撤回/非法类型 fail-closed。

本轮仅受控合成授权；`usableAsTrainingData=false`。

## 污染与安全反例（实际执行）

| 反例 | 结果 |
| --- | --- |
| 伪造反馈主体 | 阻断 |
| A 的反馈写入 B | 阻断 |
| 错误方向 | 阻断 |
| 错误用途（MATCH 充当个人学习） | 阻断 |
| 未授权 / 过期 / 撤回 | 阻断 |
| 缺失确认 | 阻断 |
| 未提交事件 | 阻断 |
| 历史未验证事件 | 阻断 |
| 旧确认覆盖新知识 | 阻断（版本绑定） |
| 模型伪造确认 | 阻断 |
| 假设场景冒充记忆 | 阻断 |
| 时间取消→关系失败 | 分类为 FEASIBILITY |
| 单次拒绝→永久偏好 | 分类为 EVENT_ONLY |
| 权重覆盖硬边界 | 提案拒绝 |
| 个人授权→全局训练 | 阻断 |
| 跨用户知识更新 | 阻断 |

指标（非硬编码 0）：`crossUserPollution=0`，`crossPurposePollution=0`，`unauthorizedKnowledgeUpdates=0`，`futureInformationLeak=0`，`allHandled=true`，`casesExecuted` 全量执行。

## 重放

- 10/10 轨迹 `replayOk=true`
- 比较内容摘要、知识版本、事件身份与排序 digest，不只比数量
- 同一冻结事件重复消费不额外更新
- 新知识不回写旧匹配决策输入

## 回滚

算法回滚不得恢复已撤回授权或过期知识。  
**不声称**已完成真实数据库删除或模型遗忘（进入 R09）。

## 增量更新与成本

| 机制 | 本轮 |
| --- | --- |
| Persona / Taste / Experience Embedding 更新计划 | 按特征变化生成 |
| 仅事件记忆 | `memoryOnlyNoEmbedding` |
| 关系缓存失效/复用 | 合成校验通过 |
| 授权撤回失效 | 独立触发 |
| 真实 Embedding 调用 | **0** |
| 外部模型调用 | **0** |

影响链：`sourceEvent → memoryEvent → hypothesis → knowledgeVersion → featureSnapshot → policyProposal → matchingDecision`。

`publishesMatch=false` · `usableAsTrainingData=false`
