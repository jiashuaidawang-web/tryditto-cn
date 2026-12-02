# R09 Event and Transaction Design

版本：`r09-event-and-transaction-design-0.1`  
日期：`2026-12-02`  
状态：`DESIGN_FOR_REVIEW`  
范围：匹配交付、邀请、约会、反馈与学习证据的事务边界。不实现代码，不把 B05-03 的内存 CAS 当成生产证明。

门禁：Semantic Accuracy=`UNRESOLVED`；Product Effectiveness=`NOT_RUN`；Production Release=`NO-GO`；`publishesMatch=false`；`finalRecommendation=false`。

研究依据：`research/product-first/r08-b/reports/B05-03-REPLAY-AND-CONCURRENCY-REPORT.md`，`research/product-first/r08-b/reports/B05-03-EVENT-AND-FEEDBACK-DATA-REPORT.md`，`research/product-first/r08-b/reports/B05-03-INVITATION-AND-MUTUAL-ACCEPTANCE.md`，`research/product-first/r08-b/reports/B06-01-LEARNING-EVIDENCE-GATE-REPORT.md`，`research/product-first/r08-b/reports/B06-02-TRAINING-EVIDENCE-GATE-REPORT.md`。积压 R09-12、R09-13、R09-14、R09-20。

---

## 1. 提交与失败

业务事实只有在数据库事务提交之后才成为 `COMMITTED_EVENT`。同一事务写入：

1. 聚合新版本（CAS 成功）；  
2. 权威副作用行（容量预留、确认失效、样本隔离标记）；  
3. Outbox 行，`committed_status=COMMITTED_EVENT`，`published_at` 为空。

事务回滚时不写 Outbox，不写学习证据，不增加成本成功次数。被拒绝的尝试可以另事务写入 `REJECTED_ATTEMPT` 审计，且该审计的类型不能被证据门当成反馈。

| 类别 | 进入学习证据 | 进入通知 Outbox |
| --- | --- | --- |
| `COMMITTED_EVENT` | 仍需证据门；提交不等于可训练 | 是 |
| `REJECTED_ATTEMPT` | 否 | 否 |
| `DUPLICATE_REPLAY` | 否（不产生第二条事实） | 否 |
| `UNVERIFIED_HISTORICAL_EVENT` | 否，隔离 | 否 |

B05-03 报告中的 `allZeroPass=true` 是夹具计算结果，B06 协议明确不信任该标志，也不信任 `lineageComplete=true`。生产验收看事务测试与重放差异，不看历史布尔。

---

## 2. 幂等与 CAS

幂等键在聚合动作上唯一，例如「某邀请、某用户、某提案摘要、某动作」。

| 再入请求 | 结果 |
| --- | --- |
| 同键、同 `proposal_digest`、同动作 | `DUPLICATE_REPLAY`。状态不变，版本不增加 |
| 同键、不同摘要或不同动作 | `ID_CONTENT_CONFLICT`。状态不变 |
| 版本号落后于当前行 | CAS 失败。客户端重读，不覆盖新状态 |
| 窗口已 `EXPIRED` 后的接受 | 拒绝。不把状态打回 `PENDING` |
| `AI_MODEL` 或 `SYSTEM_JOB` 的接受 | 拒绝。记非法尝试 |

并发：两侧接受的到达顺序可以是 AB 或 BA。最终不变量相同：仅当两条用户接受都提交，双方接受才成立；任一侧拒绝不发明另一侧的拒绝。容量在邀请进入 `PENDING` 的同一事务预留，在拒绝、过期、撤回的同一事务释放。第二次交付在容量仍被占用时失败。

研究核对过这些不变量，并写明内存 CAS 不是生产数据库事务证明（B05-03 重放报告）。R10 用真实数据库隔离级别复测。`OPEN_DECISION`：默认隔离级别采用 `READ COMMITTED` 加行锁，还是对邀请行使用 `REPEATABLE READ`。无论选择，都禁止丢失更新。

---

## 3. Outbox

```mermaid
sequenceDiagram
  participant API
  participant TX as DB 事务
  participant OB as Outbox
  participant PUB as 投递器
  participant N as 通知或投影
  API->>TX: CAS 更新邀请 + 写 Outbox
  TX-->>API: 提交
  API-->>API: 此时才可对用户返回已接受
  PUB->>OB: 读取 published_at 为空的 COMMITTED_EVENT
  PUB->>N: 投递
  N-->>PUB: 成功
  PUB->>OB: 填写 published_at
```

投递器崩溃后可以重放同一 Outbox 行。下游用 `outbox_id` 幂等。投递失败保持 `published_at` 为空，业务状态保持已提交。禁止为了「通知没发出去」把用户接受改回待定，也禁止在通知成功之前把学习样本标成已曝光——曝光以用户可见事实的提交为准，而不是以推送回执为准。系统邀请创建与用户看见是两个事件。

Outbox 正文保存摘要与引用。私密拒绝原因与效用名次默认不进给对方的投影（B05-03 对解释模板的研究观察）。

---

## 4. 事务边界

