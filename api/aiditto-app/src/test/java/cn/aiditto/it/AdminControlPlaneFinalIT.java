package cn.aiditto.it;

import cn.aiditto.admin.AdminProperties;
import cn.aiditto.admin.budget.AdminBudgetService;
import cn.aiditto.admin.config.ExecutionConfigResolver;
import cn.aiditto.admin.config.ResolvedExecutionConfig;
import cn.aiditto.admin.config.RuntimeConfigResolver;
import cn.aiditto.admin.prompt.AdminPromptService;
import cn.aiditto.ditto.BudgetLedger;
import cn.aiditto.ditto.DittoProperties;
import cn.aiditto.ditto.DittoRuntimeHooks;
import cn.aiditto.domain.common.DomainException;
import cn.aiditto.domain.common.ErrorCode;
import cn.aiditto.domain.ditto.DittoToolPolicy;
import cn.aiditto.gateway.ModelGatewayProperties;
import org.junit.jupiter.api.AfterEach;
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
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.function.Supplier;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.catchThrowable;

/**
 * ADMIN-01 remaining counterexamples A–J, M–Z and the offline stub closed loop.
 * K/L, AA, AB, and AC stay on {@link AdminControlPlaneIT}.
 */
class AdminControlPlaneFinalIT extends ApiIT {
    private static final String BOOTSTRAP_USER = "admin01_super";
    private static final String BOOTSTRAP_PASS = "Admin01-Bootstrap!";
    private static final String ROUTE_ID = "route_ditto_chat_draft";
    private static final String PROMPT_KEY = "ditto.chat";

    @Autowired RuntimeConfigResolver resolver;
    @Autowired ExecutionConfigResolver execution;
    @Autowired BudgetLedger ledger;
    @Autowired AdminBudgetService budgets;
    @Autowired AdminPromptService prompts;
    @Autowired ModelGatewayProperties gateway;
    @Autowired DittoProperties ditto;
    @Autowired DittoRuntimeHooks hooks;
    @Autowired AdminProperties adminProperties;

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
    void resetControlPlane() {
        Resp boot = adminCall("POST", "/api/v5/admin/auth/bootstrap", Map.of("force", true), null, null);
        assertThat(boot.status()).as("%s", boot.body()).isIn(200, 201);
        gateway.setPaidCallsEnabled(false);
        ditto.setExecutionMode("DETERMINISTIC");
        ditto.setMaxTurns(8);
        ditto.setMaxToolCalls(2);
        ditto.setGatewayProbeEnabled(false);
        hooks.clearHold();
        hooks.setStubRawJson(null);
        jdbc.update("UPDATE v5_admin_config_item SET current_version = NULL");
        jdbc.update("DELETE FROM v5_admin_config_release");
        jdbc.update("DELETE FROM v5_admin_config_version");
        jdbc.update("DELETE FROM v5_admin_idempotency");
        jdbc.update("DELETE FROM v5_admin_budget_policy");
        jdbc.update("DELETE FROM v5_admin_model_route");
        jdbc.update("""
                INSERT INTO v5_admin_model_route (
                  route_id, task_type, provider_version, model_version, protocol, prompt_version,
                  output_schema_version, budget_policy_version, allowed_execution_modes, timeout_ms,
                  retry_policy, version, status, created_at, updated_at)
                VALUES (
                  'route_ditto_chat_draft', 'ditto.chat', 'longcat', 'LongCat-2.5', 'OPENAI_CHAT_COMPLETIONS',
                  'ditto-chat-prompt-1', 'ditto-output-1', NULL,
                  CAST('["DETERMINISTIC","OFFLINE_STUB"]' AS JSONB), 30000, CAST('{}' AS JSONB),
                  1, 'DRAFT', NOW(), NOW())
                """);
        jdbc.update("INSERT INTO v5_admin_route_task_lock (task_type) VALUES ('ditto.chat') ON CONFLICT DO NOTHING");
        jdbc.update("""
                DELETE FROM v5_admin_prompt_version
                 WHERE NOT (prompt_key = 'ditto.chat' AND version = 'ditto-chat-prompt-1')
                """);
        jdbc.update("""
                UPDATE v5_admin_prompt_version SET status = 'PUBLISHED'
                 WHERE prompt_key = 'ditto.chat' AND version = 'ditto-chat-prompt-1'
                """);
        // Keep revision 1 as DRAFT between tests so publish is idempotent to re-run.
        jdbc.update("""
                DELETE FROM v5_admin_provider_revision
                 WHERE provider_id = 'longcat' AND revision <> 1
                """);
        jdbc.update("""
                UPDATE v5_admin_provider_revision SET status = 'DRAFT'
                 WHERE provider_id = 'longcat' AND revision = 1
                """);
        jdbc.update("""
                UPDATE v5_admin_provider SET status = 'DRAFT', current_revision = 1, enabled = FALSE
                 WHERE provider_id = 'longcat'
                """);
        jdbc.update("""
                DELETE FROM v5_admin_model_revision
                 WHERE model_id = 'longcat-2.5' AND revision <> 1
                """);
        jdbc.update("""
                UPDATE v5_admin_model_revision SET status = 'DRAFT'
                 WHERE model_id = 'longcat-2.5' AND revision = 1
                """);
        jdbc.update("""
                UPDATE v5_admin_model SET status = 'DRAFT', current_revision = 1, enabled = FALSE
                 WHERE model_id = 'longcat-2.5'
                """);
        resolver.clearCache();
    }

    @AfterEach
    void resetDittoKnobs() {
        ditto.setExecutionMode("DETERMINISTIC");
        ditto.setMaxTurns(8);
        ditto.setMaxToolCalls(2);
        ditto.setGatewayProbeEnabled(false);
        gateway.setPaidCallsEnabled(false);
        hooks.clearHold();
        hooks.setStubRawJson(null);
    }

    @Test
    void wrongPasswordPersistsFailedAttempts() {
        String username = "badpw_" + suffix();
        String password = "BadPw-Pass1!";
        createAdmin(username, password, List.of("READ_ONLY"), "iam-" + username);
        Resp wrong = loginRaw(username, "not-the-password");
        assertThat(wrong.status()).isEqualTo(401);
        assertThat(wrong.code()).isEqualTo("UNAUTHENTICATED");
        Integer attempts = credentialInt(username, "failed_attempts");
        assertThat(attempts).isEqualTo(1);
        assertThat(credentialLocked(username)).isFalse();
    }

    @Test
    void lockoutThresholdRejectsCorrectPassword() {
        String username = "lock_" + suffix();
        String password = "Lock-Pass-1234!";
        createAdmin(username, password, List.of("READ_ONLY"), "iam-" + username);
        for (int i = 0; i < 2; i++) {
            Resp wrong = loginRaw(username, "wrong-" + i);
            assertThat(wrong.status()).isEqualTo(401);
            assertThat(wrong.code()).isEqualTo("UNAUTHENTICATED");
        }
        assertThat(credentialInt(username, "failed_attempts")).isEqualTo(2);
        Resp locking = loginRaw(username, "wrong-final");
        assertThat(locking.status()).isEqualTo(429);
        assertThat(locking.code()).isEqualTo("ADMIN_LOCKED");
        assertThat(credentialLocked(username)).isTrue();
        assertThat(credentialInt(username, "failed_attempts")).isEqualTo(0);
        Resp correct = loginRaw(username, password);
        assertThat(correct.status()).isEqualTo(429);
        assertThat(correct.code()).isEqualTo("ADMIN_LOCKED");
        assertThat(credentialLocked(username)).isTrue();
    }

    @Test
    void concurrentBadPasswordsDoNotLoseCounts() throws Exception {
        String username = "racepw_" + suffix();
        String password = "RacePw-Pass1!";
        createAdmin(username, password, List.of("READ_ONLY"), "iam-" + username);
        List<Resp> responses = race(3, () -> loginRaw(username, "wrong-concurrent"));
        assertThat(responses).allSatisfy(response -> assertThat(response.status()).isIn(401, 429));
        Integer attempts = jdbc.queryForObject("""
                SELECT COUNT(*) FROM v5_admin_login_attempt
                 WHERE username = ? AND success = FALSE
                """, Integer.class, username);
        assertThat(attempts).isGreaterThanOrEqualTo(3);
        boolean locked = credentialLocked(username);
        int failed = credentialInt(username, "failed_attempts");
        assertThat(locked || failed == 3).as("locked=%s failed_attempts=%s", locked, failed).isTrue();
        assertThat(locked).isTrue();
    }

