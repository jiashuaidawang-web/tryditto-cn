# B04-F01 研究快照合同

版本：`r08b-research-snapshot-b04-f01`。字典：`claim-v2-dict-0.2`。政策：`r08b-eligibility-policy-b04-f01`。这是 Relationship Intelligence 的研究适配器，不是生产快照发布。

## 必需字段

`ownerId`、`snapshotRevision`、`purpose`、`authorizedResearchClaims`、`evidenceRefs`、`criticalUnknowns`、`pendingRestrictions`、`eligibilityReceipt`、`schemaVersion`、`dictionaryVersion`、`policyVersion`、`consentContext`、`sourceDigest`、`asOf`、`expiresAt`、`provenance`

`eligibilityReceipt` 是研究回执。它记录所有者、用途、三个协议版本、来源、时间和绑定摘要。它不是 B01 的生产画像回执，也不能当成真实用户授权。

## 来源

- `REVIEWED_SYNTHETIC`：已经复核的合成研究知识。
- `DETERMINISTIC_QUESTIONNAIRE`：确定性结构化问卷知识。
- `AI_CANDIDATE`：只进入隔离结果。授权研究 claim 必须为空，不能写成已验证知识。

一份快照只能有一种来源。claim 的所有者和来源必须与快照一致。其他用户的材料不能进入 `authorizedResearchClaims`。对方证据只能以 `CANDIDATE_EVIDENCE` 出现在证据引用里。

## 授权隔离

`consentContext.realUserAuthorization`、回执里的同一字段，以及快照顶层的同一字段都是 false。调用方传入真实授权、生产授权或真实用户种类时，适配器不接收，并记下 `SYNTHETIC_CANNOT_MINT_REAL_AUTHORIZATION`。

摘要覆盖所有者、修订、用途、schema、dictionary、policy、授权上下文、来源、已授权研究 claim、证据引用、关键未知、限制、时间和回执正文。回执保存同一摘要。版本或所有者不一致时，快照不能支持推荐。

## 推荐边界

`validate_research_snapshot` 判断结构完整性：字段、摘要、版本、来源形状、同意一致性、时间和发布隔离。`NEED_CLARIFICATION` 和 `BLOCKED` 可以是结构完整的快照，空的 `problems` 只说明信封完整。

`recommendation_blocking_problems` 判断推荐资格，投影消费同一函数。只有内嵌 `status=RESEARCH_VALID`、来源与同意匹配、没有关键未知、没有待处理限制，并且结构校验通过时，快照才能支持推荐。状态缺失、`UNKNOWN`、`BLOCKED`、`NEED_CLARIFICATION` 和其他未识别状态都阻断推荐，但不把合法待澄清快照记成结构损坏。`REVOKED` 与 `WITHDRAWN` 是最高阻断。存储的 `usableForRecommendation` 和空 `problems` 不能覆盖这次判断。

## 消费入口

`project_frozen_replay` 只回放历史冻结标签，不读取研究快照。输出不是模型推理。`project_relationship_research` 用于后续关系研究消费，没有回放开关。省略快照、传入 `None` 或空快照不会退回冻结回放，也不能留下有效 `RECOMMEND` 或 `EXPLORE`，不能进入研究候选池。

严格入池还要求非空 `pairId`、两名不同的非空主体、严格互反、合法且一致的用途、唯一且一致的 pair 元数据、双方有效方向回执、双方有效研究快照，以及双向有效 `RECOMMEND`。缺少、重复或冲突的元数据，以及单向推荐，都不能入池。原始语义标签保持不变。

## 方向回执

允许的来源和同意只有两对：`REVIEWED_SYNTHETIC` 对应 `SYNTHETIC_RESEARCH`，`DETERMINISTIC_QUESTIONNAIRE` 对应 `DETERMINISTIC_QUESTIONNAIRE`。缺失、`UNKNOWN`、未识别来源和 `AI_CANDIDATE` 不能通过。来源与 `consentState` 冲突不能通过。`REAL_USER` 和 `PRODUCTION` 不能写成真实用户授权。回执绑定 `pairId`、所有者和用途，不能跨 pair、跨方向或跨用途复用。带有 `snapshotRevision` 或 `boundSnapshotDigest` 的回执必须绑定本次快照；严格研究入口只在回执写了这些字段时用当前快照比对。省略这两个字段的历史回执保持原来的校验。明确撤回优先于其他待澄清原因。

`receiptId`、`sourceDigest` 和 `boundDigest` 都是普通 SHA-256 关联值，不是真实授权签名。`publishesMatch` 和 `realPublicationCapability` 都是 false。
