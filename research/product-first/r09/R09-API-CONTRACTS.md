# R09 API 合同

状态：`ARCHITECTURE_DESIGN`（待 ChatGPT 审查 + 负责人确认）  
证据基线：工程 `feature/v5-engineering` @ `5e2f0e23a01995908a1ee68d0f6decdfde72410b`；研究 `71f0c3dbd7594b7de6a06882655c6a66bb9d7030`  
门禁：Semantic Accuracy=`UNRESOLVED` · Product Effectiveness=`NOT_RUN` · Production Release=`NO-GO` · `publishesMatch=false` · `finalRecommendation=false` · `usableAsTrainingData=false`

本文件是合同草案，不是已上线接口说明。`NEW` 路径尚未实现。实现时不得把本草案写成生产匹配已启用。

## 1. 标记

| 标记 | 含义 |
| --- | --- |
| `REUSE` | `5e2f0e2` 上已有控制器与路径，R10 沿用请求形状，不把旧周匹配改成 V5 决策引擎 |
| `EVOLVE` | 路径保留，语义要补版本、摘要或用途，且不能破坏现有调用方 |
| `NEW` | R09 新资源。默认失败关闭，直到对应 R10 里程碑验收 |
| `INTERNAL` | 进程内或管理员面，浏览器用户会话不能当模型调用入口 |

证据等级：路径与状态码来自控制器与 `ErrorCode` 的，标 `ORIGINAL_PRODUCT_EVIDENCE`。V5 资源划分标 `V5_AUTONOMOUS_DESIGN`。研究门禁标 `RUN_EXPERIMENT` 的限制，不标产品效果。

## 2. 横切约定

### 2.1 认证

`ORIGINAL_PRODUCT_EVIDENCE`。`BearerTokenFilter` 读取 `Authorization: Bearer <opaque>`。库中只存 SHA-256。无 Cookie，无 CSRF。

| 范围 | 规则 |
| --- | --- |
| 公开 | `POST /api/auth/sms/send`、`POST /api/auth/login`、`GET /api/places/search` |
| 登录用户 | 其余 `/api/**`，主体只来自会话 `userId` |
| 管理员 | `/api/admin/**`、`/api/match-lab/**` 需要 `ROLE_ADMIN` |
| 照片原图 | `GET /api/photos/{id}/raw` 走签名或本人会话，不把签名当成他人授权 |

请求体里的 `userId` 不能覆盖会话身份。跨用户读取返回 `403 FORBIDDEN` 或 `404`（不泄露对方是否存在），见安全文档。

### 2.2 错误

`ORIGINAL_PRODUCT_EVIDENCE`。响应 `application/problem+json`（RFC 9457），扩展字段 `code` 为 `ErrorCode.name()`。可带 `fields`、`retryAfter`。

R10 新增码（`NEW`，尚未进入枚举）：

| code | HTTP | 何时 |
| --- | --- | --- |
| `CONSENT_REQUIRED` | 403 | 该用途未授予 |
| `CONSENT_PURPOSE_MISMATCH` | 403 | 用匹配授权充当学习或训练授权 |
| `STALE_KNOWLEDGE` | 409 | 确认基于过期修订（R09-16） |
| `PROPOSAL_DIGEST_MISMATCH` | 409 | 确认正文与提案摘要不一致（R09-17） |
| `IDEMPOTENCY_CONFLICT` | 409 | 同键不同正文（R09-14） |
| `MATCHING_DISABLED` | 409 | `LEGACY_ONLY` 或生产门禁下调用 V5 匹配写接口 |
| `BUDGET_EXCEEDED` | 429 | 模型预算账本拒绝 |
| `TRAINING_NOT_AUTHORIZED` | 403 | 样本或训练消费缺少 `GLOBAL_MODEL_TRAINING` |

`UNKNOWN` 不是 HTTP 错误码。它是知识、效用和标签状态，禁止折成 0 或 50。

### 2.3 幂等

| 类 | 规则 |
| --- | --- |
| `REUSE` 自然幂等 | 匹配同意按 `user_id` 一行；重复授予只前进版本，不制造第二个人。反馈重复提交 `409 FEEDBACK_EXISTS`。遗留发布重复调用保持幂等（`PublishSafetyIT.duplicatePublishIsIdempotent`） |
| `NEW` 写接口 | 必带 `Idempotency-Key`（1–128 可见 ASCII）。作用域 = `userId + method + path + key`。同键同正文回放同一结果；同键异正文 `409 IDEMPOTENCY_CONFLICT`。键至少保留到业务撤销窗口结束 |

模型、管理员任务、系统定时器不能替用户提交确认类幂等键。

### 2.4 分页

列表默认游标，不用偏移翻页深翻。

| 参数 | 规则 |
| --- | --- |
| `limit` | 默认 20，最大 50；越界 `400 BAD_REQUEST` |
| `cursor` | 不透明；过期或篡改 `400` |
| 响应 | `{ "items": [], "nextCursor": null }` |

`REUSE` 的短列表（屏蔽、管理员周次、`/api/admin/metrics?limit=`）保持现有形状，直到有破坏性变更。`OPEN_DECISION-PAGINATION-LEGACY`：遗留列表是否在 R10 后期改为游标，不在首包决定。

### 2.5 版本

两套版本同时存在，职责不同。

| 层 | 约定 |
| --- | --- |
| URL | `REUSE` 保持 `/api/...`（无版本前缀）。`NEW` 使用 `/api/v5/...`，避免和遗留周匹配状态机混路径 |
| 资源 | `consentVersion`、`policyVersion`、知识 `revision`、`contentDigest`、`promptVersion`、`datasetVersion`、`matchingPolicyVersion` 写入响应 |
| 兼容 | 新增可选字段可以；删除或改义必须升 URL 主版本 |

`OPEN_DECISION-API-VERSION`：负责人确认前，`/api/v5` 只是合同分区，不是已发布的公共兼容承诺。确认前不要让客户端写死生产主机。

`OPEN_DECISION-LEGACY-CARD`：`LEGACY_ONLY` 期间，用户仍可能看到遗留 `GET /api/matches/current`。V5 `GET /api/v5/me/matching/current` 在门禁打开前必须返回空态或 `409 MATCHING_DISABLED`，不能偷偷调用 `WeekRunner`。

## 3. 资源关系

```mermaid
flowchart LR
  Account["账号 /api/me"] --> Consent["用途同意"]
  Consent --> MatchConsent["REUSE 匹配同意"]
  Consent --> LearnConsent["NEW 个人学习同意"]
  Consent --> TrainConsent["NEW 全局训练同意"]
  Onboarding["REUSE 问卷"] --> Knowledge["NEW 可信知识"]
  Ditto["NEW Message Ditto"] --> Knowledge
  Knowledge --> Matching["NEW 匹配读模型 默认关闭"]
  Matching --> Invite["NEW 邀请双确认"]
  Invite --> Date["NEW 约会"]
  Date --> Feedback["NEW 方向反馈"]
  Feedback --> Personal["NEW 个人学习"]
  Personal --> Global["NEW 全局数据沉淀 非训练"]
  Gateway["INTERNAL ModelGateway"] --> Ditto
  Gateway --> Matching
```

用途三者不可互相代替：`MATCH` ≠ `PERSONAL_LEARNING` ≠ `GLOBAL_MODEL_TRAINING`（`B06-02-CONSENT-REVOCATION-AND-REPLAY.md`）。

## 4. 总表