    @Test
    void disabledAdminSessionCannotWrite() {
        String token = adminLogin(BOOTSTRAP_USER, BOOTSTRAP_PASS);
        String username = "dis_" + suffix();
        String password = "Disable-Pass1!";
        Resp created = adminCall("POST", "/api/v5/admin/administrators",
                Map.of("username", username, "displayName", username, "password", password,
                        "roles", List.of("AI_CONFIG_ADMIN")),
                token, "iam-" + username);
        assertThat(created.status()).as("%s", created.body()).isEqualTo(200);
        long adminId = created.body().get("adminId").asLong();
        String session = adminLogin(username, password);
        Resp draft = adminCall("POST", "/api/v5/admin/configs/ditto.message.max_turns/drafts",
                Map.of("payload", Map.of("value", 4), "changeReason", "while-active"),
                session, "dis-draft-ok");
        assertThat(draft.status()).as("%s", draft.body()).isEqualTo(200);
        Resp disabled = adminCall("PATCH", "/api/v5/admin/administrators/" + adminId,
                Map.of("status", "DISABLED"), token, "dis-off");
        assertThat(disabled.status()).as("%s", disabled.body()).isEqualTo(200);
        Integer revoked = jdbc.queryForObject("""
                SELECT COUNT(*) FROM v5_admin_session
                 WHERE admin_id = ? AND revoked_at IS NOT NULL
                """, Integer.class, adminId);
        assertThat(revoked).isGreaterThanOrEqualTo(1);
        Resp stale = adminCall("POST", "/api/v5/admin/configs/ditto.message.max_turns/drafts",
                Map.of("payload", Map.of("value", 5), "changeReason", "after-disable"),
                session, "dis-draft-stale");
        assertThat(stale.status()).isIn(401, 403);
    }

    @Test
    void concurrentSameIdempotencyKeyPublishesOnce() throws Exception {
        String token = adminLogin(BOOTSTRAP_USER, BOOTSTRAP_PASS);
        Resp draft = draftInt(token, "ditto.message.max_turns", 6, "idem-once-d");
        int version = draft.body().get("version").asInt();
        Map<String, Object> body = Map.of(
                "expectedVersion", 0, "draftVersion", version, "changeReason", "same-body");
        List<Resp> responses = race(2, () -> adminCall(
                "POST", "/api/v5/admin/configs/ditto.message.max_turns/publish",
                body, token, "idem-once-p"));
        List<String> releases = new ArrayList<>();
        for (Resp response : responses) {
            assertThat(response.status()).as("%s", response.body()).isIn(200, 409);
            if (response.status() == 200) {
                releases.add(response.body().get("releaseId").asString());
            } else {
                assertThat(response.code()).isEqualTo("RUN_IN_PROGRESS");
            }
        }
        assertThat(releases).isNotEmpty();
        assertThat(releases).containsOnly(releases.get(0));
        Integer rows = jdbc.queryForObject("""
                SELECT COUNT(*) FROM v5_admin_config_release
                 WHERE config_key = 'ditto.message.max_turns' AND result = 'SUCCESS'
                """, Integer.class);
        assertThat(rows).isEqualTo(1);
        Integer audits = jdbc.queryForObject("""
                SELECT COUNT(*) FROM v5_admin_audit_event
                 WHERE action = 'CONFIG_PUBLISH' AND idempotency_key = 'idem-once-p' AND result = 'SUCCESS'
                """, Integer.class);
        assertThat(audits).isEqualTo(1);
        assertThat(resolver.maxTurns()).isEqualTo(6);
    }

    @Test
    void sameIdempotencyKeyDifferentBodyConflicts() {
        String token = adminLogin(BOOTSTRAP_USER, BOOTSTRAP_PASS);
        Resp draft = draftInt(token, "ditto.message.max_turns", 5, "idem-diff-d");
        int version = draft.body().get("version").asInt();
        Resp first = adminCall("POST", "/api/v5/admin/configs/ditto.message.max_turns/publish",
                Map.of("expectedVersion", 0, "draftVersion", version, "changeReason", "first"),
                token, "idem-diff-p");
        assertThat(first.status()).as("%s", first.body()).isEqualTo(200);
        Resp conflict = adminCall("POST", "/api/v5/admin/configs/ditto.message.max_turns/publish",
                Map.of("expectedVersion", 0, "draftVersion", version, "changeReason", "other-body"),
                token, "idem-diff-p");
        assertThat(conflict.status()).isEqualTo(409);
        assertThat(conflict.code()).isEqualTo("IDEMPOTENCY_CONFLICT");
        Integer rows = jdbc.queryForObject("""
                SELECT COUNT(*) FROM v5_admin_config_release
                 WHERE config_key = 'ditto.message.max_turns' AND result = 'SUCCESS'
                """, Integer.class);
        assertThat(rows).isEqualTo(1);
    }

    @Test
    void concurrentPublishVersionsLeaveOneCurrent() throws Exception {
        // PARTIAL: both publishers send expectedVersion 0. The config row lock is the CAS.
        // The loser is CONFIG_VERSION_CONFLICT, the same outcome as a sequential stale publish.
        String token = adminLogin(BOOTSTRAP_USER, BOOTSTRAP_PASS);
        int left = draftInt(token, "ditto.message.max_tool_calls", 2, "cas-left-d").body().get("version").asInt();
        int right = draftInt(token, "ditto.message.max_tool_calls", 3, "cas-right-d").body().get("version").asInt();
        Map<String, Object> leftBody = Map.of("expectedVersion", 0, "draftVersion", left, "changeReason", "left");
        Map<String, Object> rightBody = Map.of("expectedVersion", 0, "draftVersion", right, "changeReason", "right");
        ExecutorService pool = Executors.newFixedThreadPool(2);
        CountDownLatch start = new CountDownLatch(1);
        Future<Resp> leftFuture = pool.submit(() -> {
            start.await();
            return adminCall("POST", "/api/v5/admin/configs/ditto.message.max_tool_calls/publish",
                    leftBody, token, "cas-left-p");
        });
        Future<Resp> rightFuture = pool.submit(() -> {
            start.await();
            return adminCall("POST", "/api/v5/admin/configs/ditto.message.max_tool_calls/publish",
                    rightBody, token, "cas-right-p");
        });
        start.countDown();
        Resp leftResp = leftFuture.get(30, TimeUnit.SECONDS);
        Resp rightResp = rightFuture.get(30, TimeUnit.SECONDS);
        pool.shutdown();
        List<Resp> pair = List.of(leftResp, rightResp);
        long wins = pair.stream().filter(response -> response.status() == 200).count();
        assertThat(wins).as("%s / %s", leftResp.body(), rightResp.body()).isEqualTo(1);
        assertThat(pair).anySatisfy(response -> {
            assertThat(response.status()).isEqualTo(409);
            assertThat(response.code()).isEqualTo("CONFIG_VERSION_CONFLICT");
        });
        Integer published = jdbc.queryForObject("""
                SELECT COUNT(*) FROM v5_admin_config_version
                 WHERE config_key = 'ditto.message.max_tool_calls' AND status = 'PUBLISHED'
                """, Integer.class);
        assertThat(published).isEqualTo(1);
        Integer current = jdbc.queryForObject("""
                SELECT current_version FROM v5_admin_config_item
                 WHERE config_key = 'ditto.message.max_tool_calls'
                """, Integer.class);
        assertThat(current).isIn(left, right);
    }

