# R10-M1-FINAL Audit Resolution

Status after this delivery (pending ChatGPT final audit): **`R10-M1_EXECUTION_COMPLETE_PENDING_FINAL_AUDIT`**  
Not `R10-M1_ACCEPTED`. Not merged to engineering mainline. M2 not started.

Baseline product commit before FINAL: `b72dbebb645de56bc4eb5468fdf93043c7f4dd8d`  
Docs tip before FINAL: `dfd1b60f687f54c5d645933972340467a1b25677`  
FINAL green CI: run `46866589144` @ `0ac37b815dd9aef7cae05725a840c55e12f56f10`

## Finding → fix map

| ID | Cause | Fix files | Tests / evidence |
| --- | --- | --- | --- |
| P0-01 Time semantics | GRANTED only checked `expiresAt`; `asOf` could rewind revoke | `PurposeConsentPolicy`, `PurposeConsent` (+`effectiveAt`), `PurposeConsentService.authorize` modes CURRENT/HISTORICAL/RECEIPT_INTEGRITY | Domain: not-yet-effective / expire boundary; IT: AS_OF_FORBIDDEN, HISTORICAL_UNVERIFIED |
| P0-02 Scope gate | `allowedDataScopes` stored but unused | `ConsentDataScope`, `ConsentConsumptionRequest`, `authorizeCurrentConsumption` | IT: empty/unknown/over-scope |
| P0-03 Receipt binding | Projection-only allow; weak receipt check | Unified bind in `authorizeCurrent` + `checkReceiptForNewConsumptionInternal` | IT: missing/stale/subject/purpose/digest/scope |
| P0-04 Identity / MATCH | MATCH skipped account; no eligibility contract | Account checks on all purposes; `ConsentEligibility` / `basicEligibility` | IT: deactivated consume; MATCH age incomplete → ACCOUNT_INELIGIBLE |
| P0-05 DEV isolation | `marked_dev` active in prod | `ConsentPolicyCatalog.requireMatchingGrantPolicy` + consume path `DEV_POLICY_FORBIDDEN` | Catalog productionRuntime + ProductIntegrationGate |
| Policy digest | `map()` overwrote stored digest | Keep `storedStatementDigest` vs `computedStatementDigest`; fail-closed | IT: corrupt digest grant denied |
| P1-01 Idempotent replay | Returned current projection only | `operationReceipt` + `currentConsent` + `replayed` | IT: grant→revoke→replay K1 |
| Revoke input | Client policy fields written into receipt | Server uses current projection / `server:revoke-without-prior-grant` | IT: malicious revoke fields ignored |
| P1-02 DB | Weak uniqueness / FK | **V28** (keep V27): unique version, FK current_receipt, GRANTED requires receipt, `effective_at` | Flyway blank + V27→V28 upgrade |
| Txn / concurrency | Success-path only | Fail-after-receipt probe + concurrent grants | `PurposeConsentHardeningIT` |
| Digest canonicalize | Quote-stripping | Closed `ConsentDataScope` enum; no lossy strip | `ConsentReceiptDigestTest` |
| H5 | Revoke required policy load | Revoke omits policy; stable op keys; no false success | `ConsentsPage.tsx` + Playwright |
| Browser E2E | Page/jump only | Real grant/revoke/refresh/policy-fail | `consents-center.spec.ts` + CI job `consents-browser-e2e` |

## Remaining OPEN (not falsely CLOSED)

| Item | Status |
| --- | --- |
| M2 knowledge module | Not started |
| M4 full bidirectional matching eligibility | Contract only (`matchingBasicEligible`) |
| M10 bilateral training dataset rebuild | Not started |
| Formal legal policy text | Still DEV/TEST; `legalComplianceCertified=false` |
| Production release / Semantic Accuracy / Product Effectiveness | NO-GO / UNRESOLVED / NOT_RUN |
| Qdrant | NOT_RUN until M4 vector use |

## M2 consumer contract (summary)

Use `PurposeConsentService.authorize(ConsentConsumptionRequest)` or `authorizeCurrentConsumption(...)`.

- **Pass:** `subjectUserId` from auth, `purpose`, non-empty `requiredDataScopes` (V5), optional expected receipt/version/digest, `mode`.
- **Do not pass:** client success flags; client `asOf` for CURRENT; peer-claimed subject.
- **Server owns:** clock, account status, policy integrity, receipt digest recompute, DEV/prod isolation.
- Status-only `checkConsumable` / GET views are **not** scoped consumption allows.
