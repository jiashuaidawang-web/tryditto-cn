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
        Resp deniedByDefault = dittoOpen(user, "admin-open-0");
        assertThat(deniedByDefault.status()).as("%s", deniedByDefault.body()).isEqualTo(403);
        publishBool(token, "ditto.message.new_sessions_allowed", true, "sess-on");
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

    @Test
    void usersReadDoesNotImplyGlobalDataScope() {
        String superToken = adminLogin(BOOTSTRAP_USER, BOOTSTRAP_PASS);
        String storedScope = jdbc.queryForObject("""
                SELECT s.scope_type FROM v5_admin_data_scope s
                  JOIN v5_admin_principal p ON p.admin_id = s.admin_id
                 WHERE p.username = ?
                """, String.class, BOOTSTRAP_USER);
        assertThat(storedScope).isEqualTo("GLOBAL_READ");

        Long before = jdbc.queryForObject("SELECT COALESCE(MAX(id), 0) FROM \"user\"", Long.class);
        String userTokenA = login(randomPhone());
        String userTokenB = login(randomPhone());
        List<Long> createdUsers = jdbc.queryForList(
                "SELECT id FROM \"user\" WHERE id > ? ORDER BY id", Long.class, before);
        assertThat(createdUsers).hasSize(2);
        long userA = createdUsers.get(0);
        long userB = createdUsers.get(1);
        String keyA = "user:" + userA + ":purpose:ONBOARDING_EXTEND:task:ditto.chat";
        String keyB = "user:" + userB + ":purpose:ONBOARDING_EXTEND:task:ditto.chat";
        java.sql.Timestamp now = java.sql.Timestamp.from(Instant.now());
        java.sql.Timestamp later = java.sql.Timestamp.from(Instant.now().plusSeconds(3600));
        long messageId = java.util.concurrent.ThreadLocalRandom.current().nextLong(1_000_000_000_000L, 2_000_000_000_000L);
        long auditA = java.util.concurrent.ThreadLocalRandom.current().nextLong(2_000_000_000_000L, 3_000_000_000_000L);
        long auditB = java.util.concurrent.ThreadLocalRandom.current().nextLong(3_000_000_000_000L, 4_000_000_000_000L);
        // Use the real M1 consent write path so GRANTED satisfies the receipt binding check.
        Resp policy = adminCall("GET", "/api/v5/me/consent-policies/MODEL_PROCESSING", null, userTokenA, null);
        assertThat(policy.status()).as("%s", policy.body()).isEqualTo(200);
        Resp granted = adminCall("PUT", "/api/v5/me/consents/MODEL_PROCESSING",
                Map.of("status", "GRANTED",
                        "policyVersion", policy.body().get("policyVersion").asString(),
                        "statementDigest", policy.body().get("statementDigest").asString()),
                userTokenA, "scope-consent-a");
        assertThat(granted.status()).as("%s", granted.body()).isEqualTo(200);
        assertThat(userTokenB).isNotBlank();
        String sessionA = "ds_scope_a_" + userA;
        String sessionB = "ds_scope_b_" + userB;
        jdbc.update("""
                INSERT INTO v5_ditto_session (
                  session_id, owner_user_id, purpose, state, session_version, created_at, updated_at,
                  expires_at, turn_count, max_turns, logical_budget_key, budget_version)
                VALUES (?, ?, 'ONBOARDING_EXTEND', 'OPEN', 1, ?, ?, ?, 0, 4, ?, 1)
                """, sessionA, userA, now, now, later, keyA);
        jdbc.update("""
                INSERT INTO v5_ditto_session (
                  session_id, owner_user_id, purpose, state, session_version, created_at, updated_at,
                  expires_at, turn_count, max_turns, logical_budget_key, budget_version)
                VALUES (?, ?, 'ONBOARDING_EXTEND', 'OPEN', 1, ?, ?, ?, 0, 4, ?, 1)
                """, sessionB, userB, now, now, later, keyB);
        jdbc.update("""
                INSERT INTO v5_ditto_message (
                  message_id, session_id, owner_user_id, role, sequence, content, content_digest, source_type,
                  occurred_at, recorded_at, available_at, provenance, quarantined)
                VALUES (?, ?, ?, 'USER', 1, 'PRIVATE_MESSAGE_BODY_SENTINEL', ?, 'USER', ?, ?, ?, CAST('{}' AS JSONB), FALSE)
                """, messageId, sessionA, userA, "ab".repeat(32), now, now, now);
        jdbc.update("""
                INSERT INTO v5_ditto_tool_audit (audit_id, turn_id, owner_user_id, tool_name, outcome, reason_code, recorded_at)
                VALUES (?, 1, ?, 'scope_probe', 'REJECTED', 'SCOPE_TEST', ?)
                """, auditA, userA, now);
        jdbc.update("""
                INSERT INTO v5_ditto_tool_audit (audit_id, turn_id, owner_user_id, tool_name, outcome, reason_code, recorded_at)
                VALUES (?, 1, ?, 'scope_probe', 'REJECTED', 'SCOPE_TEST', ?)
                """, auditB, userB, now);
        ledger.openDevBudget(keyA, 1, 100, "DEV_TEST_ADMIN_IT", Instant.now());
        ledger.openDevBudget(keyB, 1, 100, "DEV_TEST_ADMIN_IT", Instant.now());
        ledger.openDevBudget("bk_scope_plain_" + userA, 1, 100, "DEV_TEST_ADMIN_IT", Instant.now());

        String noneUser = "none_" + UUID.randomUUID().toString().substring(0, 8);
        Resp noneCreated = adminCall("POST", "/api/v5/admin/administrators",
                Map.of("username", noneUser, "displayName", "None", "password", "NonePass-1234!",
                        "roles", List.of("READ_ONLY")),
                superToken, "iam-none-scope");
        assertThat(noneCreated.status()).as("%s", noneCreated.body()).isEqualTo(200);
        assertThat(noneCreated.body().get("scopeType").asString()).isEqualTo("NONE");
        long noneAdminId = noneCreated.body().get("adminId").asLong();
        String noneToken = adminLogin(noneUser, "NonePass-1234!");

        Resp noneUsers = adminCall("GET", "/api/v5/admin/users", null, noneToken, null);
        assertThat(noneUsers.status()).isEqualTo(200);
        assertThat(noneUsers.body()).isEmpty();
        assertThat(adminCall("GET", "/api/v5/admin/users/" + userA, null, noneToken, null).status()).isEqualTo(403);
        Resp noneBudgets = adminCall("GET", "/api/v5/admin/budget-accounts", null, noneToken, null);
        assertThat(noneBudgets.status()).isEqualTo(200);
        assertThat(noneBudgets.body()).isEmpty();
        Resp noneAudit = adminCall("GET", "/api/v5/admin/audit-events?limit=50", null, noneToken, null);
        assertThat(noneAudit.status()).isEqualTo(200);
        assertThat(noneAudit.body().size()).isGreaterThan(0);
        for (JsonNode event : noneAudit.body()) {
            assertThat(event.get("admin_id").asLong()).isEqualTo(noneAdminId);
        }
        assertThat(adminCall("PUT", "/api/v5/admin/administrators/" + noneAdminId + "/data-scope",
                Map.of("scopeType", "GLOBAL_READ"), noneToken, "scope-denied").status()).isEqualTo(403);

        String scopedUser = "subj_" + UUID.randomUUID().toString().substring(0, 8);
        Resp scopedCreated = adminCall("POST", "/api/v5/admin/administrators",
                Map.of("username", scopedUser, "displayName", "Subj", "password", "SubjPass-1234!",
                        "roles", List.of("READ_ONLY")),
                superToken, "iam-subj-scope");
        assertThat(scopedCreated.status()).as("%s", scopedCreated.body()).isEqualTo(200);
        long scopedAdminId = scopedCreated.body().get("adminId").asLong();
        Resp assigned = adminCall("PUT", "/api/v5/admin/administrators/" + scopedAdminId + "/data-scope",
                Map.of("scopeType", "SUBJECT_SET", "subjectUserIds", List.of(userA)),
                superToken, "scope-set-a");
        assertThat(assigned.status()).as("%s", assigned.body()).isEqualTo(200);
        assertThat(assigned.body().get("scopeType").asString()).isEqualTo("SUBJECT_SET");
        String scopedToken = adminLogin(scopedUser, "SubjPass-1234!");

        Resp users = adminCall("GET", "/api/v5/admin/users", null, scopedToken, null);
        assertThat(users.status()).isEqualTo(200);
        assertThat(texts(users.body(), "userId")).contains(Long.toString(userA)).doesNotContain(Long.toString(userB));
        Resp detail = adminCall("GET", "/api/v5/admin/users/" + userA, null, scopedToken, null);
        assertThat(detail.status()).as("%s", detail.body()).isEqualTo(200);
        assertThat(detail.body().get("maskedIdIsAnonymization").asBoolean()).isFalse();
        assertThat(detail.body().get("purposeConsentStatus").get("MODEL_PROCESSING").asString()).isEqualTo("GRANTED");
        assertThat(detail.body().get("purposeConsentStatus").get("PERSONAL_LEARNING").asString()).isEqualTo("UNKNOWN");
        assertThat(detail.body().get("purposeConsentStatusNote").asString()).contains("Not a current consumption grant");
        assertThat(detail.body().get("fullMessages").asString()).isEqualTo("OMITTED");
        assertThat(detail.body().toString()).doesNotContain("PRIVATE_MESSAGE_BODY_SENTINEL");
        assertThat(adminCall("GET", "/api/v5/admin/users/" + userB, null, scopedToken, null).status()).isEqualTo(403);

        Resp sessions = adminCall("GET", "/api/v5/admin/tasks/ditto/sessions", null, scopedToken, null);
        assertThat(sessions.status()).isEqualTo(200);
        assertThat(texts(sessions.body(), "session_id")).contains(sessionA).doesNotContain(sessionB);
        Resp sessionABody = adminCall("GET", "/api/v5/admin/tasks/ditto/sessions/" + sessionA, null, scopedToken, null);
        assertThat(sessionABody.status()).isEqualTo(200);
        assertThat(sessionABody.body().toString()).doesNotContain("PRIVATE_MESSAGE_BODY_SENTINEL");
        assertThat(adminCall("GET", "/api/v5/admin/tasks/ditto/sessions/" + sessionB, null, scopedToken, null).status())
                .isEqualTo(403);
        assertThat(adminCall("GET", "/api/v5/admin/tasks/ditto/sessions/" + sessionA + "/turns", null, scopedToken, null)
                .status()).isEqualTo(200);
        assertThat(adminCall("GET", "/api/v5/admin/tasks/ditto/sessions/" + sessionB + "/turns", null, scopedToken, null)
                .status()).isEqualTo(403);
        Resp tools = adminCall("GET", "/api/v5/admin/tasks/ditto/tool-audit", null, scopedToken, null);
        assertThat(tools.status()).isEqualTo(200);
        assertThat(texts(tools.body(), "owner_user_id")).contains(Long.toString(userA)).doesNotContain(Long.toString(userB));

        Resp budgets = adminCall("GET", "/api/v5/admin/budget-accounts", null, scopedToken, null);
        assertThat(budgets.status()).isEqualTo(200);
        assertThat(texts(budgets.body(), "budget_key")).contains(keyA).doesNotContain(keyB)
                .doesNotContain("bk_scope_plain_" + userA);
        assertThat(adminCall("GET", "/api/v5/admin/budget-accounts/" + keyA, null, scopedToken, null).status())
                .isEqualTo(200);
        assertThat(adminCall("GET", "/api/v5/admin/budget-accounts/" + keyB, null, scopedToken, null).status())
                .isEqualTo(403);

        Resp revise = adminCall("POST", "/api/v5/admin/budget-accounts/" + keyA + "/revise-limit",
                Map.of("expectedBudgetVersion", 1, "newLimit", 80, "reason", "ADMIN_SCOPE"),
                superToken, "scope-bud-a");
        assertThat(revise.status()).as("%s", revise.body()).isEqualTo(200);
        Resp scopedAudit = adminCall("GET", "/api/v5/admin/audit-events?action=BUDGET_REVISE_LIMIT&limit=50",
                null, scopedToken, null);
        assertThat(scopedAudit.status()).isEqualTo(200);
        assertThat(texts(scopedAudit.body(), "resource_id")).contains(keyA).doesNotContain(keyB);
        Resp superUsers = adminCall("GET", "/api/v5/admin/users", null, superToken, null);
        assertThat(texts(superUsers.body(), "userId")).contains(Long.toString(userA), Long.toString(userB));
    }

    private static List<String> texts(JsonNode array, String field) {
        List<String> out = new java.util.ArrayList<>();
        if (array != null && array.isArray()) {
            for (JsonNode row : array) {
                JsonNode value = row.get(field);
                if (value != null && !value.isNull()) out.add(value.asText());
            }
        }
        return out;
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
