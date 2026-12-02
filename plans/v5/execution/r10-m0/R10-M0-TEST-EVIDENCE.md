# R10-M0 Test Evidence

All commands run under JDK 17 with `MAVEN_SKIP_RC=1` from `api/` unless noted. Logs in this directory.

## Tooling

| Check | Result | Evidence |
| --- | --- | --- |
| `java -version` | 17.0.12 | `java-maven-jdk17.txt` |
| `mvn -version` (with skip rc) | Maven 3.9.16 / Java 17.0.12 | same |
| Default host mvn without skip | Java **21** via `~/.mavenrc` | noted |

## Backend

| Check | Command | Exit | Summary |
| --- | --- | --- | --- |
| Dependency tree | `mvn -DskipTests dependency:tree -pl aiditto-app -am` | 0 | Boot 4.1.1, MP 3.5.18, PG 42.7.13, Flyway 12.4.0, JGraphT 1.5.3 |
| Compile | `mvn -DskipTests compile -pl aiditto-app -am` | 0 | parent+domain+app SUCCESS ~13s |
| Targeted | `-Dtest=ProductIntegrationModeTest,ModelGatewayTest,KnowledgeTrustTest` | 0 | **7** tests, 0 fail / 0 err / 0 skip |
| Domain full | `mvn -B -pl aiditto-domain test` | 0 | **619** tests, 0 fail / 0 err / 0 skip |

### Not run (environment)

| Scope | Reason |
| --- | --- |
| App IT requiring `TEST_DB_URL` / Postgres | No local Docker/psql; port 5432 closed |
| Full `aiditto-app` test suite beyond ModelGatewayTest | DB-dependent ITs skipped intentionally |
| Live LLM / embedding | Forbidden; mock only |
| Production DB / Qdrant | Forbidden |

## Frontend

| Check | Result |
| --- | --- |
| Node / npm | v22.23.2 / 10.9.8 |
| Install | `npm ci` exit 0 |
| Build | `npm run build` (`tsc -b && vite build`) exit 0; `web/dist/` produced |
| Warning | chunk >500kB size warning only |

## Security gates (code + unit)

| Gate | Evidence |
| --- | --- |
| Default LEGACY_ONLY | `ProductIntegrationModeTest` + `application.yml` |
| V5_PILOT / V5_SHADOW / V4_PILOT reject parse | `ProductIntegrationModeTest` |
| Paid kill switch | `ModelGatewayTest.livePaidCallsFailClosedWhenKillSwitchOff` |
| Prod yaml | paid false, LEGACY_ONLY |
| Knowledge trust stub | `KnowledgeTrustTest` 2/2 |
