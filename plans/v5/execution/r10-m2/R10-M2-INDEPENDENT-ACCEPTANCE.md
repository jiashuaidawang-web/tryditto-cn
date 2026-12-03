# R10-M2 Independent Acceptance

**Status:** `R10-M2_ACCEPTED_WITH_RECORDED_LIMITATIONS`  
Scope: trusted user-knowledge authority, proposal revision binding, three PostgreSQL races, and isolated backup guards.  
Not M3. Not M4 consumption. Not production release.

## Independent audit

ChatGPT audited the prior M2 tree, CI, and backup script. Retained: original answer edit/delete, knowledge invalidation, confirmation idempotency, and snapshot freeze. Rejected: snapshot admission that treated a missing `confirmation.claimId` as optional, and proposal fields `targetClaimRevision` / `sourceEvidenceRevision` that were stored but not checked.

Starting document SHA: `1103c74477d4b6b196b1c0ea517a5f1ef5cf11f9`.  
Prior software SHA: `d5aa57c9b47e5ececbaad5fb05ce345ce9e9461e` (CI `46934084730`).

## Fixes

| Item | Resolution |
| --- | --- |
| Authority contract | `KnowledgeAuthorityVerifier` is the single admit path for snapshot create and `consumeMatchSnapshot` |
| Lineage | Evidence → Proposal → Confirmation → Claim → Snapshot. `CONFIRM` only. `claimId` required and equal to the claim. Proposal id, result revision, recomputed proposal digest, confirmation digest, and evidence refs must agree |
| Claim body | Object text, predicate, scope, value status, epistemic state, and mapping version must match the confirmed candidate |
| Evidence | Owner, content digest, source triple, not revoked, `availableAt` not in the future. Non-onboarding sources fail closed |
| Versions | Stored `schemaVersion`, `dictionaryVersion`, `mappingVersion`, `digestVersion`, and frozen `matchProjectionVersion` are checked. Recomputation uses the stored fields |
| Consent | Consume checks live MATCH `consentVersion`, `policyVersion`, and `consentReceiptRef`. History GET stays `OWNER_HISTORY` with `authorizesNewConsumption=false` |
| Proposal revisions | Digest `v5-proposal-digest-4` includes source and target revisions. Confirm requires those revisions to still be the legal post-invalidation state. A head refresh does not retarget. Old confirmation rows are not rewritten. Older digest versions cannot be newly consumed |
| Expired claim | Skipped, so it does not enter a new snapshot. V31 drops `uq_v5_snapshot_user_purpose_kr_consent` because that non-partial key turned the replacement snapshot into HTTP 500. One live snapshot per user and purpose remains `uq_v5_snapshot_user_purpose_live` |
| Backup | Proof connects only through the M0 Flyway guard and `TEST_DB_URL`. No `pg_terminate_backend` on the maintenance database. Drops only proof databases this run created |

## CI (acceptance of the code)

| Field | Value |
| --- | --- |
| runId | `46998593274` |
| testedCommit | `a9b787610c32343b94bac55c5ba45e39a84c9f80` |
| URL | https://github.com/jiashuaidawang-web/tryditto-cn/actions/runs/46998593274 |
| Jobs | domain-compile-tests, postgres-flyway-it, frontend-build, consents-browser-e2e, knowledge-browser-e2e, safety-gates-report — **success** |
| Domain | Local surefire on this tree: 657 tests, 0 failures, 0 errors, 0 skipped. Domain sources are unchanged since that run |
| App IT | Failsafe whitelist is 135 methods (baseline 131 plus four `TrustedUserKnowledgeIT` methods). `postgres-flyway-it` success is the execution evidence |
| Browser | `e2e/consents-center.spec.ts` and `e2e/knowledge-center.spec.ts` jobs succeeded |
| Flyway | Blank migrate and upgrade through V31. V1–V30 files were not edited |

## Counterexamples (production HTTP + PostgreSQL)

`TrustedUserKnowledgeIT.authorityLineageCounterexamples` and `proposalDependencyRevisionBinding` passed in the run above.