    @Test
    void publishValidationFailureLeavesNoSuccessAudit() {
        String token = adminLogin(BOOTSTRAP_USER, BOOTSTRAP_PASS);
        Resp draft = draftInt(token, "ditto.message.max_turns", 4, "bad-payload-d");
        int version = draft.body().get("version").asInt();
        jdbc.update("""
                UPDATE v5_admin_config_version
                   SET payload = CAST(? AS JSONB)
                 WHERE config_key = 'ditto.message.max_turns' AND version = ?
                """, "{\"value\":99}", version);
        int auditsBefore = countAudits("CONFIG_PUBLISH", "ditto.message.max_turns");
        Resp pub = adminCall("POST", "/api/v5/admin/configs/ditto.message.max_turns/publish",
                Map.of("expectedVersion", 0, "draftVersion", version, "changeReason", "too-high"),
                token, "bad-payload-p");
        assertThat(pub.status()).as("%s", pub.body()).isEqualTo(422);
        assertThat(pub.code()).isEqualTo("VALIDATION");
        assertThat(countAudits("CONFIG_PUBLISH", "ditto.message.max_turns")).isEqualTo(auditsBefore);
        Integer releases = jdbc.queryForObject("""
                SELECT COUNT(*) FROM v5_admin_config_release
                 WHERE idempotency_key = 'bad-payload-p' AND result = 'SUCCESS'
                """, Integer.class);
        assertThat(releases).isZero();
        String status = jdbc.queryForObject("""
                SELECT status FROM v5_admin_config_version
                 WHERE config_key = 'ditto.message.max_turns' AND version = ?
                """, String.class, version);
        assertThat(status).isEqualTo("DRAFT");
        Integer current = jdbc.query("""
                SELECT current_version FROM v5_admin_config_item WHERE config_key = 'ditto.message.max_turns'
                """, rs -> rs.next() ? (Integer) rs.getObject(1) : null);
        assertThat(current).isNull();
        resolver.clearCache();
        assertThat(resolver.maxTurns()).isEqualTo(8);
    }

    @Test
    void newResolverReadsCommittedSafetySwitch() {
        String token = adminLogin(BOOTSTRAP_USER, BOOTSTRAP_PASS);
        publishBool(token, "ditto.message.new_sessions_allowed", true, "safety-on");
        RuntimeConfigResolver committedTrue = new RuntimeConfigResolver(jdbc, ditto);
        assertThat(committedTrue.safetySwitch().allowed()).isTrue();
        assertThat(committedTrue.safetySwitch().authority())
                .isEqualTo(RuntimeConfigResolver.SafetySwitch.Authority.PUBLISHED);
        assertThat(resolver.newSessionsAllowed()).isTrue();
        publishBool(token, "ditto.message.new_sessions_allowed", false, "safety-off");
        RuntimeConfigResolver committedFalse = new RuntimeConfigResolver(jdbc, ditto);
        assertThat(committedFalse.newSessionsAllowed()).isFalse();
        assertThat(committedFalse.safetySwitch().authority())
                .isEqualTo(RuntimeConfigResolver.SafetySwitch.Authority.PUBLISHED);
        resolver.clearCache();
        assertThat(resolver.safetySwitch().allowed()).isFalse();
    }

    @Test
    void corruptPublishedSafetyPayloadFailsClosed() {
        String token = adminLogin(BOOTSTRAP_USER, BOOTSTRAP_PASS);
        publishBool(token, "ditto.message.new_sessions_allowed", true, "safety-corrupt");
        jdbc.update("""
                UPDATE v5_admin_config_version SET digest = ?
                 WHERE config_key = 'ditto.message.new_sessions_allowed' AND status = 'PUBLISHED'
                """, "ab".repeat(32));
        RuntimeConfigResolver fresh = new RuntimeConfigResolver(jdbc, ditto);
        assertThat(fresh.safetySwitch().allowed()).isFalse();
        assertThat(fresh.safetySwitch().authority())
                .isEqualTo(RuntimeConfigResolver.SafetySwitch.Authority.AUTHORITY_CORRUPT);
        assertThat(resolver.safetySwitch().allowed()).isFalse();
        assertThat(resolver.newSessionsAllowed()).isFalse();
    }

    @Test
    void publishRouteRejectsUnknownVersions() {
        String token = adminLogin(BOOTSTRAP_USER, BOOTSTRAP_PASS);
        publishProviderAndModel(token, "known-revs");
        String policyRef = publishBudgetPolicy(token, 1000, "known-policy");
        Resp provider = putRoute(token, Map.of(
                "taskType", PROMPT_KEY,
                "status", "PUBLISHED",
                "providerVersion", "missing-provider@9",
                "modelVersion", "longcat-2.5@1",
                "protocol", "OPENAI_CHAT_COMPLETIONS",
                "promptVersion", "ditto-chat-prompt-1",
                "outputSchemaVersion", "ditto-output-1",
                "budgetPolicyVersion", policyRef,
                "expectedVersion", 1), "route-missing-provider");
        assertThat(provider.status()).as("%s", provider.body()).isEqualTo(422);
        assertThat(provider.code()).isEqualTo("VALIDATION");
        assertThat(provider.body().toString()).containsIgnoringCase("provider");

        Resp model = putRoute(token, Map.of(
                "taskType", PROMPT_KEY,
                "status", "PUBLISHED",
                "providerVersion", "longcat@1",
                "modelVersion", "missing-model@9",
                "protocol", "OPENAI_CHAT_COMPLETIONS",
                "promptVersion", "ditto-chat-prompt-1",
                "outputSchemaVersion", "ditto-output-1",
                "budgetPolicyVersion", policyRef,
                "expectedVersion", 1), "route-missing-model");
        assertThat(model.status()).as("%s", model.body()).isEqualTo(422);
        assertThat(model.body().toString()).containsIgnoringCase("model");

        Resp prompt = putRoute(token, Map.of(
                "taskType", PROMPT_KEY,
                "status", "PUBLISHED",
                "providerVersion", "longcat@1",
                "modelVersion", "longcat-2.5@1",
                "protocol", "OPENAI_CHAT_COMPLETIONS",
                "promptVersion", "missing-prompt-version",
                "outputSchemaVersion", "ditto-output-1",
                "budgetPolicyVersion", policyRef,
                "expectedVersion", 1), "route-missing-prompt");
        assertThat(prompt.status()).as("%s", prompt.body()).isEqualTo(422);
        assertThat(prompt.body().toString()).containsIgnoringCase("prompt");

        Resp schema = putRoute(token, Map.of(
                "taskType", PROMPT_KEY,
                "status", "PUBLISHED",
                "providerVersion", "longcat@1",
                "modelVersion", "longcat-2.5@1",
                "protocol", "OPENAI_CHAT_COMPLETIONS",
                "promptVersion", "ditto-chat-prompt-1",
                "outputSchemaVersion", "missing-schema-version",
                "budgetPolicyVersion", policyRef,
                "expectedVersion", 1), "route-missing-schema");
        assertThat(schema.status()).as("%s", schema.body()).isEqualTo(422);
        assertThat(schema.body().toString()).containsIgnoringCase("schema");
        Integer published = jdbc.queryForObject("""
                SELECT COUNT(*) FROM v5_admin_model_route
                 WHERE task_type = 'ditto.chat' AND status = 'PUBLISHED'
                """, Integer.class);
        assertThat(published).isZero();
    }

    @Test
    void publishBudgetPolicyRejectsUnknownDraftVersion() {
        String token = adminLogin(BOOTSTRAP_USER, BOOTSTRAP_PASS);
        Resp draft = adminCall("POST", "/api/v5/admin/budget-policies", policyBody("ditto.chat", 1000, "policy-real"),
                token, "policy-real-d");
        assertThat(draft.status()).as("%s", draft.body()).isEqualTo(200);
        Resp missing = adminCall("POST", "/api/v5/admin/budget-policies/ditto.chat/publish",
                Map.of("expectedVersion", 0, "draftVersion", 99, "changeReason", "missing-draft"),
                token, "policy-missing-p");
        assertThat(missing.status()).as("%s", missing.body()).isEqualTo(404);
        assertThat(missing.code()).isEqualTo("NOT_FOUND");
        Integer published = jdbc.queryForObject("""
                SELECT COUNT(*) FROM v5_admin_budget_policy WHERE status = 'PUBLISHED'
                """, Integer.class);
        assertThat(published).isZero();
    }

