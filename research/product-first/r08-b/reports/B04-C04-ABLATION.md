# B04-C04 多路融合消融

runId：`b04-c04-20261201T050252Z`。融合 `b04-c04-equal-rrf-0.1`。`k_constant=60`，每个出现的通道权重 1.0。
权重没有按已知参考搜索。决策 K 与单路评价相同。
C02.1 与 L4-B 的参考分开计算。

## b04-c02.1 / L1 / REP0_R1_P0

| 组合 | K=5 | K=10 | K=20 |
| --- | ---: | ---: | ---: |
| C1 | 1.0000 | 1.0000 | 1.0000 |
| C2 | 0.6711 | 0.7149 | 0.7851 |
| C3 | 0.6754 | 0.8596 | 1.0000 |
| C1+C2 | 0.7412 | 0.9298 | 1.0000 |
| C1+C3 | 0.9254 | 1.0000 | 1.0000 |
| C2+C3 | 0.6886 | 0.7675 | 1.0000 |
| C1+C2+C3 | 0.8070 | 0.9737 | 1.0000 |

主 K=10。融合相对单路新增已知正例 {'C1': 0, 'C2': 13, 'C3': 5}。
融合相对单路遗漏已知正例 {'C1': 1, 'C2': 0, 'C3': 0}。
融合 Top-K 明确冲突 12。
只被一路 Top-K 找到的已知正例 {'C1': 3}。
UNKNOWN / UNRESOLVED：{'judgmentVocabulary': ['POSITIVE', 'NEGATIVE', 'AMBIGUOUS', 'UNJUDGED'], 'unknownToken': 0, 'unresolvedToken': 0, 'criticalUnknownDirectedPairs': 92, 'criticalUnknownInFusionTopK': 0, 'note': 'C02.1 designed judgments have no UNKNOWN or UNRESOLVED token. CRITICAL_UNKNOWN comes from eligibility enumeration and is not copied from a reference label.'}。

C1+C3 与冻结 C4-PARTIAL 排序差异 0。

## b04-c02.1 / L2 / REP0_R1_P0

| 组合 | K=5 | K=10 | K=20 |
| --- | ---: | ---: | ---: |
| C1 | 1.0000 | 1.0000 | 1.0000 |
| C2 | 0.6447 | 0.7412 | 0.9254 |
| C3 | 0.6754 | 0.8596 | 1.0000 |
| C1+C2 | 0.8377 | 0.9561 | 1.0000 |
| C1+C3 | 0.9254 | 1.0000 | 1.0000 |
| C2+C3 | 0.7149 | 0.8377 | 1.0000 |
| C1+C2+C3 | 0.8860 | 1.0000 | 1.0000 |

主 K=10。融合相对单路新增已知正例 {'C1': 0, 'C2': 13, 'C3': 6}。
融合相对单路遗漏已知正例 {'C1': 0, 'C2': 0, 'C3': 0}。
融合 Top-K 明确冲突 12。
只被一路 Top-K 找到的已知正例 {'C1': 2}。
UNKNOWN / UNRESOLVED：{'judgmentVocabulary': ['POSITIVE', 'NEGATIVE', 'AMBIGUOUS', 'UNJUDGED'], 'unknownToken': 0, 'unresolvedToken': 0, 'criticalUnknownDirectedPairs': 92, 'criticalUnknownInFusionTopK': 0, 'note': 'C02.1 designed judgments have no UNKNOWN or UNRESOLVED token. CRITICAL_UNKNOWN comes from eligibility enumeration and is not copied from a reference label.'}。

C1+C3 与冻结 C4-PARTIAL 排序差异 0。

## b04-c02.1 / A3 / REP0_R1_P0

| 组合 | K=5 | K=10 | K=20 |
| --- | ---: | ---: | ---: |
| C1 | 1.0000 | 1.0000 | 1.0000 |
| C2 | 0.6447 | 0.7412 | 0.8728 |
| C3 | 0.6754 | 0.8596 | 1.0000 |
| C1+C2 | 0.8289 | 0.9868 | 1.0000 |
| C1+C3 | 0.9254 | 1.0000 | 1.0000 |
| C2+C3 | 0.7412 | 0.8553 | 1.0000 |
| C1+C2+C3 | 0.9298 | 1.0000 | 1.0000 |

