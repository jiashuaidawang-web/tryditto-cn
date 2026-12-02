# R10-M0 Engineering Baseline

| Item | Value |
| --- | --- |
| Parent branch | `feature/v5-engineering` |
| Parent SHA | `5e2f0e23a01995908a1ee68d0f6decdfde72410b` |
| Work branch | `feature/v5-r10-m0-rebaseline` |
| Architecture | V1.0 locked `98dea7abe36c993a94f17c40b77567fad0da7b5e` / `ditto-v5-architecture-v1.0` |
| R08-B | `71f0c3dbd7594b7de6a06882655c6a66bb9d7030` |
| Stack (pom) | Java release 17; Spring Boot 4.1.1; MyBatis-Plus 3.5.18; Flyway 12.4.0 (via Boot); PostgreSQL driver 42.7.13; JGraphT 1.5.3 |
| Agent host default `mvn` | `~/.mavenrc` forces JDK **21** — M0 verification used `MAVEN_SKIP_RC=1` + JDK 17.0.12 |
| LangChain4j / LangGraph4j | Present in BOM; not forced this round |
| Integration default | `LEGACY_ONLY` |
| Paid calls | `aiditto.model-gateway.paid-calls-enabled=false` |
| Prod profile | `application-prod.yml` forces LEGACY_ONLY + paid false |

## Frozen assets (unchanged vs parent)

See `frozen-files.txt` — WeekRunner / Scorer / MatchingSolver / BlossomMatcher / eng V26 digests match parent; no api/web business diffs in M0.
