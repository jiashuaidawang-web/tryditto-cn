# ADMIN-01-REUSE-MAPPING

Post-implementation inventory on `feature/v5-admin-01-control-plane`.

Engineering mainline `783c919` is **not** merged. Prior tested software `8c32ca1`. Worktree start `ae7bced`. FINAL SHA **TBD** after commit. CI for this delta `PENDING_PUSH` (runId `TBD`, testedCommit `TBD`).

Do not silently reclassify Match Lab as product Admin.

---

## Verdicts (after ADMIN-01 build)

| Question | Reality |
| --- | --- |
| `/api/admin/*` production-grade Admin V1? | **No.** Still legacy week-ops + demo helpers. Pattern only. |
| `/api/v5/admin/*` Admin V1 foundation? | **Yes (ADMIN-01 slice + FINAL P0/P1 in tree)** — status `ADMIN-01_EXECUTION_COMPLETE_PENDING_FINAL_AUDIT`. Not ACCEPTED. This delta's CI is not green. |
| Match Lab = Admin? | **No.** `RESEARCH_ONLY`. |
| Admin auth | Separate admin principal + RBAC sessions. `ADMIN_PHONES` / user bearer **not** Admin V1 IAM. |
| Admin SPA | **Exists** at top-level [`admin/`](https://github.com/jiashuaidawang-web/tryditto-cn/tree/feature/v5-admin-01-control-plane/admin) |
| Latest Flyway | **V36** appended. V1–V35 files not rewritten. Budget money authority still **V32**. |

---

## REUSE (as used)

| Asset | Path | How ADMIN-01 used it |
| --- | --- | --- |
| Security filter chain | [`SecurityConfig.java`](https://github.com/jiashuaidawang-web/tryditto-cn/blob/feature/v5-admin-01-control-plane/api/aiditto-app/src/main/java/cn/aiditto/infra/config/SecurityConfig.java) | Matchers for `/api/v5/admin/**` |
| Bearer filter pattern | [`BearerTokenFilter.java`](https://github.com/jiashuaidawang-web/tryditto-cn/blob/feature/v5-admin-01-control-plane/api/aiditto-app/src/main/java/cn/aiditto/auth/BearerTokenFilter.java) | Skips admin paths; parallel [`AdminBearerFilter`](https://github.com/jiashuaidawang-web/tryditto-cn/blob/feature/v5-admin-01-control-plane/api/aiditto-app/src/main/java/cn/aiditto/admin/auth/AdminBearerFilter.java) |
| ProductIntegrationGate / Settings | domain + app integration | Overview / safety-gates read |
| ModelGateway + kill switch | `gateway/*` | Paid calls remain fail-closed; Admin cannot flip via ordinary publish |
| PromptRegistry / DittoOutputContract | `ditto` / domain | Prompt overlay may publish; `PromptRegistry` and the tool allowlist stay the floor. Schema stays a read-only mirror |
| **BudgetLedger + V32 tables** | [`BudgetLedger.java`](https://github.com/jiashuaidawang-web/tryditto-cn/blob/feature/v5-admin-01-control-plane/api/aiditto-app/src/main/java/cn/aiditto/ditto/BudgetLedger.java) | **Only** ledger; `reviseLimit` / `setBlocked` added for Admin |
| DittoConversationFlow | `DittoConversationFlow.java` | Consumes `RuntimeConfigResolver` (safety fail-closed) and freezes `ResolvedExecutionConfig` on the turn |
| PurposeConsent / KnowledgeAuthority | consent / knowledge | Unchanged; Admin hard-bans proxy grant/confirm/consume |
| ApiIT scaffolding | `it/ApiIT.java` | Base for `AdminControlPlaneIT` and `AdminControlPlaneFinalIT` |
| Playwright / V5 CI shapes | `web/e2e/*`, `v5-ci.yml` | Mirrored as `admin-frontend-build`, `admin-browser-e2e` |
| Flyway V1–V35 | `db/migration/V1`–`V35` | **Not rewritten.** V36 is a new file |

---

## ADAPT (done)

| Asset | Adaptation shipped |
| --- | --- |
| Legacy `/api/admin/*` | Left legacy; product Admin is `/api/v5/admin/*` |
| `ADMIN_PHONES` / H5 `isAdmin` | Not Admin SPA IAM; optional bootstrap only conceptually — ADMIN-01 uses `auth/bootstrap` + principals |
| `DittoProperties` maxTurns/maxToolCalls | Effective numeric values from Runtime Resolver after publish. Safety switch does not default open |
| CI | Both Admin IT classes on the failsafe list; admin FE + browser jobs; flyway script expects V33–V36. **This delta not run** |

---

## NEW (shipped in ADMIN-01)

| Asset | Notes |
| --- | --- |
| `admin/` SPA | React+TS+Vite+Ant Design + Playwright |
| `cn.aiditto.admin.*` | Controllers/services/RBAC/audit/idempotency, plus `AdminLoginFailureService`, `AdminDataScopeStore`, `ExecutionConfigResolver`, `ResolvedExecutionConfig` |
| Tables V33–V36 | IAM, model center, config releases, budget **policy**, data scope, provider/model revisions |
| Prompt writes | Draft/validate/approve/publish/rollback. Page `IMPLEMENTED`. Schema `READ_ONLY` |
| Offline connect-test | Default live network off. Response is config validation, not a live test |
| Evidence docs | This folder, including `ADMIN-01-FINAL-AUDIT-RESOLUTION.md` |

---

## NOT REUSE (still explicit)

- Match Lab engines/API/UI as Admin V1  
- `/api/demo/*` + DemoPanel as Admin auth  
- Demo login code as admin auth  
- Editing `WeekRunner` / `Scorer` / `MatchingSolver` / `Blossom`  
- Promoting `V5_PILOT` / production Match Lab  
- Second cost ledger  
- Claiming Production GO or Semantic Accuracy from Admin UI
