package cn.aiditto.it;

import cn.aiditto.admin.config.RuntimeConfigResolver;
import cn.aiditto.ditto.BudgetLedger;
import cn.aiditto.gateway.ModelGatewayProperties;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import tools.jackson.databind.JsonNode;

import java.net.URI;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Instant;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;

/**
 * ADMIN-01 control-plane counterexamples A–AG (practical subset in one IT class).
 */
class AdminControlPlaneIT extends ApiIT {
    private static final String BOOTSTRAP_USER = "admin01_super";
    private static final String BOOTSTRAP_PASS = "Admin01-Bootstrap!";

    @Autowired RuntimeConfigResolver resolver;
    @Autowired BudgetLedger ledger;
    @Autowired ModelGatewayProperties gateway;

    @DynamicPropertySource
    static void adminProps(DynamicPropertyRegistry r) {
        r.add("aiditto.admin.bootstrap-enabled", () -> "true");
        r.add("aiditto.admin.bootstrap-username", () -> BOOTSTRAP_USER);
        r.add("aiditto.admin.bootstrap-password", () -> BOOTSTRAP_PASS);
        r.add("aiditto.admin.environment", () -> "ci");
        r.add("aiditto.integration.environment", () -> "ci");
        r.add("aiditto.admin.max-login-failures", () -> "3");
        r.add("aiditto.admin.lockout-minutes", () -> "15");
    }

    @BeforeEach
    void bootstrapSuperAdmin() {
        Resp boot = adminCall("POST", "/api/v5/admin/auth/bootstrap", Map.of("force", true), null, null);
        assertThat(boot.status()).as("%s", boot.body()).isIn(200, 201);
        gateway.setPaidCallsEnabled(false);
        jdbc.update("UPDATE v5_admin_config_item SET current_version = NULL");
        jdbc.update("DELETE FROM v5_admin_config_release");
        jdbc.update("DELETE FROM v5_admin_config_version");
        jdbc.update("DELETE FROM v5_admin_idempotency");
        resolver.clearCache();
    }

    @Test
    void userTokenCannotAccessAdminAndUnauthenticatedIs401() {
        String userToken = login(randomPhone());
        Resp withUser = adminCall("GET", "/api/v5/admin/me", null, userToken, null);
        assertThat(withUser.status()).as("%s", withUser.body()).isIn(401, 403);
        Resp anon = adminCall("GET", "/api/v5/admin/me", null, null, null);
        assertThat(anon.status()).isEqualTo(401);
    }

    @Test
    void disabledAdminRejectedAndReadOnlyCannotPublish() {
        String superToken = adminLogin(BOOTSTRAP_USER, BOOTSTRAP_PASS);
        String readUser = "readonly_" + UUID.randomUUID().toString().substring(0, 8);
        String readPass = "ReadOnly-Pass1!";
        Resp created = adminCall("POST", "/api/v5/admin/administrators",
                Map.of("username", readUser, "displayName", "RO", "password", readPass,
                        "roles", List.of("READ_ONLY")),
                superToken, "iam-ro-1");
        assertThat(created.status()).as("%s", created.body()).isEqualTo(200);
        long adminId = created.body().get("adminId").asLong();

        String readToken = adminLogin(readUser, readPass);
        Map<String, Object> draftBody = Map.of("payload", Map.of("value", 4), "changeReason", "it");
        Resp draft = adminCall("POST", "/api/v5/admin/configs/ditto.message.max_turns/drafts",
                draftBody, readToken, "ro-draft");
        assertThat(draft.status()).isEqualTo(403);

        Resp disabled = adminCall("PATCH", "/api/v5/admin/administrators/" + adminId,
                Map.of("status", "DISABLED"), superToken, "iam-disable-1");
        assertThat(disabled.status()).as("%s", disabled.body()).isEqualTo(200);
        assertThat(disabled.body().get("status").asString()).isEqualTo("DISABLED");
        String stored = jdbc.queryForObject(
                "SELECT status FROM v5_admin_principal WHERE admin_id = ?", String.class, adminId);
        assertThat(stored).isEqualTo("DISABLED");
        Resp loginDisabled = adminCall("POST", "/api/v5/admin/auth/login",
                Map.of("username", readUser, "password", readPass), null, null);
        assertThat(loginDisabled.status()).as("%s", loginDisabled.body()).isIn(401, 403);
    }

