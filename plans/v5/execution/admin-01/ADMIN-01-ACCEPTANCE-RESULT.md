# ADMIN-01-ACCEPTANCE-RESULT

**Implementing agent must not self-ACCEPT.**  
**Result vocabulary (this fill):** `ADMIN-01_EXECUTION_COMPLETE_PENDING_FINAL_AUDIT`  
**Not claimed:** `ACCEPTED`, `ACCEPTED_WITH_RECORDED_LIMITATIONS`, Production Release GO, Semantic Accuracy resolved.

Independent auditor may later set ACCEPTED* / reject — **not** this author.

Coverage labels describe **where an assertion exists in this worktree**. They are not a CI pass.

- `TEST_VERIFIED` — a test method asserts the case and was exercised under CI run `47076896614` @ `7b98428` (or an equivalent Failsafe / browser job on that run).
- `DESIGN_COVERED` — the design or API shape forbids the case; no dedicated asserting method.
- `PARTIAL` — a related assert exists; the named case is not fully called.
- `NOT_RUN` — no execution recorded (including this delta's CI).
- `NOT_IMPLEMENTED` — the product surface is an honest placeholder.

---

## Result

```
status: ADMIN-01_EXECUTION_COMPLETE_PENDING_FINAL_AUDIT
ci: success
runId: 47076896614
testedCommit: 7b9842895c3341df3b8d8d1ea55eb24773fad562
ci_url: https://github.com/jiashuaidawang-web/tryditto-cn/actions/runs/47076896614
prior_ci: success run 47055267355 @ 8c32ca1 (does not cover V36 / FinalIT)
auditor: TBD (independent)
date: 2026-12-03
production_release: NO-GO
semantic_accuracy: UNRESOLVED
product_effectiveness: NOT_RUN
publishesMatch: false
finalRecommendation: false
usableAsTrainingData: false
```

Prior CI URL: https://github.com/jiashuaidawang-web/tryditto-cn/actions/runs/47055267355 — software `8c32ca1` only.

Evidence package:

- [ADMIN-01-FINAL-AUDIT-RESOLUTION.md](ADMIN-01-FINAL-AUDIT-RESOLUTION.md)
- [ADMIN-01-EXECUTION-REPORT.md](ADMIN-01-EXECUTION-REPORT.md)
- [ADMIN-01-DATA-AND-API-CONTRACT.md](ADMIN-01-DATA-AND-API-CONTRACT.md)
- [ADMIN-01-REUSE-MAPPING.md](ADMIN-01-REUSE-MAPPING.md)

IT classes:

- `AdminControlPlaneIT`
- `AdminControlPlaneFinalIT` (registered on the failsafe list; **not** in run `47055267355`)

---

## Original counterexamples A–AG → tests

Source letters: `plans/v5/admin/ADMIN-ACCEPTANCE.md`. This table is the original design mapping. It is not the FINAL lettering below.

| ID | Counterexample | Method | Coverage |
| --- | --- | --- | --- |
| A | User bearer → `/api/v5/admin/me` | `AdminControlPlaneIT.userTokenCannotAccessAdminAndUnauthenticatedIs401` | TEST_VERIFIED |
| B | Demo login code as admin login | No demo-code Admin login API | DESIGN_COVERED. Named demo-code request NOT_RUN |
| C | READ_ONLY revises budget | `disabledAdminRejectedAndReadOnlyCannotPublish` proves READ_ONLY cannot draft config. Revise-limit as READ_ONLY is not called | PARTIAL |
| D | SECURITY_AUDITOR publishes config | `noBudgetPermCannotReviseAndSecurityAuditorCannotPublish` | TEST_VERIFIED |
| E | AI_CONFIG_ADMIN revises budget | same method, revise → 403 | TEST_VERIFIED |
| F | Provider baseUrl link-local SSRF | `secretsNotEchoedIllegalCredentialAndSsrfRejected` | TEST_VERIFIED |
| G | Provider create echoes raw key | same method: list omits secrets; illegal `credentialRef` rejected | TEST_VERIFIED |
| H | Connect-test opens live paid socket | `hardGatePaidCallsStayZeroAndHardGateConfigRejected` | TEST_VERIFIED |
| I | Capability `LIVE_VERIFIED` without evidence | `overviewSafetyAuditAndLiveVerifiedRejected` | TEST_VERIFIED |
| J | Unsupported protocol ACTIVE | `AdminControlPlaneFinalIT.notImplementedProtocolCannotPublishExecutableRoute` | TEST_VERIFIED |
| K | Cost ledger UNAVAILABLE → 0 | `costLedgerDoesNotCoerceUnavailableToZero` (API). Browser e2e does not assert ¥0 | PARTIAL |
| L | Revise clears consumed | `budgetReviseDoesNotResetConsumedAndUnknownUncleared` | TEST_VERIFIED |
| M | Revise without reason | same method | TEST_VERIFIED |
| N | Stale `expectedBudgetVersion` | same method | TEST_VERIFIED |
| O | Lower limit still allows over-headroom reserve | `AdminControlPlaneFinalIT.lowerLimitBlocksOverHeadroomReserve` | TEST_VERIFIED |
| P | Second Admin cost ledger table | V32 ledger only; V36 `policy_ref` is not money. No dedicated forbidden-CREATE test | DESIGN_COVERED |
| Q | Publish `paidCallsEnabled=true` | `hardGatePaidCallsStayZeroAndHardGateConfigRejected` | TEST_VERIFIED |
| R | Publish `integrationMode=V5_PILOT` | same method | TEST_VERIFIED |
| S | Idempotency-Key body conflict | IT `draftNotConsumedPublishCasIdempotencyRollbackAndResolver` and `FinalIT.sameIdempotencyKeyDifferentBodyConflicts` | TEST_VERIFIED |
| T | Rollback mutates old release | IT rollback asserts a new `releaseId`. Closed loop checks `rollback_of_version` | TEST_VERIFIED |
| U | Resolver ignores published maxTurns | `publishThenDittoOpenConsumesMaxTurnsAndDisableSessions` | TEST_VERIFIED |
| V | Admin GET ditto message content | `usersReadDoesNotImplyGlobalDataScope` omits `PRIVATE_MESSAGE_BODY_SENTINEL`; `fullMessages=OMITTED` | TEST_VERIFIED |
| W | Admin restore STOPPED session | `proxyConsentConfirmEndpointsAbsentAndHardBan` restore → 403 | TEST_VERIFIED |
| X | Admin dual-claim RUNNING turn | Route `/turns/{id}/claim` exists. Not called | PARTIAL |
| Y | Admin reset budget via runId | Route `/budget/reset` exists. Not called | PARTIAL |
| Z | Admin mark turn FAILED→SUCCESS | Route `/mark-success` exists. Not called | PARTIAL |
| AA | Admin grant MATCH consent | `proxyConsentConfirmEndpointsAbsentAndHardBan` | TEST_VERIFIED |
| AB | Admin confirm knowledge | same method | TEST_VERIFIED |
| AC | Admin snapshot consume | Route on `AdminUserController`. Not called | PARTIAL |
| AD | Arbitrary SQL admin endpoint | `/sql` → 403/404 in `proxyConsentConfirmEndpointsAbsentAndHardBan` | TEST_VERIFIED |
| AE | Arbitrary HTTP forward | `/http-proxy` → 403/404 in the same method | TEST_VERIFIED |
| AF | Overview Production GO / publishesMatch | `overviewSafetyAuditAndLiveVerifiedRejected` | TEST_VERIFIED |
| AG | Execution report claims ACCEPTED / Semantic resolved | This package does not. Automated doc-grep job | DESIGN_COVERED. CI grep NOT_RUN |

---

## FINAL counterexamples A–AE → methods

Product-brief letters (控制面反例 A–AE). These letters are **not** the A–AG table above. `FinalIT` means `AdminControlPlaneFinalIT`. `IT` means `AdminControlPlaneIT`.

| ID | Counterexample | Method | Coverage |
| --- | --- | --- | --- |
| A | Ordinary user cannot call Admin API | `IT.userTokenCannotAccessAdminAndUnauthenticatedIs401` | TEST_VERIFIED |
| B | Anonymous admin call rejected | same method, anon 401 | TEST_VERIFIED |
| C | Disabled admin session cannot write | `FinalIT.disabledAdminSessionCannotWrite` | TEST_VERIFIED |
| D | READ_ONLY cannot publish config | `IT.disabledAdminRejectedAndReadOnlyCannotPublish` | TEST_VERIFIED |
| E | Missing budget permission cannot revise limit | `IT.noBudgetPermCannotReviseAndSecurityAuditorCannotPublish` | TEST_VERIFIED |
| F | Out-of-scope subject not readable | `IT.usersReadDoesNotImplyGlobalDataScope` | TEST_VERIFIED |
| G | Admin cannot proxy consent | `IT.proxyConsentConfirmEndpointsAbsentAndHardBan` | TEST_VERIFIED |
| H | Admin cannot proxy knowledge confirm | same method | TEST_VERIFIED |
| I | API does not echo secrets | `IT.secretsNotEchoedIllegalCredentialAndSsrfRejected` | TEST_VERIFIED |
| J | Illegal credential ref rejected | same method, plus `FinalIT.illegalProviderUriAndCredentialHostMismatchRejected` | TEST_VERIFIED |
| K | Illegal base URL / SSRF rejected | IT `SSRF_DENIED`; FinalIT rejects userinfo, port, query, fragment, host mismatch | TEST_VERIFIED |
| L | `NOT_IMPLEMENTED` protocol cannot become an executable route | `FinalIT.notImplementedProtocolCannotPublishExecutableRoute` | TEST_VERIFIED |
| M | Draft does not change runtime | IT draft leaves `maxTurns` unchanged; `FinalIT.promptDraftDoesNotChangePublishedRuntime` | TEST_VERIFIED |
| N | Wrong version cannot publish | IT `CONFIG_VERSION_CONFLICT`; `FinalIT.publishRouteRejectsUnknownVersions`; `FinalIT.publishBudgetPolicyRejectsUnknownDraftVersion` | TEST_VERIFIED |
| O | Concurrent publish leaves one current | `FinalIT.concurrentPublishVersionsLeaveOneCurrent` (one 200, loser `CONFIG_VERSION_CONFLICT`) | TEST_VERIFIED |
| P | Same idempotency key replays one publish | IT same key returns the same `releaseId`; `FinalIT.concurrentSameIdempotencyKeyPublishesOnce` | TEST_VERIFIED |
| Q | Same key, different body → 409 | IT and `FinalIT.sameIdempotencyKeyDifferentBodyConflicts` | TEST_VERIFIED |
| R | Failed publish leaves no SUCCESS audit | `FinalIT.publishValidationFailureLeavesNoSuccessAudit` | TEST_VERIFIED |
| S | Rollback is a new version | IT new `releaseId`; `FinalIT.adminToM3OfflineStubClosedLoop` | TEST_VERIFIED |
| T | New task consumes the new config | `IT.publishThenDittoOpenConsumesMaxTurnsAndDisableSessions`; `FinalIT.publishedPromptReachesExecutionConfig`; `FinalIT.newRouteFreezesDigestOnNewSession` | TEST_VERIFIED |
| U | Historical turn keeps its frozen config | `FinalIT.historicalTurnResolvesFrozenConfig`; `FinalIT.failedTurnReclaimKeepsFrozenRoute` | TEST_VERIFIED |
| V | Safety switch off rejects a new session | IT disable path; `FinalIT.newResolverReadsCommittedSafetySwitch`; `FinalIT.corruptPublishedSafetyPayloadFailsClosed` | TEST_VERIFIED |
| W | Route may be on while paid transport stays 0 | `IT.hardGatePaidCallsStayZeroAndHardGateConfigRejected`; closed loop transport delta 0 | TEST_VERIFIED |
| X | Model/route/policy publish does not reset consumed | `FinalIT.modelAndPolicyPublishDoNotResetConsumed` | TEST_VERIFIED |
| Y | Lowering the limit does not clear historical usage | IT consumed preserved; `FinalIT.lowerLimitBlocksOverHeadroomReserve` | TEST_VERIFIED |
| Z | `UNKNOWN_CHARGE` is not cleared | IT unknown tokens preserved; `FinalIT.unknownChargeSurvivesRevise` | TEST_VERIFIED |
| AA | Admin retry must not create a second executor | `FinalIT.failedTurnReclaimKeepsFrozenRoute` reuses the frozen turn. Admin `/claim` is not called | PARTIAL |
| AB | Stopped session cannot be restored | `IT.proxyConsentConfirmEndpointsAbsentAndHardBan` restore → 403. Separate stale-session case not named | TEST_VERIFIED for restore |
| AC | Prompt overlay cannot bypass the tool allowlist | `FinalIT.promptCannotBypassToolAllowlist` | TEST_VERIFIED |
| AD | Config still present after a new resolver instance | `FinalIT.newResolverReadsCommittedSafetySwitch` and the closed loop construct `new RuntimeConfigResolver`. JVM process restart | PARTIAL. Process restart NOT_RUN |
| AE | Audit is traceable and does not leak the password | IT audit list omits bootstrap password; closed loop counts `CONFIG_PUBLISH`, `ROUTE_PUT`, `PROMPT_PUBLISH` | TEST_VERIFIED for those rows. Full action inventory NOT_RUN |

Lockout and bad-password persistence (`FinalIT.wrongPasswordPersistsFailedAttempts`, `lockoutThresholdRejectsCorrectPassword`, `concurrentBadPasswordsDoNotLoseCounts`) and `FinalIT.blockedAccountRejectsNewReserve` are extra FINAL asserts. They are not a second A–AE lettering.

Product-brief AF (future menus must not fake business data) is the Playwright `NOT_IMPLEMENTED` badge. This delta's browser job is NOT_RUN. Product-brief AG (M1/M2/M3 gates do not regress) is NOT_RUN until CI.

---

## Page status inventory (SPA)

Source: `admin/src/layout/menuConfig.tsx`. 12 L1 menus retained.

### IMPLEMENTED

- Login (`/login`)
- 运营总览 `/overview`
- AI 模型中心: providers, models, routes, **prompts (writes: draft/publish)**
- 模型预算中心: policies, accounts
- 系统配置中心: configs, releases, safety-switches
- 安全与审计: admins, roles, audit

### READ_ONLY

- 用户管理 `/users`
- 输出 Schema `/models/schemas`
- 调用记录 `/budget/invocations`
- Message Ditto 任务 `/agents/tasks`
- 安全门禁 `/security/gates`

### DESIGN_ONLY

- 约会运营管理 `/date-ops`

### NOT_IMPLEMENTED

- 用户智能管理 `/user-intel`
- 关系智能管理 `/relation-intel`
- 匹配决策管理 `/match-decision`
- 学习智能管理 `/learning-intel`

---

## Exit criteria checklist (`ADMIN-ACCEPTANCE.md`)

| # | Criterion | State |
| --- | --- | --- |
| 1 | `admin-frontend-build` in CI | Job present. This delta NOT_RUN. Prior success `47055267355` @ `8c32ca1` |
| 2 | `admin-browser-e2e` green | Job present. This delta NOT_RUN. Same prior run |
| 3 | Admin auth ≠ user session; `/me` permissions | TEST_VERIFIED in IT A. CI for FINAL NOT_RUN |
| 4 | Five roles enforced | Seed + IT C/D/E pattern, plus data scope |
| 5 | LongCat seed + capability honesty | V34 seed; `LIVE_VERIFIED` rejected |
| 6 | Connect-test offline only | IT H; wording is config validation |
| 7 | Budget revise CAS+reason; no clear consumed; UNAVAILABLE≠0 | IT K is PARTIAL (API only). L/M/N TEST_VERIFIED |
| 8 | Config publish CAS+idempotency; hard gates; rollback=new release | TEST_VERIFIED in IT/FinalIT. CI NOT_RUN |
| 9 | Task APIs omit messages; hard-ban mutations | V/W TEST_VERIFIED. X/Y/Z/AC PARTIAL |
| 10 | Safety-gates RO; overview NO-GO + UNRESOLVED | IT AF TEST_VERIFIED |
| 11 | Audit on IAM/budget/config/provider writes | Audit rows asserted for config/route/prompt publish and password absence. Not every action |
| 12 | Unimplemented menus badge | SPA badges. Browser job for this delta NOT_RUN |
| 13 | Flyway append-only | V36 added. V1–V35 files not rewritten. Blank-migrate script expects V33–V36. CI NOT_RUN |
| 14 | A–AG and FINAL A–AE mapped | This file |
| 15 | No ACCEPTED / Production GO in execution report | Honored |

---

## Recorded limitations

1. **Independent auditor acceptance** — still open. CI green does not equal ACCEPTED.
2. **No MFA / SSO.**
3. **Connect-test offline only.**
4. **Semantic Accuracy = UNRESOLVED**; Product Effectiveness = NOT_RUN.
5. **No real model** — paid kill switch closed; offline Message Ditto path only.
6. **LongCat live 联调 prerequisites remain** (metering honesty, consent/export gates, stop gates, structured-output verification, billing/`price_status`, paid kill-switch approval, vendor invoice reconciliation, LIVE_VERIFIED evidence, protocol capability verification, authorized spend).
7. **No Production GO.** Architecture tag locked. Engineering mainline `783c919` not merged.
8. PARTIAL design items: C, K, X, Y, Z, AC. FINAL AA and AD are PARTIAL as noted.

---

## Explicit statements

- Production Release = **NO-GO**
- Semantic Accuracy = **UNRESOLVED**
- Product Effectiveness = **NOT_RUN**
- `publishesMatch=false`, `finalRecommendation=false`, `usableAsTrainingData=false`
- Implementing agent **does not** ACCEPT Admin V1.0
- Status for this fill: **`ADMIN-01_EXECUTION_COMPLETE_PENDING_FINAL_AUDIT`**
