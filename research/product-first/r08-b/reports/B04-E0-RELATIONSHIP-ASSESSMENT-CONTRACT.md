# B04-E0 关系评估输出合同

日期：2026-12-01。实现见 `relationship_b04.e0_rules`。`publishesMatch=false`。

`RelationshipAssessment` 至少包含：

- `pairId`
- `purpose`
- `directionAssessments`
- `similarityEvidence`
- `complementarityEvidence`
- `preferenceSatisfaction`
- `compatibilityEvidence`
- `sharedPossibilities`
- `criticalConflicts`
- `missingKnowledge`
- `clarificationQuestions`
- `evidenceRefs`
- `contextDigest`
- `reasoningStrategy`
- `modelMetadata`
- `researchStatus`
- `publishesMatch=false`

五类关系信息各自成条：`SIMILARITY`、`COMPLEMENTARITY`、`PREFERENCE_SATISFACTION`、`COMPATIBILITY`、`SHARED_POSSIBILITY`。

每条包含 `hypothesisId`、`relationDimension`、`direction`、`subjectEvidenceRefs`、`counterpartEvidenceRefs`、`status`、`scope`、`rationale`、`missingEvidence`、`contradictionEvidence`。

状态只使用 `SUPPORTED`、`CONFLICT`、`UNKNOWN`、`NOT_APPLICABLE`。没有关系兼容分。比较状态只是按冲突、支持、未知、不适用折叠后的对照字段，不能写成兼容性。

`A_TO_B` 用 A 的偏好对照 B 的已确认本人事实。`B_TO_A` 反过来。一侧支持不会写成另一侧支持。共同机会存在也不等于双方同意。

输出同时保留四层：

- `semanticRelationshipAssessment`
- `eligibilityDecision`
- `purposeEligibility`
- `effectiveRecommendation=false`

`finalRecommendation=false`。空结果和 `UNKNOWN` 是合法输出。

E0 不猜测人格、吸引力、心理状态、隐含恋爱意愿或未来行为。开放语义留在 `UNKNOWN`。召回名次不进入推理。

`publishesMatch=false`。
