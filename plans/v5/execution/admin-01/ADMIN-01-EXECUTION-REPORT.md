# ADMIN-01-EXECUTION-REPORT

**Proposed status:** `ADMIN-01_EXECUTION_COMPLETE_PENDING_FINAL_AUDIT`  
**CI:** success run `47076896614` @ testedCommit `7b9842895c3341df3b8d8d1ea55eb24773fad562` — https://github.com/jiashuaidawang-web/tryditto-cn/actions/runs/47076896614 (all 9 jobs green).  
**Prior CI (not this delta):** run `47055267355` success @ `8c32ca1b555efd92e9e900d21ae73f4069660b78` — https://github.com/jiashuaidawang-web/tryditto-cn/actions/runs/47055267355  
**Must not claim:** `ACCEPTED`, Production Release GO, Semantic Accuracy resolved, real LongCat spend, M4.

Independent audit fills acceptance. This report does **not** ACCEPT Admin V1.0.

Resolution: [ADMIN-01-FINAL-AUDIT-RESOLUTION.md](ADMIN-01-FINAL-AUDIT-RESOLUTION.md).

---

## Identity

| Field | Value |
| --- | --- |
| Branch | `feature/v5-admin-01-control-plane` |
| Engineering mainline | `783c91928c0db6f2791f6b1681b90cc732d5c282` — **not merged** this round |
| Prior tested software | `8c32ca1b555efd92e9e900d21ae73f4069660b78` |
| Worktree tip at start of FINAL | `ae7bced5e4662967ba960ebf8034a29d99748579` |
| FINAL testedCommit | `7b9842895c3341df3b8d8d1ea55eb24773fad562` |
| Architecture | Locked `ditto-v5-architecture-v1.0` @ `98dea7abe36c993a94f17c40b77567fad0da7b5e` — **not moved** |
| Prior milestone | R10-M3 `ACCEPTED_WITH_RECORDED_LIMITATIONS` |
| ADR | [ADR-006](../../adr/ADR-006-independent-admin-and-product-route.md) |

---

## What was built

### Admin SPA (`admin/`)

Independent React + TypeScript + Vite + Ant Design control plane (not H5 `/ops`, not Match Lab).

- 12 L1 menus kept in `admin/src/layout/menuConfig.tsx`
- Prompt page is **IMPLEMENTED** and can draft/publish. Output Schema stays **READ_ONLY**. Task center stays **READ_ONLY**
- Playwright: `admin/e2e/admin-control-plane.spec.ts` (not re-run for this delta)

### Backend `/api/v5/admin/*`

Foundation from the prior tip, plus this FINAL delta:

| Area | What FINAL changed |
| --- | --- |
| Auth | `AdminLoginFailureService` `REQUIRES_NEW` lockout. Disabled session cannot keep writing |
| RBAC / scope | `GLOBAL_READ` / `SUBJECT_SET` / `NONE`. `users.read` is not global data access |
| Idempotency | Claim `IN_PROGRESS`, then `COMPLETED` or `FAILED` |
| Config | Safety switch fail-closed (`NEVER_CONFIGURED` vs `AUTHORITY_CORRUPT`). Cache invalidation `afterCommit` |
| Execution | `ResolvedExecutionConfig` + `ExecutionConfigResolver`. Freeze on session/turn. `OFFLINE_STUB` consumes it. `LIVE` banned. `PromptRegistry` floor kept |
| Model center | Provider/model revision tables. Published route versions immutable. Unknown version and `NOT_IMPLEMENTED` protocol rejected |
| Prompts | Draft, validate, approve, publish, rollback, runtime overlay |
| Budget | Policy schema check. `ensureAccountFromPolicy` for new accounts. No UNKNOWN clear. No second ledger |
| Providers | URI userinfo/port/query/fragment rejected. Credential ref bound to host. Connect-test described as offline |
| Tasks / users | Still read-only. Hard bans unchanged. Message bodies omitted |

### Flyway

| Version | File | This round |
| --- | --- | --- |
| V1–V32 | unchanged | Not edited |
| V33–V35 | admin foundation / model center / config policy | Files not rewritten |
| V36 | `V36__v5_admin_control_plane_hardening.sql` | **Appended** |

