# B06-02 Training Evidence Gate Report

runId：`b06-02-20261202T120000Z`

## 独立边界

不信任：`confirmed=true`、`synthetic=true`、`usableAsTrainingData`、历史 PASS、裸事件 ID、调用方 `consentAllowed`。

必须：可信注册表（**eventId ↔ 冻结内容摘要**）、已提交状态、匹配决策、候选集成员、双方身份、方向、用途、特征快照、决策版本、曝光关联、时间、观察窗口、当前训练用途授权。

同一 ID 同内容：幂等。同一 ID 不同内容：`ID_CONTENT_CONFLICT`。

## 历史资产隔离

| 来源 | 全局训练接受 | 隔离 |
| --- | ---: | ---: |
| B05-03 108 事件 + 4 反馈 | 0 | 全部 |
| B06-01 34 事件 / 34 记忆 / 10 假设 / 6 确认 | 0 | 全部 |

不改写历史运行；不补造真实授权。

## 本轮闸门

| 状态 | 数量 |
| --- | ---: |
| ACCEPTED_RESEARCH_TRAINING_EVIDENCE | 566 |
| CONSENT_MISSING | 154 |

污染套件 `allHandled=true`，`hardcodedZeroMetrics=false`。

`usableAsTrainingData=false`（研究样本 `researchDatasetEligible` 可 true）
