# R10-M2-FINAL Audit Resolution

Status after this delivery (pending ChatGPT final audit): **`R10-M2_EXECUTION_COMPLETE_PENDING_FINAL_AUDIT`**

Not `ACCEPTED`. Not merged to `feature/v5-engineering`. M3 not started.

CI for this FINAL delta: runId `46934084730`, testedCommit `d5aa57c9b47e5ececbaad5fb05ce345ce9e9461e`,
https://github.com/jiashuaidawang-web/tryditto-cn/actions/runs/46934084730 (six V5 jobs green).

## Finding → fix map

| ID | Cause | Fix | Tests |
| --- | --- | --- | --- |
| P0-01 Answer change left old claims and MATCH snapshots consumable | `OnboardingConfirmFlow` only walked current answers | Same transaction revokes stale evidence, ends ACTIVE claims (`SUPERSEDED` / `REVOKED`), stales pending proposals for that question, bumps the knowledge head, and supersedes live MATCH snapshots. A later edit back to an old value does not revive the old confirmation. | `TrustedUserKnowledgeIT.finalAuthorityAndLifecycleGates` A/B/D |
| P0-02 Confirm trusted a refreshed head without evidence binding | Client `baseRevision` was rewritten to the live head; one confirm could invalidate unrelated proposals | Server keeps `proposalBaseRevision`, checks the live head separately, and binds `sourceEvidenceRevision` / `targetClaimRevision` / paired evidence refs. `supersedePendingExcept` only retires the same claim key. Dependency changes mark the old proposal `STALE`. | Matrix digest/stale cases; gates D and E |
| P0-03 Evidence ids and digests were sorted apart | Confirm could accept a partial or swapped pair | `EvidenceRef` canonical lines. Confirm rejects empty refs, unequal lengths, and swapped id/digest pairs before any claim write. | Gates F/G/H (HTTP 409) |
| P0-04 Snapshot hashed a body it did not store | `confirmationRefs` stayed empty; consume could not replay the digest | V30 stores `frozen_body`, `frozen_body_digest`, and `knowledge_head_at_create`. Consume recomputes both digests from the frozen row. V29 rows without lineage are backfilled as non-trusted legacy text. | Gate N; `flywayV30ColumnsExist`; `ci/v5/flyway_blank_migrate_validate.sh` head=30 |
| P0-05 MATCH consent exposed every confirmed predicate | Display name and contact/ops fields could enter a match snapshot | `MatchProjectionWhitelist` (`match-projection-1`). MATCH consent is necessary and not sufficient. | Matrix snapshot predicates; gate V (`persona.display_name` confirmed, absent from `trustedClaims` and `frozen_body`) |
| P0-06 `revise` checked the idempotency header and did not record it | Controller lock was outside the write | `KnowledgeRevisionService` locks the user, checks the account, writes the authoritative answer, ingests once, and stores the idempotency row in that transaction. Same key + same body replays. Same key + different body is 409. Explicit ingest uses the same lock. | Gates W/X |

## A–Z gate map (`TrustedUserKnowledgeIT.finalAuthorityAndLifecycleGates` + matrix)

| Gate | Assertion | Method |
| --- | --- | --- |
| A | Confirmed answer change ends ACTIVE claim before re-confirm; old MATCH object gone | `finalAuthorityAndLifecycleGates` |
| B | Delete answer (`value=null`) ends prior confirmed claim | same |
| C | Drop hobby → branch `musicSound` evidence revoked + claim `REVOKED` | same |
| D | Old proposal + refreshed head cannot confirm after answer change (`STALE`) | same |
| E | Confirm gender then hobbies (different claim keys) both succeed | same |
| F/G/H | Empty refs / length mismatch / swapped pairs → 409 | same |
| I | Tampered Evidence `content_digest` → confirm 409 | same |
| J | Wrong `ownerId` on EvidenceRef → 403/409 | same |
| K | Orphan `USER_CONFIRMED` without `confirmation_id` excluded from MATCH | same |
| L | Superseded hobbies claim id excluded | same |
| M | Snapshot `confirmationRefs` resolve to real confirmation rows | same |
| N | Frozen body + contentDigest recomputes via `KnowledgeDigests.snapshotDigest` | same |
| O | Mutated `frozen_body` → consume 409 | same |
| P | Knowledge head drift / cross-user 404 | gates + matrix |
| Q | `expires_at` in the past → consume 409 | same |
| R | MATCH revoke → consume 403 | same |
| S | Re-grant MATCH → old snapshot still 409 | same |
| T | Idempotent remint same `snapshotId` | same |
| U | `PERSONAL_LEARNING` cannot create MATCH snapshot | same |
| V | Confirmed `persona.display_name` absent from MATCH body | same |
| W/X | Revise same key/body replay; different body 409 | same |
| Y | Fail-after-writes full rollback | same |
| Z | Concurrent confirm: one 200, one 409 | same |

`onboardingToTrustedKnowledgeMatrix` still confirms only an allow-listed predicate (`taste.self_hobbies`, `persona.gender`, or `taste.first_date_budget`) and requires `trustedClaims` size ≥ 1 plus a stored `frozen_body`.

## Backup

`scripts/m2-backup-restore-proof.sh` exits 2 with `CLEAR_BLOCKED` when the URL is missing or `createdb` fails. It creates a source database and a different restore database, refuses production-like names, seeds a synthetic revision head and frozen snapshot, dumps, restores, compares counts, and drops both in a trap. `postgres-flyway-it` runs it after the integration tests, using `TEST_DB_*`.

## H5

Knowledge and proposal screens show Chinese/English predicate titles and value summaries. Digest JSON sits in a diagnostic disclosure. Superseded, revoked, and expired claims render under 已失效, not under 已确认. Confirm and reject still send the live head, server digest, and idempotency key.

## Remaining limits

- Z covers concurrent confirm of one proposal. Separate races (answer-edit vs confirm, revoke vs snapshot create, delete vs snapshot create) remain residual engineering debt for a follow-up hardening pass if ChatGPT requires them before ACCEPTED.
- Restore proves an isolated engineering dump. It does not prove production encryption, retention, or RTO/RPO.
- Semantic Accuracy=`UNRESOLVED`. Product Effectiveness=`NOT_RUN`. Production Release=`NO-GO`. `publishesMatch=false`.
- V1–V29 migration files were not edited. No production database migration.
- M3/M4 surfaces are contract-only in `R10-M2-DATA-AND-API-CONTRACT.md`.
