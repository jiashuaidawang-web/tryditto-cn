# Execution — M01 Build

Delivered on `feature/v5-engineering` (base `origin/master_agent_v4` @ `c101a04`):

1. Domain knowledge stubs + `KnowledgeTrust` gate tests.
2. `ProductIntegrationMode` V5_INTEGRATION_TEST / V5_SHADOW_TEST stubs; V5_PILOT/V5_SHADOW fail-closed.
3. `ModelGateway` facade over `LlmGateway` with purpose allowlist and paid-call kill switch.
4. H5 `/matching-consent` page + API client for existing `/api/me/matching-consent`.
5. Flyway `V26__v5_knowledge_foundation.sql` (evidence/claim/snapshot draft; empty consumers).

Verification:

- `mvn -pl aiditto-domain test -Dtest=ProductIntegrationModeTest,KnowledgeTrustTest`
- `mvn -pl aiditto-app -am test -Dtest=ModelGatewayTest -Dsurefire.failIfNoSpecifiedTests=false`

Production remains `LEGACY_ONLY` / NO-GO. No paid model calls. No matching enablement.
