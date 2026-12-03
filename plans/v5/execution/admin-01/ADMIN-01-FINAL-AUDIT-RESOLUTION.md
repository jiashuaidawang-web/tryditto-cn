# ADMIN-01-FINAL Audit Resolution

Status after this delivery (pending independent final audit): **`ADMIN-01_EXECUTION_COMPLETE_PENDING_FINAL_AUDIT`**

Not `ACCEPTED`. Not `ACCEPTED_WITH_RECORDED_LIMITATIONS`. Not Production Release GO. Semantic Accuracy stays `UNRESOLVED`. Not merged to `feature/v5-engineering`. M4 / LIVE-01 / ADMIN-02 not started.

FINAL CI for this delta: **success** run [`47076896614`](https://github.com/jiashuaidawang-web/tryditto-cn/actions/runs/47076896614) @ testedCommit `7b9842895c3341df3b8d8d1ea55eb24773fad562` (all 9 jobs green). Do not reuse prior run `47055267355` as proof of this delta. Failed attempts on this delta: `47069581929` @ `31fa562`, `47071104113` @ `99c1dc7`, `47072160925` @ `5a63618` (never-configured deny), `47074348904` @ `5aac3d6` (seed before app Flyway).

## Baseline

| Field | Value |
| --- | --- |
| Branch | `feature/v5-admin-01-control-plane` |
| Engineering mainline | `783c91928c0db6f2791f6b1681b90cc732d5c282` — **not merged** this round |
| Architecture | `98dea7abe36c993a94f17c40b77567fad0da7b5e` / tag `ditto-v5-architecture-v1.0` **LOCKED** |
| Prior tested software | `8c32ca1b555efd92e9e900d21ae73f4069660b78` |
| Prior tip / worktree start | `ae7bced5e4662967ba960ebf8034a29d99748579` |
| Prior CI | run `47055267355` success @ `8c32ca1` — does **not** cover V36, P0/P1, or `AdminControlPlaneFinalIT` |
| FINAL testedCommit | `7b9842895c3341df3b8d8d1ea55eb24773fad562` |
| FINAL CI | run `47076896614` success — https://github.com/jiashuaidawang-web/tryditto-cn/actions/runs/47076896614 |
| Main feature commit | `31fa562d753db660e41f67185716344d994646ba` |
| Follow-up fixes | `99c1dc7` (mode rebind), `5a63618` (data-scope consent IT), `7b98428` (publish `new_sessions_allowed` after app Flyway) |

## Finding → fix map

| ID | Fix | Evidence in tree |
| --- | --- | --- |
| P0-01 | `ditto.message.new_sessions_allowed` loads from DB, not the cache. Missing published config is `NEVER_CONFIGURED`. Illegal payload or digest is `AUTHORITY_CORRUPT`. Both deny new sessions. Non-safety keys may cache; `invalidate` runs in `afterCommit`. | `RuntimeConfigResolver`, `AdminConfigService` |
| P0-02 | `AdminLoginFailureService.recordBadPassword` is `REQUIRES_NEW`: lock credential row, increment `failed_attempts`, set `locked_until`, insert `v5_admin_login_attempt`. Password is not stored. | `AdminLoginFailureService` |
| P0-03 | `AdminIdempotencyService` claims `IN_PROGRESS` before the action, then `COMPLETED` or `FAILED`. Same key + different body is `IDEMPOTENCY_CONFLICT`. | `AdminIdempotencyService`; V36 status check |
| P0-04 | Data scope `GLOBAL_READ` / `SUBJECT_SET` / `NONE`. `users.read` does not imply global rows. Bootstrap SUPER_ADMIN is `GLOBAL_READ`. New non-super admins default `NONE`. | `v5_admin_data_scope`, `AdminAccess`, `AdminDataScopeStore` |
| P1-01 | `ResolvedExecutionConfig` + `ExecutionConfigResolver`. Freeze on session/turn. `OFFLINE_STUB` consumes the frozen config. `LIVE` is dropped. `PromptRegistry` stays the hard floor. | `ExecutionConfigResolver`; `v5_ditto_turn` / `v5_ditto_session` columns |
| P1-02 | Provider/model revision tables. Published revision rows are not mutated. Route publish rejects unknown versions and `NOT_IMPLEMENTED` as an executable protocol. | `v5_admin_provider_revision`, `v5_admin_model_revision`, `v5_admin_route_task_lock` |
| P1-03 | Prompt draft / validate / approve / publish / rollback. Drafts do not change runtime. Published body is an overlay. `PromptRegistry.SYSTEM` and the tool allowlist stay. Page status `IMPLEMENTED`. | `AdminPromptService`; `model.prompts.write` |
| P1-04 | Budget policy payload is schema-checked. `ensureAccountFromPolicy` opens **new** accounts only. Revise does not clear consumed or `UNKNOWN_CHARGE`. | `AdminBudgetService`; `v5_budget_account.policy_ref` |
| P1-05 | Base URL rejects userinfo, non-allowlisted port, query, and fragment. Credential ref is bound to an allowed host. Connect-test copy is offline / config validation. | `AdminUrlValidator` |
| V36 | Append-only `V36__v5_admin_control_plane_hardening.sql`. V1–V35 files not rewritten. | Flyway blank-migrate script expects head 36 |

Real LongCat / external model / embedding / training / pilot / production migration / match publish = **0**.

`publishesMatch=false`. `finalRecommendation=false`. `usableAsTrainingData=false`.

## Receipt A–S

| ID | Checklist item | This delivery |
| --- | --- | --- |
| A | 实际起始及最终完整 SHA | Start `ae7bced`. Prior tested software `8c32ca1`. Engineering mainline `783c919` (not merged). testedCommit `7b98428`. Feature body `31fa562`. |
| B | 工作分支 | `feature/v5-admin-01-control-plane`. Not merged to `feature/v5-engineering`. |
| C | Admin V1.0 完整设计文档 | `plans/v5/admin/` retained. Stale Prompt read-only and Flyway-head claims updated for writes + V36. ADR-006 unchanged as a product decision. |
| D | 12 个一级菜单及二级菜单 | 12 L1 kept: 运营总览, 用户管理, 用户智能管理, 关系智能管理, 匹配决策管理, 约会运营管理, 学习智能管理, AI 模型中心, 模型预算中心, Agent 与任务中心, 系统配置中心, 安全与审计中心. |
| E | 首期页面及 READ_ONLY / DESIGN_ONLY | Prompt **IMPLEMENTED** with draft/publish writes. Output Schema **READ_ONLY**. Task center **READ_ONLY**. Users **READ_ONLY**. Safety gates **READ_ONLY**. Date ops **DESIGN_ONLY**. Four engine L1 menus **NOT_IMPLEMENTED**. |
| F | 管理员认证 | Username/password session, separate from user bearer. Lockout persistence is `REQUIRES_NEW`. No MFA/SSO. Demo login code is not an Admin login API. |
| G | RBAC 及数据权限 | Five operable roles remain. Data scope is `GLOBAL_READ` / `SUBJECT_SET` / `NONE`. |
| H | 模型供应商与模型注册 | Identity row plus immutable revision. Published revision content is not updated in place. |
| I | 模型厂商及协议解耦 | LongCat stays a seeded candidate. `NOT_IMPLEMENTED` protocol cannot publish an executable route. `LIVE` is not an allowed execution mode. |
| J | Prompt 和 Schema 版本 | Prompt draft/validate/approve/publish/rollback. Schema endpoints stay read-only. Overlay cannot replace `PromptRegistry` floor. Semantic Accuracy stays `UNRESOLVED`. |
| K | 路由发布及实际运行消费 | Published route versions are immutable. New sessions/turns store `config_digest`. Historical turns use `resolveFrozen`. |
| L | 预算管理真实实现 | Still V32 `BudgetLedger` only. Policy schema + `ensureAccountFromPolicy` for new accounts. No second money ledger. No UNKNOWN clear. |
| M | 动态配置发布及回滚 | CAS + idempotency claim-before-action. Rollback inserts a new release. Safety switch fail-closed; cache drop is `afterCommit`. |
| N | 硬门禁与后台开关 | `paidCallsEnabled=true` and `integrationMode=V5_PILOT` rejected. `new_sessions_allowed` missing or corrupt denies new sessions. |
| O | Agent 与任务管理 | Message Ditto task APIs stay read-only. Restore / claim / mark-success / budget reset remain hard-banned. Frozen config reused on failed-turn reclaim. |
| P | 操作审计 | `v5_admin_audit_event`. List path omits the bootstrap password. Closed-loop test expects publish audit rows. Not every write type is enumerated. |
| Q | 用户管理及运营总览 | Masked user read; `maskedIdIsAnonymization=false`; consent status is not a consumption grant; message bodies omitted. Overview stays NO-GO / UNRESOLVED / `publishesMatch=false`. |
| R | 数据库迁移及实际 API | V33–V35 kept. V36 appended. `/api/v5/admin/*` plus prompt write routes. Contract: [ADMIN-01-DATA-AND-API-CONTRACT.md](ADMIN-01-DATA-AND-API-CONTRACT.md). |
| S | 真实纵向业务链路 | `AdminControlPlaneFinalIT.adminToM3OfflineStubClosedLoop` covered under postgres-flyway-it / Failsafe on run `47076896614`. Browser H5 ditto + admin e2e also green on that run. |

## Exit conditions

| Condition | State |
| --- | --- |
| Admin V1.0 design present | Yes — `plans/v5/admin/` |
| 12 L1 menus retained | Yes |
| ADMIN-01 control plane runs in code (auth, RBAC, scope, config, route, prompt, budget, tasks) | Implemented in this worktree |
| Config is consumed by Message Ditto, not isolated CRUD | `ExecutionConfigResolver` + `DittoConversationFlow`; safety switch via `RuntimeConfigResolver` |
| Permissions and safety controls in code | Yes, including hard bans and fail-closed safety switch |
| Budget reuses the authoritative ledger | V32 `BudgetLedger` only |
| Publish and rollback leave history | New release id; published revisions not mutated |
| Real browser E2E green on this delta | **Met** — consents / knowledge / ditto / admin browser e2e success on `47076896614` |
| Required CI green on this delta | **Met** — runId `47076896614`, testedCommit `7b98428`, all 9 jobs success |
| Ordered status | `ADMIN-01_EXECUTION_COMPLETE_PENDING_FINAL_AUDIT` |
| Self-ACCEPT | Forbidden |

Green CI does not get rewritten as `ACCEPTED` in this file. The ordered status stays pending final independent audit.

## Stop conditions

| Condition | State |
| --- | --- |
| Architecture V1.0 locked | Held @ `98dea7a` / `ditto-v5-architecture-v1.0` |
| R10-M3 acceptance | Unchanged `ACCEPTED_WITH_RECORDED_LIMITATIONS`; this round does not reopen it |
| Semantic Accuracy | `UNRESOLVED` |
| Product Effectiveness | `NOT_RUN` |
| Production Release | `NO-GO` |
| `publishesMatch` / `finalRecommendation` / `usableAsTrainingData` | `false` |
| Real model / embedding / training / pilot / production migration / match publish | 0 |
| V1–V35 migration files | Not rewritten. V36 is append-only |
| `WeekRunner` / `Scorer` / `MatchingSolver` / `Blossom` | Not modified |
| Legacy weekly match behavior | Not changed |
| Real LongCat | Not called |
| M4 / LIVE-01 / ADMIN-02 | Not started |
| Merge to `feature/v5-engineering` | Not done |
| Push | Not done in this docs pass |

## Remaining limits

- FINAL delta is not on a green Actions run.
- No MFA/SSO.
- Connect-test is offline wording and `providerTransportAttempts=0`. It is not a live socket test.
- LongCat live 联调 prerequisites remain open.
- Some original design counterexamples are route-covered without a called method (see acceptance result).
- `AdminControlPlaneFinalIT.concurrentPublishVersionsLeaveOneCurrent` proves one CAS winner (`CONFIG_VERSION_CONFLICT` for the loser), not a lost-update of two already-current versions.
- Process restart of the JVM is not executed. A new `RuntimeConfigResolver` instance reading committed rows is what the tests construct.
- Local Failsafe for this delta is **not** recorded as green here.