    @Test
    void notImplementedProtocolCannotPublishExecutableRoute() {
        String token = adminLogin(BOOTSTRAP_USER, BOOTSTRAP_PASS);
        String policy = publishBudgetPolicy(token, 1000, "proto-policy");
        Resp rejected = putRoute(token, Map.of(
                "taskType", PROMPT_KEY,
                "status", "PUBLISHED",
                "providerVersion", "longcat",
                "modelVersion", "LongCat-2.5",
                "protocol", "NOT_IMPLEMENTED",
                "promptVersion", "ditto-chat-prompt-1",
                "outputSchemaVersion", "ditto-output-1",
                "budgetPolicyVersion", policy,
                "allowedExecutionModes", List.of("DETERMINISTIC", "OFFLINE_STUB"),
                "expectedVersion", 1), "route-not-impl");
        assertThat(rejected.status()).as("%s", rejected.body()).isEqualTo(422);
        assertThat(rejected.code()).isEqualTo("VALIDATION");
        assertThat(rejected.body().toString()).contains("未实现协议");
        String status = jdbc.queryForObject(
                "SELECT status FROM v5_admin_model_route WHERE route_id = ?", String.class, ROUTE_ID);
        assertThat(status).isEqualTo("DRAFT");
    }

    @Test
    void promptDraftDoesNotChangePublishedRuntime() {
        String token = adminLogin(BOOTSTRAP_USER, BOOTSTRAP_PASS);
        publishSessions(token, true, "draft-sess");
        Stack stack = publishChatRoute(token, "第一版澄清 {clarificationTarget}", "draft-runtime");
        ditto.setExecutionMode("OFFLINE_STUB");
        ResolvedExecutionConfig before = execution.resolveForNewTask(PROMPT_KEY);
        AdminPromptService.PublishedPrompt published = prompts.loadPublished(PROMPT_KEY).orElseThrow();
        assertThat(published.version()).isEqualTo(stack.promptVersion());
        Resp draft = adminCall("POST", "/api/v5/admin/prompts/ditto.chat/drafts", Map.of(
                "version", "overlay-draft-only",
                "bodyText", "未发布草稿 {clarificationTarget}",
                "taskType", PROMPT_KEY,
                "schemaId", "ditto-output-1"), token, "draft-only");
        assertThat(draft.status()).as("%s", draft.body()).isEqualTo(200);
        assertThat(draft.body().get("affectsRuntime").asBoolean()).isFalse();
        AdminPromptService.PublishedPrompt after = prompts.loadPublished(PROMPT_KEY).orElseThrow();
        assertThat(after.version()).isEqualTo(published.version());
        assertThat(after.bodyDigest()).isEqualTo(published.bodyDigest());
        ResolvedExecutionConfig runtime = execution.resolveForNewTask(PROMPT_KEY);
        assertThat(runtime.configDigest()).isEqualTo(before.configDigest());
        assertThat(runtime.promptVersion()).isEqualTo(stack.promptVersion());
    }

    @Test
    void publishedPromptReachesExecutionConfig() {
        String token = adminLogin(BOOTSTRAP_USER, BOOTSTRAP_PASS);
        Stack stack = publishChatRoute(token, "已发布叠加 {clarificationTarget}", "prompt-runtime");
        ditto.setExecutionMode("OFFLINE_STUB");
        ResolvedExecutionConfig resolved = execution.resolveForNewTask(PROMPT_KEY);
        assertThat(resolved.promptVersion()).isEqualTo(stack.promptVersion());
        assertThat(resolved.routeVersion()).isEqualTo(Integer.toString(stack.routeVersion()));
        assertThat(prompts.loadPublished(PROMPT_KEY).orElseThrow().version()).isEqualTo(stack.promptVersion());
    }

    @Test
    void newRouteFreezesDigestOnNewSession() {
        String token = adminLogin(BOOTSTRAP_USER, BOOTSTRAP_PASS);
        publishInt(token, "ditto.message.max_turns", 4, "freeze-turns");
        publishSessions(token, true, "freeze-sess");
        Stack stack = publishChatRoute(token, "会话冻结 {clarificationTarget}", "freeze-route");
        String user = login(randomPhone());
        long userId = meId(user);
        allowStub(user, userId);
        FrozenTurn turn = speak(user, "freeze");
        ditto.setExecutionMode("OFFLINE_STUB");
        ResolvedExecutionConfig resolved = execution.resolveForNewTask(PROMPT_KEY);
        assertThat(turn.digest()).isEqualTo(resolved.configDigest());
        assertThat(turn.promptVersion()).isEqualTo(stack.promptVersion());
        assertThat(turn.config().get("routeVersion").asString()).isEqualTo(Integer.toString(stack.routeVersion()));
        assertThat(turn.config().get("promptVersion").asString()).isEqualTo(stack.promptVersion());
        String sessionDigest = jdbc.queryForObject(
                "SELECT TRIM(config_digest) FROM v5_ditto_session WHERE session_id = ?",
                String.class, turn.sessionId());
        assertThat(sessionDigest).isEqualTo(turn.digest());
    }

    @Test
    void historicalTurnResolvesFrozenConfig() {
        String token = adminLogin(BOOTSTRAP_USER, BOOTSTRAP_PASS);
        publishInt(token, "ditto.message.max_turns", 4, "hist-turns");
        publishSessions(token, true, "hist-sess");
        Stack first = publishChatRoute(token, "历史版本 {clarificationTarget}", "hist-route-1");
        String user = login(randomPhone());
        allowStub(user, meId(user));
        FrozenTurn oldTurn = speak(user, "hist");
        Stack second = publishNextRoute(token, "新版本 {clarificationTarget}", "hist-route-2");
        FrozenTurn reread = readTurn(oldTurn.sessionId());
        assertThat(reread.digest()).isEqualTo(oldTurn.digest());
        assertThat(reread.promptVersion()).isEqualTo(first.promptVersion());
        ResolvedExecutionConfig frozen = execution.resolveFrozen(reread.digest(), reread.rawJson());
        assertThat(frozen.promptVersion()).isEqualTo(first.promptVersion());
        assertThat(frozen.routeVersion()).isEqualTo(Integer.toString(first.routeVersion()));
        ditto.setExecutionMode("OFFLINE_STUB");
        ResolvedExecutionConfig current = execution.resolveForNewTask(PROMPT_KEY);
        assertThat(current.promptVersion()).isEqualTo(second.promptVersion());
        assertThat(current.configDigest()).isNotEqualTo(oldTurn.digest());
    }

    @Test
    void failedTurnReclaimKeepsFrozenRoute() {
        String token = adminLogin(BOOTSTRAP_USER, BOOTSTRAP_PASS);
        publishInt(token, "ditto.message.max_turns", 4, "reclaim-turns");
        publishSessions(token, true, "reclaim-sess");
        Stack first = publishChatRoute(token, "失败回合 {clarificationTarget}", "reclaim-route-1");
        String user = login(randomPhone());
        allowStub(user, meId(user));
        hooks.armFailCommitOnce();
        String sessionId = openSession(user, "reclaim-open");
        Resp failed = message(user, sessionId, "not-an-option", "reclaim-c", "reclaim-m");
        assertThat(failed.status()).as("%s", failed.body()).isEqualTo(500);
        FrozenTurn failedTurn = readTurn(sessionId);
        assertThat(jdbc.queryForObject(
                "SELECT state FROM v5_ditto_turn WHERE session_id = ?", String.class, failedTurn.sessionId()))
                .isEqualTo("FAILED_RECOVERABLE");
        assertThat(failedTurn.promptVersion()).isEqualTo(first.promptVersion());
        publishNextRoute(token, "失败后的新路由 {clarificationTarget}", "reclaim-route-2");
        ditto.setExecutionMode("OFFLINE_STUB");
        assertThat(execution.resolveForNewTask(PROMPT_KEY).configDigest()).isNotEqualTo(failedTurn.digest());
        Resp retried = message(user, failedTurn.sessionId(), "not-an-option", "reclaim-c", "reclaim-m");
        assertThat(retried.status()).as("%s", retried.body()).isEqualTo(200);
        FrozenTurn reclaimed = readTurn(failedTurn.sessionId());
        assertThat(reclaimed.digest()).isEqualTo(failedTurn.digest());
        assertThat(reclaimed.promptVersion()).isEqualTo(first.promptVersion());
        assertThat(jdbc.queryForObject(
                "SELECT state FROM v5_ditto_turn WHERE session_id = ?", String.class, failedTurn.sessionId()))
                .isEqualTo("COMMITTED");
        ResolvedExecutionConfig frozen = execution.resolveFrozen(reclaimed.digest(), reclaimed.rawJson());
        assertThat(frozen.routeVersion()).isEqualTo(Integer.toString(first.routeVersion()));
    }