| 域 | 标记 | 路径族 | 启用 |
| --- | --- | --- | --- |
| 账号 | `REUSE` | `/api/me`、`/api/account`、`/api/referrals/me` | 现网遗留 |
| 认证 | `REUSE` | `/api/auth/*` | 现网遗留 |
| 匹配同意 | `REUSE` | `/api/me/matching-consent` | 现网；缺行=`UNKNOWN` |
| 其他用途同意 | `NEW` | `/api/v5/me/consents/{purpose}` | 不回写匹配同意行 |
| 入驻 | `REUSE` | `/api/onboarding/*`、`/api/profile` | 现网 |
| 知识 | `NEW` | `/api/v5/me/knowledge/*` | 表草案在 V26，消费者为空 |
| Message Ditto | `NEW` | `/api/v5/me/ditto/*` | 无控制器 |
| 遗留匹配卡 | `REUSE` | `/api/matches/*` | 周匹配产品，不是 V5 引擎 |
| V5 匹配 | `NEW` | `/api/v5/me/matching/*` | 失败关闭 |
| 邀请 | `NEW` | `/api/v5/me/invitations/*` | 失败关闭 |
| 约会 | `NEW` | `/api/v5/me/dates/*` | 失败关闭 |
| 反馈 | `EVOLVE` + `NEW` | 遗留 `.../feedback`；V5 `/api/v5/me/feedback` | V5 不把客户端 `confirmed` 当事实 |
| 个人学习 | `NEW` | `/api/v5/me/learning/*` | 不训练 |
| 管理 | `REUSE` + `NEW` | `/api/admin/*`；`/api/v5/admin/*` | V5 管理面禁止 `publish=true` |
| 模型网关 | `REUSE` 门面 + `NEW` 账本 | 进程内 `ModelGateway.call`；管理读账本 | `paid-calls-enabled=false` |
| 评价 | `NEW` | `/api/v5/admin/evaluation/*` | 不能把研究通过写成生产 GO |
| 实验台 | `REUSE` 非产品 | `/api/match-lab/*`、`/api/internal/profile-diagnostic` | 默认关；生产/遗留诊断 404 |

卫星 `REUSE`（账号域附带，不单列产品引擎）：`/api/profile`、`/api/photos`、`/api/places/search`、`/api/blocks`、`/api/voice`、`/api/demo/*`（演示关闭时 404）。演示验证码不是管理员认证。

## 5. 账号

`REUSE`。`AccountController`、`MeService.MeView`。

| 方法 | 路径 | 请求 | 响应 | 备注 |
| --- | --- | --- | --- | --- |
| GET | `/api/me` | — | `id,name,onboarded,isStudent,email,phone,inviteUrl,status,photoIssue,isAdmin,demoMode` | 只返回本人 |
| GET | `/api/referrals/me` | — | `{ "url" }` | |
| POST | `/api/account/deactivate` | 空 | 204 | |
| POST | `/api/account/reactivate` | 空 | 204 | |
| DELETE | `/api/account` | 空 | 204 | `LEGACY_ONLY` 不调用 `eraseActor`（`V4-I01-account-lifecycle.md`） |

授权：本人。停用后再写业务返回 `403 ACCOUNT_INACTIVE`。

`NEW` 注销影响面（合同，不在本轮改代码）：删除请求要登记对 V4/V5 行、向量派生、训练样本的擦除任务。关系数据库提交 ≠ 外部存储已删除。`OPEN_DECISION-ERASURE-SCOPE`：生产遗留注销何时开始调用隔离擦除，须单独验收，不能借 R09 文档打开。

## 6. 认证

`REUSE`。`AuthController`。

| 方法 | 路径 | 请求 | 响应 |
| --- | --- | --- | --- |
| POST | `/api/auth/sms/send` | `{ "phone" }` | `{ "cooldown" }` 秒；过频 `429 SMS_TOO_FREQUENT` |
| POST | `/api/auth/login` | `{ "phone","code","ref" }` | `{ "token","expiresAt","me" }` |
| POST | `/api/auth/logout` | — | 204，需登录 |
| POST | `/api/auth/email/code` | `{ "email","code"? }` | `{ "sentTo" }` |
| POST | `/api/auth/email/verify` | `{ "email","code" }` | `{ "verified" }` |

年龄不在登录接口判断。入驻生日题失败为 `422 UNDER_AGE`（「年满 18 周岁才能加入」）。学生邮箱未验证 `409 EMAIL_NOT_VERIFIED`。验证码错误 `401 AUTH_CODE_WRONG`，锁定 `429 AUTH_CODE_LOCKED`。

## 7. 同意

### 7.1 匹配同意 `REUSE`

`MatchingConsentController`。响应：

```json
{
  "consentStatus": "UNKNOWN",
  "consentVersion": 1,
  "grantedAt": null,
  "revokedAt": null,
  "policyVersion": "string",
  "updatedAt": "2026-12-02T00:00:00Z"
}
```

`consentStatus` ∈ `UNKNOWN | GRANTED | REVOKED`。缺行是 `UNKNOWN`，注册不写成 `GRANTED`（V13 注释）。

| 方法 | 路径 | 行为 |
| --- | --- | --- |
| GET | `/api/me/matching-consent` | 本人当前行 |
| POST | `/api/me/matching-consent` | 授予。重新确认是新的 POST，不改历史审计含义 |
| DELETE | `/api/me/matching-consent` | 撤回。立即退出新池；不改写已发生约会 |

H5 已调用这三条（`web/src/api/index.ts`，`5e2f0e2`）。页面是 `/matching-consent`。

匹配池只接受 `GRANTED`。管理员和演示不能绕过未知同意（`PublishSafetyIT.unknownCannotPublishAndAdminOrDemoCannotBypass`）。

### 7.2 分用途同意 `NEW`

不把个人学习、全局训练折成 `matching_consent` 上的布尔位（R09-15）。

| 方法 | 路径 | 请求 | 响应 |
| --- | --- | --- | --- |
| GET | `/api/v5/me/consents` | — | 各用途当前状态，分页可选 |
| GET | `/api/v5/me/consents/{purpose}` | — | 单用途 + `receiptDigest` |
| PUT | `/api/v5/me/consents/{purpose}` | `{ "status":"GRANTED\|REVOKED", "policyVersion", "statementDigest" }` + 幂等键 | 新回执 |

`purpose` ∈ `PERSONAL_LEARNING | GLOBAL_MODEL_TRAINING | MODEL_PROCESSING`。  
`purpose=MATCH` 在本草案返回 `409`，正文指向 `POST /api/me/matching-consent`，避免双写。`OPEN_DECISION-CONSENT-ALIAS`：以后是否用只读投影合并展示。

双方个人数据进入训练样本时，需要双方当时的 `GLOBAL_MODEL_TRAINING` 回执（`trustedReceiptDigest`）。事件时点授权与当前消费授权分开；缺失、撤回、过期失败关闭。

## 8. 入驻

`REUSE`。`OnboardingController`。

| 方法 | 路径 | 请求 | 响应 |
| --- | --- | --- | --- |
| PUT | `/api/onboarding/answers/{questionId}` | `{ "value", "furthestStepId"? }`；`value` 空则删除该答案 | 204 |
| PUT | `/api/onboarding/progress` | `{ "furthestStepId" }` | 204 |
| GET | `/api/onboarding/progress` | — | 进度对象 |
| POST | `/api/onboarding/complete` | — | 204；未完成 `422 ONBOARDING_INCOMPLETE` |

未完成入驻访问匹配页：`403 ONBOARDING_REQUIRED`。问卷答案是用户已提交的确定性事实，可进入可信知识映射；自由文本模型摘录不行（`KnowledgeTrust`，`5e2f0e2`）。

`EVOLVE`：完成入驻后应产生知识提案或确定性映射，而不是直接写匹配特征。映射规则要带 `questionId + answerDigest + revision`。本路径的 HTTP 形状在首包不改。

## 9. 知识

`NEW`。PostgreSQL 草案已在 `V26__v5_knowledge_foundation.sql`（`v5_evidence`、`v5_claim`、`v5_knowledge_snapshot`）。M01 声明消费者为空。`KnowledgeTrust.trustedForMatching` 仅当 `USER_CONFIRMED` 且认识状态为 `OBSERVED` 或 `INFERRED`。

| 方法 | 路径 | 请求要点 | 响应要点 |
| --- | --- | --- | --- |
| GET | `/api/v5/me/knowledge/claims` | `state,dimension,cursor` | 本人主张，含 `revision,epistemicState,confirmationState,lifecycleState` |
| GET | `/api/v5/me/knowledge/claims/{claimId}` | — | 单条；非本人 404 |
| POST | `/api/v5/me/knowledge/proposals/{proposalId}/confirm` | `{ "baseRevision", "proposalDigest" }` + 幂等键 | 新修订。过期 `STALE_KNOWLEDGE`；摘要不符 `PROPOSAL_DIGEST_MISMATCH` |
| POST | `/api/v5/me/knowledge/proposals/{proposalId}/reject` | 同上 | `USER_REJECTED`，不进入匹配 |
| GET | `/api/v5/me/knowledge/snapshots` | 游标 | 快照列表：`revision,purpose,consentVersion,contentDigest` |
| GET | `/api/v5/me/knowledge/snapshots/{snapshotId}` | — | 快照；不含对方数据 |

