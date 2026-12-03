# ADMIN-API-CONTRACTS

**Base path:** `/api/v5/admin/*`  
**Auth:** Admin bearer session (separate from user H5 session).  
**Forbidden globally:** arbitrary SQL, arbitrary HTTP forward, prompt/secret exfiltration, hard-ban actions.

Legacy `/api/admin/*` (week-ops) remains outside this contract.

---

## Conventions

| Topic | Rule |
| --- | --- |
| Auth | Missing/invalid → `401`; authenticated without permission → `403` |
| Idempotency | Required on all mutating POST/PATCH that create/publish/revise; header `Idempotency-Key` |
| CAS | `expectedVersion` / `expectedBudgetVersion` where noted |
| Audit | Successful and failed hard-ban attempts write audit when actor known |
| Pagination | Cursor `?cursor=&limit=` (default limit 50, max 100) |
| Errors | `{ "code", "message", "requestId" }` |
| 501 | Unimplemented future resources may return `501 NOT_IMPLEMENTED` with honest body |

---

## 1. Auth

| Method | Path | Perm | Notes |
| --- | --- | --- | --- |
| POST | `/api/v5/admin/auth/login` | public | Admin principal login; not demo user code |
| POST | `/api/v5/admin/auth/logout` | `auth.me` | Invalidate admin session |

---

## 2. Me

| Method | Path | Perm | Notes |
| --- | --- | --- | --- |
| GET | `/api/v5/admin/me` | `auth.me` | adminId, roles, permissionCodes, env, integrationMode, NO-GO flags |

Client must not trust locally stored role lists over `/me`.

---

## 3. Administrators & roles

| Method | Path | Perm | Idempotency | Notes |
| --- | --- | --- | --- | --- |
| GET | `/api/v5/admin/administrators` | `iam.admins.read` | — | List |
| POST | `/api/v5/admin/administrators` | `iam.admins.write` | Yes | Create/disable lifecycle |
| PATCH | `/api/v5/admin/administrators/{adminId}` | `iam.admins.write` | Yes | Status/roles assign |
| GET | `/api/v5/admin/roles` | `iam.roles.read` | — | Role catalog + permissions |

---

## 4. Overview

| Method | Path | Perm | Notes |
| --- | --- | --- | --- |
| GET | `/api/v5/admin/overview` | `overview.read` | Aggregate counters + gate strip fields |

---

## 5. Users (ADMIN-02; may 501 in ADMIN-01)

| Method | Path | Perm | Notes |
| --- | --- | --- | --- |
| GET | `/api/v5/admin/users` | `users.read` | Masked list |
| GET | `/api/v5/admin/users/{userId}` | `users.read` | No consent proxy; no full messages |

---

## 6. Providers

| Method | Path | Perm | Idempotency / CAS | Notes |
| --- | --- | --- | --- | --- |
| GET | `/api/v5/admin/providers` | `model.providers.read` | — | List |
| POST | `/api/v5/admin/providers` | `model.providers.write` | Idempotency | SSRF validate baseUrl |
| PATCH | `/api/v5/admin/providers/{providerId}` | `model.providers.write` | Idempotency | No raw secret |
| POST | `/api/v5/admin/providers/{providerId}/connect-tests` | `model.providers.write` | Idempotency | FakeTransport/OfflineStub only in ADMIN-01 |

Seed LongCat: baseUrl `https://api.longcat.chat/openai/v1`, credentialRef `DITTO_LONGCAT_API_KEY`.

---

## 7. Models

| Method | Path | Perm | Notes |
| --- | --- | --- | --- |
| GET | `/api/v5/admin/models` | `model.models.read` | Capability matrix included |
| POST | `/api/v5/admin/models` | `model.models.write` | Protocol enum enforced |
| PATCH | `/api/v5/admin/models/{modelId}` | `model.models.write` | Cannot self-set LIVE_VERIFIED without evidence |

---

## 8. Model routes

| Method | Path | Perm | Notes |
| --- | --- | --- | --- |
| GET | `/api/v5/admin/model-routes` | `model.routes.read` | Includes `ditto.chat` |
| PUT | `/api/v5/admin/model-routes/{routeKey}` | `model.routes.write` | Versioned; idempotent put with expectedVersion |

---

## 9. Prompts

As-built ADMIN-01: prompt writes are **IMPLEMENTED**. Output schema stays read-only. A published body is an overlay. `PromptRegistry` and the tool allowlist stay the floor. Publish is not Semantic Accuracy acceptance.

