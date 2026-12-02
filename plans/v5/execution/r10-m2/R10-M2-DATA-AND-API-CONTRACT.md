# R10-M2 Data & API Contract

## Migrations

- **V26** retained: `v5_evidence`, `v5_claim`, `v5_knowledge_snapshot`
- **V29** new: provenance columns + `v5_knowledge_proposal`, `v5_knowledge_confirmation`, `v5_knowledge_revision_head`, `v5_knowledge_idempotency`, `v5_knowledge_mapping_version`
- **V30** `V30__v5_knowledge_authority_hardening.sql`: `v5_knowledge_snapshot.frozen_body`, `frozen_body_digest`, `knowledge_head_at_create`; `v5_claim.confirmation_id`; confirmation and proposal evidence-ref columns. V29 rows without lineage are not promoted to trusted MATCH facts.
- V1–V29 files unchanged

## Flows

| Flow | Trigger | Model |
| --- | --- | --- |
| `OnboardingConfirmFlow` | After authoritative onboarding answer write / complete | Deterministic mapping only |
| `ConfirmProposalFlow` | User confirm/reject | None. Paired `EvidenceRef` required. Fail-after-writes test hook rolls the transaction back. |
| `KnowledgeRevisionService` | `POST /revise` and explicit ingest | None. Idempotency ledger inside the user lock transaction. |
| `TrustedSnapshotService` | POST match snapshot / consume-check | None. Stores and replays `frozen_body`. MATCH predicates must pass `MatchProjectionWhitelist`. |

## HTTP

| Method | Path | Notes |
| --- | --- | --- |
| GET | `/api/v5/me/knowledge/claims` | filters: dimension, confirmationState |
| GET | `/api/v5/me/knowledge/claims/{claimId}` | non-owner 404 |
| GET | `/api/v5/me/knowledge/proposals` | filter: state |
| GET | `/api/v5/me/knowledge/proposals/{id}` | `baseRevision` is the revision when the proposal was created. Confirm/reject body `baseRevision` must equal the current head from list `knowledgeRevision`. `proposalDigest` is immutable. |
| POST | `.../proposals/{id}/confirm` | `{baseRevision, proposalDigest}` + Idempotency-Key |
| POST | `.../proposals/{id}/reject` | same |
| POST | `/api/v5/me/knowledge/revise` | `{questionId, value, expectedKnowledgeHead?}` + Idempotency-Key. Same key and body replays. Same key and different body → 409 `IDEMPOTENCY_CONFLICT`. |
| GET | `/api/v5/me/knowledge/snapshots` | owner history |
| GET | `/api/v5/me/knowledge/snapshots/{id}` | owner history; not consumption proof |
| POST | `/api/v5/me/knowledge/snapshots/match` | create MATCH snapshot via `authorizeCurrentConsumption`. Repeat of the same revision, consent version, and claim set returns the same `snapshotId`. Response includes `frozenBodyDigest`. `trustedClaims` are allow-listed only. `PERSONAL_LEARNING` cannot call this. |
| POST | `/api/v5/me/knowledge/snapshots/{id}/consume-check` | M4-oriented CURRENT re-check of frozen body, head, expiry, and MATCH consent version. Owner GET is history and is not consumption. |
| POST | `/api/v5/me/knowledge/ingest-onboarding` | explicit re-ingest |

## Errors

| Code | HTTP |
| --- | --- |
| `STALE_KNOWLEDGE` | 409 |
| `PROPOSAL_DIGEST_MISMATCH` | 409 |
| `IDEMPOTENCY_CONFLICT` | 409 |
| `EVIDENCE_CONTENT_CONFLICT` | 409 |
| `CONSENT_REQUIRED` | 403 |

## M1 consumption

- MATCH snapshot create/consume: `PurposeConsentService.authorizeCurrentConsumption(user, MATCH, emptyScopes, context)`
- Empty scopes required for MATCH (V5 scopes rejected on MATCH)
- Self knowledge read/confirm does **not** require MATCH or training consent
- `consentReceiptRef` for MATCH = `matching_consent:{userId}:v{version}` — no invented receiptId

## Digests

- Evidence / proposal / snapshot digests: `KnowledgeDigests` (`v5-*-digest-1`)
- Proposal body immutable per `proposal_id`
- Snapshot digest `v5-snapshot-digest-2` includes the frozen body and `match-projection-1`
- Proposal digest `v5-proposal-digest-3` uses paired evidence-ref lines, not independently sorted id and digest lists

## M3 / M4 consume contract (stable surface only; not implemented this milestone)

### M3 Message Ditto (contract only)

| May | Must not |
| --- | --- |
| Append new Evidence from an authoritative message source (`sourceType` other than onboarding must be verifiable before trust) | Mutate ACTIVE Claim rows directly |
| Create PENDING Proposal rows bound to paired `EvidenceRef`s | Confirm Claims without the user confirm path |
| Rely on the same revise / revoke / version head rules as onboarding | Treat refreshed `knowledgeRevision` alone as proof that old proposal deps are still valid |
| Use `POST .../proposals/{id}/confirm` after the user decides | Bypass `ConfirmProposalFlow` evidence re-verification |

User confirmation, rejection, answer revision, and knowledge invalidation remain the only write paths that change current MATCH-eligible Claims.

### M4 Relationship Intelligence (contract only)

| Step | Contract |
| --- | --- |
| Obtain current consumable knowledge | `POST /api/v5/me/knowledge/snapshots/match` then `POST .../snapshots/{id}/consume-check` |
| Verified payload | Response with `viewMode=VERIFIED_MATCH_SNAPSHOT`, `authorizesNewConsumption=true`, `verifiedMatchSnapshot=true`, and authoritative `frozenBody` |
| History vs consumption | Owner `GET` snapshots is `OWNER_HISTORY` / `authorizesNewConsumption=false` — never a consumption permit |
| Fail closed | Wrong owner, superseded, expired, digest mismatch, knowledge head drift, MATCH consent missing/version change → deny |
| After revoke or knowledge change | Remint a new MATCH snapshot under CURRENT consent; old ids stay historical and non-consumable |
| Assembly | M4 must not rebuild trusted knowledge from bare Claim/Evidence rows |

This milestone does not implement session extraction, embeddings, candidate discovery, relationship inference, or match publish.
