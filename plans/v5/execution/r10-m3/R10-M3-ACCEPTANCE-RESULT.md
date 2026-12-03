# R10-M3 acceptance result

Status: **`R10-M3_EXECUTION_COMPLETE_PENDING_AUDIT`**. Not declared `ACCEPTED`.

Independent audit fix round (P1-01 / P1-02).

testedCommit: `15325a6facdcbe6c3ac4409ff2eaf858d0e51f6d`

CI runId: `47031384001`

CI URL: https://github.com/jiashuaidawang-web/tryditto-cn/actions/runs/47031384001

Jobs green: `domain-compile-tests`, `postgres-flyway-it`, `frontend-build`, `consents-browser-e2e`, `knowledge-browser-e2e`, `ditto-browser-e2e`, `safety-gates-report`.

Local evidence for the audit fix: `MessageDittoIT` 14/14; domain suite 663/663; focused `LogicalTaskIdentityTest` 2/2. Product fix commit `aecd560` is an ancestor of the tested tip.

Semantic accuracy remains `UNRESOLVED`. Product effectiveness remains `NOT_RUN`. Production release remains `NO-GO`.

`publishesMatch=false`. `finalRecommendation=false`. `usableAsTrainingData=false`.

External model calls: not executed. Embeddings: not executed. Training: not executed. Production migration: not executed. Production match publish: not executed.

## A-M3

- Message proposals are inserted `PENDING`. `USER_CONFIRMED` is produced only by `POST /api/v5/me/knowledge/proposals/{id}/confirm`.
- `publish_match` is not on the tool allowlist and the message response sets `publishesMatch=false`.
- A stub call without `v5_budget_account` returns `429 BUDGET_EXCEEDED`.

## Scenarios

`MessageDittoIT` drives the HTTP API and PostgreSQL for session persistence, owner 404, idempotency, context contents, consent and export refusal, kill switch with no `llm_call_log` prompt version `ditto-chat-prompt-1`, missing budget, concurrent reservation, replayed run id, double settle, unknown charge, null price, quarantine, tool denial, assistant/foreign/wrong-session evidence, illegal output, unconfirmed draft, M2 confirm, stale revision, stop versus late result, consent revoke during a held stub, failed commit rollback, turn cap, R0 wording, service without global-training consent, M1/M2 denial of match snapshot and foreign confirm, single-executor concurrency for the same client message, late stop reject, and context-bound `ditto-logical-task-2` keys.

### Audit fix counterexamples

P1-01 before: a RUNNING turn could be resumed by a second request and executed twice. After: `FOR UPDATE` + `RUN_IN_PROGRESS` while RUNNING; only `FAILED_RECOVERABLE` may reclaim with a new `run_id`; commit/fail use `finishTurnIfClaimed(... run_id)`.

P1-02 before: logical task key hashed input text without context. After: versioned `ditto-logical-task-2` binds context digest, knowledge revision, clarification target, and session id. Historical rows are not rewritten.

Browser: `web/e2e/ditto-message.spec.ts` on `/ditto`.

CI history for this branch:

- `45cdc75` https://github.com/jiashuaidawang-web/tryditto-cn/actions/runs/47015406063 — quarantine digest / budget INSERT placeholder count.
- `9deced0` https://github.com/jiashuaidawang-web/tryditto-cn/actions/runs/47020199212 — Flyway plugin download flake.
- `6954859` https://github.com/jiashuaidawang-web/tryditto-cn/actions/runs/47021191651 — backup proof still expected source head 31.
- `54a5cad` https://github.com/jiashuaidawang-web/tryditto-cn/actions/runs/47022169781 — ITs green; restore head assertion still 31.
- `668e57c` https://github.com/jiashuaidawang-web/tryditto-cn/actions/runs/47023513309 — full V5 CI green before audit fixes.
- `aecd560` https://github.com/jiashuaidawang-web/tryditto-cn/actions/runs/47027480304 — product IT green; ditto-browser-e2e Maven package flake.
- `15325a6` https://github.com/jiashuaidawang-web/tryditto-cn/actions/runs/47031384001 — full V5 CI green after audit fixes.

## Risks left open

R09-05: ledger implementation is tested with `SYNTHETIC_USAGE`. Provider prices and a production money policy are not accepted.

R09-14 through R09-17 and R09-21/R09-22: prompt injection is contained by tools, schema, and writes; keyword quarantine is not complete. Real model quality, training use, and production erasure remain later milestones.

M4 may reuse the session, gateway gate, and budget ledger only after Qdrant isolation is actually run and a real model contract is separately authorized. M8/M9 may reuse the same control plane. They do not inherit a permission to publish matches or train.

Before any real model call: explicit provider config, credential outside the repo, price status other than a fake zero, kill switch still default off, export and `MODEL_PROCESSING` both current, and a semantic evaluation that is still `UNRESOLVED` today.