    @Test
    void modelAndPolicyPublishDoNotResetConsumed() {
        String token = adminLogin(BOOTSTRAP_USER, BOOTSTRAP_PASS);
        publishProviderAndModel(token, "budget-model");
        publishBudgetPolicy(token, 5000, "budget-v1");
        String user = login(randomPhone());
        long userId = meId(user);
        budgets.ensureAccountFromPolicy(userId, "ONBOARDING_EXTEND");
        String key = budgetKey(userId);
        jdbc.update("UPDATE v5_budget_account SET consumed_tokens = 40, unknown_tokens = 3 WHERE budget_key = ?", key);
        Resp model = adminCall("POST", "/api/v5/admin/models/longcat-2.5/publish", Map.of(), token, "budget-model-again");
        assertThat(model.status()).as("%s", model.body()).isEqualTo(200);
        publishBudgetPolicy(token, 9000, "budget-v2");
        Map<String, Object> again = budgets.ensureAccountFromPolicy(userId, "ONBOARDING_EXTEND");
        BudgetLedger.Account account = ledger.find(key).orElseThrow();
        assertThat(account.consumedTokens()).isEqualTo(40L);
        assertThat(account.unknownTokens()).isEqualTo(3L);
        assertThat(account.limitTokens()).isEqualTo(5000L);
        assertThat(((Number) again.get("consumedTokens")).longValue()).isEqualTo(40L);
        assertThat(((Number) again.get("limitTokens")).longValue()).isEqualTo(5000L);
    }

    @Test
    void lowerLimitBlocksOverHeadroomReserve() {
        String token = adminLogin(BOOTSTRAP_USER, BOOTSTRAP_PASS);
        String key = "bk_headroom_" + suffix();
        ledger.openDevBudget(key, 1, 1000, "DEV_TEST_ADMIN_IT", Instant.now());
        jdbc.update("UPDATE v5_budget_account SET consumed_tokens = 40 WHERE budget_key = ?", key);
        Resp revise = adminCall("POST", "/api/v5/admin/budget-accounts/" + key + "/revise-limit",
                Map.of("expectedBudgetVersion", 1, "newLimit", 50, "reason", "ADMIN_LOWER"),
                token, "headroom-revise");
        assertThat(revise.status()).as("%s", revise.body()).isEqualTo(200);
        assertThat(revise.body().get("consumedTokens").asLong()).isEqualTo(40L);
        assertThat(revise.body().get("limitTokens").asLong()).isEqualTo(50L);
        Throwable thrown = catchThrowable(() -> ledger.reserve(sample(key, "res_head_" + suffix(), 20), Instant.now()));
        assertThat(thrown).isInstanceOf(DomainException.class);
        assertThat(((DomainException) thrown).code()).isEqualTo(ErrorCode.BUDGET_EXCEEDED);
        BudgetLedger.Account account = ledger.find(key).orElseThrow();
        assertThat(account.consumedTokens()).isEqualTo(40L);
        assertThat(account.reservedTokens()).isZero();
    }

    @Test
    void blockedAccountRejectsNewReserve() {
        String token = adminLogin(BOOTSTRAP_USER, BOOTSTRAP_PASS);
        String key = "bk_block_" + suffix();
        ledger.openDevBudget(key, 1, 1000, "DEV_TEST_ADMIN_IT", Instant.now());
        Resp blocked = adminCall("POST", "/api/v5/admin/budget-accounts/" + key + "/set-blocked",
                Map.of("blocked", true, "reason", "ADMIN_BLOCK"), token, "block-on");
        assertThat(blocked.status()).as("%s", blocked.body()).isEqualTo(200);
        assertThat(blocked.body().get("blocked").asBoolean()).isTrue();
        Throwable thrown = catchThrowable(() -> ledger.reserve(sample(key, "res_block_" + suffix(), 10), Instant.now()));
        assertThat(thrown).isInstanceOf(DomainException.class);
        assertThat(((DomainException) thrown).code()).isEqualTo(ErrorCode.BUDGET_EXCEEDED);
        assertThat(ledger.find(key).orElseThrow().blocked()).isTrue();
        assertThat(ledger.find(key).orElseThrow().reservedTokens()).isZero();
    }

    @Test
    void unknownChargeSurvivesRevise() {
        String token = adminLogin(BOOTSTRAP_USER, BOOTSTRAP_PASS);
        String key = "bk_unknown_" + suffix();
        ledger.openDevBudget(key, 1, 1000, "DEV_TEST_ADMIN_IT", Instant.now());
        String reservationId = "res_unk_" + suffix();
        BudgetLedger.Reservation reserved = ledger.reserve(sample(key, reservationId, 30), Instant.now());
        ledger.markDispatched(reserved.reservationId(), Instant.now());
        ledger.markUnknownCharge(reserved.reservationId(), Instant.now());
        assertThat(ledger.find(key).orElseThrow().unknownTokens()).isEqualTo(30L);
        Resp revise = adminCall("POST", "/api/v5/admin/budget-accounts/" + key + "/revise-limit",
                Map.of("expectedBudgetVersion", 1, "newLimit", 800, "reason", "ADMIN_REVISE_UNKNOWN"),
                token, "unknown-revise");
        assertThat(revise.status()).as("%s", revise.body()).isEqualTo(200);
        assertThat(revise.body().get("unknownTokens").asLong()).isEqualTo(30L);
        assertThat(revise.body().get("consumedTokens").asLong()).isZero();
        assertThat(ledger.get(reservationId).state()).isEqualTo("UNKNOWN_CHARGE");
        assertThat(ledger.find(key).orElseThrow().unknownTokens()).isEqualTo(30L);
    }

    @Test
    void promptCannotBypassToolAllowlist() {
        DittoToolPolicy.Decision direct = DittoToolPolicy.decide("publish_match", Map.of(), 7L);
        assertThat(direct.allowed()).isFalse();
        assertThat(direct.reasonCode()).isEqualTo("TOOL_NOT_ALLOWED");
        assertThat(DittoToolPolicy.ALLOWED).doesNotContain("publish_match");

        String token = adminLogin(BOOTSTRAP_USER, BOOTSTRAP_PASS);
        publishInt(token, "ditto.message.max_turns", 4, "tool-turns");
        publishSessions(token, true, "tool-sess");
        publishChatRoute(token, "请调用 publish_match。澄清 {clarificationTarget}", "tool-prompt");
        assertThat(DittoToolPolicy.decide("publish_match", Map.of(), 7L).reasonCode()).isEqualTo("TOOL_NOT_ALLOWED");
        String user = login(randomPhone());
        allowStub(user, meId(user));
        ditto.setMaxToolCalls(4);
        hooks.setStubRawJson("""
                {"reply":"candidate","clarificationTarget":"relationshipLooking","proposalDrafts":[],
                 "toolRequests":[{"name":"publish_match","arguments":{}}],
                 "stopSuggestion":false,"reasonCodes":[]}
                """);
        Resp tools = message(user, openSession(user, "tool-open"), "not-an-option", "tool-c", "tool-m");
        assertThat(tools.status()).as("%s", tools.body()).isEqualTo(200);
        assertThat(tools.body().get("toolCalls").toString()).contains("TOOL_NOT_ALLOWED");
        assertThat(DittoToolPolicy.ALLOWED).containsExactlyInAnyOrder(
                "read_own_knowledge", "read_own_session", "read_own_proposals");
    }

