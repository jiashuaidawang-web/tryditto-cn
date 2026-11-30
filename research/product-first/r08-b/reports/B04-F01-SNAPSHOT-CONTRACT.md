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

关键未知、隔离失败、模型候选和试图写成真实授权的上下文都使 `usableForRecommendation=false`。消费投影时不信任这份标志，也不信任当时写下的空 `problems`。投影按自己的 `as_of` 重新验证摘要、版本、内嵌回执和有效时间。尚未生效、恰好到期、已过期或时间无法解析时不能推荐。内嵌同意必须单独通过：未知或不被协议接受时不能推荐，明确撤回时按撤回阻断。同意上下文必须和内嵌回执一致。内嵌回执只有 `status=RESEARCH_VALID` 且 `provenance` 与快照一致时才能支持研究投影。状态缺失、未知、阻断或待澄清，以及来源冲突，都不能产生推荐或探索，也不能进入研究候选池。同意种类和同意状态冲突时，明确撤回优先于待确认并返回拒绝。快照即使可用于研究投影，也不能把方向资格从失败或待澄清改成通过，也不能代替缺失的方向回执。`publishesMatch` 和 `realPublicationCapability` 都是 false。
