# ADMIN-01-DATA-AND-API-CONTRACT

**As-built** contract for ADMIN-01 on `feature/v5-admin-01-control-plane`, including the FINAL hardening delta.  
Design sources remain [`ADMIN-API-CONTRACTS.md`](../../admin/ADMIN-API-CONTRACTS.md) / [`ADMIN-DATABASE-DESIGN.md`](../../admin/ADMIN-DATABASE-DESIGN.md).  
Does **not** claim ACCEPTED. User H5 `/api/v5/me/ditto/*` is **not** an Admin API.

**CI for this delta:** success run `47076896614` @ testedCommit `7b9842895c3341df3b8d8d1ea55eb24773fad562`. Prior run `47055267355` @ `8c32ca1` does not cover V36.

---

## Flyway versions

| Version | Script | Purpose |
| --- | --- | --- |
| V1–V32 | unchanged | Product + Message Ditto ledger authority |
| V33 | [`V33__v5_admin_foundation.sql`](https://github.com/jiashuaidawang-web/tryditto-cn/blob/feature/v5-admin-01-control-plane/api/aiditto-app/src/main/resources/db/migration/V33__v5_admin_foundation.sql) | IAM, sessions, audit, idempotency |
| V34 | [`V34__v5_admin_model_center.sql`](https://github.com/jiashuaidawang-web/tryditto-cn/blob/feature/v5-admin-01-control-plane/api/aiditto-app/src/main/resources/db/migration/V34__v5_admin_model_center.sql) | Providers, models, routes, prompts, schemas, connect-test |
| V35 | [`V35__v5_admin_config_budget_policy.sql`](https://github.com/jiashuaidawang-web/tryditto-cn/blob/feature/v5-admin-01-control-plane/api/aiditto-app/src/main/resources/db/migration/V35__v5_admin_config_budget_policy.sql) | Config versions/releases + budget **policy** registry |
| V36 | `V36__v5_admin_control_plane_hardening.sql` | Append-only. Idempotency status, data scope, prompt write permission, provider/model revisions, route task lock, frozen execution config, `policy_ref`. V1–V35 files not rewritten |

### Tables created (V33–V36)

**V33 foundation**

- `v5_admin_principal`, `v5_admin_credential`, `v5_admin_session`, `v5_admin_login_attempt`
- `v5_admin_role`, `v5_admin_permission`, `v5_admin_role_permission`, `v5_admin_principal_role`
- `v5_admin_audit_event`, `v5_admin_idempotency`

**V34 model center**

- `v5_admin_provider`, `v5_admin_model`, `v5_admin_model_capability`, `v5_admin_model_route`
- `v5_admin_prompt_version`, `v5_admin_output_schema`, `v5_admin_connect_test`

**V35 config / budget policy**

- `v5_admin_config_item`, `v5_admin_config_version`, `v5_admin_config_release`
- `v5_admin_budget_policy` (policy documents only — **not** token/money authority)

### Budget authority (unchanged V32)

Admin **does not** invent a second ledger. Token/reserve/settle/cost truth stays:

- `v5_budget_account`, reservation / invocation / cost tables from [`V32__v5_message_ditto.sql`](https://github.com/jiashuaidawang-web/tryditto-cn/blob/feature/v5-admin-01-control-plane/api/aiditto-app/src/main/resources/db/migration/V32__v5_message_ditto.sql)
- Code: [`BudgetLedger`](https://github.com/jiashuaidawang-web/tryditto-cn/blob/feature/v5-admin-01-control-plane/api/aiditto-app/src/main/java/cn/aiditto/ditto/BudgetLedger.java) (`reviseLimit`, `setBlocked`, list/read APIs)

`v5_admin_budget_policy` stores published policy JSON only. V36 adds nullable `v5_budget_account.policy_ref` when a **new** account is opened from a policy. It is not a second balance.

### V36 objects (append-only)

- `v5_admin_idempotency.status` in `IN_PROGRESS` / `COMPLETED` / `FAILED`
- `v5_admin_data_scope`, `v5_admin_data_scope_subject` (`GLOBAL_READ`, `SUBJECT_SET`, `NONE`)
- Permissions `users.scope.manage` (SUPER_ADMIN), `model.prompts.write` (SUPER_ADMIN, AI_CONFIG_ADMIN)
- Unique index: one `PUBLISHED` prompt row per `prompt_key`
- `v5_admin_provider_revision`, `v5_admin_model_revision`; `current_revision` on identity tables
- `v5_admin_route_task_lock`; route status adds `SUPERSEDED`
- `v5_ditto_turn` / `v5_ditto_session`: `execution_config_json`, `config_digest` (nullable; null is not re-resolved)

---

## Seed data (as shipped)

| Seed | Detail |
| --- | --- |
| Permissions + 5 operable roles | SUPER_ADMIN, AI_CONFIG_ADMIN, BUDGET_ADMIN, READ_ONLY, SECURITY_AUDITOR (+ catalog-only roles) |
| LongCat provider | `provider_id=longcat`, baseUrl `https://api.longcat.chat/openai/v1`, `credential_ref=DITTO_LONGCAT_API_KEY`, status `DRAFT`, enabled false |
| Model | `longcat-2.5` / `LongCat-2.5`, capabilities `PROVIDER_DECLARED` / `NOT_VERIFIED` / `NOT_IMPLEMENTED` — not `LIVE_VERIFIED` |
| Route | `ditto.chat` draft route limited to `DETERMINISTIC` / `OFFLINE_STUB` |
| Prompt / schema | `ditto.chat` / `ditto-chat-prompt-1`, schema `ditto-output-1` (digest placeholders; metadata) |
| Config keys | See runtime keys below (`current_version` null until publish) |

Bootstrap SUPER_ADMIN is **runtime** via `POST /api/v5/admin/auth/bootstrap` when enabled — not a Flyway password seed.

---

## Runtime config keys consumed

Safety and numeric knobs: `RuntimeConfigResolver`, wired into `DittoConversationFlow`.  
Task binding: `ExecutionConfigResolver` → `ResolvedExecutionConfig`, frozen on the new session/turn.

| Key | Type | Effect |
| --- | --- | --- |
| `ditto.message.max_turns` | INTEGER | Session `maxTurns` on open. Cacheable. Illegal published number falls back to `DittoProperties` |
| `ditto.message.max_tool_calls` | INTEGER | Tool-call cap. Cacheable |
| `ditto.message.new_sessions_allowed` | BOOLEAN | **Not cached.** Missing published value → `NEVER_CONFIGURED` (deny). Bad payload or digest → `AUTHORITY_CORRUPT` (deny). Invalidate after commit |
| `ditto.message.execution_mode_policy` | OBJECT | Hard-gate fields (`paidCallsEnabled=true`, `integrationMode=V5_PILOT`, …) rejected |

`ExecutionConfigResolver.resolveForNewTask("ditto.chat")` loads the single published route and checks referenced provider/model/prompt/schema/budget-policy versions. Other task types are not executable. Allowed modes are the intersection of the route, runtime safety, and `DittoProperties`. `LIVE` is removed. `OFFLINE_STUB` is used when the process asks for it and the route allows it; otherwise `DETERMINISTIC`. `configDigest` is sha256 of the canonical resolved fields.

`resolveFrozen` reads the turn's stored JSON. It does not re-resolve the current route. Null frozen JSON is not treated as "look up today's route".

Prompt overlay: published admin body may be consumed as overlay content. `PromptRegistry.SYSTEM`, the tool allowlist, and M1–M3 gates stay the floor. Draft prompt rows do not change `loadPublished`.

Unpublished numeric keys fall back to `DittoProperties`. The safety switch does **not** fall open. Drafts are **not** consumed until publish.

---

## Key `/api/v5/admin` endpoints (as-built)

Auth: Admin bearer only (`AdminBearerFilter`). User product tokens → 401/403 on `/me`.

| Method | Path | Notes |
| --- | --- | --- |
| POST | `/api/v5/admin/auth/bootstrap` | Env-gated SUPER_ADMIN seed |
| POST | `/api/v5/admin/auth/login` | Username/password → admin session token |
| POST | `/api/v5/admin/auth/logout` | Invalidate session |
| GET | `/api/v5/admin/me` | Username, roles, **permission codes** |
| GET/POST/PATCH | `/api/v5/admin/administrators` | IAM CRUD/disable |
| GET | `/api/v5/admin/roles` | Role catalog |
| GET | `/api/v5/admin/overview` | `productionRelease=NO-GO`, `semanticAccuracy=UNRESOLVED`, `publishesMatch=false` |
| GET | `/api/v5/admin/safety-gates` | Read-only gate board |
| GET | `/api/v5/admin/audit-events` | Audit trail (no secrets) |
| GET/POST/PATCH | `/api/v5/admin/providers` | Registry; secrets never echoed |
| POST | `/api/v5/admin/providers/{id}/connect-tests` | Offline / config validation. `providerTransportAttempts=0` means no live socket. Userinfo, disallowed port, query, fragment, and unbound credential host are rejected on create/patch |
| GET/POST/PATCH | `/api/v5/admin/models` | Registry; `LIVE_VERIFIED` without evidence rejected |
| GET/PUT | `/api/v5/admin/model-routes` | Task routing versions |
| GET | `/api/v5/admin/prompts`, `/prompts/{key}/versions` | Version list |
| GET | `/api/v5/admin/prompts/{promptKey}/versions/{version}` | Includes `bodyText` for `model.prompts.read` |
| POST | `/api/v5/admin/prompts/{promptKey}/drafts` | `model.prompts.write`. Draft does not affect runtime |
| POST | `/api/v5/admin/prompts/{promptKey}/versions/{version}/validate` | Allowed template variables only |
| POST | `/api/v5/admin/prompts/{promptKey}/versions/{version}/approve` | `DEV_CONFIG_PUBLISH` in local/ci/isolated. Not semantic acceptance |
| POST | `/api/v5/admin/prompts/{promptKey}/publish` | `expectedCurrent`, `draftVersion`, `changeReason`, Idempotency-Key |
| POST | `/api/v5/admin/prompts/{promptKey}/rollback` | New published version from a historical body |
| GET | `/api/v5/admin/output-schemas` | Read-only schemas |
| PUT | `/api/v5/admin/administrators/{id}/data-scope` | `users.scope.manage`. `GLOBAL_READ` / `SUBJECT_SET` / `NONE` |
| GET | `/api/v5/admin/budget-accounts`, `.../{budgetKey}` | V32 ledger projection |
| POST | `/api/v5/admin/budget-accounts/{budgetKey}/revise-limit` | CAS `expectedBudgetVersion` + reason; does not clear consumed |
| POST | `/api/v5/admin/budget-accounts/{budgetKey}/set-blocked` | Block flag |
| GET/POST | `/api/v5/admin/budget-policies`, `.../{id}/publish` | Policy JSON must include `limitTokens` (>0), `unit=TOKENS`, `scopeType` in `USER_PURPOSE` or `GLOBAL_TASK`. Unknown `draftVersion` cannot publish. `ensureAccountFromPolicy` opens new ledger accounts only |
| GET | `/api/v5/admin/model-invocations`, `/cost-ledger` | `price_status` honest; UNAVAILABLE ≠ 0 |
| GET | `/api/v5/admin/configs`, `.../effective` | Config catalog / effective |
| POST | `/api/v5/admin/configs/{key}/drafts`, `.../validate`, `.../publish` | CAS + Idempotency-Key |
| GET | `/api/v5/admin/releases` | Release history |
| POST | `/api/v5/admin/releases/{id}/rollback` | **New** release id (does not mutate old row) |
| GET | `/api/v5/admin/tasks/ditto/sessions`, `.../{id}`, `.../turns`, `/tool-audit` | No message bodies |
| GET | `/api/v5/admin/users`, `/users/{id}` | Masked; `fullMessages=OMITTED` |

### Explicit non-APIs / hard bans

Return 403/404 — no proxy product authority:

- `/api/v5/admin/users/{id}/consents/grant|revoke`
- `/api/v5/admin/users/{id}/knowledge/confirm`
- `/api/v5/admin/users/{id}/snapshots/consume`
- `/api/v5/admin/tasks/ditto/sessions/{id}/restore|retry`
- `/api/v5/admin/tasks/ditto/turns/{id}/mark-success|claim`
- `/api/v5/admin/tasks/ditto/budget/reset`
- `/api/v5/admin/sql`, `/api/v5/admin/http-proxy`
- `/api/v5/admin/tasks/workflows/**` → NOT_IMPLEMENTED

Legacy `/api/admin/*` remains week-ops; not Admin V1.

---

## Drift vs design (honest)

| Item | Drift |
| --- | --- |
| SPA base path | Vite app routes are `/overview`, `/login`, … (deploy path may mount under `/admin`); design docs often write `/admin/overview` |
| Separate IT class names in acceptance design (`AdminAuthIT`, …) | `AdminControlPlaneIT` plus `AdminControlPlaneFinalIT` |
| Prompt API in the design doc (GET metadata only) | Writes exist. Schema stays read-only. Semantic Accuracy stays UNRESOLVED |
| Flyway design stopped at V35 | V36 appended. V1–V35 files not rewritten |
| Demo-login-as-admin dedicated assert | Admin login is username/password only; demo SMS code path is not an Admin login API (covered by separate auth surfaces, not a named `AdminAuthIT` method) |

---

## Honesty

Do not document Admin APIs as enabling Production GO, Semantic Accuracy, or paid LongCat. Budget tables for money remain V32.
