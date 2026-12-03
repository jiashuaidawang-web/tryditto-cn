# R10-M3 acceptance result

Status: `R10-M3_EXECUTION_COMPLETE_PENDING_AUDIT` only after the branch CI jobs for the tested commit are green. Not declared `ACCEPTED`.

Local evidence before push: `MessageDittoIT` 11/11 on isolated PostgreSQL 16 (`jdbc:postgresql://127.0.0.1:55432/aiditto_s01_test`). Domain `DittoControlPlaneTest` + `KnowledgeDigestsTest` 13/13.

Semantic accuracy remains `UNRESOLVED`. Product effectiveness remains `NOT_RUN`. Production release remains `NO-GO`.

`publishesMatch=false`. `finalRecommendation=false`. `usableAsTrainingData=false`.

External model calls: not executed. Embeddings: not executed. Training: not executed. Production migration: not executed. Production match publish: not executed.

## A-M3

- Message proposals are inserted `PENDING`. `USER_CONFIRMED` is produced only by `POST /api/v5/me/knowledge/proposals/{id}/confirm`.
- `publish_match` is not on the tool allowlist and the message response sets `publishesMatch=false`.
- A stub call without `v5_budget_account` returns `429 BUDGET_EXCEEDED`.

## Scenarios

`MessageDittoIT` drives the HTTP API and PostgreSQL for session persistence, owner 404, idempotency, context contents, consent and export refusal, kill switch with no `llm_call_log` prompt version `ditto-chat-prompt-1`, missing budget, concurrent reservation, replayed run id, double settle, unknown charge, null price, quarantine, tool denial, assistant/foreign/wrong-session evidence, illegal output, unconfirmed draft, M2 confirm, stale revision, stop versus late result, consent revoke during a held stub, failed commit rollback, turn cap, R0 wording, service without global-training consent, and M1/M2 denial of match snapshot and foreign confirm.

Browser: `web/e2e/ditto-message.spec.ts` on `/ditto`.

CI history for this branch:

- `45cdc75` https://github.com/jiashuaidawang-web/tryditto-cn/actions/runs/47015406063 — quarantine digest / budget INSERT placeholder count (product bugs; fixed in `9deced0`).
- `9deced0` https://github.com/jiashuaidawang-web/tryditto-cn/actions/runs/47020199212 — product ITs did not start; Flyway Maven plugin `12.4.0` failed to download from Maven Central (`PluginResolutionException`). Domain and frontend jobs were green.

The tested tip, run id, and URL below are filled only after a green V5 CI run for this branch.

## Risks left open

R09-05: ledger implementation is tested with `SYNTHETIC_USAGE`. Provider prices and a production money policy are not accepted.

R09-14 through R09-17 and R09-21/R09-22: prompt injection is contained by tools, schema, and writes; keyword quarantine is not complete. Real model quality, training use, and production erasure remain later milestones.

M4 may reuse the session, gateway gate, and budget ledger only after Qdrant isolation is actually run and a real model contract is separately authorized. M8/M9 may reuse the same control plane. They do not inherit a permission to publish matches or train.

Before any real model call: explicit provider config, credential outside the repo, price status other than a fake zero, kill switch still default off, export and `MODEL_PROCESSING` both current, and a semantic evaluation that is still `UNRESOLVED` today.