`ci/v5/flyway_blank_migrate_validate.sh` expects V33–V36 and the new admin tables. `scripts/m2-backup-restore-proof.sh` expected head defaults to 36. Those script changes are not CI-proven.

### Runtime wiring

- `RuntimeConfigResolver` safety key is read from the database on each call.
- `ExecutionConfigResolver` resolves `ditto.chat` for a new task and `resolveFrozen` for a historical turn.
- `DittoConversationFlow` stores the frozen config. Failed-turn reclaim does not call `resolveForNewTask` again.
- Budget authority remains V32 `BudgetLedger`.

---

## Tests added

| Layer | Artifact |
| --- | --- |
| IT | `AdminControlPlaneIT` — original practical subset, including `usersReadDoesNotImplyGlobalDataScope` |
| FINAL IT | `AdminControlPlaneFinalIT` — 25 methods, including `adminToM3OfflineStubClosedLoop` |
| Failsafe guard | `ci/v5/reject_missing_it.py` lists both classes |
| Workflow | `.github/workflows/v5-ci.yml` failsafe `-Dit.test` includes `AdminControlPlaneFinalIT` |
| E2E | `admin/e2e/admin-control-plane.spec.ts` |

**Actions for this delta:** success run `47076896614` (9/9 jobs).

Mapping: [ADMIN-01-ACCEPTANCE-RESULT.md](ADMIN-01-ACCEPTANCE-RESULT.md).

---

## CI jobs

Jobs already on the branch: `admin-frontend-build`, `admin-browser-e2e`, `postgres-flyway-it` (now listing `AdminControlPlaneFinalIT`).

**This delta:** https://github.com/jiashuaidawang-web/tryditto-cn/actions/runs/47076896614 — runId `47076896614`, testedCommit `7b98428`.

---

## Stop conditions honored

| Condition | Evidence |
| --- | --- |
| No M4 / LIVE-01 / ADMIN-02 | Not started |
| No real LongCat / paid live | Connect-test transport attempts stay 0; `LIVE` not an execution mode; `LIVE_VERIFIED` rejected |
| No production profile / prod DB | Production Release remains NO-GO |
| Architecture locked | Tag / SHA unchanged |
| No Match Lab as Admin | Separate SPA + `/api/v5/admin/*` |
| No self-ACCEPT / Production GO | Status is pending final audit only |
| Engineering mainline | `783c919` not merged |

---

## Limitations / NOT_RUN

- testedCommit `7b98428` CI green on run `47076896614`. Docs tip may advance after this evidence update.
- No MFA / SSO.
- Connect-test is offline / config validation.
- Semantic Accuracy **UNRESOLVED**; Product Effectiveness **NOT_RUN**; Production Release **NO-GO**.
- Real model, embedding, training, pilot, production migration, and match publish stay 0.
- LongCat live 联调 prerequisites remain open.
- Design counterexamples C, K, X, Y, Z, AC are PARTIAL. FINAL AA and AD are PARTIAL.
- M1/M2/M3 regression on this delta is NOT_RUN until CI.

---

## Work packages vs design

| Package | Result |
| --- | --- |
| 12 L1 menus | Kept. Prompt writes `IMPLEMENTED`. Task center `READ_ONLY` |
| `/api/v5/admin/*` | Prior slice plus P0/P1 above |
| V33–V35 | Unchanged files |
| V36 | Appended |
| RBAC + data scope + audit | Shipped in tree; CI not green |
| CI jobs | Present; **this delta green** on `47076896614` |

---

## Proposed status (implementing agent)

```
status: ADMIN-01_EXECUTION_COMPLETE_PENDING_FINAL_AUDIT
ci: success
runId: 47076896614
testedCommit: 7b9842895c3341df3b8d8d1ea55eb24773fad562
production_release: NO-GO
semantic_accuracy: UNRESOLVED
product_effectiveness: NOT_RUN
self_accept: forbidden
```

After commit + push: fill FINAL SHA, runId, and testedCommit. Do not move the status to ACCEPTED from this report.
