# ADMIN-DATABASE-DESIGN

**Flyway:** new versions **V33+** only. **Do not modify V1–V32.**  
**Authority:** PostgreSQL. Qdrant remains derived (unused by Admin V1.0).

---

## 1. Reuse (no alter)

| Table | Origin | Admin usage |
| --- | --- | --- |
| `v5_budget_account` | V32 | Read + revise via BudgetLedger |
| `v5_logical_task_budget` | V32 | Read |
| `v5_budget_reservation` | V32 | Read |
| `v5_model_invocation` | V32 | Read |
| `v5_cost_ledger` | V32 | Read |
| `v5_ditto_session` | V32 | Read summaries |
| `v5_ditto_turn` | V32 | Read |
| `v5_ditto_tool_audit` | V32 | Read |
| `v5_ditto_message` | V32 | **Not** exposed in ADMIN-01 APIs |
| `user` / `auth_session` | V1 | User ops later; not Admin principal store |

V6 `llm_call_log` may be joined for legacy obs only — **not** the V5 cost ledger.

---

## 2. New tables (V33+ target names)

Exact DDL ships in implementation migration; this design locks names/intent.

### 2.1 Admin identity / RBAC

| Table | Purpose |
| --- | --- |
| `v5_admin_principal` | Admin identity (`admin_id`, status, display_name, bootstrap_ref) |
| `v5_admin_principal_auth` | Auth binding (phone hash / password hash / SSO subject — choose one path in impl; secrets hashed) |
| `v5_admin_session` | Opaque token hash, TTL, admin_id |
| `v5_admin_role` | roleCode PK |
| `v5_admin_permission` | permission code PK |
| `v5_admin_role_permission` | M:N |
| `v5_admin_principal_role` | M:N assignments |

### 2.2 Model center

| Table | Purpose |
| --- | --- |
| `v5_admin_provider` | Provider registry (base_url, credential_ref, status) |
| `v5_admin_model` | Model registry + capability JSON + protocol |
| `v5_admin_model_route` | routeKey → modelId + routingPolicyVersion |
| `v5_admin_prompt_version` | promptKey, version, content_digest [, blob_ref elevated] |
| `v5_admin_output_schema` | schemaId, version, digest (mirror DittoOutputContract) |
| `v5_admin_connect_test` | Optional evidence rows for FakeTransport results |

### 2.3 Config / releases

| Table | Purpose |
| --- | --- |
| `v5_admin_config_draft` | Draft payloads |
| `v5_admin_config_release` | Immutable releases |
| `v5_admin_config_current` | CURRENT pointer per configKey |

### 2.4 Budget policy

| Table | Purpose |
| --- | --- |
| `v5_admin_budget_policy` | Policy definitions / versions |

### 2.5 Audit

| Table | Purpose |
| --- | --- |
| `v5_admin_audit_event` | actor, action, object, request_id, result, reason, at |
| `v5_admin_idempotency` | Admin write idempotency store |

---

## 3. Suggested columns (normative intent)

### `v5_admin_principal`

- `admin_id BIGINT PK`
- `status VARCHAR` (`ACTIVE`/`DISABLED`)
- `display_name VARCHAR`
- `created_at`, `updated_at`

### `v5_admin_provider`

- `provider_id VARCHAR PK`
- `display_name VARCHAR`
- `base_url TEXT`
- `credential_ref VARCHAR` — e.g. `DITTO_LONGCAT_API_KEY`
- `status VARCHAR`
- `protocols JSONB`
- `created_at`, `updated_at`

### `v5_admin_model`

- `model_id VARCHAR PK`
- `provider_id VARCHAR FK`
- `protocol VARCHAR` (`OPENAI_CHAT_COMPLETIONS` / `OPENAI_RESPONSES` / …)
- `capability_matrix JSONB`
- `status VARCHAR`

### `v5_admin_config_release`

- `release_id VARCHAR PK`
- `config_key VARCHAR`
- `version INTEGER`
- `payload JSONB`
- `payload_digest CHAR(64)`
- `published_by BIGINT`
- `published_at`
- `reason VARCHAR`

### `v5_admin_audit_event`

- `event_id BIGINT PK`
- `actor_admin_id BIGINT`
- `action VARCHAR`
- `object_type VARCHAR`
- `object_id VARCHAR`
- `request_id VARCHAR`
- `result_code VARCHAR`
- `reason VARCHAR NULL`
- `detail JSONB` (no secrets / no message bodies)
- `recorded_at`

---

## 4. Constraints

- No FK from admin tables into `v5_ditto_message.content` exposure path.  
- `credential_ref` CHECK length; never store raw key.  
- Cost tables remain V32 constraints (`cost_micros` null or >0 when KNOWN).  
- Soft-delete admins (`DISABLED`); do not hard-delete audit rows.

---

## 5. Migration plan

1. `V33__v5_admin_foundation.sql` — IAM + audit + idempotency  
2. `V34__v5_admin_model_center.sql` — provider/model/route/prompt/schema  
3. `V35__v5_admin_config_budget_policy.sql` — config + budget policy  
4. `V36__v5_admin_control_plane_hardening.sql` — **as-built append** (FINAL): idempotency `IN_PROGRESS|COMPLETED|FAILED`, data scope, `model.prompts.write`, provider/model revisions, route task lock, frozen `execution_config_json` / `config_digest` on ditto turn and session, `v5_budget_account.policy_ref`. Does not rewrite V1–V35.

Versions must be >32 and never rewrite history. V36 is the current head in the ADMIN-01 worktree. That head is not CI-proven for the FINAL delta.

---

## 6. Seed data

- Roles/permissions for ADMIN-01 five roles  
- Provider `longcat` + model `LongCat-2.5` as DRAFT/ACTIVE candidate with capabilities `NOT_VERIFIED` or `PROVIDER_DECLARED`  
- Prompt version row mirroring `PromptRegistry.VERSION` digest  
- Output schema row for `DittoOutputContract`
