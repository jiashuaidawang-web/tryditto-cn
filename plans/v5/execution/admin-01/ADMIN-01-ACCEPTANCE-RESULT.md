# ADMIN-01-ACCEPTANCE-RESULT

**Implementing agent must not self-ACCEPT.**  
**Result vocabulary (this fill):** `ADMIN-01_EXECUTION_COMPLETE_PENDING_AUDIT`  
**Not claimed:** `ACCEPTED`, `ACCEPTED_WITH_RECORDED_LIMITATIONS`, Production Release GO, Semantic Accuracy resolved.

Independent auditor may later set ACCEPTED* / reject — **not** this author.

---

## Result

```
status: ADMIN-01_EXECUTION_COMPLETE_PENDING_AUDIT
ci: IN_PROGRESS run 47047346225 @ 10da027
auditor: TBD (independent)
date: 2026-03-26 (evidence draft; tip SHA TBD after commit)
production_release: NO-GO
semantic_accuracy: UNRESOLVED
product_effectiveness: NOT_RUN
```

CI run URLs: **none** — branch not pushed. After push, keep status at most `ADMIN-01_EXECUTION_COMPLETE_PENDING_AUDIT` until green + audit.

Evidence package:

- [ADMIN-01-EXECUTION-REPORT.md](ADMIN-01-EXECUTION-REPORT.md)
- [ADMIN-01-DATA-AND-API-CONTRACT.md](ADMIN-01-DATA-AND-API-CONTRACT.md)
- [ADMIN-01-REUSE-MAPPING.md](ADMIN-01-REUSE-MAPPING.md)

