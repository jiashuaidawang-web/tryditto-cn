# ADMIN-MASTER-BLUEPRINT — Ditto Admin V1.0

**Product:** TryDitto CN / AI 关系智能引擎  
**Scope:** Admin V1.0 控制面设计（全量）+ ADMIN-01 可实施切片  
**Status:** DESIGN — not ACCEPTED; Production Release = **NO-GO**  
**Depends on:** R10-M3 `ACCEPTED_WITH_RECORDED_LIMITATIONS`; ADR-006  
**Does not:** enable production V5 matching, live paid calls, Semantic Accuracy, or self-ACCEPT

---

## 1. Purpose

Admin V1.0 is the **desktop control plane** for operators: model/budget/config/task observability, RBAC, safety-gate visibility, and audited policy changes. It is **not** the user product (H5), **not** Match Lab, and **not** a second matching engine.

Users stay on H5. Operators use an independent Admin SPA. Both talk to the same modular-monolith Java API.

---

## 2. Design vs ADMIN-01 implementation

| Layer | Delivers | Claimable status |
| --- | --- | --- |
| **Admin V1.0 Design** (this folder) | All 12 L1 menus, RBAC, DB/API contracts, roadmap, acceptance counterexamples | DESIGN complete when docs land; pages may be `DESIGN_ONLY` / `NOT_IMPLEMENTED` |
| **ADMIN-01 Implementation** | Independent `admin/` SPA + `/api/v5/admin/*`: auth/me, RBAC, data scope, overview, model registry, prompt draft/publish, budget revise, config publish, frozen execution config, task summaries, safety-gates read, audit. Prompt page `IMPLEMENTED`. Task center `READ_ONLY`. Flyway through V36 | At most `ADMIN-01_EXECUTION_COMPLETE_PENDING_FINAL_AUDIT` — **never** self-ACCEPT. FINAL CI not green yet |
| **ADMIN-02…04 / M11+** | 用户智能 / 关系智能 / 匹配决策 / 约会运营 / 学习智能 depth | Later; menus stay visible as `NOT_IMPLEMENTED` or `READ_ONLY` shells |

**Rule:** Unimplemented menus must render an honest badge (`NOT_IMPLEMENTED` / `DESIGN_ONLY` / `READ_ONLY`). Never fake green “live” data or ¥0 costs.

---

## 3. Product ADR summary (ADR-006)

Recorded owner decisions (see `plans/v5/adr/ADR-006-independent-admin-and-product-route.md`):

1. **Clients:** H5 user product + **independent Admin SPA** + unified Java backend.  
2. **Deferred:** WeChat mini-program / Taro / WeChat login. Account system unchanged.  
3. **Models:** Vendor-agnostic. **LongCat-2.5** is first 联调 candidate, not exclusive winner.  
4. **Sequence:** ADMIN-01 **after M3**, **before M4** / before controlled real-model product 联调.  
5. **Packaging:** New top-level `admin/` (React+TS+Vite+Ant Design). Incremental vs frozen same-Vite `/ops` research — **does not** move architecture tag or rewrite frozen research.  
6. **API:** New namespace `/api/v5/admin/*` (legacy `/api/admin/*` week-ops remains separate).  
7. **Identity:** Real admin identity **separate** from user JWT/session and from `ADMIN_PHONES` phone→`ROLE_ADMIN` alone (ADMIN-01 introduces admin principals + RBAC tables; phone allowlist may bootstrap SUPER_ADMIN only).

---

## 4. Tech stack

| Layer | Choice | Notes |
| --- | --- | --- |
| Admin FE | `admin/` — React + TypeScript + Vite + **Ant Design** | Independent package; not mounted inside `web/` H5 routes |
| User FE | Existing `web/` H5 | Unchanged by Admin V1.0 packaging |
| Backend | Same modular monolith `api/aiditto-domain` + `api/aiditto-app` | **No new microservice** |
| Admin API | `/api/v5/admin/*` | Bearer admin session; permission codes; audit |
| Legacy ops | `/api/admin/*` | WeekRunner ops + demo helpers — **not** Admin V1 product surface |
| Match Lab | `/api/match-lab/**` + `/match-lab` | `RESEARCH_ONLY`; fail-closed; not Admin |
| DB | PostgreSQL authority; Flyway **V33+** for admin tables | **Do not modify V1–V32** |
| Auth (ADMIN-01) | Opaque admin session token (pattern reuse from `SessionService`) + `v5_admin_*` tables | Not user JWT; demo login code ≠ admin auth |

