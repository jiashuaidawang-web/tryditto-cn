# B04-E0 关系推理上下文合同

日期：2026-12-01。实现见 `relationship_b04.reasoning_context`。`publishesMatch=false`。

发现记录里的 `authorizedSnapshotRefs` 可以只是数据集版本，`evidenceRefs` 可以只是体验机会标识。它们不是双方知识。Context Resolver 按身份、用途和已保存的研究快照重新绑定，只读，不补造快照、证据或授权。

## RelationshipReasoningContext

状态是 `READY` 或 `NOT_READY`。`READY` 至少包含：

- `pairId`
- `directionId`：`A_TO_B` 与 `B_TO_A`
- `purpose`
- `ownerKnowledge`
- `counterpartKnowledge`
- `authorizedEvidenceRefs`
- `effectiveBoundaries`
- `criticalUnknowns`
- `confirmedIntent`
- `contextDigest`
- `snapshotVersions`
- `eligibilityContext`
- `researchProvenance`
- `publishesMatch=false`

每侧知识分开保存：

- 用户已确认的事实。
- 用户明确表达的偏好。
- 用户边界。
- 用户当前关系意图。
- 未经确认的假设。
- 缺失与拒答。

这些认知状态不能合并成一个“已知程度”。

## 授权

授权要同时满足：快照摘要与正文一致，所有者和用途一致，修订和回执绑定一致，来源属于 `REVIEWED_SYNTHETIC` 或 `DETERMINISTIC_QUESTIONNAIRE`，真实用户授权标志为 false，知识正文通过摘要校验。调用方传入的 `VERIFIED` 或 `verified=true` 不构成授权。

撤回同意、过期、未生效、模型候选来源、摘要不一致、缺少一侧快照，都返回 `NOT_READY`。

资格不通过不等于上下文不存在。硬边界、封禁和关键未知可以留在 `eligibilityContext`。关系语义仍然不能发布匹配，也不能代替实时资格门禁。

## 三套数据

- B02 V2 的已授权研究快照只有 B04-F01 实际保存的 HP-001。其余冻结关系标签不进入推理，也不做 Holdout 评分。
- C02.1 使用已经物化的研究快照和知识正文。
- L4-B 的回执修订号是数据集版本，没有可绑定的双方研究快照。单向合成资格保持 `ONE_DIRECTION_SYNTHETIC_NOT_BILATERAL_AUTHORIZATION`。Oracle 标记为 `DESIGNED_SYNTHETIC` 且不进入上下文。Canonical 未消费。B03 未验收提取不进入上下文。

`publishesMatch=false`。