`epistemicState` ∈ `OBSERVED | INFERRED | UNKNOWN | CONFLICTED`（V26 检查约束）。`UNKNOWN` 必须保持未知。模型不能调用 confirm。

## 10. Message Ditto

`NEW`。`ModelTask.DITTO_CHAT`（`ditto.chat`）只是网关路由名，没有会话 API。

| 方法 | 路径 | 请求 | 响应 |
| --- | --- | --- | --- |
| POST | `/api/v5/me/ditto/sessions` | `{ "purpose":"ONBOARDING_EXTEND" }` + 幂等键 | `{ "sessionId","state":"OPEN" }` |
| GET | `/api/v5/me/ditto/sessions/{sessionId}` | — | 本人会话摘要与未确认提案 |
| POST | `/api/v5/me/ditto/sessions/{sessionId}/messages` | `{ "text", "clientMessageId" }` + 幂等键 | `{ "reply", "proposals":[], "toolCalls":[] }` |
| POST | `/api/v5/me/ditto/sessions/{sessionId}/stop` | 幂等键 | `{ "state":"STOPPED" }` |

约束：

- 回复里的提案停留在 `UNCONFIRMED`，不写 `v5_claim` 的确认态。
- `toolCalls` 只允许白名单只读工具（本人知识、本人进度）。禁止匹配发布、同意代签、读取他人行。
- 提示注入命中隔离策略时，本轮不产生提案，`proposals=[]`，审计码 `PROMPT_QUARANTINED`（见安全文档）。
- 预算不足：`429 BUDGET_EXCEEDED`，会话保持可停止，不部分写入确认知识。
- `paid-calls-enabled=false` 时，实时模型调用被网关拒绝；合同允许返回确定性澄清，不能假装成模型理解。

## 11. 匹配

### 11.1 遗留周匹配 `REUSE`

`MatchController` `/api/matches`。这是现有产品卡，不是 V5 全局求解。

| 方法 | 路径 | 响应 |
| --- | --- | --- |
| GET | `/current` | 当前卡或空 |
| POST | `/{id}/accept` | 204 |
| POST | `/{id}/slots/confirm` | `{ "slotIds" }`；空 `422 SLOTS_EMPTY` |
| POST | `/{id}/decline` | `{ "reasons","note" }` |
| POST | `/{id}/reasons/{index}/flag` | 204 |
| POST | `/{id}/checkin` | 窗口外 `409 CHECKIN_WINDOW` |
| POST | `/{id}/cancel` | 204 |
| POST | `/{id}/feedback` | 见反馈节 |
| POST | `/{id}/report` | `{ "category","note" }` |
| GET | `/{id}/contact` | 仅在规则允许时返回联系方式 |

状态冲突 `409 MATCH_STATE`。非参与者 `404 MATCH_NOT_FOUND`。R10 不把这些写路径接到 V5 `publishesMatch`。

### 11.2 V5 读模型 `NEW`

| 方法 | 路径 | 行为 |
| --- | --- | --- |
| GET | `/api/v5/me/matching/eligibility` | 返回资格与阻塞原因码，不返回候选人 |
| GET | `/api/v5/me/matching/current` | 门禁关闭时 `{ "selected": false, "emptyReason": "MATCHING_DISABLED", "publishesMatch": false }`，HTTP 200 的空态，避免客户端把 404 当成「没有人」 |
| GET | `/api/v5/me/matching/runs/{runId}` | 本人决策收据。须校验 `expectedBind`（R09-11）。无绑定 `404` |

写匹配、求解、发布不在用户 API。研究求解留在隔离任务，见管理与评价。

空匹配是合法结果：`selected=false` 加 `emptyReason`，不制造安慰性候选人。

## 12. 邀请

`NEW`。与遗留 `accept` 分开。模型不能接受。

| 方法 | 路径 | 请求 | 结果 |
| --- | --- | --- | --- |
| GET | `/api/v5/me/invitations` | 游标 | 只列本人为一方的邀请 |
| GET | `/api/v5/me/invitations/{id}` | — | 状态、双方动作时间、`expectedBind` |
| POST | `.../accept` | `{ "expectedBind", "decisionDigest" }` + 幂等键 | 仅记录本方。单方接受 ≠ 互相接受 |
| POST | `.../decline` | 同上 + `reasonCode` | 只否定本方向；不自动把后续目标都打成负样本 |
| POST | `.../withdraw` | 同上 | 仅提出方、且对方未完成双确认时 |

状态：`OFFERED → ACCEPTED_ONE → MUTUAL | DECLINED | EXPIRED | WITHDRAWN`。超时是 `EXPIRED`，标签层是 `UNKNOWN` 或未成熟，不是明确拒绝（`B06-02-LABEL-MATURITY-AND-CENSORING.md`）。

`expectedBind` 必须等于服务端交付收据。不一致 `409`，不写成功事件（R09-12：CAS 成功后才记事件）。

## 13. 约会

`NEW`。建议不是确认。改期必须重新双确认。

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/v5/me/dates/{id}` | 本人可见的约会；建议与已确认时段分开 |
| POST | `.../suggestions:refresh` | 调用 `date.suggest`。响应 `suggestions[]`，`status=SUGGESTED`。失败不影响已确认时段 |
| POST | `.../slots:propose` | 用户提案 `{ "slotIds", "baseRevision" }` |
| POST | `.../confirm` | 双方各自确认同一 `slotDigest` 后才 `CONFIRMED` |
| POST | `.../cancel` | `{ "reasonClass" }` 必填。时间冲突不写成关系效用负样本 |
| POST | `.../checkin` | 窗口由服务端时钟判断 |

`reasonClass` 至少区分：用户取消、时间冲突、安全、对方未出现、未知。未知保持未知。

## 14. 反馈

遗留 `REUSE`：`POST /api/matches/{id}/feedback`，体 `{ "met","rating","again","comment","feltSafe" }`，204。重复 `409 FEEDBACK_EXISTS`。

V5 `NEW`：

| 方法 | 路径 | 请求 | 响应 |
| --- | --- | --- | --- |
| POST | `/api/v5/me/feedback` | `{ "targetRef","direction","label","reasonCode","source" }` + 幂等键。主体只取会话，不接受请求体里的用户 id | `{ "feedbackId","serverAccepted": true }` 仅表示服务端已接受本人提交 |
| GET | `/api/v5/me/feedback/{id}` | — | 本人记录 |

`direction` ∈ `A_TO_B | B_TO_A`，且必须与会话用户的顺序一致（R09-30）。客户端传入的 `confirmed`、`usableAsTrainingData`、`consentAllowed` 一律忽略。对方的评价不写入本人画像。

## 15. 个人学习

`NEW`。只服务本人策略提案。不产生全局训练集。

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/v5/me/learning/hypotheses` | 未确认假设；默认不进入匹配 |
| POST | `.../hypotheses/{id}/confirm` | `{ "baseRevision","proposalDigest" }` |
| POST | `.../hypotheses/{id}/reject` | 拒绝后不得再当事实 |
| GET | `/api/v5/me/learning/policy` | 当前有界策略与版本；权重状态默认不是生产锁定 |
| POST | `.../policy/proposals/{id}/confirm` | 用户确认后才对本人下一轮可见 |

没有 `PERSONAL_LEARNING` 授权时，上述写接口 `403 CONSENT_REQUIRED`。撤回后停止新的个人更新；不把历史研究行改造成真实训练语料。

## 16. 管理

遗留 `REUSE`：`/api/admin/match-runs` 可对城市池 `dryRun/publish`，并写审计。这是遗留周跑，不是 V5 发布。`OPEN_DECISION-LEGACY-ADMIN-PUBLISH`：R10 不扩展其 `publish` 语义；生产配置保持 `LEGACY_ONLY`。