Versions for Ant Design / React / Vite are listed in `ADMIN-UI-DESIGN.md` and locked **after** `npm` verify in ADMIN-01 impl.

---

## 5. Twelve L1 menus (overview)

Product owner lock — **exact** Chinese labels (do not rename/replace; no 13th L1):

| # | menuId | 中文 | English | ADMIN-01 depth |
| --- | --- | --- | --- | --- |
| 1 | `MENU_OPS_OVERVIEW` | 运营总览 | Ops Overview | Basic real metrics only (no fake growth/match success) |
| 2 | `MENU_USERS` | 用户管理 | User Management | Minimal desensitized list + consent status `READ_ONLY` |
| 3 | `MENU_USER_INTEL` | 用户智能管理 | User Intelligence | `NOT_IMPLEMENTED` (ADMIN-02+) |
| 4 | `MENU_RELATION_INTEL` | 关系智能管理 | Relation Intelligence | `NOT_IMPLEMENTED` (ADMIN-03 / M4+) |
| 5 | `MENU_MATCH_DECISION` | 匹配决策管理 | Match Decision | `NOT_IMPLEMENTED` (ADMIN-03 / M6+) |
| 6 | `MENU_DATE_OPS` | 约会运营管理 | Date Ops | `NOT_IMPLEMENTED` (M7+) |
| 7 | `MENU_LEARNING_INTEL` | 学习智能管理 | Learning Intelligence | `NOT_IMPLEMENTED` (ADMIN-04 / M9+) |
| 8 | `MENU_AI_MODEL` | AI 模型中心 | AI Model Center | Providers/models/capabilities/routes/prompts; schemas `READ_ONLY`; connect-test offline |
| 9 | `MENU_MODEL_BUDGET` | 模型预算中心 | Model Budget Center | Policies, accounts, reserves/invocations query |
| 10 | `MENU_AGENT_TASK` | Agent 与任务中心 | Agent & Task Center | Message Ditto task query `READ_ONLY` |
| 11 | `MENU_SYS_CONFIG` | 系统配置中心 | System Config Center | Dynamic config, safety switches, release history |
| 12 | `MENU_SECURITY_AUDIT` | 安全与审计中心 | Security & Audit Center | Admins/roles/permissions, audit log, safety + prod gates |

Full page map: `ADMIN-MENU-AND-PAGE-MAP.md`.

---

## 6. REUSE / ADAPT / NEW (summary)

Inventory detail: `plans/v5/execution/admin-01/ADMIN-01-REUSE-MAPPING.md`.

| Class | Assets |
| --- | --- |
| **REUSE** | `SecurityConfig` / Bearer pattern; `ProductIntegrationGate`; `ModelGateway` + `ModelTask`; `LlmGateway` / `LlmProperties`; `BudgetLedger` + V32 `v5_budget_*` / `v5_model_invocation` / `v5_cost_ledger`; `DittoConversationFlow` / session / tool audit; `PromptRegistry` / `DittoOutputContract`; `PurposeConsentService`; `KnowledgeAuthorityVerifier`; V5 CI + Playwright shapes; Flyway V1–V32 (**untouched**) |
| **ADAPT** | Role-gated ops API pattern from `/api/admin/*` → new `/api/v5/admin/*`; Match Lab env-banner UX ideas only; `ApiIT` admin phone bootstrap → admin principal seed; join V6 `llm_call_log` vs V32 ledger carefully (different semantics) |
| **NEW** | `admin/` SPA; `v5_admin_*` / provider / model / route / prompt / config / release / audit tables (V33+); Admin RBAC; Runtime Config Registry; Provider Registry with SSRF rules; FakeTransport/OfflineStub connect test; admin IT + `admin-frontend-build` + `admin-browser-e2e` CI jobs |
| **NOT product Admin** | Match Lab; `/api/demo/*`; demo login code as admin auth; editing frozen solvers; promoting `V5_PILOT` / production Match Lab |

