# ADMIN-01-EXECUTION-REPORT

**Proposed status:** `ADMIN-01_EXECUTION_COMPLETE_PENDING_AUDIT`  
**CI:** `PENDING_PUSH` — this branch has **not** been pushed; no GitHub Actions run URL yet. Treat engineering evidence as **local / worktree** until push + green `v5-ci`.  
**Must not claim:** `ACCEPTED`, Production Release GO, Semantic Accuracy resolved, real LongCat spend, M4.

Independent audit fills acceptance. This report alone does **not** ACCEPT Admin V1.0.

---

## Identity

| Field | Value |
| --- | --- |
| Branch | `feature/v5-admin-01-control-plane` |
| Starting SHA (branch cut / pre-ADMIN-01 tip) | [`783c91928c0db6f2791f6b1681b90cc732d5c282`](https://github.com/jiashuaidawang-web/tryditto-cn/commit/783c91928c0db6f2791f6b1681b90cc732d5c282) |
| Engineering tip after ADMIN-01 commit | **TBD** (uncommitted at evidence-fill time; fill after commit) |
| Architecture | Locked `ditto-v5-architecture-v1.0` @ `98dea7abe36c993a94f17c40b77567fad0da7b5e` — **not moved** |
| Prior milestone | R10-M3 `ACCEPTED_WITH_RECORDED_LIMITATIONS` |
| ADR | [ADR-006](https://github.com/jiashuaidawang-web/tryditto-cn/blob/feature/v5-admin-01-control-plane/plans/v5/adr/ADR-006-independent-admin-and-product-route.md) |

---

## What was built

### Admin SPA (`admin/`)

Independent React + TypeScript + Vite + Ant Design control plane (not H5 `/ops`, not Match Lab).

- App shell + 12 L1 Chinese menus: [`admin/src/layout/menuConfig.tsx`](https://github.com/jiashuaidawang-web/tryditto-cn/blob/feature/v5-admin-01-control-plane/admin/src/layout/menuConfig.tsx)
- Routes / honest placeholders: [`admin/src/App.tsx`](https://github.com/jiashuaidawang-web/tryditto-cn/blob/feature/v5-admin-01-control-plane/admin/src/App.tsx)
- Playwright: [`admin/e2e/admin-control-plane.spec.ts`](https://github.com/jiashuaidawang-web/tryditto-cn/blob/feature/v5-admin-01-control-plane/admin/e2e/admin-control-plane.spec.ts)

### Backend `/api/v5/admin/*`

Package under [`api/aiditto-app/src/main/java/cn/aiditto/admin/`](https://github.com/jiashuaidawang-web/tryditto-cn/tree/feature/v5-admin-01-control-plane/api/aiditto-app/src/main/java/cn/aiditto/admin):

| Area | Controllers / services |
| --- | --- |
| Auth / session | `AdminAuthController`, `AdminBearerFilter`, `AdminSessionService` — admin principal ≠ user bearer |
| RBAC | Five operable roles + catalog-only roles; `AdminIamController` / `AdminAccess` |
| Overview / safety | `AdminOverviewController`, `AdminSafetyController` — NO-GO + UNRESOLVED |
| Model center | Providers, models, routes, prompts, schemas, offline connect-test |
| Budget | Accounts revise/block via **reused** `BudgetLedger`; policies; invocations; cost ledger read |
| Config | Draft / validate / publish / rollback + `RuntimeConfigResolver` |
| Tasks | Message Ditto session/turn/tool **read**; hard-ban restore/retry/claim/mark-success/budget-reset |
| Users | Masked list/detail; hard-ban consent/confirm/snapshot proxy |
| Audit / idempotency | `AdminAuditService`, `v5_admin_audit_event`, `v5_admin_idempotency` |

### Flyway V33–V35 (V1–V32 untouched)

| Version | File |
| --- | --- |
| V33 | [`V33__v5_admin_foundation.sql`](https://github.com/jiashuaidawang-web/tryditto-cn/blob/feature/v5-admin-01-control-plane/api/aiditto-app/src/main/resources/db/migration/V33__v5_admin_foundation.sql) |
| V34 | [`V34__v5_admin_model_center.sql`](https://github.com/jiashuaidawang-web/tryditto-cn/blob/feature/v5-admin-01-control-plane/api/aiditto-app/src/main/resources/db/migration/V34__v5_admin_model_center.sql) |
| V35 | [`V35__v5_admin_config_budget_policy.sql`](https://github.com/jiashuaidawang-web/tryditto-cn/blob/feature/v5-admin-01-control-plane/api/aiditto-app/src/main/resources/db/migration/V35__v5_admin_config_budget_policy.sql) |

Blank-migrate CI script extended to assert V33–V35 history + admin tables: [`ci/v5/flyway_blank_migrate_validate.sh`](https://github.com/jiashuaidawang-web/tryditto-cn/blob/feature/v5-admin-01-control-plane/ci/v5/flyway_blank_migrate_validate.sh).

### Runtime wiring

- [`RuntimeConfigResolver`](https://github.com/jiashuaidawang-web/tryditto-cn/blob/feature/v5-admin-01-control-plane/api/aiditto-app/src/main/java/cn/aiditto/admin/config/RuntimeConfigResolver.java) consumes published `ditto.message.*` keys.
- [`DittoConversationFlow`](https://github.com/jiashuaidawang-web/tryditto-cn/blob/feature/v5-admin-01-control-plane/api/aiditto-app/src/main/java/cn/aiditto/ditto/DittoConversationFlow.java) uses resolver for `maxTurns` / new-session gate (and related caps).
- Budget authority remains V32 `BudgetLedger` + `v5_budget_account` / invocations / cost ledger — Admin revise calls [`BudgetLedger.reviseLimit`](https://github.com/jiashuaidawang-web/tryditto-cn/blob/feature/v5-admin-01-control-plane/api/aiditto-app/src/main/java/cn/aiditto/ditto/BudgetLedger.java); **no second money ledger**.

---

## Tests added

| Layer | Artifact |
| --- | --- |
| IT | [`AdminControlPlaneIT`](https://github.com/jiashuaidawang-web/tryditto-cn/blob/feature/v5-admin-01-control-plane/api/aiditto-app/src/test/java/cn/aiditto/it/AdminControlPlaneIT.java) — counterexamples A–AG practical subset (11 methods) |
| Failsafe guard | [`ci/v5/reject_missing_it.py`](https://github.com/jiashuaidawang-web/tryditto-cn/blob/feature/v5-admin-01-control-plane/ci/v5/reject_missing_it.py) registers `AdminControlPlaneIT` methods |
| E2E | [`admin/e2e/admin-control-plane.spec.ts`](https://github.com/jiashuaidawang-web/tryditto-cn/blob/feature/v5-admin-01-control-plane/admin/e2e/admin-control-plane.spec.ts) |

**Local CI / Actions:** not run on this branch tip yet → `PENDING_PUSH`.

---

## CI jobs added

In [`.github/workflows/v5-ci.yml`](https://github.com/jiashuaidawang-web/tryditto-cn/blob/feature/v5-admin-01-control-plane/.github/workflows/v5-ci.yml):

| Job | Purpose |
| --- | --- |
| `admin-frontend-build` | `admin/` npm ci + build; artifact meta |
| `admin-browser-e2e` | Disposable PG → Flyway → app → Vite preview → Playwright |
| `postgres-flyway-it` | Failsafe list includes `AdminControlPlaneIT` |
| Summary gate | Requires `admin-frontend-build` + `admin-browser-e2e` success when CI runs |

**Run URLs:** none yet (`PENDING_PUSH`).

---

## Stop conditions honored

| Condition | Evidence |
| --- | --- |
| No M4 | No discovery/recall product work; Match/Qdrant still closed |
| No real LongCat / paid live | Connect-test asserts `providerTransportAttempts=0`, `liveSocketOpened=false`; paid kill switch stays closed; `LIVE_VERIFIED` rejected without evidence |
| No production profile / prod DB | Admin bootstrap + IT use `ci` / isolated patterns; Production Release remains NO-GO |
| Architecture locked | Tag / SHA unchanged; ADR-006 is incremental packaging decision only |
| No Match Lab as Admin | Separate SPA + `/api/v5/admin/*`; Match Lab remains research-only |
| No self-ACCEPT / Production GO | This report proposes `…_PENDING_AUDIT` only |

---

## Limitations / NOT_RUN

- Branch **not pushed**; CI green **not proven** (`PENDING_PUSH` → then `PENDING_CI` until green).
- No MFA / SSO for admin auth (password + lockout only).
- Connect-test offline / FakeTransport only.
- Semantic Accuracy **UNRESOLVED**; Product Effectiveness **NOT_RUN**; Production Release **NO-GO**.
- Real model path closed; LongCat live 联调 prerequisites (M3/Admin roadmap gate, ~10 items: metering, consent/export, stop gates, structured output, billing states, paid kill-switch approval, vendor invoice, LIVE_VERIFIED evidence, protocol capability verification, authorized spend) **remain open**.
- Several A–AG items covered by hard-ban routes / RBAC seed rather than dedicated one-assertion methods — see [ADMIN-01-ACCEPTANCE-RESULT.md](ADMIN-01-ACCEPTANCE-RESULT.md).

---

## Work packages vs design

Design sources: [`plans/v5/admin/`](https://github.com/jiashuaidawang-web/tryditto-cn/tree/feature/v5-admin-01-control-plane/plans/v5/admin).

| Package | Result |
| --- | --- |
| Independent Admin SPA + 12 L1 menus | Shipped with honest `IMPLEMENTED` / `READ_ONLY` / `DESIGN_ONLY` / `NOT_IMPLEMENTED` badges |
| `/api/v5/admin/*` foundation | Shipped (see contract doc) |
| V33–V35 | Shipped; V1–V32 not edited |
| RBAC five roles + audit | Shipped |
| Model / Budget / Config / Task / Safety | ADMIN-01 slice shipped; engine L1 menus stay placeholders |
| CI jobs | Workflows added; **execution PENDING_PUSH** |

---

## Proposed status (implementing agent)

```
status: ADMIN-01_EXECUTION_COMPLETE_PENDING_AUDIT
ci: PENDING_PUSH
production_release: NO-GO
semantic_accuracy: UNRESOLVED
self_accept: forbidden
```

After commit + push: replace tip TBD, attach Actions run URLs, keep status at most `ADMIN-01_EXECUTION_COMPLETE_PENDING_AUDIT` until independent audit.