另有 `GET /weeks`、`GET /metrics`、`POST /metrics/{weekId}/refresh`、`GET /weeks/{id}`、`GET /matches`、`POST /synthetic/load`、`POST /demo/reset`。合成装载与演示重置只在非生产、显式开关下存在。

V5 `NEW`（管理员）：

| 方法 | 路径 | 行为 |
| --- | --- | --- |
| GET | `/api/v5/admin/safety-gates` | 返回集成模式、`publishesMatch`、付费开关、预算账本是否强制。只读 |
| GET | `/api/v5/admin/runs` | 隔离运行列表，游标 |
| POST | `/api/v5/admin/runs` | 仅 `dryRun=true`。`publish=true` → `403` 或 `409 MATCHING_DISABLED` |
| GET | `/api/v5/admin/model-gateway/budget` | 用途预算与累计 |
| GET | `/api/v5/admin/model-gateway/ledger` | 调用账本，不含提示词全文 |

Match Lab（`/api/match-lab/*`）与画像诊断（`/api/internal/profile-diagnostic`）保持实验/隔离面。生产与 `LEGACY_ONLY` 诊断按现实现返回 404。它们不替代本节评价 API。

## 17. 模型网关

`REUSE` 门面，`INTERNAL`。`ModelGateway.call(ModelTask, LlmRequest)`：

- 任务不在允许表：拒绝（`knowledge.extract,ditto.chat,relationship.assess,date.suggest,feedback.understand,evidence.review`）。
- `llm.live=true` 且 `paid-calls-enabled=false`：拒绝付费调用。
- 不选择生产模型赢家（类注释）。

`NEW` 账本（设计，首包不写 Java）：每次允许的调用先占预算，成功或失败都落 `routeKey,promptVersion,tokenIn,tokenOut,costMicros,decisionRef`。无账本配置时失败关闭，而不是无限调用（R09-05）。用户 HTTP 不暴露 `call`。

`E3/E4` 不在默认链（R09-04）。`evidence.review` 可选且单独门禁。

## 18. 评价

`NEW`。管理员 + 研究或隔离环境。

| 方法 | 路径 | 行为 |
| --- | --- | --- |
| POST | `/api/v5/admin/evaluation/runs` | `{ "protocolId","datasetVersion","kind" }`。`kind` ∈ `SYNTHETIC_MECHANISM \| FORMAL_SEMANTIC \| CONTROLLED_USER` |
| GET | `/api/v5/admin/evaluation/runs/{id}` | 指标、局限、是否允许宣称 |
| POST | `.../freeze` | 冻结报告摘要。不能把 `Production Release` 写成 GO |

生产 profile 拒绝创建运行。预构造分数上的 AUC 只证明计算器（B06-02 评价合同 `preconstructedOnly=true`），响应必须带 `claimsRealModelPerformance=false`。

## 19. 授权矩阵（摘要）

| 调用者 | 本人资源 | 对方知识/反馈 | V5 发布 | 训练样本 | 网关账本 |
| --- | --- | --- | --- | --- | --- |
| 登录用户 | 读写自己的 | 否 | 否 | 否 | 否 |
| 模型工具 | 只读白名单 | 否 | 否 | 否 | 经网关占预算 |
| 管理员 | 审计元数据 | 默认否，工单例外另议 | 本草案否 | 否 | 读 |
| 研究任务 | 仅隔离库 | 仅合成或已授权快照 | 否 | 仅研究集且 `usableAsTrainingData=false` | 预算为 0 时 0 次调用 |

`OPEN_DECISION-COUNSEL`：敏感字段、工单越权读、未成年人边界的律师意见时间未定（`plans/v5/PROJECT-STATUS.md` 待决项）。在此之前按最小收集实现。

---

## 附录 A. OpenAPI 3.0 草案

下列 YAML 是可评审的浓缩草案：覆盖全部资源族、认证、错误、幂等与分页参数。未列出的遗留字段以第 5–11 节表为准。服务器主机是占位，不是生产地址。

