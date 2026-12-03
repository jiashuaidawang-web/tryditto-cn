# ADMIN-TASK-CENTER

Task Center observes Message Ditto execution authority without becoming a second executor.

---

## 1. Reuse M3 execution model

| Concept | Source | Admin use |
| --- | --- | --- |
| `sessionId` / session state | `v5_ditto_session` | Summary list |
| `turnId` / turn state | `v5_ditto_turn` | Turn list |
| `logicalTaskKey` | Hashed logical budget key | Correlate budget |
| `runId` | Attempt id | Display only — not a budget reset knob |
| Tool audit | `v5_ditto_tool_audit` | Allow/reject trail |

Product writer: `DittoConversationFlow` + `DittoSessionStore`. Admin is **read** in ADMIN-01.

---

## 2. ADMIN-01 surfaces

1. Session summaries: state, turn_count/max_turns, purpose, budget_key/version, timestamps — **no message `content`**.  
2. Turn summaries: logicalTaskKey, runId, execution_mode, state, audit_code, failure_code, reservation_id.  
3. Tool audit: tool_name, outcome, reason_code.

API: `/api/v5/admin/tasks/...` (see contracts).

---

## 3. Future workflows — `NOT_IMPLEMENTED`

Discovery / assess / solve / invite / date jobs appear as placeholder page `PAGE_TASK_WORKFLOWS` until M4+ / M11. No fake progress bars.

---

## 4. Admin hard bans on tasks

Admin **must not**:

| Action | Why |
| --- | --- |
| Dual-claim a RUNNING turn | Exclusive turn execution authority is product path |
| Restore STOPPED → OPEN | Stop is user/safety durable |
| Reset budget via new `runId` | R09-05 logical task cumulative |
| Mark FAILED / REJECTED_STALE → SUCCESS | Integrity |
| Re-dispatch tools / replay model call from Admin | Bypass budget/privacy |
| Read full user/assistant message bodies | Privacy hard ban |

Any such API → `403 HARD_BAN` + audit.

---

## 5. Correlation to budget

UI may deep-link from turn → reservation/invocation by `reservation_id` / `logical_task_key` for BUDGET_ADMIN / SUPER_ADMIN. Still no rewrite.

---

## 6. Acceptance

- List endpoints omit `content` fields (contract test).  
- Negative tests for restore/dual-claim/reset/success-rewrite.  
- Synthetic offline sessions visible with `execution_mode` honesty.
