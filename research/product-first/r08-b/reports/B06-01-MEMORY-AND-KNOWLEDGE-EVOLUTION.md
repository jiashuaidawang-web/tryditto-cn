# B06-01 Memory and Knowledge Evolution

runId：`b06-01-20261202T100000Z`

## 记忆分层

| 层 | 含义 | 本轮 |
| --- | --- | --- |
| Semantic Memory | 经确认的用户知识 | 版本化快照 |
| Episodic Memory | 经验证的历史事件 | 34 条 memory events |
| Preference Hypothesis | 待确认偏好 | 10 条 |
| Personal Matching Policy | 版本化服务策略提案 | 独立层，不与知识混写 |

不改 User Agent 的 Persona/Taste/Boundary/Intent/Voice/Memory 六维领域模型；只加学习与存储机制。

## Episodic Memory

合同字段含：`memoryEventId`、`ownerId`、`eventType`、`sourceEventRefs`、`matchingDecisionId`、`matchId`、`purpose`、`eventScope`、`observedFacts`、`occurredAt`、`recordedAt`、`sourceProvenance`、`confirmationStatus`、`learningConsentRef`、`memoryVersion`、`retentionStatus`、`sourceDigest`、`synthetic`、`usableAsTrainingData`。

约束：不把本人事件升级为对方长期画像；历史记忆 ≠ 当前意图；不存模型虚构共同经历。

## 反馈分类实绩

| 类 | 数量 |
| --- | --- |
| EVENT_ONLY | 19 |
| EXPLICIT_CONFIRMED_PREFERENCE | 6 |
| NO_LEARNING_SIGNAL | 3 |
| FEASIBILITY_FEEDBACK | 2 |
| PREFERENCE_HYPOTHESIS | 2 |
| EXPLICIT_KNOWLEDGE_CORRECTION | 1 |
| NEEDS_CLARIFICATION | 1 |

要点：

- 无具体原因的 `MEET_AGAIN_WILLING` / `MEET_AGAIN_UNWILLING` → `EVENT_ONLY`
- 时间取消 → `FEASIBILITY_FEEDBACK`，不映射为关系失败
- 单次拒绝不扩张为永久偏好

## 偏好假设与确认

| 状态 | 数量 |
| --- | --- |
| CONFIRMED | 6 |
| NEEDS_CLARIFICATION | 3 |
| REJECTED | 1 |

确认前假设不得进入可信知识（H3 支持）。用户可拒绝系统假设（`traj_reject_hypothesis`）。

## 知识版本演进

| 操作 | 数量 |
| --- | --- |
| ADD | 3 |
| UPDATE / SUPERSEDE / NARROW_SCOPE | 3 |
| RETRACT | 0 |

每次更新绑定：owner、原版本、假设、确认事件、授权、新内容、来源、时间、新版本、摘要。

禁止：模型代确认、跨用户更新、局部事件永久人格化、未授权更新、算法覆盖硬边界。

## 时间与冲突

保留 `validFrom` / `recordedAt` / 版本；旧知识进 `historicalPreferences`；当前有效声明治理消费。  
`traj_revise_preference`：indoor → outdoor（SUPERSEDE）再 NARROW_SCOPE 到 `WEEKEND_ONLY`。

`publishesMatch=false` · `usableAsTrainingData=false`