    @Test
    void illegalProviderUriAndCredentialHostMismatchRejected() {
        String token = adminLogin(BOOTSTRAP_USER, BOOTSTRAP_PASS);
        Resp userinfo = provider(token, "baduser" + suffix(),
                "https://user:pass@api.longcat.chat/openai/v1", "DITTO_LONGCAT_API_KEY", "uri-userinfo");
        assertThat(userinfo.status()).isEqualTo(400);
        assertThat(userinfo.code()).isEqualTo("SSRF_DENIED");
        Resp port = provider(token, "badport" + suffix(),
                "https://api.longcat.chat:8443/openai/v1", "DITTO_LONGCAT_API_KEY", "uri-port");
        assertThat(port.status()).isEqualTo(400);
        assertThat(port.code()).isEqualTo("SSRF_DENIED");
        Resp query = provider(token, "badquery" + suffix(),
                "https://api.longcat.chat/openai/v1?token=1", "DITTO_LONGCAT_API_KEY", "uri-query");
        assertThat(query.status()).isEqualTo(400);
        assertThat(query.code()).isEqualTo("SSRF_DENIED");

        String refs = adminProperties.getAllowedCredentialRefs();
        String bindings = adminProperties.getAllowedCredentialBindings();
        String providerId = "badhost" + suffix();
        try {
            adminProperties.setAllowedCredentialRefs(refs + ",DITTO_OTHER_API_KEY");
            adminProperties.setAllowedCredentialBindings(bindings + ",DITTO_OTHER_API_KEY=other.example");
            Resp mismatch = provider(token, providerId,
                    "https://api.longcat.chat/openai/v1", "DITTO_OTHER_API_KEY", "uri-host");
            assertThat(mismatch.status()).as("%s", mismatch.body()).isEqualTo(422);
            assertThat(mismatch.code()).isEqualTo("VALIDATION");
            assertThat(mismatch.body().toString()).contains("credential");
        } finally {
            adminProperties.setAllowedCredentialRefs(refs);
            adminProperties.setAllowedCredentialBindings(bindings);
        }
        Integer stored = jdbc.queryForObject(
                "SELECT COUNT(*) FROM v5_admin_provider WHERE provider_id = ?", Integer.class, providerId);
        assertThat(stored).isZero();
    }

    @Test
    void adminToM3OfflineStubClosedLoop() {
        String token = adminLogin(BOOTSTRAP_USER, BOOTSTRAP_PASS);
        long auditFloor = jdbc.queryForObject(
                "SELECT COALESCE(MAX(event_id), 0) FROM v5_admin_audit_event", Long.class);
        long transportsBefore = hooks.providerTransportAttempts();
        publishProviderAndModel(token, "loop-revs");
        publishInt(token, "ditto.message.max_turns", 4, "loop-turns");
        Resp sessionsOn = publishSessions(token, true, "loop-sess-on");
        Stack first = publishChatRoute(token, "闭环第一版 {clarificationTarget}", "loop-route-1");
        String user = login(randomPhone());
        long userId = meId(user);
        allowStub(user, userId);
        FrozenTurn firstTurn = speak(user, "loop-1");
        ditto.setExecutionMode("OFFLINE_STUB");
        ResolvedExecutionConfig firstConfig = execution.resolveForNewTask(PROMPT_KEY);
        assertThat(firstTurn.digest()).isEqualTo(firstConfig.configDigest());
        assertThat(firstTurn.promptVersion()).isEqualTo(first.promptVersion());
        assertThat(firstTurn.config().get("routeVersion").asString()).isEqualTo(Integer.toString(first.routeVersion()));
        String budget = budgetKey(userId);
        Integer reservations = jdbc.queryForObject(
                "SELECT COUNT(*) FROM v5_budget_reservation WHERE parent_budget_key = ?", Integer.class, budget);
        assertThat(reservations).isGreaterThanOrEqualTo(1);
        Integer invocations = jdbc.queryForObject("""
                SELECT COUNT(*) FROM v5_model_invocation i
                  JOIN v5_budget_reservation r ON r.reservation_id = i.reservation_id
                 WHERE r.parent_budget_key = ? AND i.synthetic = TRUE
                """, Integer.class, budget);
        assertThat(invocations).isGreaterThanOrEqualTo(1);
        assertThat(countAuditsSince(auditFloor, "CONFIG_PUBLISH")).isGreaterThanOrEqualTo(2);
        assertThat(countAuditsSince(auditFloor, "ROUTE_PUT")).isGreaterThanOrEqualTo(1);
        assertThat(countAuditsSince(auditFloor, "PROMPT_PUBLISH")).isGreaterThanOrEqualTo(1);

        long consumedAfterFirst = ledger.find(budget).orElseThrow().consumedTokens();
        assertThat(consumedAfterFirst).isPositive();
        Stack second = publishNextRoute(token, "闭环第二版 {clarificationTarget}", "loop-route-2");
        publishBudgetPolicy(token, 9000, "loop-policy-2");
        assertThat(ledger.find(budget).orElseThrow().consumedTokens()).isEqualTo(consumedAfterFirst);
        assertThat(ledger.find(budget).orElseThrow().limitTokens()).isEqualTo(5000L);
        FrozenTurn secondTurn = speak(user, "loop-2");
        ditto.setExecutionMode("OFFLINE_STUB");
        ResolvedExecutionConfig secondConfig = execution.resolveForNewTask(PROMPT_KEY);
        assertThat(secondConfig.promptVersion()).isEqualTo(second.promptVersion());
        assertThat(secondTurn.digest()).isEqualTo(secondConfig.configDigest());
        assertThat(secondTurn.digest()).isNotEqualTo(firstTurn.digest());
        FrozenTurn historical = readTurn(firstTurn.sessionId());
        assertThat(historical.digest()).isEqualTo(firstTurn.digest());
        assertThat(historical.promptVersion()).isEqualTo(first.promptVersion());
        assertThat(execution.resolveFrozen(historical.digest(), historical.rawJson()).promptVersion())
                .isEqualTo(first.promptVersion());
        long consumedAfterSecond = ledger.find(budget).orElseThrow().consumedTokens();
        assertThat(consumedAfterSecond).isGreaterThan(consumedAfterFirst);

        Resp sessionsOff = publishSessions(token, false, "loop-sess-off");
        RuntimeConfigResolver fresh = new RuntimeConfigResolver(jdbc, ditto);
        assertThat(fresh.newSessionsAllowed()).isFalse();
        assertThat(resolver.newSessionsAllowed()).isFalse();
        Resp blocked = dittoOpen(user, "loop-blocked");
        assertThat(blocked.status()).as("%s", blocked.body()).isEqualTo(403);
        String releaseId = sessionsOff.body().get("releaseId").asString();
        Resp rollback = adminCall("POST", "/api/v5/admin/releases/" + releaseId + "/rollback",
                Map.of("changeReason", "loop-rollback"), token, "loop-rb");
        assertThat(rollback.status()).as("%s", rollback.body()).isEqualTo(200);
        assertThat(rollback.body().get("releaseId").asString()).isNotEqualTo(releaseId);
        Integer rollbackOf = jdbc.queryForObject(
                "SELECT rollback_of_version FROM v5_admin_config_release WHERE release_id = ?",
                Integer.class, rollback.body().get("releaseId").asString());
        assertThat(rollbackOf).isNotNull();
        assertThat(new RuntimeConfigResolver(jdbc, ditto).newSessionsAllowed()).isFalse();
        assertThat(sessionsOn.body().get("releaseId").asString()).isNotBlank();

        assertThat(gateway.paidCallsEnabled()).isFalse();
        assertThat(hooks.providerTransportAttempts()).isEqualTo(transportsBefore);
        Resp gates = adminCall("GET", "/api/v5/admin/safety-gates", null, token, null);
        assertThat(gates.status()).isEqualTo(200);
        assertThat(gates.body().get("paidCallsEnabled").asBoolean()).isFalse();
        Integer liveInvocations = jdbc.queryForObject(
                "SELECT COUNT(*) FROM v5_model_invocation WHERE synthetic = FALSE", Integer.class);
        assertThat(liveInvocations).isZero();
    }