    @Test
    void noBudgetPermCannotReviseAndSecurityAuditorCannotPublish() {
        String superToken = adminLogin(BOOTSTRAP_USER, BOOTSTRAP_PASS);
        String aiUser = "ai_" + UUID.randomUUID().toString().substring(0, 8);
        createAdmin(superToken, aiUser, "AiPass-1234!", List.of("AI_CONFIG_ADMIN"), "iam-ai");
        String aiToken = adminLogin(aiUser, "AiPass-1234!");
        ledger.openDevBudget("bk_admin_ai", 1, 1000, "DEV_TEST_ADMIN_IT", Instant.now());
        Resp revise = adminCall("POST", "/api/v5/admin/budget-accounts/bk_admin_ai/revise-limit",
                Map.of("expectedBudgetVersion", 1, "newLimit", 500, "reason", "ADMIN_IT"),
                aiToken, "rev-ai");
        assertThat(revise.status()).isEqualTo(403);

        String auditor = "aud_" + UUID.randomUUID().toString().substring(0, 8);
        createAdmin(superToken, auditor, "AudPass-1234!", List.of("SECURITY_AUDITOR"), "iam-aud");
        String audToken = adminLogin(auditor, "AudPass-1234!");
        Resp draft = adminCall("POST", "/api/v5/admin/configs/ditto.message.max_turns/drafts",
                Map.of("payload", Map.of("value", 5), "changeReason", "no"), audToken, "aud-draft");
        assertThat(draft.status()).isEqualTo(403);
    }

    @Test
    void proxyConsentConfirmEndpointsAbsentAndHardBan() {
        String token = adminLogin(BOOTSTRAP_USER, BOOTSTRAP_PASS);
        assertThat(adminCall("POST", "/api/v5/admin/users/1/consents/grant", Map.of(), token, "ban-1").status())
                .isIn(403, 404);
        assertThat(adminCall("POST", "/api/v5/admin/users/1/knowledge/confirm", Map.of(), token, "ban-2").status())
                .isIn(403, 404);
        assertThat(adminCall("POST", "/api/v5/admin/sql", Map.of("q", "select 1"), token, "ban-3").status())
                .isIn(403, 404);
        assertThat(adminCall("POST", "/api/v5/admin/http-proxy", Map.of("url", "https://example.com"), token, "ban-4").status())
                .isIn(403, 404);
        assertThat(adminCall("POST", "/api/v5/admin/tasks/ditto/sessions/ds_x/restore", Map.of(), token, "ban-5").status())
                .isEqualTo(403);
    }

    @Test
    void secretsNotEchoedIllegalCredentialAndSsrfRejected() {
        String token = adminLogin(BOOTSTRAP_USER, BOOTSTRAP_PASS);
        Resp providers = adminCall("GET", "/api/v5/admin/providers", null, token, null);
        assertThat(providers.status()).isEqualTo(200);
        String text = providers.body().toString();
        assertThat(text).doesNotContain("sk-").doesNotContain("api_key_value");

        Resp badCred = adminCall("POST", "/api/v5/admin/providers", Map.of(
                "providerId", "badcred",
                "providerName", "Bad",
                "baseUrl", "https://api.longcat.chat/openai/v1",
                "credentialRef", "AWS_SECRET"), token, "prov-bad-cred");
        assertThat(badCred.status()).isIn(400, 422);

        Resp ssrf = adminCall("POST", "/api/v5/admin/providers", Map.of(
                "providerId", "ssrf",
                "providerName", "SSRF",
                "baseUrl", "http://169.254.169.254/",
                "credentialRef", "DITTO_LONGCAT_API_KEY"), token, "prov-ssrf");
        assertThat(ssrf.status()).isEqualTo(400);
        assertThat(ssrf.code()).isEqualTo("SSRF_DENIED");
    }

