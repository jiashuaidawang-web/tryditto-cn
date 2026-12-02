# V5 Matching Learning Dataset Contract

版本：`v5-matching-learning-dataset-contract-0.1`  
日期：`2026-12-02`  
状态：`RESEARCH_CONTRACT` / 实体为研究模式，未建生产表  
来源：`fad3acb` 学习飞轮档案 + B04-CLOSE 移交限制  
本轮：外部模型调用 `0`；无训练集构建、无训练、无生产库写入。

## 1. 分离规则

| 规则 | 合同 |
| --- | --- |
| 个人学习 / 全局学习 | 两条闭环分开存储、分开授权、分开版本 |
| 模型文本 | 关系推理输出是特征候选，不是 FeedbackEvent |
| 合成样本 | 只能进入 `SYNTHETIC_RESEARCH` 数据集，不能进入真实训练 |
| 决策时点 | 学习行绑定匹配当时的快照与策略版本 |
| 匹配同意 / 训练同意 | 两种同意独立；见标签合同 |

禁止用三个月后的最新画像解释当时的匹配。该行若缺少决策时快照，标记 `TIME_TRAVEL_BLOCKED`，不进训练。

## 2. 实体

字段是最小研究合同，不是 DDL。

| 实体 | 最小字段 | 备注 |
| --- | --- | --- |
| MatchingRun | `runId`, `poolScope`, `startedAt`, `policyVersion`, `funnelConfigId`, `synthetic` | 一次池级决策 |
| MatchingContextSnapshot | `contextId`, `runId`, `asOf`, `eligibilityDigest`, `capacityDigest` | 决策当时上下文 |
| CandidateSet | `candidateSetId`, `runId`, `subjectUserId`, `memberPairIds`, `channelMix` | 保留未曝光成员 |
| CandidateDecision | `decisionId`, `candidateSetId`, `pairId`, `stage`, `kept`, `dropReason` | L0–L4 去留 |
| RelationshipFeatureSnapshot | `featureSnapshotId`, `pairId`, `revisionA`, `revisionB`, `purpose`, `fiveDimEvidenceRef`, `evidenceValidatorStatus` | 五维证据指针，不内嵌未校验模型散文 |
| DirectionalUtility | `utilityId`, `featureSnapshotId`, `direction`, `value`, `known`, `unit` | `known=false` 时 `value=null` |
| MatchingDecision | `matchDecisionId`, `runId`, `pairId`, `selected`, `emptyReason`, `aggregationArm`, `policyIdA`, `policyIdB` | `selected=false` 是合法结果 |
| MatchExposureEvent | `exposureId`, `matchDecisionId`, `subjectUserId`, `exposedAt`, `surface` | 未曝光不生成此事件 |
| InvitationEvent | `invitationId`, `exposureId`, `actorUserId`, `action`, `at`, `idempotencyKey` | 动作见状态机协议 |
| DateEvent | `dateEventId`, `invitationId`, `action`, `reasonClass`, `at` | `reasonClass` 必填于取消 |
| FeedbackEvent | `feedbackId`, `subjectUserId`, `direction`, `label`, `reasonCode`, `source`, `confirmed` | 方向标签不交叉复制 |
| LearningSample | `sampleId`, `feedbackId`, `featureSnapshotId`, `maturity`, `censorReason`, `loop` | `loop` = `PERSONAL` 或 `GLOBAL` |
| TrainingDatasetVersion | `datasetVersion`, `sampleIds`, `consentCutoff`, `synthetic`, `builtAt` | 同意撤销触发重建 |
| MatchingPolicyVersion | `policyVersion`, `scope`, `weightsStatus`, `parentVersion` | 权重状态默认 `ILLUSTRATIVE_NOT_LOCKED` |
| LearningConsent | `consentId`, `userId`, `purpose`, `granted`, `revokedAt` | 与匹配授权分键 |

`direction` ∈ {`A_TO_B`, `B_TO_A`}。`unit` 固定为 `RESEARCH_RELATIVE_UTILITY`，不是恋爱成功概率。

## 3. 版本与重建

| 事件 | 数据集动作 |
| --- | --- |
| 用户撤销 `LearningConsent` | 受影响 `TrainingDatasetVersion` 标记 `REBUILD_REQUIRED`；重建时剔除该用户样本 |
| 用户撤销匹配授权 | 新的 MatchingRun 不得入选；已冻结研究行保留审计指针，默认不再进入新训练集 |
| 快照修订 | 新修订写新 `RelationshipFeatureSnapshot`；旧决策仍指向旧修订 |
| 策略版本更替 | 只影响之后的 MatchingRun；不回写历史 `MatchingDecision` |

最小化：训练集保存决策时特征引用、标签、同意指针与版本。不保存全量聊天，不把对方主观评价写入本人 Persona。

## 4. 本轮允许的载体

唯一冻结输入样例：

`research/product-first/r08-b/datasets/b05-inputs/B05-FROZEN-RESEARCH-INPUT-MANIFEST.json`

`usableAsTrainingData=false`。`referenceClass=DESIGNED_SYNTHETIC_RESEARCH_INPUT`。

## 5. 明确排除

- 生产数据库、生产 Qdrant、生产 `match` 表
- 调用方传入的成功标志当作外部存储已删除
- 未校准的 `score/100` 写成 `P(outcome)`
- 模型 `SUPPORTED` 计数写成产品效果

## Gate

| gate | status |
| --- | --- |
| publishesMatch | false |
| finalRecommendation | false |
| dataset built this round | research-only synthetic in B06-02; usableAsTrainingData=false |
| model training | false |

`publishesMatch=false`. `finalRecommendation=false`.
