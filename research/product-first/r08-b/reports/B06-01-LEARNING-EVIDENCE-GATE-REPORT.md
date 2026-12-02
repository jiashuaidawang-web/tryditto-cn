# B06-01 Learning Evidence Gate Report

runId：`b06-01-20261202T100000Z`

## 独立消费边界

B06 建立独立 Learning Evidence Gate，不继承 B05-03 聚合级布尔同意或默认 `confirmed=true`。

必查字段：`eventId`、`eventDigest`、`payloadDigest`、`feedbackEventId`、`matchingRunId`、`matchingDecisionId`、`matchId`、`subjectUserId`、`counterpartUserId`、`direction`、`purpose`、`actorId`、`actorType`、`source`、`committedStatus`、`occurredAt`、`recordedAt`、`observationWindow`、`sourceSnapshotRevision`、`feedbackConfirmed`、`learningConsentRef`、`currentConsentStatus`、`synthetic`。

## 禁止的信任捷径

| 捷径 | 本轮处理 |
| --- | --- |
| 仅 `confirmed=true` | 拒绝；历史另加 `HISTORICAL_CONFIRMED_NOT_TRUSTED_ALONE` |
| 仅 `synthetic=true` | 必须落入受控合成注册表 |
| 仅账本存在 | 不足；需 commit class + digest |
| 仅 ID 字符串 | 不足；需 payload/event digest 绑定 |

## 提交状态分离

`COMMITTED_EVENT` / `REJECTED_ATTEMPT` / `DUPLICATE_REPLAY` / `UNVERIFIED_HISTORICAL_EVENT`

失败尝试、版本冲突、非法动作不得形成学习证据。

## B05-03 历史对账

| 项 | 值 |
| --- | --- |
| 事件账本 | 108 |
| 反馈 | 4 |
| 学习接受 | **0** |
| 隔离 | **4**（全部 `HISTORICAL_UNVERIFIED`） |

四条反馈内容（诊断，不可推导长期偏好）：

1. `p00100_00000` → `p00100_00036`：`MEET_AGAIN_WILLING`
2. `p00100_00036` → `p00100_00000`：`MEET_AGAIN_WILLING`
3. `p00100_00020` → `p00100_00024`：`MEET_AGAIN_WILLING`
4. `p00100_00024` → `p00100_00020`：`MEET_AGAIN_UNWILLING`，`reasonCode=RELATIONSHIP`，`reasonScope=EVENT`

未补造真实确认。独立合成轨迹另建。

## 合成轨迹闸门结果

| 状态 | 数量 |
| --- | --- |
| `ACCEPTED_RESEARCH_EVENT` | 34 |
| `CONSENT_REVOKED` | 1 |

## 学习输入状态枚举

已实现并审计：`ACCEPTED_RESEARCH_EVENT`、`DUPLICATE`、`HISTORICAL_UNVERIFIED`、`INVALID_LINEAGE`、`INVALID_ACTOR`、`UNCONFIRMED`、`CONSENT_MISSING`、`CONSENT_REVOKED`、`PURPOSE_NOT_ALLOWED`、`EVENT_NOT_COMMITTED`、`QUARANTINED`。

`publishesMatch=false` · `usableAsTrainingData=false`
