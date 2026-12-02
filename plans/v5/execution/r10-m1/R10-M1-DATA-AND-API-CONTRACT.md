# R10-M1 Data & API Contract (as implemented + FINAL)

## Migrations

- **V27** (retained): `V27__v5_purpose_consent.sql` — four tables + DEV policies
- **V28** (FINAL): `V28__v5_purpose_consent_hardening.sql` — `effective_at`, unique `(user_id,purpose,consent_version)`, FK `current_receipt_id`, GRANTED requires receipt

MATCH remains exclusively in `matching_consent` (V13). No second MATCH authority table.

### DB vs app constraints

| Concern | DB | App |
| --- | --- | --- |
| One receipt per version | UNIQUE index | version++ under `UserLock` |
| Current points at receipt | FK | insert receipt then projection same txn |
| GRANTED has receipt | CHECK | policy deny `MISSING_RECEIPT` |
| Subject/purpose/digest/scope bind | — | `authorizeCurrent` |
| Time / DEV / policy integrity | — | service + catalog |

## Purposes

| Purpose | Writer | Status query | Scoped consumption |
| --- | --- | --- | --- |
| MATCH | legacy `/api/me/matching-consent` | GET consents | `authorize` CURRENT (consent + basic eligibility) |
| PERSONAL_LEARNING | `PUT /api/v5/me/consents/...` | GET / `checkConsumable` | `authorizeCurrentConsumption` |
| GLOBAL_MODEL_TRAINING | same | same | same |
| MODEL_PROCESSING | same | same | same (≠ V4 export) |

## M2+ consumption contract

```text
PurposeConsentService.authorize(ConsentConsumptionRequest)
PurposeConsentService.authorizeCurrentConsumption(userId, purpose, requiredScopes, context)
```

### Modes

| Mode | Use | Client `asOf` | Allow meaning |
| --- | --- | --- | --- |
| CURRENT | New data consume | **Forbidden** | May consume now |
| HISTORICAL | Point-in-time eval | Required | Historical fact only |
| RECEIPT_INTEGRITY | Receipt proof | Optional | Integrity ≠ current allow |

### Caller must supply

- `subjectUserId` from trusted auth (never peer claim)
- `purpose`
- For V5 CURRENT consume: non-empty `requiredDataScopes` ⊆ granted scopes
- Optional: `expectedReceiptId` / `expectedReceiptDigest` / `expectedConsentVersion`

### Caller must not supply / trust

- Client clock rewind for CURRENT
- Client-computed digests as authority
- Historical receipt alone as current allow
- DEV policy grants/consumes under production profile

### Server owns

- Clock, account status, policy stored/computed digests, receipt recompute, DEV isolation, UserLock + txn atomicity

### Deny reasons (selected)

`MISSING`, `REVOKED`, `EXPIRED`, `NOT_YET_EFFECTIVE`, `EMPTY_SCOPE`, `UNKNOWN_SCOPE`, `SCOPE_NOT_ALLOWED`, `MISSING_RECEIPT`, `RECEIPT_BINDING_MISMATCH`, `STALE_RECEIPT`, `SUBJECT_MISMATCH`, `PURPOSE_MISMATCH`, `ACCOUNT_INACTIVE`, `ACCOUNT_INELIGIBLE`, `DEV_POLICY_FORBIDDEN`, `POLICY_NOT_ALLOWED`, `POLICY_MISMATCH`, `AS_OF_FORBIDDEN`, `HISTORICAL_UNVERIFIED`, `MATCH_HISTORY_LIMITED`

### Eligibility (M1 basic / M4 expands)

`basicEligibility(userId)` → grant / revoke / consume account flags + matchingConsentPresent + matchingAgeEligible + matchingBasicEligible.  
Matching Consent ≠ Account Eligibility ≠ Matching Eligibility.

## HTTP APIs

| Method | Path | Notes |
| --- | --- | --- |
| GET | `/api/v5/me/consents` | Status views; `statusOnly=true` |
| GET | `/api/v5/me/consents/{purpose}` | Single |
| PUT | `/api/v5/me/consents/{purpose}` | `Idempotency-Key`; response includes `operationReceipt`, `currentConsent`, `replayed` |
| GET | `/api/v5/me/consent-policies/{purpose}` | Policy + stored/computed digests |

Grant requires policyVersion + statementDigest. Revoke may omit them (server authority).

## Receipt digest

`ConsentReceiptDigest` / `DIGEST_VERSION=v5-consent-digest-1` (documented; v1 body stable for V27 receipts). Scopes via closed `ConsentDataScope` enum — no quote-stripping.