主 K=10。融合相对单路新增已知正例 {'C1': 0, 'C2': 13, 'C3': 6}。
融合相对单路遗漏已知正例 {'C1': 0, 'C2': 0, 'C3': 0}。
融合 Top-K 明确冲突 12。
只被一路 Top-K 找到的已知正例 {'C1': 3}。
UNKNOWN / UNRESOLVED：{'judgmentVocabulary': ['POSITIVE', 'NEGATIVE', 'AMBIGUOUS', 'UNJUDGED'], 'unknownToken': 0, 'unresolvedToken': 0, 'criticalUnknownDirectedPairs': 92, 'criticalUnknownInFusionTopK': 0, 'note': 'C02.1 designed judgments have no UNKNOWN or UNRESOLVED token. CRITICAL_UNKNOWN comes from eligibility enumeration and is not copied from a reference label.'}。

C1+C3 与冻结 C4-PARTIAL 排序差异 0。

## b04-c022-l4b-dev-0.2 / L1 / EQUAL

| 组合 | K=1 | K=3 | K=5 |
| --- | ---: | ---: | ---: |
| C1 | 0.3333 | 0.3333 | 0.3333 |
| C2 | 0.3333 | 0.3333 | 0.3333 |
| C3 | 1.0000 | 1.0000 | 1.0000 |
| C1+C2 | 0.3333 | 0.3333 | 0.3333 |
| C1+C3 | 1.0000 | 1.0000 | 1.0000 |
| C2+C3 | 1.0000 | 1.0000 | 1.0000 |
| C1+C2+C3 | 1.0000 | 1.0000 | 1.0000 |

主 K=5。融合相对单路新增已知正例 {'C1': 16, 'C2': 16, 'C3': 0}。
融合相对单路遗漏已知正例 {'C1': 0, 'C2': 0, 'C3': 0}。
融合 Top-K 明确冲突 2。
只被一路 Top-K 找到的已知正例 {'C3': 16}。
UNKNOWN / UNRESOLVED：{'legalRelationship': {'UNKNOWN': 0, 'UNRESOLVED': 254, 'CONFLICT': 10, 'SUPPORTED': 24}, 'fusionTopKRelationship': {'UNKNOWN': 0, 'UNRESOLVED': 70, 'CONFLICT': 2, 'SUPPORTED': 24}, 'legalPreferenceUnknown': {'A_TO_B': 127, 'B_TO_A': 3}, 'fusionTopKPreferenceUnknown': {'A_TO_B': 52}, 'legalExperienceUnknown': 254, 'fusionTopKExperienceUnknown': 70, 'referenceFileRelationship': {'UNKNOWN': 0, 'UNRESOLVED': 348, 'CONFLICT': 12, 'SUPPORTED': 24}, 'referenceFileUnknownOrUnresolved': {'experienceOpportunity:NONE:UNKNOWN': 348, 'preferenceSatisfaction:A_TO_B:UNKNOWN': 180, 'preferenceSatisfaction:B_TO_A:UNKNOWN': 4, 'relationshipHypothesis:NONE:UNRESOLVED': 348}, 'note': 'UNKNOWN and UNRESOLVED stay distinct. Metrics map both to AMBIGUOUS and do not treat either as a negative. Legal counts cover the discovery pool; reference-file counts include labels outside that pool. These designed reference states are not copied into criticalUnknowns.'}。

## b04-c022-l4b-dev-0.2 / L1 / EXPANDED

