# ADMIN-01-REUSE-MAPPING

Post-implementation inventory on `feature/v5-admin-01-control-plane` (starting tip [`783c919`](https://github.com/jiashuaidawang-web/tryditto-cn/commit/783c91928c0db6f2791f6b1681b90cc732d5c282); ADMIN-01 tip **TBD** after commit).  
Do not silently reclassify Match Lab as product Admin.

---

## Verdicts (after ADMIN-01 build)

| Question | Reality |
| --- | --- |
| `/api/admin/*` production-grade Admin V1? | **No.** Still legacy week-ops + demo helpers. Pattern only. |
| `/api/v5/admin/*` Admin V1 foundation? | **Yes (ADMIN-01 slice)** — pending audit / CI green. |
| Match Lab = Admin? | **No.** `RESEARCH_ONLY`. |
| Admin auth | Separate admin principal + RBAC sessions. `ADMIN_PHONES` / user bearer **not** Admin V1 IAM. |
| Admin SPA | **Exists** at top-level [`admin/`](https://github.com/jiashuaidawang-web/tryditto-cn/tree/feature/v5-admin-01-control-plane/admin) |
| Latest Flyway | **V35** (Admin). V1–V32 untouched. Budget money authority still **V32**. |

---

## REUSE (as used)

| Asset | Path | How ADMIN-01 used it |
| --- | --- | --- |
| Security filter chain | [`SecurityConfig.java`](https://github.com/jiashuaidawang-web/tryditto-cn/blob/feature/v5-admin-01-control-plane/api/aiditto-app/src/main/java/cn/aiditto/infra/config/SecurityConfig.java) | Matchers for `/api/v5/admin/**` |
| Bearer filter pattern | [`BearerTokenFilter.java`](https://github.com/jiashuaidawang-web/tryditto-cn/blob/feature/v5-admin-01-control-plane/api/aiditto-app/src/main/java/cn/aiditto/auth/BearerTokenFilter.java) | Skips admin paths; parallel [`AdminBearerFilter`](https://github.com/jiashuaidawang-web/tryditto-cn/blob/feature/v5-admin-01-control-plane/api/aiditto-app/src/main/java/cn/aiditto/admin/auth/AdminBearerFilter.java) |
| ProductIntegrationGate / Settings | domain + app integration | Overview / safety-gates read |
| ModelGateway + kill switch | `gateway/*` | Paid calls remain fail-closed; Admin cannot flip via ordinary publish |
| PromptRegistry / DittoOutputContract | `ditto` / domain | Mirrored as Admin prompt/schema metadata |
| **BudgetLedger + V32 tables** | [`BudgetLedger.java`](https://github.com/jiashuaidawang-web/tryditto-cn/blob/feature/v5-admin-01-control-plane/api/aiditto-app/src/main/java/cn/aiditto/ditto/BudgetLedger.java) | **Only** ledger; `reviseLimit` / `setBlocked` added for Admin |
| DittoConversationFlow | [`DittoConversationFlow.java`](https://github.com/jiashuaidawang-web/tryditto-cn/blob/feature/v5-admin-01-control-plane/api/aiditto-app/src/main/java/cn/aiditto/ditto/DittoConversationFlow.java) | Consumes [`RuntimeConfigResolver`](https://github.com/jiashuaidawang-web/tryditto-cn/blob/feature/v5-admin-01-control-plane/api/aiditto-app/src/main/java/cn/aiditto/admin/config/RuntimeConfigResolver.java) |
| PurposeConsent / KnowledgeAuthority | consent / knowledge | Unchanged; Admin hard-bans proxy grant/confirm/consume |
| ApiIT scaffolding | `it/ApiIT.java` | Base for `AdminControlPlaneIT` |
| Playwright / V5 CI shapes | `web/e2e/*`, `v5-ci.yml` | Mirrored as `admin-frontend-build`, `admin-browser-e2e` |
| Flyway V1–V32 | `db/migration/*` | **Not edited** |

---

## ADAPT (done)

| Asset | Adaptation shipped |
| --- | --- |
| Legacy `/api/admin/*` | Left legacy; product Admin is `/api/v5/admin/*` |
| `ADMIN_PHONES` / H5 `isAdmin` | Not Admin SPA IAM; optional bootstrap only conceptually — ADMIN-01 uses `auth/bootstrap` + principals |
| `DittoProperties` maxTurns/maxToolCalls | Effective values from Runtime Resolver after publish |
| CI | `AdminControlPlaneIT` on failsafe list; admin FE + browser jobs; flyway asserts V33–V35 |

---

## NEW (shipped in ADMIN-01)

| Asset | Notes |
| --- | --- |
| `admin/` SPA | React+TS+Vite+Ant Design + Playwright |
| `cn.aiditto.admin.*` | Controllers/services/RBAC/audit/idempotency |
| Tables V33–V35 | IAM, model center, config releases, budget **policy** |
| Offline connect-test | Default live network off |
| Evidence docs | This folder |

---

## NOT REUSE (still explicit)

- Match Lab engines/API/UI as Admin V1  
- `/api/demo/*` + DemoPanel as Admin auth  
- Demo login code as admin auth  
- Editing `WeekRunner` / `Scorer` / `MatchingSolver` / `Blossom`  
- Promoting `V5_PILOT` / production Match Lab  
- Second cost ledger  
- Claiming Production GO or Semantic Accuracy from Admin UI
