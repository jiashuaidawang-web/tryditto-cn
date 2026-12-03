# ADMIN-BUDGET-CENTER

**One ledger only.** Reuse M3 `BudgetLedger` and V32 tables. Admin never invents a parallel money book.

---

## 1. Reused tables (V32 — do not modify)

| Table | Role |
| --- | --- |
| `v5_budget_account` | Parent account balances |
| `v5_logical_task_budget` | Logical task key cumulative usage |
| `v5_budget_reservation` | Per-attempt reservation/settlement |
| `v5_model_invocation` | Dispatch evidence (incl. `synthetic`) |
| `v5_cost_ledger` | Cost rows with `price_status` |

Writer of record: `cn.aiditto.ditto.BudgetLedger`.

---

## 2. Admin-owned policy table (V33+)

`v5_admin_budget_policy` describes **intended** limits / purpose / task bindings. Applying a policy creates a new `budget_version` on `v5_budget_account` via BudgetLedger revise API — same path DEV_TEST used, but with admin actor + reason (not a second ledger).

---

## 3. Concepts

| Concept | Rule |
| --- | --- |
| **Account** | `budget_key` (e.g. `user:{id}:purpose:ONBOARDING_EXTEND:task:ditto.chat`) |
| **Logical task** | Hash of task type, subject, purpose, input digest, prompt version, routing version — **not** reset by new `runId` |
| **Reserve** | Pre-call hold; failures still book against logical task |
| **Invocation** | Dispatch record; synthetic flagged |
| **Cost** | `price_status ∈ {UNAVAILABLE, KNOWN, UNKNOWN_CHARGE}` |

---

## 4. Cost honesty

| Forbidden | Required |
| --- | --- |
| Display `¥0` / `0` when `UNAVAILABLE` | Show `UNAVAILABLE` |
| Write `cost_micros=0` as free known price | Keep `cost_micros` NULL when unavailable |
| Treat synthetic M3 rows as vendor invoice | Badge `SYNTHETIC` / `SYNTHETIC_USAGE` |

R09-05 / M3: passing synthetic ledger tests ≠ production price acceptance.

---

## 5. Admin revise limit

`POST /api/v5/admin/budget-accounts/{budgetKey}/revise-limit`

| Input | Rule |
| --- | --- |
| `expectedBudgetVersion` | CAS; mismatch → 409 |
| `newLimitTokens` | ≥ 0 |
| `reason` | Required, durable on account `revision_reason` |
| `Idempotency-Key` | Required |

Effects:

- Increments `budget_version`.  
- Updates `limit_tokens`.  
- **Cannot** clear or decrease `consumed_tokens` / `unknown_tokens` / open `reserved_tokens` by revise.  
- If `newLimitTokens < consumed+reserved+unknown`, account may set `blocked` / refuse **new** reserves (existing DISPATCHED settlements follow BudgetLedger rules).

---

## 6. Policies

Policy document fields (design):

- `policyId`, `version`, `purpose`, `taskType`, `defaultLimitTokens`, `currency`, `status`  
- Publish binds to account creation template for new subjects  
- Existing accounts change only via revise-limit (audited)

---

## 7. UI pages

See `ADMIN-MENU-AND-PAGE-MAP.md` `MENU_MODEL_BUDGET`（模型预算中心）. All money/token numbers labeled with units (`tokens`, `price_status`).

---

## 8. Non-goals (ADMIN-01)

- Vendor invoice import  
- Multi-currency FX  
- Automatic top-up  
- Resetting logical task by new `runId`  
- Enabling paid live via budget UI