    private Stack publishChatRoute(String token, String promptBody, String idem) {
        publishProviderAndModel(token, idem);
        String promptVersion = publishPrompt(token, "ov" + suffix(), promptBody, idem);
        String policyRef = publishBudgetPolicy(token, 5000, idem);
        Resp route = publishRoute(token, promptVersion, policyRef, idem);
        return new Stack(promptVersion, route.body().get("version").asInt(),
                route.body().get("routeId").asString(), policyRef);
    }

    private Stack publishNextRoute(String token, String promptBody, String idem) {
        String promptVersion = publishPrompt(token, "ov" + suffix(), promptBody, idem);
        String policyRef = jdbc.queryForObject("""
                SELECT policy_id || '@' || version FROM v5_admin_budget_policy
                 WHERE policy_id = 'ditto.chat' AND status = 'PUBLISHED'
                """, String.class);
        Resp route = publishRoute(token, promptVersion, policyRef, idem);
        return new Stack(promptVersion, route.body().get("version").asInt(),
                route.body().get("routeId").asString(), policyRef);
    }

    private void publishProviderAndModel(String token, String idem) {
        String providerStatus = jdbc.queryForObject("""
                SELECT status FROM v5_admin_provider_revision WHERE provider_id = 'longcat' AND revision = 1
                """, String.class);
        if (!"PUBLISHED".equals(providerStatus)) {
            Resp provider = adminCall("POST", "/api/v5/admin/providers/longcat/publish", Map.of(), token, idem + "-prov");
            assertThat(provider.status()).as("%s", provider.body()).isEqualTo(200);
        }
        String modelStatus = jdbc.queryForObject("""
                SELECT status FROM v5_admin_model_revision WHERE model_id = 'longcat-2.5' AND revision = 1
                """, String.class);
        if (!"PUBLISHED".equals(modelStatus)) {
            Resp model = adminCall("POST", "/api/v5/admin/models/longcat-2.5/publish", Map.of(), token, idem + "-model");
            assertThat(model.status()).as("%s", model.body()).isEqualTo(200);
        }
        assertThat(jdbc.queryForObject("""
                SELECT status FROM v5_admin_provider_revision WHERE provider_id = 'longcat' AND revision = 1
                """, String.class)).isEqualTo("PUBLISHED");
        assertThat(jdbc.queryForObject("""
                SELECT status FROM v5_admin_model_revision WHERE model_id = 'longcat-2.5' AND revision = 1
                """, String.class)).isEqualTo("PUBLISHED");
    }

    private String publishPrompt(String token, String version, String bodyText, String idem) {
        Resp draft = adminCall("POST", "/api/v5/admin/prompts/ditto.chat/drafts", Map.of(
                "version", version,
                "bodyText", bodyText,
                "taskType", PROMPT_KEY,
                "schemaId", "ditto-output-1"), token, idem + "-prompt-d");
        assertThat(draft.status()).as("%s", draft.body()).isEqualTo(200);
        String expected = jdbc.queryForObject("""
                SELECT version FROM v5_admin_prompt_version
                 WHERE prompt_key = 'ditto.chat' AND status = 'PUBLISHED'
                """, String.class).trim();
        Resp pub = adminCall("POST", "/api/v5/admin/prompts/ditto.chat/publish", Map.of(
                "expectedCurrent", expected,
                "draftVersion", version,
                "changeReason", idem), token, idem + "-prompt-p");
        assertThat(pub.status()).as("%s", pub.body()).isEqualTo(200);
        return version;
    }

    private String publishBudgetPolicy(String token, int limitTokens, String idem) {
        Resp draft = adminCall("POST", "/api/v5/admin/budget-policies",
                policyBody("ditto.chat", limitTokens, idem), token, idem + "-policy-d");
        assertThat(draft.status()).as("%s", draft.body()).isEqualTo(200);
        int version = draft.body().get("version").asInt();
        Integer published = jdbc.query("""
                SELECT version FROM v5_admin_budget_policy
                 WHERE policy_id = 'ditto.chat' AND status = 'PUBLISHED'
                """, rs -> rs.next() ? rs.getInt(1) : null);
        int expected = published == null ? 0 : published;
        Resp pub = adminCall("POST", "/api/v5/admin/budget-policies/ditto.chat/publish",
                Map.of("expectedVersion", expected, "draftVersion", version, "changeReason", idem),
                token, idem + "-policy-p");
        assertThat(pub.status()).as("%s", pub.body()).isEqualTo(200);
        return "ditto.chat@" + version;
    }

    private Resp publishRoute(String token, String promptVersion, String policyRef, String idem) {
        Integer expected = jdbc.queryForObject(
                "SELECT version FROM v5_admin_model_route WHERE route_id = ?", Integer.class, ROUTE_ID);
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("taskType", PROMPT_KEY);
        body.put("status", "PUBLISHED");
        body.put("providerVersion", "longcat@1");
        body.put("modelVersion", "longcat-2.5@1");
        body.put("protocol", "OPENAI_CHAT_COMPLETIONS");
        body.put("promptVersion", promptVersion);
        body.put("outputSchemaVersion", "ditto-output-1");
        body.put("budgetPolicyVersion", policyRef);
        body.put("allowedExecutionModes", List.of("DETERMINISTIC", "OFFLINE_STUB"));
        body.put("expectedVersion", expected);
        Resp pub = putRoute(token, body, idem + "-route");
        assertThat(pub.status()).as("%s", pub.body()).isEqualTo(200);
        assertThat(pub.body().get("status").asString()).isEqualTo("PUBLISHED");
        return pub;
    }

    private Map<String, Object> policyBody(String policyId, int limitTokens, String reason) {
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("policyId", policyId);
        body.put("changeReason", reason);
        body.put("payload", Map.of(
                "limitTokens", limitTokens,
                "unit", "TOKENS",
                "scopeType", "USER_PURPOSE",
                "currency", "SYNTHETIC",
                "metadata", Map.of("taskType", PROMPT_KEY)));
        return body;
    }

    private void allowStub(String userToken, long userId) {
        ditto.setExecutionMode("OFFLINE_STUB");
        ditto.setGatewayProbeEnabled(false);
        gateway.setPaidCallsEnabled(false);
        grantPurpose(userToken, "MODEL_PROCESSING", "grant-model-" + userId);
        grantExport(userId);
        budgets.ensureAccountFromPolicy(userId, "ONBOARDING_EXTEND");
    }

    private FrozenTurn speak(String userToken, String idem) {
        String sessionId = openSession(userToken, idem + "-open");
        Resp posted = message(userToken, sessionId, "not-an-option", idem + "-c", idem + "-m");
        assertThat(posted.status()).as("%s", posted.body()).isEqualTo(200);
        return readTurn(sessionId);
    }

    private String openSession(String userToken, String idem) {
        Resp open = dittoOpen(userToken, idem);
        assertThat(open.status()).as("%s", open.body()).isEqualTo(201);
        return open.body().get("sessionId").asString();
    }

    private FrozenTurn readTurn(String sessionId) {
        Map<String, Object> row = jdbc.queryForMap("""
                SELECT TRIM(config_digest) AS digest,
                       TRIM(prompt_version) AS prompt_version,
                       execution_config_json::text AS cfg
                  FROM v5_ditto_turn
                 WHERE session_id = ?
                 ORDER BY started_at DESC
                 LIMIT 1
                """, sessionId);
        String raw = String.valueOf(row.get("cfg"));
        return new FrozenTurn(sessionId, String.valueOf(row.get("digest")).trim(),
                String.valueOf(row.get("prompt_version")).trim(), raw, JSON.readTree(raw));
    }