| Method | Path | Perm | Notes |
| --- | --- | --- | --- |
| GET | `/api/v5/admin/prompts` | `model.prompts.read` | Version list |
| GET | `/api/v5/admin/prompts/{promptKey}/versions` | `model.prompts.read` | Version list |
| GET | `/api/v5/admin/prompts/{promptKey}/versions/{version}` | `model.prompts.read` | Includes body for an authorized reader |
| POST | `/api/v5/admin/prompts/{promptKey}/drafts` | `model.prompts.write` | Draft does not change runtime |
| POST | `/api/v5/admin/prompts/{promptKey}/versions/{version}/validate` | `model.prompts.write` | Allowed template variables only |
| POST | `/api/v5/admin/prompts/{promptKey}/versions/{version}/approve` | `model.prompts.write` | local/ci/isolated may use `DEV_CONFIG_PUBLISH` |
| POST | `/api/v5/admin/prompts/{promptKey}/publish` | `model.prompts.write` | CAS + Idempotency-Key. Supersede previous PUBLISHED |
| POST | `/api/v5/admin/prompts/{promptKey}/rollback` | `model.prompts.write` | New published version from historical body |

---

## 10. Output schemas

| Method | Path | Perm | Notes |
| --- | --- | --- | --- |
| GET | `/api/v5/admin/output-schemas` | `model.schemas.read` | Read-only `DittoOutputContract` mirror |
| GET | `/api/v5/admin/output-schemas/{schemaId}` | `model.schemas.read` | |

---

## 11. Budget policies

| Method | Path | Perm | Notes |
| --- | --- | --- | --- |
| GET | `/api/v5/admin/budget-policies` | `budget.policies.read` | |
| POST | `/api/v5/admin/budget-policies` | `budget.policies.write` | Idempotency |
| POST | `/api/v5/admin/budget-policies/{policyId}/publish` | `budget.policies.write` | CAS + idempotency |

---

## 12. Budget accounts

| Method | Path | Perm | Notes |
| --- | --- | --- | --- |
| GET | `/api/v5/admin/budget-accounts` | `budget.accounts.read` | From `v5_budget_account` |
| GET | `/api/v5/admin/budget-accounts/{budgetKey}` | `budget.accounts.read` | |
| POST | `/api/v5/admin/budget-accounts/{budgetKey}/revise-limit` | `budget.accounts.revise_limit` | `expectedBudgetVersion`, `reason`, Idempotency-Key; cannot clear consumed/unknown |

---

## 13. Model invocations & cost ledger

| Method | Path | Perm | Notes |
| --- | --- | --- | --- |
| GET | `/api/v5/admin/model-invocations` | `budget.invocations.read` | Filter `synthetic` |
| GET | `/api/v5/admin/cost-ledger` | `budget.cost.read` | Expose `price_status`; never coerce UNAVAILABLE→0 |

Optional: `GET .../budget-reservations` under same perm family.

---

## 14. Tasks

| Method | Path | Perm | Notes |
| --- | --- | --- | --- |
| GET | `/api/v5/admin/tasks/ditto/sessions` | `tasks.ditto.read` | No content fields |
| GET | `/api/v5/admin/tasks/ditto/sessions/{sessionId}` | `tasks.ditto.read` | Summary |
| GET | `/api/v5/admin/tasks/ditto/sessions/{sessionId}/turns` | `tasks.ditto.read` | |
| GET | `/api/v5/admin/tasks/ditto/tool-audit` | `tasks.ditto.read` | |
| * | `/api/v5/admin/tasks/workflows/**` | — | `501 NOT_IMPLEMENTED` |

No POST restore/claim/reset/success.

---

## 15. Configs & releases

| Method | Path | Perm | CAS / Idempotency | Notes |
| --- | --- | --- | --- | --- |
| GET | `/api/v5/admin/configs` | `config.read` | — | Keys + current version |
| POST | `/api/v5/admin/configs/{configKey}/drafts` | `config.write` | Idempotency | |
| POST | `/api/v5/admin/configs/{configKey}/drafts/{draftId}/validate` | `config.write` | | Hard-gate denylist |
| POST | `/api/v5/admin/configs/{configKey}/publish` | `config.releases.write` | expectedVersion + Idempotency | |
| GET | `/api/v5/admin/releases` | `config.releases.read` | | History |
| POST | `/api/v5/admin/releases/{releaseId}/rollback` | `config.releases.write` | Creates **new** release | |
| GET | `/api/v5/admin/configs/{configKey}/effective` | `config.read` | | Resolver view (`maxTurns`…) |

---

## 16. Audit events

| Method | Path | Perm | Notes |
| --- | --- | --- | --- |
| GET | `/api/v5/admin/audit-events` | `audit.read` | Filter actor/action/object |

---

## 17. Safety gates

| Method | Path | Perm | Notes |
| --- | --- | --- | --- |
| GET | `/api/v5/admin/safety-gates` | `safety.gates.read` | Read-only: integrationMode, publishesMatch, paidCallsEnabled, matchLabAdmitted, budgetLedgerForced, demoMode, productionRelease=NO-GO, semanticAccuracy=UNRESOLVED |

No PATCH/POST to flip hard gates.

---

## 18. Explicit non-APIs

- No `/api/v5/admin/sql`  
- No `/api/v5/admin/http-proxy`  
- No `/api/v5/admin/users/{id}/consents/grant`  
- No `/api/v5/admin/knowledge/confirm`  
- No `/api/v5/admin/messages/{id}/content` in ADMIN-01