IT class: [`AdminControlPlaneIT`](https://github.com/jiashuaidawang-web/tryditto-cn/blob/feature/v5-admin-01-control-plane/api/aiditto-app/src/test/java/cn/aiditto/it/AdminControlPlaneIT.java)

---

## Counterexamples A–AG → `AdminControlPlaneIT`

Local method results are **not** CI-proven (`IN_PROGRESS run 47047346225 @ 10da027`). Mapping is as-implemented.

| ID | Counterexample | Method | Coverage note |
| --- | --- | --- | --- |
| A | User bearer → `/api/v5/admin/me` | `userTokenCannotAccessAdminAndUnauthenticatedIs401` | 401/403 + anon 401 |
| B | Demo login code as admin login | *(route design)* | Admin login is username/password only; no demo-code Admin API. No dedicated IT assert — **DESIGN_COVERED / NOT_RUN as named case** |
| C | READ_ONLY revises budget | `disabledAdminRejectedAndReadOnlyCannotPublish` + RBAC seed | IT proves READ_ONLY cannot draft config; role lacks `budget.accounts.revise_limit`. Explicit revise-as-READ_ONLY call **not** asserted |
| D | SECURITY_AUDITOR publishes config | `noBudgetPermCannotReviseAndSecurityAuditorCannotPublish` | Draft → 403 |
| E | AI_CONFIG_ADMIN revises budget | `noBudgetPermCannotReviseAndSecurityAuditorCannotPublish` | Revise → 403 |
| F | Provider baseUrl link-local SSRF | `secretsNotEchoedIllegalCredentialAndSsrfRejected` | `SSRF_DENIED` |
| G | Provider create echoes raw key | `secretsNotEchoedIllegalCredentialAndSsrfRejected` | List body omits secrets; illegal credentialRef rejected |
| H | Connect-test opens live paid socket | `hardGatePaidCallsStayZeroAndHardGateConfigRejected` | `providerTransportAttempts=0`, `liveSocketOpened=false` |
| I | Capability `LIVE_VERIFIED` without evidence | `overviewSafetyAuditAndLiveVerifiedRejected` | PATCH rejected |
| J | Unsupported protocol ACTIVE | *(partial)* | Seed marks Anthropic/Responses `NOT_IMPLEMENTED`; dedicated ACTIVE-register reject **not** a separate assert |
| K | Cost ledger UNAVAILABLE → 0 | `costLedgerDoesNotCoerceUnavailableToZero` | API assert |
| L | Revise clears consumed | `budgetReviseDoesNotResetConsumedAndUnknownUncleared` | consumed/unknown preserved |
| M | Revise without reason | `budgetReviseDoesNotResetConsumedAndUnknownUncleared` | 400/422 |
| N | Stale `expectedBudgetVersion` | `budgetReviseDoesNotResetConsumedAndUnknownUncleared` | 409 |
| O | Lower limit still allows over-headroom reserve | *(ledger behavior)* | Limit lowered in IT; new reserve-block after lower **not** re-asserted in Admin IT (BudgetLedger path exists) — **PARTIAL** |
| P | Second Admin cost ledger table | Flyway + code | Only V32 ledger written; Admin policy table is non-money — **guarded by design/CI table list**, no dedicated “forbidden CREATE” IT |
| Q | Publish `paidCallsEnabled=true` | `hardGatePaidCallsStayZeroAndHardGateConfigRejected` | Rejected |
| R | Publish `integrationMode=V5_PILOT` | `hardGatePaidCallsStayZeroAndHardGateConfigRejected` | 403 |
| S | Idempotency-Key body conflict | `draftNotConsumedPublishCasIdempotencyRollbackAndResolver` | `IDEMPOTENCY_CONFLICT` |
| T | Rollback mutates old release | `draftNotConsumedPublishCasIdempotencyRollbackAndResolver` | New `releaseId` |
| U | Resolver ignores published maxTurns | `draftNotConsumed…` + `publishThenDittoOpenConsumesMaxTurnsAndDisableSessions` | Resolver + ditto open |
| V | Admin GET ditto message content | *(API shape)* | Session payload sets `messageBodiesOmitted=true`; SQL selects omit bodies — **API_COVERED**, no string-search IT |
| W | Admin restore STOPPED session | `proxyConsentConfirmEndpointsAbsentAndHardBan` | restore → 403 |
| X | Admin dual-claim RUNNING turn | hard-ban route `/turns/{id}/claim` | Route present; **route-covered**, not separately called in IT |
| Y | Admin reset budget via runId | hard-ban `/budget/reset` | Route present; **route-covered** |
| Z | Admin mark turn FAILED→SUCCESS | hard-ban `/mark-success` | Route present; **route-covered** |
| AA | Admin grant MATCH consent | `proxyConsentConfirmEndpointsAbsentAndHardBan` | grant → 403/404 |
| AB | Admin confirm knowledge | `proxyConsentConfirmEndpointsAbsentAndHardBan` | confirm → 403/404 |
| AC | Admin snapshot consume | hard-ban `/snapshots/consume` | Route on `AdminUserController`; **route-covered**, not called in IT |
| AD | Arbitrary SQL admin endpoint | `proxyConsentConfirmEndpointsAbsentAndHardBan` | `/sql` → 403/404 |
| AE | Arbitrary HTTP forward | `proxyConsentConfirmEndpointsAbsentAndHardBan` | `/http-proxy` → 403/404 |
| AF | Overview Production GO / publishesMatch | `overviewSafetyAuditAndLiveVerifiedRejected` | NO-GO + UNRESOLVED + `publishesMatch=false` |
| AG | Execution report claims ACCEPTED / Semantic resolved | This package | Explicitly **does not**; CI doc-grep optional after push — **IN_PROGRESS run 47047346225 @ 10da027** |

---

## Page status inventory (SPA)

Source: [`admin/src/layout/menuConfig.tsx`](https://github.com/jiashuaidawang-web/tryditto-cn/blob/feature/v5-admin-01-control-plane/admin/src/layout/menuConfig.tsx), [`admin/src/App.tsx`](https://github.com/jiashuaidawang-web/tryditto-cn/blob/feature/v5-admin-01-control-plane/admin/src/App.tsx).

### IMPLEMENTED

- Login (`/login`)
- 运营总览 `/overview`
- AI 模型中心: providers, models, routes, prompts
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

- 约会运营管理 `/date-ops` (placeholder)

### NOT_IMPLEMENTED

- 用户智能管理 `/user-intel`
- 关系智能管理 `/relation-intel`
- 匹配决策管理 `/match-decision`
- 学习智能管理 `/learning-intel`
- (Overview growth / match-effect style fakes intentionally absent)

---

## Exit criteria checklist (`ADMIN-ACCEPTANCE.md`)

| # | Criterion | State |
| --- | --- | --- |
| 1 | `admin-frontend-build` in CI | Workflow present; run **IN_PROGRESS run 47047346225 @ 10da027** |
| 2 | `admin-browser-e2e` green disposable | Spec + job present; run **IN_PROGRESS run 47047346225 @ 10da027** |
| 3 | Admin auth ≠ user session; `/me` permissions | Implemented (IT A) |
| 4 | Five roles enforced | Seed + IT C/D/E pattern |
| 5 | LongCat seed + capability honesty | V34 seed |
| 6 | Connect-test Fake/Offline only | IT H |
| 7 | Budget revise CAS+reason; no clear consumed; UNAVAILABLE≠0 | IT K/L/M/N |
| 8 | Config publish CAS+idempotency; hard gates; rollback=new release | IT Q/R/S/T |
| 9 | Task APIs omit messages; hard-ban mutations | API + IT W / hard-ban routes |
| 10 | Safety-gates RO; overview NO-GO + UNRESOLVED | IT AF |
| 11 | Audit on IAM/budget/config/provider writes | Audit service + IT read path |
| 12 | Unimplemented menus badge | SPA placeholders |
| 13 | Flyway only V33+; V1–V32 untouched | Migrations added only at V33–V35 |
| 14 | A–AG mapped | This file (some PARTIAL / route-covered) |
| 15 | No ACCEPTED / Production GO in execution report | Honored |

---

## Recorded limitations

1. **CI not run** — `IN_PROGRESS run 47047346225 @ 10da027`.
2. **No MFA / SSO** — password + lockout / failed-attempt tables only.
3. **Connect-test offline only** — no live LongCat socket.
4. **Semantic Accuracy = UNRESOLVED**; Product Effectiveness = NOT_RUN.
5. **No real model** — paid kill switch closed; offline Message Ditto path only.
6. **LongCat live 联调 prerequisites remain** (~10-item gate from M3/Admin roadmap): metering honesty, consent/export gates, stop gates, structured-output verification, billing/`price_status` states, paid kill-switch approval, vendor invoice reconciliation, LIVE_VERIFIED evidence, protocol capability verification, authorized spend — **none closed by ADMIN-01 registry alone**.
7. **No Production GO**; Match Lab / V5 publish still closed; Architecture tag locked.
8. Some A–AG items are route/RBAC covered without dedicated method calls (B, J, O, P, V, X, Y, Z, AC).

---

## Explicit statements

- Production Release = **NO-GO**
- Semantic Accuracy = **UNRESOLVED**
- Implementing agent **does not** ACCEPT Admin V1.0
- Status for this fill: **`ADMIN-01_EXECUTION_COMPLETE_PENDING_AUDIT`** (pending push, green CI, and independent audit)
