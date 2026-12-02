# R10-M1 Acceptance Result

Formal status after FINAL hardening + green V5 CI: **`R10-M1_EXECUTION_COMPLETE_PENDING_FINAL_AUDIT`**  
Independent final acceptance remains ChatGPT’s job. Not `R10-M1_ACCEPTED`.

Prior (pre-FINAL) status: `R10-M1_EXECUTION_COMPLETE_PENDING_AUDIT` → audit `R10-M1_CHANGES_REQUIRED`.

## A-M1 + FINAL checklist

| Requirement | Evidence |
| --- | --- |
| MATCH / PERSONAL_LEARNING / GLOBAL_MODEL_TRAINING independent | `PurposeConsentIT` + domain tests |
| Scoped consumption gate (not purpose-only) | `PurposeConsentHardeningIT.negativeGatesAndIdempotentReplay` |
| Current vs historical vs receipt-integrity contracts | `PurposeConsentService.authorize` |
| Authoritative receipt binding | Hardening IT + V28 FK/unique |
| Idempotent replay returns operation receipt | grant→revoke→replay in IT |
| DEV policy production isolation | `ConsentPolicyCatalog` + gate helper |
| Policy stored vs computed digest | Hardening IT corrupt digest |
| Real txn rollback | `transactionRollsBackOrphanReceipt` |
| H5 revoke without policy load | `ConsentsPage` + Playwright |
| Browser business E2E | CI job `consents-browser-e2e` |
| CI whitelist | `v5-ci.yml` + `reject_missing_it.py` (`PurposeConsentHardeningIT`) |
| Flyway V27 retained + V28 | blank migrate + V27→V28 upgrade path |

## Risk mapping (not falsely CLOSED)

| Risk | M1 FINAL | Still open |
| --- | --- | --- |
| R09-14 idempotency | Replay contract fixed | Later NEW writers |
| R09-15 purpose independence | Write + single-subject consume | Bilateral M10 |
| R09-32 receipt binding | Current consume binds receipt | Dataset rebuild M10 |
| Account / MATCH eligibility | Basic contract | Full M4 bidirectional |
| Formal legal text | Fail-closed on DEV in prod | Legal approval OPEN |

## Hard gates (unchanged)

- Semantic Accuracy = **UNRESOLVED**
- Product Effectiveness = **NOT_RUN**
- Production Release = **NO-GO**
- `publishesMatch=false`, `finalRecommendation=false`, `usableAsTrainingData=false`
- External real model / Embedding / formal training / prod migrate / V5 match publish = 0

## CI evidence (FINAL)

| Field | Value |
| --- | --- |
| runId | `46866589144` |
| testedCommit | `0ac37b815dd9aef7cae05725a840c55e12f56f10` |
| URL | https://github.com/jiashuaidawang-web/tryditto-cn/actions/runs/46866589144 |
| Jobs | domain-compile-tests, postgres-flyway-it (incl. PurposeConsentIT + PurposeConsentHardeningIT + V28 Flyway), frontend-build, **consents-browser-e2e**, safety-gates-report — all **success** |
| Prior green (pre-FINAL product) | `46850251112` @ `b72dbeb` |
| Prior FINAL attempt (INSERT bug) | `46853730553` @ `b1d6c62` |
