# R09 Event and Transaction Design

版本：`r09-event-and-transaction-design-0.1`

## 1. 原则

1. 权威业务成功 = **DB 事务提交后的聚合状态**，不是日志行。  
2. Transactional Outbox 与聚合同事务。  
3. `Committed Event` 与 `Rejected Attempt` 分表/分型。  
4. 幂等键：业务自然键 + 内容 digest；同键同内容幂等；同键异内容 `ID_CONTENT_CONFLICT`。  
5. 失败事件不得当成功反馈进入学习。

```mermaid
sequenceDiagram
  participant API
  participant App as AppService
  participant DB
  participant Worker
  API->>App: command + idempotencyKey
  App->>DB: begin
  App->>DB: CAS aggregate version
  alt success
    App->>DB: write state + outbox
    App->>DB: commit
    Worker->>DB: publish outbox
    Worker->>DB: committed_event
  else conflict/fail
    App->>DB: rejected_attempt
    App->>DB: commit/rollback per policy
  end
```

## 2. 事件摘要合同

每条 committed event 最少：`eventId`, `eventType`, `aggregateType`, `aggregateId`, `aggregateVersion`, `payloadDigest`, `occurredAt`, `recordedAt`, `actorId`, `actorType`, `synthetic`, `correlationId`。

匹配相关另需：`matchingDecisionId`, `pairId`, `direction?`, `purpose`, `consentReceiptRefs[]`。

## 3. 关键事务用例

| 用例 | 事务内 | 事务后 |
| --- | --- | --- |
| 授权授予/撤回 | consent 行 + receipt + outbox | 缓存失效；阻断进行中 job 协作信号 |
| Snapshot 确认 | 校验提案 digest；CAS revision；outbox | 触发 embedding 增量 job |
| 全局求解提交 | decisions + candidate 历史 + outbox | 通知 delivery worker |
| 交付 | 重验；receipt；容量预留；outbox | 推送邀请 |
| 接受邀请 | 方向态 CAS；互惠检测；outbox | 约会建议 job |
| 反馈提交 | feedback committed；outbox | 学习 gate |
| 学习确认 | 拒 stale；写 claim/snapshot；outbox | 重评 job |

## 4. 投递、重试、死信

- Worker 拉取 `published_at IS NULL`，至少一次投递。  
- 重试指数退避；毒丸入 DLQ 表；人工/自动消毒。  
- 重放：按 `eventId` 顺序；消费者幂等。

## 5. 并发

- 聚合 `version` 乐观锁。  
- 容量预留：条件更新 `reserved_count`。  
- 邀请双接受：每方向单行 CAS，互惠用事务或确定性后置步进。

## 6. 与学习隔离

仅 `committed_status=COMMITTED` 且 registry 命中的事件可过 Learning/Training Gate。B05-03/B06 历史 `HISTORICAL_UNVERIFIED` 模式继续作为设计警示。