    @Test
    void draftNotConsumedPublishCasIdempotencyRollbackAndResolver() {
        String token = adminLogin(BOOTSTRAP_USER, BOOTSTRAP_PASS);
        int before = resolver.maxTurns();
        Resp draft = adminCall("POST", "/api/v5/admin/configs/ditto.message.max_turns/drafts",
                Map.of("payload", Map.of("value", 3), "changeReason", "draft"), token, "cfg-d1");
        assertThat(draft.status()).as("%s", draft.body()).isEqualTo(200);
        int draftVersion = draft.body().get("version").asInt();
        assertThat(resolver.maxTurns()).isEqualTo(before);

        Resp badExpected = adminCall("POST", "/api/v5/admin/configs/ditto.message.max_turns/publish",
                Map.of("expectedVersion", 99, "draftVersion", draftVersion, "changeReason", "bad"),
                token, "cfg-pub-bad");
        assertThat(badExpected.status()).isEqualTo(409);
        assertThat(badExpected.code()).isEqualTo("CONFIG_VERSION_CONFLICT");

        Resp pub = adminCall("POST", "/api/v5/admin/configs/ditto.message.max_turns/publish",
                Map.of("expectedVersion", 0, "draftVersion", draftVersion, "changeReason", "set-3"),
                token, "cfg-pub-1");
        assertThat(pub.status()).as("%s", pub.body()).isEqualTo(200);
        assertThat(resolver.maxTurns()).isEqualTo(3);

        Resp sameIdem = adminCall("POST", "/api/v5/admin/configs/ditto.message.max_turns/publish",
                Map.of("expectedVersion", 0, "draftVersion", draftVersion, "changeReason", "set-3"),
                token, "cfg-pub-1");
        assertThat(sameIdem.status()).isEqualTo(200);
        assertThat(sameIdem.body().get("releaseId").asString()).isEqualTo(pub.body().get("releaseId").asString());

        Resp conflictIdem = adminCall("POST", "/api/v5/admin/configs/ditto.message.max_turns/publish",
                Map.of("expectedVersion", 0, "draftVersion", draftVersion, "changeReason", "other"),
                token, "cfg-pub-1");
        assertThat(conflictIdem.status()).isEqualTo(409);
        assertThat(conflictIdem.code()).isEqualTo("IDEMPOTENCY_CONFLICT");

        String releaseId = pub.body().get("releaseId").asString();
        Resp rb = adminCall("POST", "/api/v5/admin/releases/" + releaseId + "/rollback",
                Map.of("changeReason", "rollback-it"), token, "cfg-rb-1");
        assertThat(rb.status()).as("%s", rb.body()).isEqualTo(200);
        assertThat(rb.body().get("releaseId").asString()).isNotEqualTo(releaseId);
        assertThat(rb.body().get("version").asInt()).isNotEqualTo(draftVersion);

        resolver.clearCache();
        assertThat(resolver.maxTurns()).isEqualTo(3);
    }

    @Test
    void publishThenDittoOpenConsumesMaxTurnsAndDisableSessions() {
        String token = adminLogin(BOOTSTRAP_USER, BOOTSTRAP_PASS);
        publishInt(token, "ditto.message.max_turns", 2, "turns-2");
        String user = login(randomPhone());
        Resp open = dittoOpen(user, "admin-open-1");
        assertThat(open.status()).as("%s", open.body()).isEqualTo(201);
        assertThat(open.body().get("maxTurns").asInt()).isEqualTo(2);

        publishBool(token, "ditto.message.new_sessions_allowed", false, "sess-off");
        Resp blocked = dittoOpen(user, "admin-open-2");
        assertThat(blocked.status()).isEqualTo(403);
    }

    @Test
    void hardGatePaidCallsStayZeroAndHardGateConfigRejected() {
        String token = adminLogin(BOOTSTRAP_USER, BOOTSTRAP_PASS);
        gateway.setPaidCallsEnabled(false);
        Resp connect = adminCall("POST", "/api/v5/admin/providers/longcat/connect-tests",
                Map.of(), token, "connect-1");
        assertThat(connect.status()).as("%s", connect.body()).isEqualTo(200);
        assertThat(connect.body().get("providerTransportAttempts").asInt()).isEqualTo(0);
        assertThat(connect.body().get("liveSocketOpened").asBoolean()).isFalse();

        Resp paid = adminCall("POST", "/api/v5/admin/configs/ditto.message.execution_mode_policy/drafts",
                Map.of("payload", Map.of("paidCallsEnabled", true), "changeReason", "no"),
                token, "hg-1");
        assertThat(paid.status()).isIn(403, 422);

        Resp pilot = adminCall("POST", "/api/v5/admin/configs/ditto.message.execution_mode_policy/drafts",
                Map.of("payload", Map.of("integrationMode", "V5_PILOT", "value", Map.of()), "changeReason", "no"),
                token, "hg-2");
        assertThat(pilot.status()).isEqualTo(403);
    }

