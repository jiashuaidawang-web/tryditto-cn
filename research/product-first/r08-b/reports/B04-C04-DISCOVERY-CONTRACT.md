# B04-C04 候选发现输出合同

日期：2026-12-01。实现见 `relationship_b04.c4_execute`。`publishesMatch=false`。

一条发现记录只描述“谁可以进入关系推理”，不描述“两人是否适合”。

必填字段：

- `ownerId`
- `candidateId`
- `purpose`
- `retrievalSources`：每个来源包含通道、该通道内名次、权重和 `kConstant`。
- `directionalEvidence`：正向名次和反向名次。`confirmsRelationship=false`。
- `experienceEvidence`：C3 名次和已保存的机会标识。`confirmsRelationship=false`。
- `authorizedSnapshotRefs`
- `evidenceRefs`
- `criticalUnknowns`：只来自资格枚举或本轮观察到的空通道。不写入设计参考的正负标签，也不写入参考里的 `UNKNOWN` 或 `UNRESOLVED`。这两类状态留在评价账本。
- `eligibilityReceiptRefs`
- `rankingVersion`：`b04-c04-equal-rrf-0.1`
- `publishesMatch=false`

同时固定：

- `scoreIsNotCompatibility=true`
- `candidateEntersReasoning=true`
- `finalRecommendation=false`

进入关系推理不等于推荐，也不等于发布匹配。融合分数不能冒充关系兼容性。

本轮实例在 `datasets/b04-c04/runs/b04-c04-20261201T050252Z/discovery-records.json`。它只包含 C1+C2+C3 在固定主 K 内的候选：C02.1 为 K=10，L4-B 为 K=5。
