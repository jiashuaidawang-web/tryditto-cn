# R10-M3 execution

Status: **`R10-M3_ACCEPTED_WITH_RECORDED_LIMITATIONS`**. Canonical file: [R10-M3-INDEPENDENT-ACCEPTANCE.md](R10-M3-INDEPENDENT-ACCEPTANCE.md). Tested tip `5cc4ac9` / CI `47034605956`.

Audit fixes:

- P1-01: one PostgreSQL-claimed executor per turn (`run_id`). Concurrent same `clientMessageId` while `RUNNING` returns `409 RUN_IN_PROGRESS`. Commit and fail require `state=RUNNING AND run_id=claim`. Late stop still rejects with `REJECTED_STALE`.
- P1-02: `LogicalTaskIdentity` version `ditto-logical-task-2` binds context digest, knowledge revision, clarification target, and session. Retries with the same bound context reuse the budget row; different context gets a new logical key. Old v1 hashes are left untouched.
- Final authority: refuse `FAILED_RECOVERABLE` reclaim while another turn is RUNNING / session `PROCESSING`; `failClaimInTx` gates session and budget side effects on the same claim; context change → `STALE_KNOWLEDGE`.

Scope decision for `OPEN_DECISION-DITTO-SCOPE`: **ONBOARDING_EXTEND**. The locked tag `ditto-v5-architecture-v1.0` (`98dea7abe36c993a94f17c40b77567fad0da7b5e`) was not moved. The first product slice clarifies and revises questionnaire knowledge already covered by onboarding. It does not open general chat, search for a partner, publish a match, accept an invite, arrange a date, or consume the other four engines.

Branch: `feature/v5-r10-m3-message-ditto`, created from verified `feature/v5-engineering` @ `1ed34e91c0ed9d0f6f1a8e3d0631ebf783d50491`.

## Layers

- Agent runtime: context builder, clarification catalog `ditto-clarify-dev-1`, prompt registry `ditto.chat` / `ditto-chat-prompt-1`, structured output `ditto-output-1`, one-pass read-only tools.
- Workflow runtime: `DittoConversationFlow` session, turn, stop, idempotency, and stale-result rejection.
- Control plane: AuthUser, M1 CURRENT `MODEL_PROCESSING`, V4 model-export row, PostgreSQL budget ledger, `KnowledgeAuthorityVerifier` plus `DittoMessageEvidenceSource`, M2 `ConfirmProposalFlow`.

The model path cannot confirm knowledge, publish a match, or choose the owner. R0 is `DETERMINISTIC` and the reply says it is not model understanding. `OFFLINE_STUB` usage is `SYNTHETIC_USAGE`. Live mode does not open a provider socket in this milestone.

## Product path

`POST /api/v5/me/ditto/sessions` with `purpose=ONBOARDING_EXTEND`, `GET` one session, `POST .../messages`, `POST .../stop`. Added read API: `GET /api/v5/me/ditto/sessions?purpose=ONBOARDING_EXTEND`. H5 route `/ditto` keeps `/voice`.

Schema: `V32__v5_message_ditto.sql`. V1–V31 are unchanged. Proposals use digest `v5-proposal-digest-5` with one source revision per evidence ref. `v5-proposal-digest-4` remains the onboarding digest.

## Still unresolved

Semantic accuracy `UNRESOLVED`. Product effectiveness `NOT_RUN`. Production release `NO-GO`. Qdrant isolation `NOT_RUN`. Real provider calls, embeddings, training, production migration, and match publish are not executed. A passing schema is not semantic accuracy. A synthetic ledger is not a provider invoice.