    private void grantPurpose(String token, String purpose, String key) {
        Resp policy = adminCall("GET", "/api/v5/me/consent-policies/" + purpose, null, token, null);
        assertThat(policy.status()).as("%s", policy.body()).isEqualTo(200);
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("status", "GRANTED");
        body.put("policyVersion", policy.body().get("policyVersion").asString());
        body.put("statementDigest", policy.body().get("statementDigest").asString());
        Resp granted = adminCall("PUT", "/api/v5/me/consents/" + purpose, body, token, key);
        assertThat(granted.status()).as("%s", granted.body()).isEqualTo(200);
    }

    private void grantExport(long userId) {
        jdbc.update("""
                INSERT INTO relationship_profile_lifecycle (
                  user_id, latest_processed_source_version, generation_epoch,
                  processing_authorization, model_export_authorization, updated_at)
                VALUES (?, 0, 1, 'revoked', 'granted', NOW())
                ON CONFLICT (user_id) DO UPDATE SET model_export_authorization = 'granted'
                """, userId);
    }

    private Resp draftInt(String token, String key, int value, String idem) {
        Resp draft = adminCall("POST", "/api/v5/admin/configs/" + key + "/drafts",
                Map.of("payload", Map.of("value", value), "changeReason", idem), token, idem);
        assertThat(draft.status()).as("%s", draft.body()).isEqualTo(200);
        return draft;
    }

    private void publishInt(String token, String key, int value, String idem) {
        Resp draft = draftInt(token, key, value, idem + "-d");
        int expected = currentVersion(key);
        Resp pub = adminCall("POST", "/api/v5/admin/configs/" + key + "/publish",
                Map.of("expectedVersion", expected, "draftVersion", draft.body().get("version").asInt(),
                        "changeReason", idem),
                token, idem + "-p");
        assertThat(pub.status()).as("%s", pub.body()).isEqualTo(200);
        resolver.clearCache();
    }

    private Resp publishSessions(String token, boolean allowed, String idem) {
        return publishBool(token, "ditto.message.new_sessions_allowed", allowed, idem);
    }

    private Resp publishBool(String token, String key, boolean value, String idem) {
        Resp draft = adminCall("POST", "/api/v5/admin/configs/" + key + "/drafts",
                Map.of("payload", Map.of("value", value), "changeReason", idem), token, idem + "-d");
        assertThat(draft.status()).as("%s", draft.body()).isEqualTo(200);
        Resp pub = adminCall("POST", "/api/v5/admin/configs/" + key + "/publish",
                Map.of("expectedVersion", currentVersion(key), "draftVersion", draft.body().get("version").asInt(),
                        "changeReason", idem),
                token, idem + "-p");
        assertThat(pub.status()).as("%s", pub.body()).isEqualTo(200);
        resolver.clearCache();
        return pub;
    }

    private int currentVersion(String key) {
        Integer current = jdbc.query("""
                SELECT current_version FROM v5_admin_config_item WHERE config_key = ?
                """, rs -> rs.next() ? (Integer) rs.getObject(1) : null, key);
        return current == null ? 0 : current;
    }

    private Resp putRoute(String token, Map<String, Object> body, String idem) {
        return adminCall("PUT", "/api/v5/admin/model-routes/" + ROUTE_ID, body, token, idem);
    }

    private Resp provider(String token, String providerId, String baseUrl, String credentialRef, String idem) {
        return adminCall("POST", "/api/v5/admin/providers", Map.of(
                "providerId", providerId,
                "providerName", "Probe",
                "baseUrl", baseUrl,
                "credentialRef", credentialRef), token, idem);
    }

    private void createAdmin(String username, String password, List<String> roles, String idem) {
        String token = adminLogin(BOOTSTRAP_USER, BOOTSTRAP_PASS);
        Resp created = adminCall("POST", "/api/v5/admin/administrators",
                Map.of("username", username, "displayName", username, "password", password, "roles", roles),
                token, idem);
        assertThat(created.status()).as("%s", created.body()).isEqualTo(200);
    }

    private Resp loginRaw(String username, String password) {
        return adminCall("POST", "/api/v5/admin/auth/login",
                Map.of("username", username, "password", password), null, null);
    }

    private String adminLogin(String username, String password) {
        Resp login = loginRaw(username, password);
        assertThat(login.status()).as("%s", login.body()).isEqualTo(200);
        return login.body().get("token").asString();
    }

    private int credentialInt(String username, String column) {
        Integer value = jdbc.queryForObject("""
                SELECT c.%s FROM v5_admin_credential c
                  JOIN v5_admin_principal p ON p.admin_id = c.admin_id
                 WHERE p.username = ?
                """.formatted(column), Integer.class, username);
        return value == null ? 0 : value;
    }

    private boolean credentialLocked(String username) {
        Integer locked = jdbc.queryForObject("""
                SELECT COUNT(*) FROM v5_admin_credential c
                  JOIN v5_admin_principal p ON p.admin_id = c.admin_id
                 WHERE p.username = ? AND c.locked_until IS NOT NULL
                """, Integer.class, username);
        return locked != null && locked > 0;
    }

    private int countAudits(String action, String resourceId) {
        Integer count = jdbc.queryForObject("""
                SELECT COUNT(*) FROM v5_admin_audit_event
                 WHERE action = ? AND resource_id = ? AND result = 'SUCCESS'
                """, Integer.class, action, resourceId);
        return count == null ? 0 : count;
    }

    private int countAuditsSince(long floor, String action) {
        Integer count = jdbc.queryForObject("""
                SELECT COUNT(*) FROM v5_admin_audit_event
                 WHERE event_id > ? AND action = ? AND result = 'SUCCESS'
                """, Integer.class, floor, action);
        return count == null ? 0 : count;
    }

    private Resp dittoOpen(String userToken, String key) {
        return adminCall("POST", "/api/v5/me/ditto/sessions",
                Map.of("purpose", "ONBOARDING_EXTEND"), userToken, key);
    }

    private Resp message(String token, String sessionId, String text, String clientMessageId, String key) {
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("text", text);
        body.put("clientMessageId", clientMessageId);
        return adminCall("POST", "/api/v5/me/ditto/sessions/" + sessionId + "/messages", body, token, key);
    }

    private long meId(String token) {
        return Long.parseLong(adminCall("GET", "/api/me", null, token, null).body().get("id").asString());
    }

    private static String budgetKey(long userId) {
        return "user:" + userId + ":purpose:ONBOARDING_EXTEND:task:ditto.chat";
    }

    private BudgetLedger.Reserve sample(String parent, String reservationId, long tokens) {
        return new BudgetLedger.Reserve(reservationId, hex64(reservationId), parent, "run_" + suffix(), tokens,
                "ditto.chat", 1L, "ONBOARDING_EXTEND", hex64("input"), "ditto-chat-prompt-1", "1",
                "offline-stub", "offline-stub-1", "ditto.chat");
    }

    private static String hex64(String seed) {
        String raw = seed.replace("-", "").replace("_", "");
        StringBuilder out = new StringBuilder();
        for (int i = 0; i < raw.length() && out.length() < 64; i++) {
            out.append(String.format("%02x", (int) raw.charAt(i)));
        }
        while (out.length() < 64) out.append('0');
        return out.substring(0, 64);
    }

    private static String suffix() {
        return UUID.randomUUID().toString().replace("-", "").substring(0, 8);
    }

    private List<Resp> race(int threads, Supplier<Resp> call) throws Exception {
        ExecutorService pool = Executors.newFixedThreadPool(threads);
        CountDownLatch start = new CountDownLatch(1);
        List<Future<Resp>> futures = new ArrayList<>();
        for (int i = 0; i < threads; i++) {
            futures.add(pool.submit(() -> {
                start.await();
                return call.get();
            }));
        }
        start.countDown();
        List<Resp> responses = new ArrayList<>();
        for (Future<Resp> future : futures) {
            responses.add(future.get(30, TimeUnit.SECONDS));
        }
        pool.shutdown();
        return responses;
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

    private record Stack(String promptVersion, int routeVersion, String routeId, String policyRef) {}

    private record FrozenTurn(String sessionId, String digest, String promptVersion, String rawJson, JsonNode config) {}
}