---

## 7. Safety non-bypass rules

Admin **cannot**:

1. Proxy user **consent** grant/revoke.  
2. Proxy user **confirm** / proposal accept.  
3. **Consume** KnowledgeSnapshot for MATCH on behalf of a user.  
4. Read **full private message** bodies (tool audit + metadata only in ADMIN-01).  
5. Dual-claim turns, restore STOPPED sessions, reset logical-task budget via new `runId`, or rewrite `FAILED` → `SUCCESS`.  
6. Flip `LEGACY_ONLY` → production V5 match / enable live paid spend via ordinary config publish.  
7. Bypass `BudgetLedger` with a second ledger or fake `cost=¥0` when `price_status=UNAVAILABLE`.  
8. Forward arbitrary HTTP or run arbitrary SQL.  
9. Clear `consumed_tokens` / `unknown_tokens`.  
10. Self-ACCEPT Admin milestone or set Production Release = GO.

Hard gates remain process/env/code enforced (`ProductIntegrationGate`, paid kill switch, Match Lab admit). UI toggles that appear to flip them must either be absent or fail closed with audit.

---

## 8. Production stance

| Gate | Status |
| --- | --- |
| Production Release | **NO-GO** (unchanged) |
| Semantic Accuracy | **UNRESOLVED** |
| Product Effectiveness | **NOT_RUN** |
| `publishesMatch` / `usableAsTrainingData` | **false** |
| Paid live model | Kill-switch closed until separate approval + prerequisites |

Admin V1.0 design and ADMIN-01 execution **do not** change these gates.

---

## 9. Document index

| Doc | Topic |
| --- | --- |
| [ADMIN-MENU-AND-PAGE-MAP.md](ADMIN-MENU-AND-PAGE-MAP.md) | 12 menus × L2 pages |
| [ADMIN-UI-DESIGN.md](ADMIN-UI-DESIGN.md) | Desktop layout / badges |
| [ADMIN-RBAC.md](ADMIN-RBAC.md) | Roles & permission codes |
| [ADMIN-MODEL-CENTER.md](ADMIN-MODEL-CENTER.md) | Providers / models / routes / prompts |
| [ADMIN-BUDGET-CENTER.md](ADMIN-BUDGET-CENTER.md) | Ledger reuse |
| [ADMIN-CONFIG-CENTER.md](ADMIN-CONFIG-CENTER.md) | Runtime config registry |
| [ADMIN-TASK-CENTER.md](ADMIN-TASK-CENTER.md) | Sessions / turns / workflows |
| [ADMIN-DATABASE-DESIGN.md](ADMIN-DATABASE-DESIGN.md) | V33+ tables |
| [ADMIN-API-CONTRACTS.md](ADMIN-API-CONTRACTS.md) | `/api/v5/admin/*` |
| [ADMIN-ENGINEERING-ROADMAP.md](ADMIN-ENGINEERING-ROADMAP.md) | ADMIN-01…04 ↔ M11–M13 |
| [ADMIN-ACCEPTANCE.md](ADMIN-ACCEPTANCE.md) | Exit criteria + A–AG |
| [../adr/ADR-006-independent-admin-and-product-route.md](../adr/ADR-006-independent-admin-and-product-route.md) | Product route ADR |
| [../execution/admin-01/](../execution/admin-01/) | Execution skeleton |

---

## 10. Out of scope for ADMIN-01 code

- M4 discovery / Qdrant product path  
- Live LongCat spend / invoice reconciliation  
- Full user private-message browser  
- Evaluation suite UI (M11)  
- WeChat mini-program  
- Microservice split  
- Editing `WeekRunner` / `Scorer` / `MatchingSolver` / `Blossom`  
- Rewriting frozen `research/` docs or moving architecture tag