| 用例 | 同一事务内 | 事务外 |
| --- | --- | --- |
| 全局求解落库 | 运行行、分量完整性、全部决策、空原因、候选全集 | 模型调用已在求解前完成并入账 |
| 研究交付放行 | 重查资格与同意、写交付收据、邀请初始 `NOT_EXPOSED` | 用户推送 |
| 标记已曝光 | 该侧 `NOT_EXPOSED → PENDING`、容量预留、曝光事件 | 对方状态不变 |
| 用户接受 | CAS、`actor_type=USER`、提案摘要、接受事件 | 不修改对侧行 |
| 双方刚刚都接受 | 只读两侧已提交行，写一条成对事实 | 不在接受事务里猜对侧即将到达 |
| 用户拒绝 | 该侧 `DECLINED`、释放容量 | 不写对侧 `DECLINED` |
| 超时 | `EXPIRED`、释放容量 | 迟到接受另事务拒绝 |
| 撤回同意 | 新回执 `REVOKED`、打开中的邀请 `WITHDRAWN`、数据集 `REBUILD_REQUIRED` | 不把旧样本从已冻结版本里物理抹掉；新版本剔除 |
| 约会方案新版本 | 插入新 `plan_version`、旧确认 `INVALIDATED` | 双方重新确认是后续用户事务 |
| 用户确认方案 | 绑定 `plan_id+plan_version+digest` | 模型不能确认 |
| 反馈 | 方向行、原因码、幂等键 | 不更新对侧标签，不更新效用分数 |
| 个人知识确认 | 校验提案摘要与旧修订，写新快照 | 拒绝过期提案 |
| 学习样本构建 | 只读已提交事件；回读特征与回执并重算摘要 | 构建失败不把半成品标成可训练 |

匹配决策事务不调用模型。模型调用有自己的预算事务：先占用逻辑任务预算，再调用，再写调用与成本。调用失败释放未消耗的预留，已消耗的 token 留下。失败调用的状态是 `FAILED` 或 `RETRY`，不是 `OK`。

---

## 5. 事件身份

每条可引用事件具备：

| 字段 | 要求 |
| --- | --- |
| `eventId` | 稳定。与内容摘要一起进入注册表 |
| `eventType` | 曝光、接受、拒绝、过期、撤回、方案变更、确认、反馈、取消 |
| `payloadDigest` | 覆盖外层业务字段：双方、方向、用途、决策、提案或方案版本、动作、时间 |
| `actorId` / `actorType` | 用户、系统任务、模型。模型可以提议，不能接受或确认 |
| `subjectUserId` / `counterpartUserId` / `direction` | 方向与用户顺序一致 |
| `matchingDecisionId` | 必要但不充分 |
| `sourceRefs` | 类型化引用。仅有决策 id 的标签为 `LINEAGE_PARTIAL` |
| `occurredAt` / `recordedAt` | 都保留 |
| `idempotencyKey` | 动作级唯一 |
| `committedStatus` | 见 §1 |

注册表校验是「取出权威行 → 重算摘要 → 与引用比对」。样本或回执对象里自带的摘要不作为签发源。这对应学习设计审计项 D、F、G、H。

方向校验：`A_TO_B` 的主体与对方必须等于决策记录中的有序双方，而不是「两个人的集合相同」。对调后的事件是 `INVALID_DIRECTION` 或身份不匹配，不是自动纠正。对应审计项 E。

---

## 6. 学习消费

证据门在独立事务中只读业务表。它不更新邀请状态。通过门禁的研究样本写入 `research_dataset_eligible`，同时保持 `usable_as_training_data=false`。

下列输入单独出现时拒绝或只作隔离：

| 输入 | 处理 |
| --- | --- |
| 只有 `confirmed=true` | 不足 |
| 只有 `synthetic=true` | 必须落在受控合成注册表，且不进真实训练 |
| 只有事件 id | 不足，要摘要 |
| 调用方 `consentAllowed=true` 但无权威回执 | `CONSENT_MISSING` |
| 未提交的接受 | `EVENT_NOT_COMMITTED` |
| 特征时点晚于决策 | `FUTURE_FEATURE_*` |
| 标签缺少 `labelAvailableAt` | `LABEL_TIME_MISSING` |
| 训练切分时标签尚未可用 | 不得进入该切分的训练集 |

重放从冻结的已提交事件重新执行门禁、特征、标签、样本与三种切分，比较身份、分布、排除原因、成员与摘要。只比较条数不算通过。血缘表全量保存；导出截断必须声明总数。对应审计项 B、C、K、L。

撤回：新消费停止。数据集版本改为 `REBUILD_REQUIRED`。重建版本剔除该用户。旧版本保留审计指针并标记不可作为新训练输入。本流程不宣布备份、向量或已训练工件已被删除。

---

## 7. 与旧表的写入关系

在双写过渡完成之前：

| 路径 | 事务 |
| --- | --- |
| 旧 `WeekRunner` 周期 | 继续只写 V5 `week` / `match`。V5 新表不插进这条事务 |
| V5 研究或未来产品路径 | 只写 `r09_*` 与 Outbox。不把 `publishes_match` 更新为 true，除非单独放行 |
| 影子运行 | 只写 `shadow_run` / `shadow_pair`。不写生产 `match`，不发通知 |
| V18 反馈 | 若产品仍写入旧事件表，学习门把它们当 `UNVERIFIED_HISTORICAL_EVENT`，直到摘要与同意绑定补齐 |

禁止一条业务事务同时把旧 `match.state` 推进到 `confirmed`，又把新邀请写成模型已接受。

`OPEN_DECISION`：通知渠道（推送、短信、站内）的 Outbox 消费者所有权；拒绝审计的保留期；重放夹具放在哪一个隔离库。

## Gate

本设计未在生产数据库执行。`publishesMatch=false`。Production Release=`NO-GO`。
