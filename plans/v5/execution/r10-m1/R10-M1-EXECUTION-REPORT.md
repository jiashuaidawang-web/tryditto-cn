# R10-M1 Execution Report

Status target after green CI: **`R10-M1_EXECUTION_COMPLETE_PENDING_AUDIT`**  
Do **not** self-declare `R10-M1_ACCEPTED`. Do **not** merge into `feature/v5-engineering`.

## Commits / branch

| Item | Value |
| --- | --- |
| Start baseline | `26f3a2f535a2d638a81498a9f9168086f12533fe` |
| Final tested tip | `b72dbebb645de56bc4eb5468fdf93043c7f4dd8d` |
| Work branch | `feature/v5-r10-m1-identity-consent` |
| Worktree | `.worktrees/v5-r10-m1` |
| Architecture lock | `98dea7a` / `ditto-v5-architecture-v1.0` |
| V5 CI | **success** run [`46850251112`](https://github.com/jiashuaidawang-web/tryditto-cn/actions/runs/46850251112) |
| Formal status | **`R10-M1_EXECUTION_COMPLETE_PENDING_AUDIT`** (not self-ACCEPTED) |

## Production code delivered

### Domain (`aiditto-domain`)

- `ConsentPurpose`, `ConsentDenyReason`, `PurposeConsent`, `ConsentReceipt`
- `ConsentReceiptDigest`, `PurposeConsentPolicy`
- Tests: `PurposeConsentPolicyTest`, `ConsentReceiptDigestTest`
- `ErrorCode` additions: `IDEMPOTENCY_CONFLICT`, `MATCH_CONSENT_USE_LEGACY`, `CONSENT_POLICY_MISMATCH`, `CONSENT_REQUIRED`, `CONSENT_PURPOSE_MISMATCH`, `TRAINING_NOT_AUTHORIZED`

### App (`aiditto-app`)

- `V27__v5_purpose_consent.sql`
- `ConsentPolicyCatalog`, `PurposeConsentStore`, `PurposeConsentService`, `PurposeConsentController`
- `AccountLifecycleCoordinator` revokes writable V5 purposes on erase

### Frontend

- Route `/consents` → `ConsentsPage`
- Entries from `/you` and `/account`
- API client: `listPurposeConsents`, `getConsentPolicy`, `putPurposeConsent`
- Playwright draft: `web/e2e/consents-center.spec.ts` (**NOT_RUN** on V5 CI frontend job; build-only)

### CI

- `PurposeConsentIT` added to `-Dit.test` whitelist and `reject_missing_it.py`
- Flyway blank migrate checks extended to **V27** while retaining V26 knowledge + research-shadow forbid

## Local verification (pre-push)

| Check | Result |
| --- | --- |
| Domain consent unit tests | PASS (12 tests: ConsentPolicy + digest + purpose policy) |
| App compile (JDK 17) | PASS |
| Frontend `npm run build` | PASS |
| PurposeConsentIT on local PG | Exercised on V5 CI disposable Postgres (run `46850251112`) |
| Browser E2E | **NOT_RUN** (V5 CI frontend is build-only; `web/e2e/consents-center.spec.ts` authored) |

CI is the authoritative PostgreSQL IT + Flyway evidence surface for M1.

## Safety gates (unchanged)

- Semantic Accuracy=`UNRESOLVED`
- Product Effectiveness=`NOT_RUN`
- Production Release=`NO-GO`
- `publishesMatch=false`, `finalRecommendation=false`, `usableAsTrainingData=false`
- External real model calls=0; Embedding=0; formal training=0; prod migrate=0; V5 match publish=0
- Frozen solvers untouched; Flyway V1–V26 untouched

## M2 handoff interface

`PurposeConsentService`:

- `checkConsumable(userId, purpose, asOf)`
- `allows(...)`
- `checkReceiptForNewConsumption(...)`
- `getView` / `history` / current `consentVersion` + `receiptDigest`

Snapshots in M2 must bind purpose consent version; do not invent training samples in M1.
