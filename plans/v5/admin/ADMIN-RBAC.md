# ADMIN-RBAC

Admin authorization is **server-enforced**. Client role lists are display-only.

---

## 1. Identity separation

| Kind | Today (pre-ADMIN-01) | ADMIN-01+ |
| --- | --- | --- |
| User session | Opaque bearer → `AuthUser` | Unchanged for H5 |
| Legacy admin flag | `ADMIN_PHONES` → `user.role=admin` → `ROLE_ADMIN` | May bootstrap seed SUPER_ADMIN only; **not** the product Admin RBAC model |
| Admin principal | — | `v5_admin_principal` + admin session; JWT/user token **cannot** call `/api/v5/admin/*` unless exchanged/bound per design |
| Demo login code | H5 convenience | **Never** admin authentication |

---

## 2. Roles (catalog)

| roleCode | 中文 | Purpose |
| --- | --- | --- |
| `SUPER_ADMIN` | 超级管理员 | Full functional permissions except hard bans; manage other admins |
| `AI_CONFIG_ADMIN` | AI 配置管理员 | Providers/models/routes/prompts metadata/config publish for AI knobs |
| `BUDGET_ADMIN` | 预算管理员 | Budget policies/accounts revise limits; read ledger |
| `ENGINE_OPERATOR` | 引擎值班 | Runtime task/session visibility; limited config read |
| `USER_OPERATOR` | 用户运营 | User list/detail (no consent proxy) |
| `MATCH_OPERATOR` | 匹配运营 | Match dry-run / legacy read |
| `LEARNING_OPERATOR` | 学习运营 | Learning/dataset views |
| `SECURITY_AUDITOR` | 安全审计 | Read audit + safety gates; no mutations |
| `READ_ONLY` | 只读 | Global read of permitted non-sensitive surfaces |

### ADMIN-01 minimal roles **actually implemented first**

Ship seed + enforcement for:

1. `SUPER_ADMIN`  
2. `AI_CONFIG_ADMIN`  
3. `BUDGET_ADMIN`  
4. `READ_ONLY`  
5. `SECURITY_AUDITOR`  

Roles `ENGINE_OPERATOR`, `USER_OPERATOR`, `MATCH_OPERATOR`, `LEARNING_OPERATOR` remain **catalogued** (`DESIGN_ONLY` / matrix rows) but are not required for ADMIN-01 acceptance. Menus gated to those roles stay `NOT_IMPLEMENTED` or hidden.

---

## 3. Permission codes

Format: `domain.action`.

### Auth / IAM

| code | Meaning |
| --- | --- |
| `auth.me` | Read self |
| `iam.admins.read` | List admins |
| `iam.admins.write` | Create/disable/assign roles |
| `iam.roles.read` | Read role matrix |

### Overview / Safety / Audit

| code | Meaning |
| --- | --- |
| `overview.read` | Overview dashboard |
| `safety.gates.read` | Safety board |
| `audit.read` | Audit events |

### Model

| code | Meaning |
| --- | --- |
| `model.providers.read` / `.write` | Provider registry |
| `model.models.read` / `.write` | Model registry |
| `model.routes.read` / `.write` | Task routes |
| `model.prompts.read` | Prompt versions; authorized read includes body text |
| `model.prompts.write` | Draft, validate, approve, publish, rollback. V36 grants SUPER_ADMIN and AI_CONFIG_ADMIN. Overlay cannot replace `PromptRegistry` |
| `model.schemas.read` | Output schemas |

### Budget

| code | Meaning |
| --- | --- |
| `budget.policies.read` / `.write` | Policies |
| `budget.accounts.read` | Accounts |
| `budget.accounts.revise_limit` | Revise limit + reason |
| `budget.reservations.read` | Reservations |
| `budget.invocations.read` | Invocations |
| `budget.cost.read` | Cost ledger |

### Config / Tasks / future

