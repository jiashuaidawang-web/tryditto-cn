# B06-02 Matching Learning Dataset Report

runId：`b06-02-20261202T120000Z` · seed=`20261202`

## 合成规模

| 项 | 值 |
| --- | ---: |
| 用户 | 160 |
| 周期 | 4 |
| 关系决策 | 720 |
| 曝光 | 457 |
| 时点特征快照 | 1440 |
| 标签观察 | 5760 |
| 样本 | 5760 |
| 研究可入选 | 4167 |
| 排除 | 余下（未成熟/删失/无授权等） |

标记：`DESIGNED_SYNTHETIC_DATA`、`REFERENCE_RULE_OVERLAP`；非真实市场数据。

## 逻辑实体

继承 15 核心实体，并增加 ObservationWindow、LabelObservation、FeatureDefinitionVersion、DatasetLineage、ModelVersion、EvaluationRun 合同字段。不锁定生产 DDL。

## Point-in-Time

`availableAt`/`featureAsOf` ≤ `decisionAt`。UNKNOWN 禁止赋值；已知 0 与 UNKNOWN / NOT_APPLICABLE 分离。禁止事后知识回填。

## 决策与曝光

`selected=true` ≠ `exposed=true`。未选中/未曝光 ≠ 负样本。`selectionProbability` 缺失保持 null，禁止补造。

## 数据集版本

`TrainingDatasetVersion` status=`RESEARCH_ONLY`；相同输入 digest 稳定；不可覆盖旧版本；`usableAsTrainingData=false`。

`publishesMatch=false`
