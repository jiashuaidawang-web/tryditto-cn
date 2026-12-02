# R10-M1 Acceptance Result

Formal status after green V5 CI push: **`R10-M1_EXECUTION_COMPLETE_PENDING_AUDIT`**  
Independent acceptance remains ChatGPT’s job. Not `R10-M1_ACCEPTED`.

## A-M1 checklist

| Requirement | Evidence |
| --- | --- |
| MATCH / PERSONAL_LEARNING / GLOBAL_MODEL_TRAINING independent | `PurposeConsentIT.scenarioMatrixAtoV` + domain tests |
| Same idempotency key different body → 409 | Scenario N in IT |
| UNKNOWN fail-closed | Scenarios A/T + MATCH legacy path |
| MATCH not dual-written | Scenario U → `MATCH_CONSENT_USE_LEGACY` |
| Server receipt digest | `ConsentReceiptDigest` + DB evidence IT |
| H5 `/consents` | `ConsentsPage` + build |
| CI whitelist includes new IT | `v5-ci.yml` + `reject_missing_it.py` |

## Scenarios A–V

All implemented in `PurposeConsentIT.scenarioMatrixAtoV` (must execute on CI PG):

| ID | Intent | Asserted in IT |
| --- | --- | --- |
| A | Defaults UNKNOWN | yes |
| B | MATCH only via legacy | yes |
| C | Learning only | yes |
| D | Training independent | yes |
| E | Revoke training; MATCH unchanged | yes |
| F | Revoke learning; others unchanged | yes |
| G | MATCH revoke blocks MATCH consume | yes |
| H | Re-grant new version | yes |
| I | Old receipt cannot bypass revoke | yes |
| J | Cross-user isolation | yes |
| K | Unauthenticated 401 | yes |
| L | Inactive/deleting blocked | yes |
| M | Idempotent replay | yes |
| N | Idempotency conflict 409 | yes |
| O | Per-user idempotency isolation | yes |
| P | Concurrent grant/revoke consistency | yes |
| Q | No half-written projection | yes |
| R | Bad policy version rejected | yes |
| S | Bad statement digest rejected | yes |
| T | Fail-closed consume after revoke | yes |
| U | MATCH V5 PUT refused | yes |
| V | No training still allows MATCH manage | yes |

## Risk mapping (not falsely CLOSED)

| Risk | M1 implemented | Not yet | Blocks prod? |
| --- | --- | --- | --- |
| R09-14 | Write idempotency + 409 | Broader NEW APIs in later Ms | Yes until all NEW writers covered |
| R09-15 | Independent purpose records + tests | Bilateral training consume (M10) | Yes for train/learn |
| R09-32 | Server receipt digest on write | M10 consume-time binding full path | Yes for training |
| R09-21 | Revoke + erase hooks recorded | Full production erasure scope | Yes (`OPEN_DECISION-ERASURE-SCOPE`) |
| R09-24 | Gate API present | Dataset asOf rebuild (M10) | Yes for train |

## CI evidence

| Field | Value |
| --- | --- |
| runId | `46850251112` |
| testedCommit | `b72dbebb645de56bc4eb5468fdf93043c7f4dd8d` |
| URL | https://github.com/jiashuaidawang-web/tryditto-cn/actions/runs/46850251112 |
| Job conclusion | **success** (domain, postgres-flyway-it incl. PurposeConsentIT whitelist path, frontend-build, safety-gates) |
| Prior failed attempt | `46849001067` @ `e543bec` (Flyway V27); fixed in `b72dbeb` |

## Frontend E2E

`web/e2e/consents-center.spec.ts` authored; **NOT_RUN** under current V5 CI frontend-build job.