| 组合 | K=1 | K=3 | K=5 |
| --- | ---: | ---: | ---: |
| C1 | 0.3333 | 0.3333 | 0.3333 |
| C2 | 0.7917 | 1.0000 | 1.0000 |
| C3 | 1.0000 | 1.0000 | 1.0000 |
| C1+C2 | 0.8750 | 1.0000 | 1.0000 |
| C1+C3 | 1.0000 | 1.0000 | 1.0000 |
| C2+C3 | 0.9167 | 1.0000 | 1.0000 |
| C1+C2+C3 | 0.9583 | 1.0000 | 1.0000 |

主 K=5。融合相对单路新增已知正例 {'C1': 16, 'C2': 0, 'C3': 0}。
融合相对单路遗漏已知正例 {'C1': 0, 'C2': 0, 'C3': 0}。
融合 Top-K 明确冲突 9。
只被一路 Top-K 找到的已知正例 {}。
UNKNOWN / UNRESOLVED：{'legalRelationship': {'UNKNOWN': 0, 'UNRESOLVED': 254, 'CONFLICT': 10, 'SUPPORTED': 24}, 'fusionTopKRelationship': {'UNKNOWN': 0, 'UNRESOLVED': 207, 'CONFLICT': 9, 'SUPPORTED': 24}, 'legalPreferenceUnknown': {'A_TO_B': 127, 'B_TO_A': 3}, 'fusionTopKPreferenceUnknown': {'A_TO_B': 97, 'B_TO_A': 3}, 'legalExperienceUnknown': 254, 'fusionTopKExperienceUnknown': 207, 'referenceFileRelationship': {'UNKNOWN': 0, 'UNRESOLVED': 348, 'CONFLICT': 12, 'SUPPORTED': 24}, 'referenceFileUnknownOrUnresolved': {'experienceOpportunity:NONE:UNKNOWN': 348, 'preferenceSatisfaction:A_TO_B:UNKNOWN': 180, 'preferenceSatisfaction:B_TO_A:UNKNOWN': 4, 'relationshipHypothesis:NONE:UNRESOLVED': 348}, 'note': 'UNKNOWN and UNRESOLVED stay distinct. Metrics map both to AMBIGUOUS and do not treat either as a negative. Legal counts cover the discovery pool; reference-file counts include labels outside that pool. These designed reference states are not copied into criticalUnknowns.'}。

## b04-c022-l4b-dev-0.2 / L2 / EQUAL

| 组合 | K=1 | K=3 | K=5 |
| --- | ---: | ---: | ---: |
| C1 | 0.3333 | 0.3333 | 0.3333 |
| C2 | 0.3333 | 0.3333 | 0.3333 |
| C3 | 1.0000 | 1.0000 | 1.0000 |
| C1+C2 | 0.3333 | 0.3333 | 0.3333 |
| C1+C3 | 1.0000 | 1.0000 | 1.0000 |
| C2+C3 | 1.0000 | 1.0000 | 1.0000 |
| C1+C2+C3 | 1.0000 | 1.0000 | 1.0000 |

主 K=5。融合相对单路新增已知正例 {'C1': 16, 'C2': 16, 'C3': 0}。
融合相对单路遗漏已知正例 {'C1': 0, 'C2': 0, 'C3': 0}。
融合 Top-K 明确冲突 2。
只被一路 Top-K 找到的已知正例 {'C3': 16}。
UNKNOWN / UNRESOLVED：{'legalRelationship': {'UNKNOWN': 0, 'UNRESOLVED': 254, 'CONFLICT': 10, 'SUPPORTED': 24}, 'fusionTopKRelationship': {'UNKNOWN': 0, 'UNRESOLVED': 70, 'CONFLICT': 2, 'SUPPORTED': 24}, 'legalPreferenceUnknown': {'A_TO_B': 127, 'B_TO_A': 3}, 'fusionTopKPreferenceUnknown': {'A_TO_B': 52}, 'legalExperienceUnknown': 254, 'fusionTopKExperienceUnknown': 70, 'referenceFileRelationship': {'UNKNOWN': 0, 'UNRESOLVED': 348, 'CONFLICT': 12, 'SUPPORTED': 24}, 'referenceFileUnknownOrUnresolved': {'experienceOpportunity:NONE:UNKNOWN': 348, 'preferenceSatisfaction:A_TO_B:UNKNOWN': 180, 'preferenceSatisfaction:B_TO_A:UNKNOWN': 4, 'relationshipHypothesis:NONE:UNRESOLVED': 348}, 'note': 'UNKNOWN and UNRESOLVED stay distinct. Metrics map both to AMBIGUOUS and do not treat either as a negative. Legal counts cover the discovery pool; reference-file counts include labels outside that pool. These designed reference states are not copied into criticalUnknowns.'}。

