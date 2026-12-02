# R10-M2 Data & API Contract

## Migrations

- **V26** retained: `v5_evidence`, `v5_claim`, `v5_knowledge_snapshot`
- **V29** new: provenance columns + `v5_knowledge_proposal`, `v5_knowledge_confirmation`, `v5_knowledge_revision_head`, `v5_knowledge_idempotency`, `v5_knowledge_mapping_version`
- V1–V28 unchanged

## Flows

| Flow | Trigger | Model |
| --- | --- | --- |
| `OnboardingConfirmFlow` | After authoritative onboarding answer write / complete | Deterministic mapping only |
| `ConfirmProposalFlow` | User confirm/reject | None |
| `TrustedSnapshotService` | POST match snapshot / consume-check | None |

## HTTP

| Method | Path | Notes |
| --- | --- | --- |
| GET | `/api/v5/me/knowledge/claims` | filters: dimension, confirmationState |
| GET | `/api/v5/me/knowledge/claims/{claimId}` | non-owner 404 |
| GET | `/api/v5/me/knowledge/proposals` | filter: state |
| GET | `/api/v5/me/knowledge/proposals/{id}` | `baseRevision` is the revision when the proposal was created. Confirm/reject body `baseRevision` must equal the current head from list `knowledgeRevision`. `proposalDigest` is immutable. |
| POST | `.../proposals/{id}/confirm` | `{baseRevision, proposalDigest}` + Idempotency-Key |
| POST | `.../proposals/{id}/reject` | same |
| POST | `/api/v5/me/knowledge/revise` | small-scope answer revise + re-ingest |
| GET | `/api/v5/me/knowledge/snapshots` | owner history |
| GET | `/api/v5/me/knowledge/snapshots/{id}` | owner history; not consumption proof |
| POST | `/api/v5/me/knowledge/snapshots/match` | create MATCH snapshot via `authorizeCurrentConsumption` |
| POST | `/api/v5/me/knowledge/snapshots/{id}/consume-check` | M4-oriented CURRENT re-check |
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
