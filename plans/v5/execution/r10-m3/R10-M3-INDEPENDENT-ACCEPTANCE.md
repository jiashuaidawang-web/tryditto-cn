# R10-M3 Independent Acceptance

**Status:** `R10-M3_ACCEPTED_WITH_RECORDED_LIMITATIONS`  
Scope: Message Ditto offline product loop — sessions, R0 clarification, authoritative user messages, knowledge proposals, user confirmation / revision, bounded turns with execution authority, consent gates, synthetic model path, synthetic budget ledger.  
Not real LongCat / paid provider calls. Not Admin. Not M4. Not production release.

## Independent audit

ChatGPT audited the GitHub work branch, engineering mainline, architecture tag `ditto-v5-architecture-v1.0`, the prior three incremental commits and ten changed files, CI run `47031384001`, `DittoConversationFlow` / `DittoSessionStore` diffs, and LogicalTaskIdentity v2.

Prior P1-01 (single RUNNING executor) and P1-02 (context-bound `ditto-logical-task-2`) were judged substantively fixed. This acceptance round closed remaining fail-recovery execution-authority gaps only. Message Ditto was not redeveloped; M3 product scope was not expanded.

| Field | Value |
| --- | --- |
| Starting remote tip (docs) | `8e89812d934e9bf24f1022b0a09d3f73b33d9c07` |
| Prior audited software | `15325a6facdcbe6c3ac4409ff2eaf858d0e51f6d` (CI `47031384001`) |
| Final tested software | `5cc4ac9ab162dafa0beb4ee821105c73f7eab612` |
| Work branch | `feature/v5-r10-m3-message-ditto` |
| Engineering parent before integrate | `1ed34e91c0ed9d0f6f1a8e3d0631ebf783d50491` |
| Architecture | `98dea7abe36c993a94f17c40b77567fad0da7b5e` / tag `ditto-v5-architecture-v1.0` (untouched) |

## Retained capabilities

PostgreSQL `FOR UPDATE`; RUNNING duplicate reject (`RUN_IN_PROGRESS`); `FAILED_RECOVERABLE` reclaim only when no other active turn; `runId` claim; `finishTurnIfClaimed`; `ditto-logical-task-2`; Context Digest; Knowledge Revision; Clarification Target; Session ID; cumulative user budget account. No JVM `synchronized` substitute for DB authority. No return to text-only task summaries.

## Final fixes

| Item | Resolution |
| --- | --- |
| A Fail recovery authority | `resumeOrReject` refuses reclaim when session is `PROCESSING` or `countRunningTurns > 0`. Reclaim only from `OPEN`. Stopped / completed / budget-exhausted sessions cannot recover old tasks. |
| B `fail()` side effects | `failClaimInTx` locks user → `FOR UPDATE` turn → requires `RUNNING` + matching `runId` → `finishTurnIfClaimed` → session reopen/exhaust only if still `PROCESSING` and sessionVersion matches the turn and expected version → budget cancel / `UNKNOWN_CHARGE` only when reservation `runId` matches. Late fail cannot rewrite a newer executor’s session or budget. |
| C Stable task vs stale context | Same logical key + frozen context digest → retry reuses frozen input; new `runId` does not reset cumulative budget. Knowledge / clarification / context change → `STALE_KNOWLEDGE`; history and settled / unknown-charge budget rows are not rewritten for a silent “retry”. |
| Bind reservation | Stub path uses `bindReservationIfClaimed(turnId, runId, reservationId)`. |

## CI (acceptance of the code)

| Field | Value |
| --- | --- |
| runId | `47034605956` |
| testedCommit | `5cc4ac9ab162dafa0beb4ee821105c73f7eab612` |
| URL | https://github.com/jiashuaidawang-web/tryditto-cn/actions/runs/47034605956 |
| Jobs | domain-compile-tests, postgres-flyway-it, frontend-build, consents-browser-e2e, knowledge-browser-e2e, ditto-browser-e2e, safety-gates-report — **success** |
| Domain | Local surefire on this tree: **663** tests, 0 failures, 0 errors, 0 skipped |
| App IT | Failsafe whitelist **150** methods across 17 classes; `MessageDittoIT` **15** methods (includes `executionAuthorityFailAndStaleRecovery`). `postgres-flyway-it` success is CI execution evidence |
| Browser | consents, knowledge, ditto Message Ditto jobs succeeded |
| Flyway | V1–V32 preserved; no new migration in this closeout |

## Counterexamples A–H

`MessageDittoIT.executionAuthorityFailAndStaleRecovery` plus retained concurrency / stop / logical-key tests. Real independent transactions and `DittoRuntimeHooks` holds — not fixed booleans or pure sequential fakes.

