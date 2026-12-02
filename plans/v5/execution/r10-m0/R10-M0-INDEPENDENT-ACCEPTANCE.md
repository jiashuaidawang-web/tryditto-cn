# R10-M0 Independent Acceptance

Status: **`R10-M0_ACCEPTED_WITH_RECORDED_LIMITATIONS`**  
Scope: engineering baseline for V5 product R&D only.  
Does **not** mean semantic accuracy, product effectiveness, or production release acceptance.

## Authority

| Role | Action |
| --- | --- |
| ChatGPT | Independent audit of Jobs/logs/workflow/Flyway scripts; conditional acceptance with recorded limitations |
| Project Owner | This task authorizes M0 integration into `feature/v5-engineering` and confirms Qdrant is not an M0 blocker |

Architecture lock remains: `98dea7abe36c993a94f17c40b77567fad0da7b5e` / tag `ditto-v5-architecture-v1.0`.

## Successful verification used for acceptance

| Field | Value |
| --- | --- |
| testedCommit | `38a6b7e4835d709c69a0630826621f8b4790d1fa` |
| runId | `46845079048` |
| URL | https://github.com/jiashuaidawang-web/tryditto-cn/actions/runs/46845079048 |
| Jobs | domain-compile-tests, postgres-flyway-it, frontend-build, safety-gates-report — all **success** |

Prior evidence retained:

- Local PARTIAL receipt `75f7ff7`
- First green core CI `d45bcbc` / run `46838563130` (pre-hardening)
- Hardening attempt failure `10cac74` / run `46844261657` (parse-url bug; fixed)
- Qdrant attempt `bdf0060` / run `46837519099` job `143309528365`

## ChatGPT audit conclusions absorbed

- Domain tests 619 passed; App IT 120 passed; safety subset passed (on audited green runs).
- PostgreSQL isolation + 27 Flyway migrations ending at eng V26 + validate passed.
- Frontend build passed.
- First Qdrant job failure root cause: **Maven Central HTTP 429** (Spring Boot parent POM download). Qdrant container was up; `V4QdrantIsolationIT` was **NOT_RUN**. Not a vector-business logic failure; also **not** a vector-test pass.

## Recorded limitations

| Item | Status | Mandatory follow-up |
| --- | --- | --- |
| Qdrant isolation IT | `DECLARED_NOT_EXECUTED` / NOT_RUN | Before first vector capability use; **no later than R10-M4 exit**. Keep prior failure evidence. Cannot permanently remove. |
| Match Lab E2E | `DECLARED_NOT_EXECUTED` / NOT_RUN | Remain on V4 CI; V5 product pages get e2e in later product milestones |
| Production Flyway history | `NOT_VERIFIED` | Do not claim all prod DBs compatible |
| Full original CI coverage | Not fully restored | V5 CI covers eng gates; V4 lab/e2e not claimed as restored on V5 |
| Call counters | Not `MEASURED_ZERO` | CONFIG_VERIFIED / DECLARED_NOT_EXECUTED only; no runtime ledger |

## Safety evidence classes (CI)

- `paid_model_calls` → `CONFIG_VERIFIED_DEFAULT_FALSE`
- `production_match_publish` → `CONFIG_VERIFIED_FAIL_CLOSED`
- `formal_training` / `real_embedding_calls` → `DECLARED_NOT_EXECUTED`
- Flyway disposable reset → `TEST_VERIFIED` under GitHub Actions V5 CI identity + `aiditto_s01_test` only
- Guard negatives → `TEST_VERIFIED` (`ci/v5/test_flyway_guard_negatives.py`)

## Unclosed product/research risks

Semantic Accuracy=`UNRESOLVED` · Product Effectiveness=`NOT_RUN` · Production Release=`NO-GO` · `publishesMatch=false` · `finalRecommendation=false` · `usableAsTrainingData=false` · R09-01…43 largely OPEN · R09-44 prod history NOT_VERIFIED.

## Next

Candidate: **R10-M1** Identity, Eligibility & Purpose-specific Consent.  
Requires a separate formal start prompt. Do **not** resume old M02. Do not start M1 business code from this acceptance.