```yaml
openapi: 3.0.3
info:
  title: TryDitto CN API
  version: 0.9.0-r09-draft
  description: >
    Architecture draft. Production Release NO-GO.
    REUSE paths exist on feature/v5-engineering @ 5e2f0e2.
    NEW /api/v5 paths are not implemented.
servers:
  - url: https://api.example.invalid
    description: placeholder only
tags:
  - name: account
  - name: auth
  - name: consent
  - name: onboarding
  - name: knowledge
  - name: ditto
  - name: matching
  - name: invitation
  - name: date
  - name: feedback
  - name: learning
  - name: admin
  - name: evaluation
security:
  - bearerAuth: []
paths:
  /api/me:
    get:
      tags: [account]
      summary: REUSE current account
      operationId: getMe
      responses:
        "200":
          description: MeView
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/MeView"
        "401":
          $ref: "#/components/responses/Problem"
  /api/account:
    delete:
      tags: [account]
      summary: REUSE request deletion. LEGACY_ONLY does not erase V4 rows.
      operationId: deleteAccount
      responses:
        "204":
          description: Accepted
        "401":
          $ref: "#/components/responses/Problem"
  /api/account/deactivate:
    post:
      tags: [account]
      summary: REUSE deactivate
      operationId: deactivateAccount
      responses:
        "204": { description: Deactivated }
  /api/account/reactivate:
    post:
      tags: [account]
      summary: REUSE reactivate
      operationId: reactivateAccount
      responses:
        "204": { description: Reactivated }
  /api/referrals/me:
    get:
      tags: [account]
      summary: REUSE invite URL
      operationId: getReferral
      responses:
        "200":
          description: URL
          content:
            application/json:
              schema:
                type: object
                required: [url]
                properties:
                  url: { type: string }
  /api/auth/sms/send:
    post:
      tags: [auth]
      summary: REUSE send login code
      operationId: sendSms
      security: []
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              required: [phone]
              properties:
                phone: { type: string }
      responses:
        "200":
          description: Cooldown seconds
          content:
            application/json:
              schema:
                type: object
                properties:
                  cooldown: { type: integer, format: int64 }
        "429":
          $ref: "#/components/responses/Problem"
  /api/auth/login:
    post:
      tags: [auth]
      summary: REUSE login
      operationId: login
      security: []
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              required: [phone, code]
              properties:
                phone: { type: string }
                code: { type: string }
                ref: { type: string }
      responses:
        "200":
          description: Session
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/LoginResult"
        "401":
          $ref: "#/components/responses/Problem"
  /api/auth/logout:
    post:
      tags: [auth]
      summary: REUSE logout
      operationId: logout
      responses:
        "204": { description: Logged out }
  /api/auth/email/code:
    post:
      tags: [auth]
      summary: REUSE send email code
      operationId: emailCode
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: "#/components/schemas/EmailBody"
      responses:
        "200":
          description: Masked destination
          content:
            application/json:
              schema:
                type: object
                properties:
                  sentTo: { type: string }
  /api/auth/email/verify:
    post:
      tags: [auth]
      summary: REUSE verify student email
      operationId: emailVerify
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: "#/components/schemas/EmailBody"
      responses:
        "200":
          description: Verification flag
          content:
            application/json:
              schema:
                type: object
                properties:
                  verified: { type: boolean }
  /api/me/matching-consent:
    get:
      tags: [consent]
      summary: REUSE read matching consent. Missing row is UNKNOWN.
      operationId: getMatchingConsent
      responses:
        "200":
          description: Consent view
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/MatchingConsentView"
    post:
      tags: [consent]
      summary: REUSE grant matching consent
      operationId: grantMatchingConsent
      responses:
        "200":
          description: Updated view
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/MatchingConsentView"
    delete:
      tags: [consent]
      summary: REUSE revoke matching consent
      operationId: revokeMatchingConsent
      responses:
        "200":
          description: Updated view
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/MatchingConsentView"
  /api/v5/me/consents:
    get:
      tags: [consent]
      summary: NEW list purpose consents other than the MATCH writer
      operationId: listPurposeConsents
      parameters:
        - $ref: "#/components/parameters/Cursor"
        - $ref: "#/components/parameters/Limit"
      responses:
        "200":
          description: Page
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/PurposeConsentPage"
  /api/v5/me/consents/{purpose}:
    parameters:
      - $ref: "#/components/parameters/Purpose"
    get:
      tags: [consent]
      summary: NEW read one purpose consent
      operationId: getPurposeConsent
      responses:
        "200":
          description: Receipt
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/PurposeConsent"
        "404":
          $ref: "#/components/responses/Problem"
    put:
      tags: [consent]
      summary: NEW grant or revoke. MATCH is rejected to protect the REUSE writer.
      operationId: putPurposeConsent
      parameters:
        - $ref: "#/components/parameters/IdempotencyKey"
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: "#/components/schemas/PurposeConsentWrite"
      responses:
        "200":
          description: New receipt
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/PurposeConsent"
        "409":
          $ref: "#/components/responses/Problem"
  /api/onboarding/answers/{questionId}:
    put:
      tags: [onboarding]
      summary: REUSE save one answer. Null value deletes it.
      operationId: putOnboardingAnswer
      parameters:
        - name: questionId
          in: path
          required: true
          schema: { type: string }
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              properties:
                value: {}
                furthestStepId: { type: string }
      responses:
        "204": { description: Saved }
        "422":
          $ref: "#/components/responses/Problem"
  /api/onboarding/progress:
    get:
      tags: [onboarding]
      summary: REUSE read progress
      operationId: getOnboardingProgress
      responses:
        "200":
          description: Progress
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/OnboardingProgress"
    put:
      tags: [onboarding]
      summary: REUSE set furthest step
      operationId: putOnboardingProgress
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              required: [furthestStepId]
              properties:
                furthestStepId: { type: string }
      responses:
        "204": { description: Saved }
  /api/onboarding/complete:
    post:
      tags: [onboarding]
      summary: REUSE complete onboarding
      operationId: completeOnboarding
      responses:
        "204": { description: Completed }
        "422":
          $ref: "#/components/responses/Problem"
  /api/v5/me/knowledge/claims:
    get:
      tags: [knowledge]
      summary: NEW list own claims
      operationId: listClaims
      parameters:
        - $ref: "#/components/parameters/Cursor"
        - $ref: "#/components/parameters/Limit"
        - name: confirmationState
          in: query
          schema:
            $ref: "#/components/schemas/ConfirmationState"
      responses:
        "200":
          description: Claims page
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/ClaimPage"
  /api/v5/me/knowledge/claims/{claimId}:
    get:
      tags: [knowledge]
      summary: NEW read own claim
      operationId: getClaim
      parameters:
        - $ref: "#/components/parameters/ClaimId"
      responses:
        "200":
          description: Claim
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/Claim"
        "404":
          $ref: "#/components/responses/Problem"
  /api/v5/me/knowledge/proposals/{proposalId}/confirm:
    post:
      tags: [knowledge]
      summary: NEW user confirms a proposal. Model must not call this.
      operationId: confirmKnowledgeProposal
      parameters:
        - $ref: "#/components/parameters/ProposalId"
        - $ref: "#/components/parameters/IdempotencyKey"
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: "#/components/schemas/DigestConfirm"
      responses:
        "200":
          description: New revision
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/Claim"
        "409":
          $ref: "#/components/responses/Problem"
  /api/v5/me/knowledge/proposals/{proposalId}/reject:
    post:
      tags: [knowledge]
      summary: NEW user rejects a proposal
      operationId: rejectKnowledgeProposal
      parameters:
        - $ref: "#/components/parameters/ProposalId"
        - $ref: "#/components/parameters/IdempotencyKey"
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: "#/components/schemas/DigestConfirm"
      responses:
        "200":
          description: Rejected claim
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/Claim"
  /api/v5/me/knowledge/snapshots:
    get:
      tags: [knowledge]
      summary: NEW list own snapshots
      operationId: listSnapshots
      parameters:
        - $ref: "#/components/parameters/Cursor"
        - $ref: "#/components/parameters/Limit"
      responses:
        "200":
          description: Snapshot page
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/SnapshotPage"
  /api/v5/me/knowledge/snapshots/{snapshotId}:
    get:
      tags: [knowledge]
      summary: NEW read one snapshot
      operationId: getSnapshot
      parameters:
        - name: snapshotId
          in: path
          required: true
          schema: { type: string }
      responses:
        "200":
          description: Snapshot
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/KnowledgeSnapshot"
  /api/v5/me/ditto/sessions:
    post:
      tags: [ditto]
      summary: NEW open Message Ditto session
      operationId: openDittoSession
      parameters:
        - $ref: "#/components/parameters/IdempotencyKey"
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              required: [purpose]
              properties:
                purpose:
                  type: string
                  enum: [ONBOARDING_EXTEND, CLARIFY]
      responses:
        "201":
          description: Open session
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/DittoSession"
        "429":
          $ref: "#/components/responses/Problem"
  /api/v5/me/ditto/sessions/{sessionId}:
    get:
      tags: [ditto]
      summary: NEW read own session
      operationId: getDittoSession
      parameters:
        - $ref: "#/components/parameters/SessionId"
      responses:
        "200":
          description: Session
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/DittoSession"
  /api/v5/me/ditto/sessions/{sessionId}/messages:
    post:
      tags: [ditto]
      summary: NEW user message. Proposals stay unconfirmed.
      operationId: postDittoMessage
      parameters:
        - $ref: "#/components/parameters/SessionId"
        - $ref: "#/components/parameters/IdempotencyKey"
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              required: [text, clientMessageId]
              properties:
                text: { type: string, maxLength: 4000 }
                clientMessageId: { type: string }
      responses:
        "200":
          description: Reply plus unconfirmed proposals
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/DittoTurn"
  /api/v5/me/ditto/sessions/{sessionId}/stop:
    post:
      tags: [ditto]
      summary: NEW stop session
      operationId: stopDittoSession
      parameters:
        - $ref: "#/components/parameters/SessionId"
        - $ref: "#/components/parameters/IdempotencyKey"
      responses:
        "200":
          description: Stopped
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/DittoSession"
  /api/matches/current:
    get:
      tags: [matching]
      summary: REUSE legacy weekly card. Not the V5 solver.
      operationId: getLegacyCurrentMatch
      responses:
        "200":
          description: Legacy card or empty object
          content:
            application/json:
              schema:
                type: object
                additionalProperties: true
  /api/matches/{id}/accept:
    post:
      tags: [matching]
      summary: REUSE legacy accept
      operationId: legacyAccept
      parameters:
        - $ref: "#/components/parameters/MatchId"
      responses:
        "204": { description: Accepted under legacy machine }
        "409":
          $ref: "#/components/responses/Problem"
  /api/matches/{id}/slots/confirm:
    post:
      tags: [matching]
      summary: REUSE legacy slot confirm
      operationId: legacySlots
      parameters:
        - $ref: "#/components/parameters/MatchId"
      requestBody:
        content:
          application/json:
            schema:
              type: object
              properties:
                slotIds:
                  type: array
                  items: { type: string }
      responses:
        "204": { description: Slots stored }
        "422":
          $ref: "#/components/responses/Problem"
  /api/matches/{id}/decline:
    post:
      tags: [matching]
      summary: REUSE legacy decline
      operationId: legacyDecline
      parameters:
        - $ref: "#/components/parameters/MatchId"
      requestBody:
        content:
          application/json:
            schema:
              type: object
              properties:
                reasons:
                  type: array
                  items: { type: string }
                note: { type: string }
      responses:
        "204": { description: Declined }
  /api/matches/{id}/reasons/{index}/flag:
    post:
      tags: [matching]
      summary: REUSE flag a shown reason
      operationId: legacyFlagReason
      parameters:
        - $ref: "#/components/parameters/MatchId"
        - name: index
          in: path
          required: true
          schema: { type: integer }
      responses:
        "204": { description: Flagged }
  /api/matches/{id}/checkin:
    post:
      tags: [matching]
      summary: REUSE legacy check-in
      operationId: legacyCheckin
      parameters:
        - $ref: "#/components/parameters/MatchId"
      responses:
        "204": { description: Checked in }
        "409":
          $ref: "#/components/responses/Problem"
  /api/matches/{id}/cancel:
    post:
      tags: [matching]
      summary: REUSE legacy cancel
      operationId: legacyCancel
      parameters:
        - $ref: "#/components/parameters/MatchId"
      responses:
        "204": { description: Cancelled }
  /api/matches/{id}/feedback:
    post:
      tags: [feedback]
      summary: REUSE legacy feedback. Not a training label.
      operationId: legacyFeedback
      parameters:
        - $ref: "#/components/parameters/MatchId"
      requestBody:
        content:
          application/json:
            schema:
              $ref: "#/components/schemas/LegacyFeedback"
      responses:
        "204": { description: Stored }
        "409":
          $ref: "#/components/responses/Problem"
  /api/matches/{id}/report:
    post:
      tags: [matching]
      summary: REUSE report
      operationId: legacyReport
      parameters:
        - $ref: "#/components/parameters/MatchId"
      requestBody:
        content:
          application/json:
            schema:
              type: object
              properties:
                category: { type: string }
                note: { type: string }
      responses:
        "204": { description: Reported }
  /api/matches/{id}/contact:
    get:
      tags: [matching]
      summary: REUSE contact only when legacy rules allow
      operationId: legacyContact
      parameters:
        - $ref: "#/components/parameters/MatchId"
      responses:
        "200":
          description: Contact payload
          content:
            application/json:
              schema:
                type: object
                additionalProperties: true
  /api/v5/me/matching/eligibility:
    get:
      tags: [matching]
      summary: NEW eligibility codes without candidates
      operationId: getEligibility
      responses:
        "200":
          description: Eligibility
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/Eligibility"
  /api/v5/me/matching/current:
    get:
      tags: [matching]
      summary: NEW V5 card. Disabled gate returns emptyReason MATCHING_DISABLED.
      operationId: getV5Current
      responses:
        "200":
          description: Current decision view
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/MatchingCurrent"
  /api/v5/me/matching/runs/{runId}:
    get:
      tags: [matching]
      summary: NEW own decision receipt. Requires expected bind.
      operationId: getMatchingRunReceipt
      parameters:
        - name: runId
          in: path
          required: true
          schema: { type: string }
        - name: expectedBind
          in: query
          required: true
          schema: { type: string }
      responses:
        "200":
          description: Receipt
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/DecisionReceipt"
        "404":
          $ref: "#/components/responses/Problem"
  /api/v5/me/invitations:
    get:
      tags: [invitation]
      summary: NEW list own invitations
      operationId: listInvitations
      parameters:
        - $ref: "#/components/parameters/Cursor"
        - $ref: "#/components/parameters/Limit"
      responses:
        "200":
          description: Page
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/InvitationPage"
  /api/v5/me/invitations/{invitationId}:
    get:
      tags: [invitation]
      summary: NEW read invitation
      operationId: getInvitation
      parameters:
        - $ref: "#/components/parameters/InvitationId"
      responses:
        "200":
          description: Invitation
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/Invitation"
  /api/v5/me/invitations/{invitationId}/accept:
    post:
      tags: [invitation]
      summary: NEW accept own side only
      operationId: acceptInvitation
      parameters:
        - $ref: "#/components/parameters/InvitationId"
        - $ref: "#/components/parameters/IdempotencyKey"
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: "#/components/schemas/BoundAction"
      responses:
        "200":
          description: Updated invitation
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/Invitation"
        "409":
          $ref: "#/components/responses/Problem"
  /api/v5/me/invitations/{invitationId}/decline:
    post:
      tags: [invitation]
      summary: NEW decline own direction
      operationId: declineInvitation
      parameters:
        - $ref: "#/components/parameters/InvitationId"
        - $ref: "#/components/parameters/IdempotencyKey"
      requestBody:
        required: true
        content:
          application/json:
            schema:
              allOf:
                - $ref: "#/components/schemas/BoundAction"
                - type: object
                  properties:
                    reasonCode: { type: string }
      responses:
        "200":
          description: Updated invitation
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/Invitation"
  /api/v5/me/invitations/{invitationId}/withdraw:
    post:
      tags: [invitation]
      summary: NEW withdraw before mutual accept
      operationId: withdrawInvitation
      parameters:
        - $ref: "#/components/parameters/InvitationId"
        - $ref: "#/components/parameters/IdempotencyKey"
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: "#/components/schemas/BoundAction"
      responses:
        "200":
          description: Updated invitation
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/Invitation"
  /api/v5/me/dates/{dateId}:
    get:
      tags: [date]
      summary: NEW read date. Suggestions are not confirmation.
      operationId: getDate
      parameters:
        - $ref: "#/components/parameters/DateId"
      responses:
        "200":
          description: Date
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/DateView"
  /api/v5/me/dates/{dateId}/suggestions:refresh:
    post:
      tags: [date]
      summary: NEW refresh suggestions via date.suggest
      operationId: refreshDateSuggestions
      parameters:
        - $ref: "#/components/parameters/DateId"
        - $ref: "#/components/parameters/IdempotencyKey"
      responses:
        "200":
          description: Suggestions
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/DateView"
        "429":
          $ref: "#/components/responses/Problem"
  /api/v5/me/dates/{dateId}/slots:propose:
    post:
      tags: [date]
      summary: NEW propose slots
      operationId: proposeDateSlots
      parameters:
        - $ref: "#/components/parameters/DateId"
        - $ref: "#/components/parameters/IdempotencyKey"
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              required: [slotIds, baseRevision]
              properties:
                slotIds:
                  type: array
                  items: { type: string }
                baseRevision: { type: integer }
      responses:
        "200":
          description: Proposal stored
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/DateView"
  /api/v5/me/dates/{dateId}/confirm:
    post:
      tags: [date]
      summary: NEW confirm a slot digest. Both sides required.
      operationId: confirmDate
      parameters:
        - $ref: "#/components/parameters/DateId"
        - $ref: "#/components/parameters/IdempotencyKey"
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              required: [slotDigest, expectedBind]
              properties:
                slotDigest: { type: string }
                expectedBind: { type: string }
      responses:
        "200":
          description: Date
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/DateView"
        "409":
          $ref: "#/components/responses/Problem"
  /api/v5/me/dates/{dateId}/cancel:
    post:
      tags: [date]
      summary: NEW cancel with reasonClass
      operationId: cancelDate
      parameters:
        - $ref: "#/components/parameters/DateId"
        - $ref: "#/components/parameters/IdempotencyKey"
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              required: [reasonClass, expectedBind]
              properties:
                reasonClass:
                  type: string
                  enum: [USER, TIME_CONFLICT, SAFETY, NO_SHOW, UNKNOWN]
                expectedBind: { type: string }
      responses:
        "200":
          description: Cancelled
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/DateView"
  /api/v5/me/dates/{dateId}/checkin:
    post:
      tags: [date]
      summary: NEW check-in inside server window
      operationId: checkinDate
      parameters:
        - $ref: "#/components/parameters/DateId"
        - $ref: "#/components/parameters/IdempotencyKey"
      responses:
        "200":
          description: Checked in
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/DateView"
  /api/v5/me/feedback:
    post:
      tags: [feedback]
      summary: NEW directional feedback. Client confirmed flag is ignored.
      operationId: postFeedback
      parameters:
        - $ref: "#/components/parameters/IdempotencyKey"
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: "#/components/schemas/FeedbackWrite"
      responses:
        "201":
          description: Stored
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/FeedbackEvent"
  /api/v5/me/feedback/{feedbackId}:
    get:
      tags: [feedback]
      summary: NEW read own feedback
      operationId: getFeedback
      parameters:
        - name: feedbackId
          in: path
          required: true
          schema: { type: string }
      responses:
        "200":
          description: Event
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/FeedbackEvent"
  /api/v5/me/learning/hypotheses:
    get:
      tags: [learning]
      summary: NEW list unconfirmed personal hypotheses
      operationId: listHypotheses
      parameters:
        - $ref: "#/components/parameters/Cursor"
        - $ref: "#/components/parameters/Limit"
      responses:
        "200":
          description: Page
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/HypothesisPage"
  /api/v5/me/learning/hypotheses/{hypothesisId}/confirm:
    post:
      tags: [learning]
      summary: NEW confirm hypothesis
      operationId: confirmHypothesis
      parameters:
        - name: hypothesisId
          in: path
          required: true
          schema: { type: string }
        - $ref: "#/components/parameters/IdempotencyKey"
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: "#/components/schemas/DigestConfirm"
      responses:
        "200":
          description: Confirmed hypothesis
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/Hypothesis"
        "403":
          $ref: "#/components/responses/Problem"
  /api/v5/me/learning/hypotheses/{hypothesisId}/reject:
    post:
      tags: [learning]
      summary: NEW reject hypothesis
      operationId: rejectHypothesis
      parameters:
        - name: hypothesisId
          in: path
          required: true
          schema: { type: string }
        - $ref: "#/components/parameters/IdempotencyKey"
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: "#/components/schemas/DigestConfirm"
      responses:
        "200":
          description: Rejected
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/Hypothesis"
  /api/v5/me/learning/policy:
    get:
      tags: [learning]
      summary: NEW read personal policy version
      operationId: getPersonalPolicy
      responses:
        "200":
          description: Policy
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/PersonalPolicy"
  /api/v5/me/learning/policy/proposals/{proposalId}/confirm:
    post:
      tags: [learning]
      summary: NEW confirm bounded policy proposal
      operationId: confirmPolicy
      parameters:
        - $ref: "#/components/parameters/ProposalId"
        - $ref: "#/components/parameters/IdempotencyKey"
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: "#/components/schemas/DigestConfirm"
      responses:
        "200":
          description: Policy
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/PersonalPolicy"
  /api/admin/match-runs:
    post:
      tags: [admin]
      summary: REUSE legacy week runner. Not a V5 publish API.
      operationId: legacyMatchRun
      requestBody:
        content:
          application/json:
            schema:
              type: object
              properties:
                pool: { type: string }
                publish: { type: boolean }
                dryRun: { type: boolean }
      responses:
        "200":
          description: Legacy run summary
          content:
            application/json:
              schema:
                type: object
                properties:
                  runs:
                    type: array
                    items: { type: object }
                  millis: { type: integer, format: int64 }
  /api/v5/admin/safety-gates:
    get:
      tags: [admin]
      summary: NEW read fail-closed flags
      operationId: getSafetyGates
      responses:
        "200":
          description: Gates
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/SafetyGates"
  /api/v5/admin/runs:
    get:
      tags: [admin]
      summary: NEW list isolated runs
      operationId: listAdminRuns
      parameters:
        - $ref: "#/components/parameters/Cursor"
        - $ref: "#/components/parameters/Limit"
      responses:
        "200":
          description: Runs
          content:
            application/json:
              schema:
                type: object
                properties:
                  items:
                    type: array
                    items:
                      $ref: "#/components/schemas/AdminRun"
                  nextCursor: { type: string, nullable: true }
    post:
      tags: [admin]
      summary: NEW dry-run only. publish true is rejected.
      operationId: createAdminRun
      parameters:
        - $ref: "#/components/parameters/IdempotencyKey"
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              required: [dryRun]
              properties:
                dryRun: { type: boolean, enum: [true] }
                pool: { type: string }
      responses:
        "201":
          description: Created
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/AdminRun"
        "409":
          $ref: "#/components/responses/Problem"
  /api/v5/admin/model-gateway/budget:
    get:
      tags: [admin]
      summary: NEW budget snapshot. No prompt text.
      operationId: getModelBudget
      responses:
        "200":
          description: Budget
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/BudgetSnapshot"
  /api/v5/admin/model-gateway/ledger:
    get:
      tags: [admin]
      summary: NEW cost ledger page
      operationId: getModelLedger
      parameters:
        - $ref: "#/components/parameters/Cursor"
        - $ref: "#/components/parameters/Limit"
      responses:
        "200":
          description: Ledger
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/LedgerPage"
  /api/v5/admin/evaluation/runs:
    post:
      tags: [evaluation]
      summary: NEW create an evaluation run. Cannot set Production Release GO.
      operationId: createEvaluation
      parameters:
        - $ref: "#/components/parameters/IdempotencyKey"
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: "#/components/schemas/EvaluationCreate"
      responses:
        "201":
          description: Run
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/EvaluationRun"
        "403":
          $ref: "#/components/responses/Problem"
  /api/v5/admin/evaluation/runs/{evaluationId}:
    get:
      tags: [evaluation]
      summary: NEW read evaluation
      operationId: getEvaluation
      parameters:
        - name: evaluationId
          in: path
          required: true
          schema: { type: string }
      responses:
        "200":
          description: Run
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/EvaluationRun"
components:
  securitySchemes:
    bearerAuth:
      type: http
      scheme: bearer
      bearerFormat: opaque
  parameters:
    Cursor:
      name: cursor
      in: query
      schema: { type: string }
    Limit:
      name: limit
      in: query
      schema: { type: integer, minimum: 1, maximum: 50, default: 20 }
    IdempotencyKey:
      name: Idempotency-Key
      in: header
      required: true
      schema: { type: string, minLength: 1, maxLength: 128 }
    Purpose:
      name: purpose
      in: path
      required: true
      schema:
        type: string
        enum: [PERSONAL_LEARNING, GLOBAL_MODEL_TRAINING, MODEL_PROCESSING]
    ProposalId:
      name: proposalId
      in: path
      required: true
      schema: { type: string }
    ClaimId:
      name: claimId
      in: path
      required: true
      schema: { type: string }
    SessionId:
      name: sessionId
      in: path
      required: true
      schema: { type: string }
    MatchId:
      name: id
      in: path
      required: true
      schema: { type: integer, format: int64 }
    InvitationId:
      name: invitationId
      in: path
      required: true
      schema: { type: string }
    DateId:
      name: dateId
      in: path
      required: true
      schema: { type: string }
  responses:
    Problem:
      description: RFC 9457 problem
      content:
        application/problem+json:
          schema:
            $ref: "#/components/schemas/Problem"
  schemas:
    Problem:
      type: object
      required: [status, title, code]
      properties:
        type: { type: string }
        title: { type: string }
        status: { type: integer }
        detail: { type: string }
        code: { type: string }
        fields:
          type: array
          items: { type: string }
        retryAfter: { type: integer, format: int64 }
    MeView:
      type: object
      properties:
        id: { type: string }
        name: { type: string }
        onboarded: { type: boolean }
        isStudent: { type: boolean }
        email: { type: string }
        phone: { type: string }
        inviteUrl: { type: string }
        status: { type: string }
        photoIssue: { type: string }
        isAdmin: { type: boolean }
        demoMode: { type: boolean }
    LoginResult:
      type: object
      required: [token, expiresAt, me]
      properties:
        token: { type: string }
        expiresAt: { type: string, format: date-time }
        me:
          $ref: "#/components/schemas/MeView"
    EmailBody:
      type: object
      required: [email]
      properties:
        email: { type: string }
        code: { type: string }
    MatchingConsentView:
      type: object
      required: [consentStatus, consentVersion, policyVersion]
      properties:
        consentStatus:
          type: string
          enum: [UNKNOWN, GRANTED, REVOKED]
        consentVersion: { type: integer }
        grantedAt: { type: string, format: date-time, nullable: true }
        revokedAt: { type: string, format: date-time, nullable: true }
        policyVersion: { type: string }
        updatedAt: { type: string, format: date-time, nullable: true }
    PurposeConsentWrite:
      type: object
      required: [status, policyVersion, statementDigest]
      properties:
        status:
          type: string
          enum: [GRANTED, REVOKED]
        policyVersion: { type: string }
        statementDigest: { type: string, pattern: "^[0-9a-f]{64}$" }
    PurposeConsent:
      type: object
      required: [purpose, status, consentVersion, receiptDigest]
      properties:
        purpose: { type: string }
        status:
          type: string
          enum: [UNKNOWN, GRANTED, REVOKED]
        consentVersion: { type: integer }
        policyVersion: { type: string }
        receiptDigest: { type: string }
        grantedAt: { type: string, format: date-time, nullable: true }
        revokedAt: { type: string, format: date-time, nullable: true }
    PurposeConsentPage:
      type: object
      properties:
        items:
          type: array
          items:
            $ref: "#/components/schemas/PurposeConsent"
        nextCursor: { type: string, nullable: true }
    OnboardingProgress:
      type: object
      properties:
        furthestStepId: { type: string }
        completed: { type: boolean }
    ConfirmationState:
      type: string
      enum: [UNCONFIRMED, USER_CONFIRMED, USER_REJECTED]
    EpistemicState:
      type: string
      enum: [OBSERVED, INFERRED, UNKNOWN, CONFLICTED]
    DigestConfirm:
      type: object
      required: [baseRevision, proposalDigest]
      properties:
        baseRevision: { type: integer, minimum: 1 }
        proposalDigest: { type: string, pattern: "^[0-9a-f]{64}$" }
    Claim:
      type: object
      required: [claimId, revision, epistemicState, confirmationState]
      properties:
        claimId: { type: string }
        dimension: { type: string }
        subject: { type: string }
        predicate: { type: string }
        objectText: { type: string }
        epistemicState:
          $ref: "#/components/schemas/EpistemicState"
        confirmationState:
          $ref: "#/components/schemas/ConfirmationState"
        lifecycleState:
          type: string
          enum: [ACTIVE, SUPERSEDED, REVOKED, EXPIRED]
        revision: { type: integer }
        contentDigest: { type: string }
    ClaimPage:
      type: object
      properties:
        items:
          type: array
          items:
            $ref: "#/components/schemas/Claim"
        nextCursor: { type: string, nullable: true }
    KnowledgeSnapshot:
      type: object
      properties:
        snapshotId: { type: string }
        revision: { type: integer }
        purpose: { type: string }
        consentVersion: { type: integer }
        contentDigest: { type: string }
        createdAt: { type: string, format: date-time }
    SnapshotPage:
      type: object
      properties:
        items:
          type: array
          items:
            $ref: "#/components/schemas/KnowledgeSnapshot"
        nextCursor: { type: string, nullable: true }
    DittoSession:
      type: object
      properties:
        sessionId: { type: string }
        state:
          type: string
          enum: [OPEN, STOPPED]
        purpose: { type: string }
    DittoProposal:
      type: object
      properties:
        proposalId: { type: string }
        proposalDigest: { type: string }
        confirmationState:
          type: string
          enum: [UNCONFIRMED]
        preview: { type: string }
    DittoTurn:
      type: object
      properties:
        reply: { type: string }
        proposals:
          type: array
          items:
            $ref: "#/components/schemas/DittoProposal"
        toolCalls:
          type: array
          items:
            type: object
            properties:
              name: { type: string }
              allowed: { type: boolean }
        quarantine: { type: string, nullable: true }
    Eligibility:
      type: object
      properties:
        eligible: { type: boolean }
        reasons:
          type: array
          items: { type: string }
        publishesMatch: { type: boolean, enum: [false] }
    MatchingCurrent:
      type: object
      required: [selected, publishesMatch]
      properties:
        selected: { type: boolean }
        emptyReason: { type: string, nullable: true }
        publishesMatch: { type: boolean, enum: [false] }
        runId: { type: string, nullable: true }
    DecisionReceipt:
      type: object
      properties:
        runId: { type: string }
        expectedBind: { type: string }
        selected: { type: boolean }
        featureSnapshotDigest: { type: string }
    BoundAction:
      type: object
      required: [expectedBind, decisionDigest]
      properties:
        expectedBind: { type: string }
        decisionDigest: { type: string }
    Invitation:
      type: object
      properties:
        invitationId: { type: string }
        state:
          type: string
          enum: [OFFERED, ACCEPTED_ONE, MUTUAL, DECLINED, EXPIRED, WITHDRAWN]
        expectedBind: { type: string }
        myAction: { type: string, nullable: true }
        mutual: { type: boolean }
    InvitationPage:
      type: object
      properties:
        items:
          type: array
          items:
            $ref: "#/components/schemas/Invitation"
        nextCursor: { type: string, nullable: true }
    DateSuggestion:
      type: object
      properties:
        suggestionId: { type: string }
        status:
          type: string
          enum: [SUGGESTED]
        text: { type: string }
    DateView:
      type: object
      properties:
        dateId: { type: string }
        status:
          type: string
          enum: [DRAFT, SUGGESTED, PROPOSED, CONFIRMED, CANCELLED, CHECKED_IN]
        suggestions:
          type: array
          items:
            $ref: "#/components/schemas/DateSuggestion"
        slotDigest: { type: string, nullable: true }
        confirmedByMe: { type: boolean }
        confirmedByOther: { type: boolean }
    LegacyFeedback:
      type: object
      properties:
        met: { type: string }
        rating: { type: integer, nullable: true }
        again: { type: string, nullable: true }
        comment: { type: string, nullable: true }
        feltSafe: { type: boolean, nullable: true }
    FeedbackWrite:
      type: object
      required: [targetRef, direction, label, reasonCode, source]
      properties:
        targetRef: { type: string }
        direction:
          type: string
          enum: [A_TO_B, B_TO_A]
        label: { type: string }
        reasonCode: { type: string }
        source: { type: string }
    FeedbackEvent:
      type: object
      properties:
        feedbackId: { type: string }
        direction:
          type: string
          enum: [A_TO_B, B_TO_A]
        label: { type: string }
        serverAccepted: { type: boolean }
        usableAsTrainingData: { type: boolean, enum: [false] }
    Hypothesis:
      type: object
      properties:
        hypothesisId: { type: string }
        confirmationState:
          $ref: "#/components/schemas/ConfirmationState"
        revision: { type: integer }
        proposalDigest: { type: string }
    HypothesisPage:
      type: object
      properties:
        items:
          type: array
          items:
            $ref: "#/components/schemas/Hypothesis"
        nextCursor: { type: string, nullable: true }
    PersonalPolicy:
      type: object
      properties:
        policyVersion: { type: string }
        weightsStatus:
          type: string
          enum: [ILLUSTRATIVE_NOT_LOCKED]
        scope: { type: string, enum: [PERSONAL] }
    SafetyGates:
      type: object
      properties:
        integrationMode: { type: string, example: LEGACY_ONLY }
        publishesMatch: { type: boolean, enum: [false] }
        finalRecommendation: { type: boolean, enum: [false] }
        paidCallsEnabled: { type: boolean }
        productionRelease: { type: string, enum: ["NO-GO"] }
    AdminRun:
      type: object
      properties:
        runId: { type: string }
        dryRun: { type: boolean }
        publishesMatch: { type: boolean, enum: [false] }
    BudgetSnapshot:
      type: object
      properties:
        paidCallsEnabled: { type: boolean }
        tasks:
          type: array
          items:
            type: object
            properties:
              routeKey: { type: string }
              spentMicros: { type: integer, format: int64 }
              capMicros: { type: integer, format: int64, nullable: true }
    LedgerEntry:
      type: object
      properties:
        entryId: { type: string }
        routeKey: { type: string }
        promptVersion: { type: string }
        tokenIn: { type: integer }
        tokenOut: { type: integer }
        costMicros: { type: integer, format: int64 }
        outcome: { type: string }
    LedgerPage:
      type: object
      properties:
        items:
          type: array
          items:
            $ref: "#/components/schemas/LedgerEntry"
        nextCursor: { type: string, nullable: true }
    EvaluationCreate:
      type: object
      required: [protocolId, datasetVersion, kind]
      properties:
        protocolId: { type: string }
        datasetVersion: { type: string }
        kind:
          type: string
          enum: [SYNTHETIC_MECHANISM, FORMAL_SEMANTIC, CONTROLLED_USER]
    EvaluationRun:
      type: object
      properties:
        evaluationId: { type: string }
        kind: { type: string }
        claimsRealModelPerformance: { type: boolean, enum: [false] }
        semanticAccuracy: { type: string, enum: [UNRESOLVED] }
        productEffectiveness: { type: string }
        productionRelease: { type: string, enum: ["NO-GO"] }
```

## 20. 本轮明确不做

- 不实现上述 `NEW` 路径，不改 `ErrorCode`，不改 Flyway。
- 不把 `/api/admin/match-runs` 的 `publish` 接到 V5。
- 不把 Match Lab 或影子匹配写成产品 API。
- Production Release 保持 **NO-GO**。