| Case | Result |
| --- | --- |
| A Old `FAILED_RECOVERABLE` vs live RUNNING turn | reclaim → 409 `RUN_IN_PROGRESS`; old turn stays `FAILED_RECOVERABLE` |
| B Late `failClaim` after claim lost | returns false; session stays `PROCESSING` at live version |
| C Late fail vs other executor budget | live reservation stays `DISPATCHED`; old reservation state unchanged |
| D Same logical task retry, frozen input | logical key stable across reclaim; 200 |
| E Clarification target changed | retry → 409 `STALE_KNOWLEDGE`; turn remains `FAILED_RECOVERABLE` |
| F `concurrentSameMessageHasSingleExecutor` | retained / green |
| G `stopDuringHeldTurnRejectsLateCommitOnce` | retained / green |
| H `logicalTaskKeyBindsContextAndReusesRetryBudget` | retained / green |

## Offline acceptance boundary (PASS only what was tested)

Accepted offline:

- Message Ditto product closed loop on OFFLINE_STUB / deterministic R0
- Deterministic clarification
- Authoritative user messages
- Knowledge proposals + real user confirm / revision (M2 gate reuse)
- Bounded turns and execution authority
- Authorization control
- Synthetic model path and synthetic budget ledger

**Not** accepted / not PASS:

- Real LongCat or any live provider call
- Real model semantic understanding
- Production model money budgets or vendor invoice reconciliation
- Full production model-supplier management
- Live path on `DittoChatGateway` remains closed

## Product owner route registration (docs only)

Formal product mainline: **H5 + Java backend**. New independent **Admin** console. WeChat mini-program, Taro, and WeChat login deferred. Existing account system unchanged. Model vendors are replaceable; **LongCat-2.5** is the first development integration candidate, not the sole production model. LongCat surfaces OpenAI Chat Completions and OpenAI Responses — protocol capability remains to be verified in a later authorized integration.

Admin V1.0 overall design and **ADMIN-01** foundation start **after** this M3 acceptance integrate and **before** M4. This milestone only registers that route. No Admin business code. No production model lock. Architecture tag not moved. Any conflict with frozen architecture delivery order is a **pending incremental ADR for formal approval**, not an edit to frozen research history.

## Preconditions for future real-model联调

Must still be solved before authorized live model product联调:

1. Unified vendor protocol adapter and dynamic routing  
2. Actual model request + real usage metering  
3. CURRENT authorization scopes and export authorization  
4. Context authority and actual validity  
5. Stop / withdraw / budget gates before real transport  
6. Strict structured output  
7. Free-text semantic candidate proposals  
8. Real billing and abnormal charge states  
9. H5 stop control usable during real waits  
10. Model result vs real source attribution  

Also remain out of scope here: crash-complete auto-recovery, provider-transport send/billing atomicity across instances, cross-instance runtime task recovery — recorded as deferred limits, not expanded into this offline milestone.

## Recorded limitations / stop gates

- Architecture V1.0 Locked (`98dea7a` / `ditto-v5-architecture-v1.0`)
- Semantic Accuracy = `UNRESOLVED`
- Product Effectiveness = `NOT_RUN`
- Production Release = **NO-GO**
- `publishesMatch=false`, `finalRecommendation=false`, `usableAsTrainingData=false`
- External model calls 0, embeddings 0, formal training 0, real-user pilot 0, production migration 0, production match publish 0
- Frozen matchers / WeekRunner / Scorer / MatchingSolver / Blossom untouched
- V1–V32 history migrations untouched; no M02 restore; no ADMIN-01; no LongCat联调; no M4 in this step

## Engineering integration

| Field | Value |
| --- | --- |
| Prior eng HEAD | `1ed34e91c0ed9d0f6f1a8e3d0631ebf783d50491` (unchanged at integrate decision) |
| Method | Fast-forward only into `feature/v5-engineering`; no force-push; no research merge |
| Integrated SHA | `88fd4dd858f0bf863bf642be4dcce391e24e5bd7` (docs acceptance tip; software tested `5cc4ac9`) |
| Eng CI | `47036044666` **success** — https://github.com/jiashuaidawang-web/tryditto-cn/actions/runs/47036044666 |
| Jobs | domain-compile-tests, postgres-flyway-it, frontend-build, consents-browser-e2e, knowledge-browser-e2e, ditto-browser-e2e, safety-gates-report |
| Architecture tag | Untouched (`98dea7a` / `ditto-v5-architecture-v1.0`) |

## Next

**Ditto Admin V1.0 Architecture & ADMIN-01** — wait for ChatGPT formal design and engineering prompt. Do not start Admin, LongCat联调, or M4 in this step.