| code | Meaning |
| --- | --- |
| `config.read` / `config.write` | Config drafts |
| `config.releases.read` / `.write` | Publish/rollback-as-new |
| `tasks.ditto.read` | Session/turn/tool audit |
| `tasks.workflows.read` | Future |
| `users.read` / `users.moderate` | Future ADMIN-02 |
| `match.runs.read` / `match.legacy.read` | Future / stub |
| `knowledge.*.read` / `learning.*.read` | Future |

---

## 4. Role → permission matrix (ADMIN-01 active roles)

| permission | SUPER | AI_CONFIG | BUDGET | SECURITY_AUDITOR | READ_ONLY |
| --- | --- | --- | --- | --- | --- |
| `auth.me` | ✓ | ✓ | ✓ | ✓ | ✓ |
| `iam.*` | ✓ | — | — | read roles only | — |
| `overview.read` | ✓ | ✓ | ✓ | ✓ | ✓ |
| `safety.gates.read` | ✓ | ✓ | ✓ | ✓ | ✓ |
| `audit.read` | ✓ | ✓ | ✓ | ✓ | ✓ |
| `model.*.read` | ✓ | ✓ | ✓ | ✓ | ✓ |
| `model.*.write` | ✓ | ✓ | — | — | — |
| `budget.*.read` | ✓ | ✓ | ✓ | ✓ | ✓ |
| `budget.policies.write` / `revise_limit` | ✓ | — | ✓ | — | — |
| `config.read` | ✓ | ✓ | ✓ | ✓ | ✓ |
| `config.write` / releases | ✓ | ✓ | — | — | — |
| `tasks.ditto.read` | ✓ | ✓ | ✓ | ✓ | ✓ |

Future roles fill remaining columns without expanding hard bans.

---

## 5. Data scope vs function permission

| Axis | Meaning | Example |
| --- | --- | --- |
| **Function permission** | Can call API / see menu | `budget.accounts.revise_limit` |
| **Data scope** | Which rows | ADMIN-01: `GLOBAL_READ` / `SUBJECT_SET` / `NONE` on `v5_admin_data_scope`. `users.read` does not grant every subject. Bootstrap SUPER_ADMIN is `GLOBAL_READ`. New non-super admins default `NONE` |

Data scope **never** grants hard-banned actions. A scoped USER_OPERATOR still cannot confirm proposals.

---

## 6. Hard bans (all roles, including SUPER_ADMIN)

Admin APIs and UI **must refuse**:

1. Proxy **consent** grant/revoke for a user.  
2. Proxy **confirm** / reject of knowledge proposals.  
3. **Snapshot consume** for MATCH (or any purpose) on behalf of user.  
4. Read or export **full private message** bodies / full prompts (default).  
5. Dual-claim in-flight turns; restore STOPPED sessions to OPEN; reset logical-task budget by minting `runId`; mark `FAILED*` → `SUCCESS`.  
6. Clear `consumed_tokens` / `unknown_tokens`.  
7. Ordinary config publish that sets production V5 matching or `paid-calls-enabled=true`.  
8. Arbitrary SQL or HTTP forward / SSRF.  
9. Declaring Semantic Accuracy resolved or Production Release GO.

Violations → `403 HARD_BAN` (or `409`) + audit.

---

## 7. Bootstrap

ADMIN-01 seed:

- Migration/data script creates roles + permissions.  
- One SUPER_ADMIN bound to controlled bootstrap identity (local/ci only via env `ADMIN_BOOTSTRAP_*` or mapped from existing admin phone **once**).  
- Production bootstrap requires out-of-band ops runbook — not demo code.

---

## 8. Audit requirements

Every IAM mutation, budget revise, config publish, provider write writes `v5_admin_audit_event` with: `actorAdminId`, `action`, `objectType`, `objectId`, `requestId`, `resultCode`, `reason` (when required), timestamp. No secrets in audit payload.