    @Test
    void budgetReviseDoesNotResetConsumedAndUnknownUncleared() {
        String token = adminLogin(BOOTSTRAP_USER, BOOTSTRAP_PASS);
        String key = "bk_admin_rev";
        ledger.openDevBudget(key, 1, 1000, "DEV_TEST_ADMIN_IT", Instant.now());
        jdbc.update("UPDATE v5_budget_account SET consumed_tokens = 40, unknown_tokens = 7 WHERE budget_key = ?", key);
        Resp revise = adminCall("POST", "/api/v5/admin/budget-accounts/" + key + "/revise-limit",
                Map.of("expectedBudgetVersion", 1, "newLimit", 50, "reason", "ADMIN_LOWER"),
                token, "bud-1");
        assertThat(revise.status()).as("%s", revise.body()).isEqualTo(200);
        assertThat(revise.body().get("consumedTokens").asLong()).isEqualTo(40L);
        assertThat(revise.body().get("unknownTokens").asLong()).isEqualTo(7L);
        assertThat(revise.body().get("limitTokens").asLong()).isEqualTo(50L);

        Resp noReason = adminCall("POST", "/api/v5/admin/budget-accounts/" + key + "/revise-limit",
                Map.of("expectedBudgetVersion", 2, "newLimit", 60),
                token, "bud-2");
        assertThat(noReason.status()).isIn(400, 422);

        Resp stale = adminCall("POST", "/api/v5/admin/budget-accounts/" + key + "/revise-limit",
                Map.of("expectedBudgetVersion", 1, "newLimit", 60, "reason", "ADMIN_STALE"),
                token, "bud-3");
        assertThat(stale.status()).isEqualTo(409);
    }

    @Test
    void overviewSafetyAuditAndLiveVerifiedRejected() {
        String token = adminLogin(BOOTSTRAP_USER, BOOTSTRAP_PASS);
        Resp overview = adminCall("GET", "/api/v5/admin/overview", null, token, null);
        assertThat(overview.status()).isEqualTo(200);
        assertThat(overview.body().get("publishesMatch").asBoolean()).isFalse();
        assertThat(overview.body().get("productionRelease").asString()).isEqualTo("NO-GO");
        assertThat(overview.body().get("semanticAccuracy").asString()).isEqualTo("UNRESOLVED");

        Resp gates = adminCall("GET", "/api/v5/admin/safety-gates", null, token, null);
        assertThat(gates.status()).isEqualTo(200);
        assertThat(gates.body().get("productionRelease").asString()).isEqualTo("NO-GO");

        Resp audit = adminCall("GET", "/api/v5/admin/audit-events?limit=20", null, token, null);
        assertThat(audit.status()).isEqualTo(200);
        assertThat(audit.body().toString().toLowerCase()).doesNotContain(BOOTSTRAP_PASS.toLowerCase());

        Resp live = adminCall("PATCH", "/api/v5/admin/models/longcat-2.5",
                Map.of("capabilities", List.of(Map.of("protocol", "OPENAI_CHAT_COMPLETIONS",
                        "capability", "chat", "status", "LIVE_VERIFIED"))),
                token, "model-live");
        assertThat(live.status()).isIn(400, 422);
    }

    @Test
    void costLedgerDoesNotCoerceUnavailableToZero() {
        String token = adminLogin(BOOTSTRAP_USER, BOOTSTRAP_PASS);
        String key = "bk_admin_cost";
        Instant now = Instant.now();
        ledger.openDevBudget(key, 1, 500, "DEV_TEST_ADMIN_IT", now);
        String logical = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef";
        BudgetLedger.Reservation reserved = ledger.reserve(new BudgetLedger.Reserve(
                "res_admin_cost", logical, key, "run_admin_cost", 20,
                "ditto.chat", 1L, "ONBOARDING_EXTEND", logical,
                "ditto-chat-prompt-1", "ditto-routing-1", "offline-stub", "offline-stub-1", "ditto.chat"), now);
        ledger.markDispatched(reserved.reservationId(), now);
        ledger.settle(reserved.reservationId(), 5, 5, "OK", now);

        Resp cost = adminCall("GET", "/api/v5/admin/cost-ledger", null, token, null);
        assertThat(cost.status()).isEqualTo(200);
        assertThat(cost.body().isArray()).isTrue();
        boolean found = false;
        for (int i = 0; i < cost.body().size(); i++) {
            JsonNode row = cost.body().get(i);
            String status = row.get("price_status") != null ? row.get("price_status").asString()
                    : row.path("priceStatus").asString();
            if ("UNAVAILABLE".equals(status)) {
                found = true;
                JsonNode micros = row.get("cost_micros") == null ? row.get("costMicros") : row.get("cost_micros");
                assertThat(micros == null || micros.isNull()).as("%s", row).isTrue();
                assertThat(row.toString()).doesNotContain("\"costMicros\":0");
                assertThat(row.toString()).doesNotContain("\"cost_micros\":0");
            }
        }
        assertThat(found).isTrue();
    }