## b04-c022-l4b-dev-0.2 / L2 / EXPANDED

| 组合 | K=1 | K=3 | K=5 |
| --- | ---: | ---: | ---: |
| C1 | 0.3333 | 0.3333 | 0.3333 |
| C2 | 0.9583 | 1.0000 | 1.0000 |
| C3 | 1.0000 | 1.0000 | 1.0000 |
| C1+C2 | 0.9583 | 1.0000 | 1.0000 |
| C1+C3 | 1.0000 | 1.0000 | 1.0000 |
| C2+C3 | 1.0000 | 1.0000 | 1.0000 |
| C1+C2+C3 | 1.0000 | 1.0000 | 1.0000 |

主 K=5。融合相对单路新增已知正例 {'C1': 16, 'C2': 0, 'C3': 0}。
融合相对单路遗漏已知正例 {'C1': 0, 'C2': 0, 'C3': 0}。
融合 Top-K 明确冲突 9。
只被一路 Top-K 找到的已知正例 {}。
UNKNOWN / UNRESOLVED：{'legalRelationship': {'UNKNOWN': 0, 'UNRESOLVED': 254, 'CONFLICT': 10, 'SUPPORTED': 24}, 'fusionTopKRelationship': {'UNKNOWN': 0, 'UNRESOLVED': 207, 'CONFLICT': 9, 'SUPPORTED': 24}, 'legalPreferenceUnknown': {'A_TO_B': 127, 'B_TO_A': 3}, 'fusionTopKPreferenceUnknown': {'A_TO_B': 106, 'B_TO_A': 3}, 'legalExperienceUnknown': 254, 'fusionTopKExperienceUnknown': 207, 'referenceFileRelationship': {'UNKNOWN': 0, 'UNRESOLVED': 348, 'CONFLICT': 12, 'SUPPORTED': 24}, 'referenceFileUnknownOrUnresolved': {'experienceOpportunity:NONE:UNKNOWN': 348, 'preferenceSatisfaction:A_TO_B:UNKNOWN': 180, 'preferenceSatisfaction:B_TO_A:UNKNOWN': 4, 'relationshipHypothesis:NONE:UNRESOLVED': 348}, 'note': 'UNKNOWN and UNRESOLVED stay distinct. Metrics map both to AMBIGUOUS and do not treat either as a negative. Legal counts cover the discovery pool; reference-file counts include labels outside that pool. These designed reference states are not copied into criticalUnknowns.'}。

## 读法

C02.1 上 C1 在 K=5、10、20 的已知正例宏召回已经是 1。C1+C3 复现冻结的 C4-PARTIAL。把 C2 加进固定 K 后，L1 在 K=10 遗漏了 C1 已经找到的 1 个已知正例。
L4-B 等量信息下，C1+C2 仍是 0.333。召回升到 1 的组合都包含 C3。C3 与设计参考共用体验规则，这个 1 不是语义通道的独立增益。
L4-B 扩展原文下，C2 自己的 K=5 召回已经是 1。融合 Top-K 的明确冲突从等量信息的 2 个增加到 9 个。
L4-B 关系参考文件有 348 个 UNRESOLVED、12 个 CONFLICT，没有 UNKNOWN。合法候选池里是 254 个 UNRESOLVED 和 10 个 CONFLICT。偏好与体验上的 UNKNOWN 单独计数，不并入 UNRESOLVED，也不写入推理输入。

`publishesMatch=false`。

