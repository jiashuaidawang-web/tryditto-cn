# R10-M1 Data & API Contract (as implemented)

## Migration

- File: `api/aiditto-app/src/main/resources/db/migration/V27__v5_purpose_consent.sql`
- Tables:
  - `v5_consent_policy` — server policies (DEV/TEST marked)
  - `v5_purpose_consent` — current projection `(user_id, purpose)`
  - `v5_consent_receipt` — append-only receipts + server `receipt_digest`
  - `v5_consent_idempotency` — `(user_id, purpose, idempotency_key)` unique

MATCH remains exclusively in `matching_consent` (V13).

## Purposes

| Purpose | Writer | Consumer gate |
| --- | --- | --- |
| MATCH | legacy `/api/me/matching-consent` | `MatchingConsentService` / `ConsentPolicy.allows` |
| PERSONAL_LEARNING | `PUT /api/v5/me/consents/PERSONAL_LEARNING` | `PurposeConsentService.checkConsumable` |
| GLOBAL_MODEL_TRAINING | `PUT /api/v5/me/consents/GLOBAL_MODEL_TRAINING` | same |
| MODEL_PROCESSING | `PUT /api/v5/me/consents/MODEL_PROCESSING` | same (not V4 export) |

Default scopes (policy-seeded, not “all data”):

- PERSONAL_LEARNING: `own_profile_features`, `own_feedback`, `own_learning_events`
- GLOBAL_MODEL_TRAINING: `own_decision_features`, `own_exposure`, `own_feedback`
- MODEL_PROCESSING: `own_profile_text`, `own_questionnaire`

## APIs

| Method | Path | Notes |
| --- | --- | --- |
| GET | `/api/v5/me/consents` | Includes MATCH read-only projection + V5 purposes |
| GET | `/api/v5/me/consents/{purpose}` | Single purpose |
| PUT | `/api/v5/me/consents/{purpose}` | Requires `Idempotency-Key`; MATCH → `409 MATCH_CONSENT_USE_LEGACY` |
| GET | `/api/v5/me/consent-policies/{purpose}` | Current DEV/TEST policy text + digest for grant UX |

Reuse unchanged: `GET/POST/DELETE /api/me/matching-consent`, `GET /api/me`.

## Receipt digest

Server SHA-256 over canonical fields (`ConsentReceiptDigest`). Client-supplied digest is never authority. Grant requires matching server policy `statementDigest`.

## Fail-closed

Missing / UNKNOWN / REVOKED / EXPIRED / account inactive / purpose mismatch → deny consumption.