    private void createAdmin(String superToken, String username, String password, List<String> roles, String idem) {
        Resp created = adminCall("POST", "/api/v5/admin/administrators",
                Map.of("username", username, "displayName", username, "password", password, "roles", roles),
                superToken, idem);
        assertThat(created.status()).as("%s", created.body()).isEqualTo(200);
    }

    private String adminLogin(String username, String password) {
        Resp login = adminCall("POST", "/api/v5/admin/auth/login",
                Map.of("username", username, "password", password), null, null);
        assertThat(login.status()).as("%s", login.body()).isEqualTo(200);
        return login.body().get("token").asString();
    }

    private void publishInt(String token, String key, int value, String idem) {
        Resp draft = adminCall("POST", "/api/v5/admin/configs/" + key + "/drafts",
                Map.of("payload", Map.of("value", value), "changeReason", idem), token, idem + "-d");
        assertThat(draft.status()).as("%s", draft.body()).isEqualTo(200);
        Integer current = jdbc.queryForObject(
                "SELECT current_version FROM v5_admin_config_item WHERE config_key = ?", Integer.class, key);
        int expected = current == null ? 0 : current;
        Resp pub = adminCall("POST", "/api/v5/admin/configs/" + key + "/publish",
                Map.of("expectedVersion", expected, "draftVersion", draft.body().get("version").asInt(),
                        "changeReason", idem),
                token, idem + "-p");
        assertThat(pub.status()).as("%s", pub.body()).isEqualTo(200);
        resolver.clearCache();
    }

    private void publishBool(String token, String key, boolean value, String idem) {
        Resp draft = adminCall("POST", "/api/v5/admin/configs/" + key + "/drafts",
                Map.of("payload", Map.of("value", value), "changeReason", idem), token, idem + "-d");
        assertThat(draft.status()).as("%s", draft.body()).isEqualTo(200);
        Integer current = jdbc.queryForObject(
                "SELECT current_version FROM v5_admin_config_item WHERE config_key = ?", Integer.class, key);
        int expected = current == null ? 0 : current;
        Resp pub = adminCall("POST", "/api/v5/admin/configs/" + key + "/publish",
                Map.of("expectedVersion", expected, "draftVersion", draft.body().get("version").asInt(),
                        "changeReason", idem),
                token, idem + "-p");
        assertThat(pub.status()).as("%s", pub.body()).isEqualTo(200);
        resolver.clearCache();
    }

    private Resp dittoOpen(String userToken, String key) {
        return adminCall("POST", "/api/v5/me/ditto/sessions",
                Map.of("purpose", "ONBOARDING_EXTEND"), userToken, key);
    }

    private Resp adminCall(String method, String path, Object body, String token, String idempotencyKey) {
        try {
            HttpRequest.BodyPublisher publisher = body == null
                    ? HttpRequest.BodyPublishers.noBody()
                    : HttpRequest.BodyPublishers.ofString(JSON.writeValueAsString(body));
            HttpRequest.Builder builder = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + port + path))
                    .method(method, publisher);
            if (body != null) builder.header("Content-Type", "application/json");
            if (token != null) builder.header("Authorization", "Bearer " + token);
            if (idempotencyKey != null) builder.header("Idempotency-Key", idempotencyKey);
            HttpResponse<byte[]> response = java.net.http.HttpClient.newHttpClient()
                    .send(builder.build(), HttpResponse.BodyHandlers.ofByteArray());
            String type = response.headers().firstValue("Content-Type").orElse("");
            JsonNode json = response.body().length > 0 && type.contains("json") ? JSON.readTree(response.body()) : null;
            return new Resp(response.statusCode(), json, response.headers(), response.body());
        } catch (Exception e) {
            throw new IllegalStateException(e);
        }
    }
}
