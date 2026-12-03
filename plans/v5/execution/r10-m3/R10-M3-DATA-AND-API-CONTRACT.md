# R10-M3 data and API

Frozen routes, all with `AuthUser`:

- `POST /api/v5/me/ditto/sessions` body `purpose=ONBOARDING_EXTEND`, header `Idempotency-Key`. Response 201, including a replay of the same key and body.
- `GET /api/v5/me/ditto/sessions/{sessionId}` owner summary, visible messages, and proposal cards. Another user gets 404.
- `POST /api/v5/me/ditto/sessions/{sessionId}/messages` body `text`, `clientMessageId`, header `Idempotency-Key`.
- `POST /api/v5/me/ditto/sessions/{sessionId}/stop` returns `state=STOPPED` and is idempotent.

Added read, recorded here: `GET /api/v5/me/ditto/sessions?purpose=ONBOARDING_EXTEND` returns `{items, nextCursor}` so the H5 can reload the server session.

Same idempotency key with a different canonical body is `409 IDEMPOTENCY_CONFLICT`. Same `clientMessageId` with a different body is `409 EVIDENCE_CONTENT_CONFLICT`. Budget refusal on a paid-shaped call is `429 BUDGET_EXCEEDED`.

V32 tables: `v5_ditto_session`, `v5_ditto_message`, `v5_ditto_turn`, `v5_ditto_idempotency`, `v5_ditto_skip`, `v5_ditto_tool_audit`, `v5_budget_account`, `v5_logical_task_budget`, `v5_budget_reservation`, `v5_model_invocation`, `v5_cost_ledger`.

Message evidence source type: `DITTO_USER_MESSAGE`. Proposal source: `DITTO_CONVERSATION`. Digest version: `v5-proposal-digest-5`. A proposal is inserted `PENDING`. `USER_CONFIRMED` is written only by M2 confirm.

Dev budget rows require a reason prefix `DEV_TEST` and a new `budgetVersion` to change the limit. They are not a production price policy. `cost_micros` stays null when `price_status=UNAVAILABLE`. Zero is not written as a free price.