| Case | Result |
| --- | --- |
| A null `confirmation.claimId` | snapshot create 409 `STALE_KNOWLEDGE` |
| B `REJECT` confirmation | snapshot create 409 `STALE_KNOWLEDGE` |
| C wrong claim, then a different proposal | snapshot create 409 `STALE_KNOWLEDGE` |
| D confirmation digest mismatch | snapshot create 409 `STALE_KNOWLEDGE` |
| E claim body differs from the confirmed proposal | snapshot create 409 `STALE_KNOWLEDGE` |
| F revoked evidence | snapshot create 409 `STALE_KNOWLEDGE` |
| G expired claim | new snapshot 200, expired claim absent, gender claim kept |
| H frozen body rewritten and self-consistent | consume 409 `STALE_KNOWLEDGE` |
| I bad `schemaVersion`, then a rebound receipt whose digest matches | consume 409 `STALE_KNOWLEDGE` |
| J target claim revision moved; head refreshed | confirm 409 `STALE_KNOWLEDGE`, proposal stays `PENDING` |
| K unrelated knowledge head change | a proposal whose target revision is still current can confirm |

## Concurrency

`TrustedUserKnowledgeIT.knowledgeAuthorityConcurrency` passed in the same run. `TransactionPause` holds the user-row lock (`SELECT … FOR UPDATE`) until the other transaction is waiting in `pg_locks`. Not sequential HTTP.

| Race | Both orders |
| --- | --- |
| Answer edit vs proposal confirm | Edit first: confirm 409 and the old claim is not ACTIVE. Confirm first: the edit ends the old claim |
| MATCH revoke vs snapshot create | Revoke first: create 403 `CONSENT_REQUIRED`. Snapshot first: consume after revoke is 403 |
| Answer delete vs snapshot create | Delete first: new snapshot omits the deleted predicate. Snapshot first: later consume is 409 `STALE_KNOWLEDGE` |

No CONFIRM row whose claim is missing. Existing concurrent-confirm coverage remains.

## Backup limitation

The isolated proof restores a synthetic revision head, a frozen snapshot body, and Flyway history. It does **not** restore an Evidence → Proposal → Confirmation → Claim chain, and it does **not** run CURRENT consumption after restore. Both remain required before production data restore. The synthetic marker is not trusted knowledge.

## M3 / M4 consumption contract

- A history read and `authorizesNewConsumption` are not a grant that can be stored or reused.
- M4 must call the consume check again inside the transaction that would use the knowledge, under the same user lock, and must not publish a match from this milestone.
- MATCH revoke, answer edit, and answer delete after a legal snapshot make later consumption fail.
- `publishesMatch=false`. `finalRecommendation=false`. `usableAsTrainingData=false`.

## Recorded limitations

- Semantic Accuracy = `UNRESOLVED`
- Product Effectiveness = `NOT_RUN`
- Production Release = **NO-GO**
- External model calls 0, real embeddings 0, formal training 0, real-user pilot 0, production migration 0, production match publish 0
- Full knowledge-lineage restore and CURRENT consumption after restore: **not verified**
- Production backup platform, retention, and offsite encryption: **not in this milestone**
- Architecture tag `ditto-v5-architecture-v1.0` stays on `98dea7abe36c993a94f17c40b77567fad0da7b5e`

## Engineering integration

| Field | Value |
| --- | --- |
| Prior eng HEAD | `b31f01fd51b161852926e80b52524746b42e3588` |
| Method | Fast-forward only (`b31f01f` → `3c7b243`); no force-push; no research merge |
| Integrated SHA | `3c7b2436164657a9b7bef9f93c3620e3ebe1702c` |
| Eng CI | `47000278617` **success** — https://github.com/jiashuaidawang-web/tryditto-cn/actions/runs/47000278617 |
| Jobs | domain-compile-tests, postgres-flyway-it, frontend-build, consents-browser-e2e, knowledge-browser-e2e, safety-gates-report |
| Architecture tag | Untouched (`98dea7a` / `ditto-v5-architecture-v1.0`) |

This follow-up only records that run. It does not change the tested software.

## Next

R10-M3 Message Ditto — Bounded Agent Runtime & Incremental User Knowledge. Wait for the ChatGPT prompt. Do not start M3 in this step.
