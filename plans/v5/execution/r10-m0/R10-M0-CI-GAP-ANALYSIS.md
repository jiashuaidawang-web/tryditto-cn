# R10-M0 CI Gap Analysis (R09-45)

## Actual workflow

File: `.github/workflows/v4-ci.yml`  
Triggers (`push`): `master_agent_v4`, `feature/v4-*` listed branches — **no** `feature/v5-engineering`, **no** `feature/v5-r10-m0-rebaseline`.  
`pull_request`: only `master_agent_v4`.  
JDK: Temurin 17. Postgres service: `postgres:16` / DB `aiditto_s01_test`. Domain + app IT + frontend jobs exist for V4 branches.

## Coverage today

| Branch | Covered by v4-ci? |
| --- | --- |
| `feature/v5-engineering` | **No** |
| `feature/v5-r10-m0-rebaseline` | **No** |

## Minimal fix (pending approval — not applied in M0)

1. Add `feature/v5-engineering` and `feature/v5-r10-m*` (or explicit M0 branch) to `on.push.branches`.
2. Optionally allow PRs targeting `feature/v5-engineering`.
3. Keep JDK 17 + isolated `aiditto_s01_test`.
4. Do not lower S01 / paid-call gates in CI.

## Compensation until workflow change approved

Local/agent evidence under this directory:

- `mvn -pl aiditto-app -am compile` SUCCESS (JDK 17 via `MAVEN_SKIP_RC=1`)
- Targeted tests: ProductIntegrationModeTest, KnowledgeTrustTest, ModelGatewayTest
- Full `aiditto-domain` tests: 619 / 0 fail
- Frontend `npm ci` + `npm run build` SUCCESS

**Not compensation for:** GitHub Actions green check on this branch; Flyway against CI Postgres (local Docker absent).

## Release condition

Cannot treat local green as GitHub CI passed. Engineering merge to parent should require either CI branch coverage shipped **or** explicit owner-approved temporary exemption listing compensation commands — Cursor must not self-grant exemption.
