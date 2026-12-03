package cn.aiditto.admin.model;

import cn.aiditto.admin.audit.AdminAuditService;
import cn.aiditto.admin.auth.AdminPrincipal;
import cn.aiditto.admin.idempotency.AdminIdempotencyService;
import cn.aiditto.domain.common.DomainException;
import cn.aiditto.domain.common.ErrorCode;
import cn.aiditto.infra.json.Json;
import cn.aiditto.infra.web.Times;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.sql.Timestamp;
import java.time.Clock;
import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

@Service
public class AdminModelService {
    private static final Set<String> IMPLEMENTED = Set.of("OPENAI_CHAT_COMPLETIONS");
    private static final Set<String> ALLOWED_MODES = Set.of("DETERMINISTIC", "OFFLINE_STUB");
    private static final Set<String> CAP_STATUS = Set.of(
            "PROVIDER_DECLARED", "TEST_VERIFIED_SYNTHETIC", "LIVE_VERIFIED", "NOT_VERIFIED",
            "NOT_SUPPORTED", "NOT_IMPLEMENTED");

    private final JdbcTemplate jdbc;
    private final AdminIdempotencyService idempotency;
    private final AdminAuditService audit;
    private final Clock clock;

    public AdminModelService(JdbcTemplate jdbc, AdminIdempotencyService idempotency, AdminAuditService audit,
                             Clock clock) {
        this.jdbc = jdbc;
        this.idempotency = idempotency;
        this.audit = audit;
        this.clock = clock;
    }

    public List<Map<String, Object>> listModels() {
        List<Map<String, Object>> models = jdbc.queryForList("""
                SELECT model_id, provider_id, model_version, protocol_binding, capability_set, context_window,
                       max_output_tokens, reasoning_policy, structured_output_support, tool_calling_support,
                       stream_support, embedding_support, price_version_ref, enabled, config_version, status, updated_at
                  FROM v5_admin_model ORDER BY model_id
                """);
        for (Map<String, Object> model : models) {
            model.put("capabilities", jdbc.queryForList("""
                    SELECT protocol, capability, status, note FROM v5_admin_model_capability WHERE model_id = ?
                    """, model.get("model_id")));
        }
        return models;
    }

    @Transactional
    public Map<String, Object> createModel(AdminPrincipal actor, Map<String, Object> body, String idempotencyKey) {
        Instant now = Times.millis(clock.instant());
        return idempotency.run(actor.adminId(), "model.create", idempotencyKey, body, () -> {
            String modelId = str(body.get("modelId"));
            String providerId = str(body.get("providerId"));
            String protocol = str(body.get("protocolBinding")).toUpperCase(Locale.ROOT);
            if (modelId.isBlank() || providerId.isBlank()) throw DomainException.invalid("modelId", "缺少 modelId");
            if (!IMPLEMENTED.contains(protocol) && !"NOT_IMPLEMENTED".equals(str(body.get("status")))) {
                // Unimplemented protocols may be registered only as NOT_IMPLEMENTED / DRAFT disabled.
                if (body.get("enabled") instanceof Boolean b && b) {
                    throw DomainException.invalid("protocolBinding", "未实现协议不能启用");
                }
            }
            Integer provider = jdbc.queryForObject(
                    "SELECT COUNT(*) FROM v5_admin_provider WHERE provider_id = ?", Integer.class, providerId);
            if (provider == null || provider == 0) throw new DomainException(ErrorCode.NOT_FOUND, "找不到 provider");
            jdbc.update("""
                    INSERT INTO v5_admin_model (
                      model_id, provider_id, model_version, protocol_binding, capability_set,
                      context_window, max_output_tokens, reasoning_policy,
                      structured_output_support, tool_calling_support, stream_support, embedding_support,
                      price_version_ref, enabled, config_version, status, created_at, updated_at)
                    VALUES (?,?,?,?,?::jsonb,?,?,?,?,?,?,?,?,FALSE,1,'DRAFT',?,?)
                    """, modelId, providerId, str(body.get("modelVersion")), protocol,
                    Json.write(body.get("capabilitySet") == null ? Map.of() : body.get("capabilitySet")),
                    body.get("contextWindow"), body.get("maxOutputTokens"), body.get("reasoningPolicy"),
                    Boolean.TRUE.equals(body.get("structuredOutputSupport")),
                    Boolean.TRUE.equals(body.get("toolCallingSupport")),
                    Boolean.TRUE.equals(body.get("streamSupport")),
                    Boolean.TRUE.equals(body.get("embeddingSupport")),
                    body.get("priceVersionRef"), Timestamp.from(now), Timestamp.from(now));
            audit.record(actor.adminId(), "MODEL_CREATE", "model", modelId, null, idempotencyKey,
                    null, 1, null, "SUCCESS", Map.of("protocol", protocol), now);
            return Map.of("modelId", modelId, "status", "DRAFT");
        }, now);
    }

    @Transactional
    public Map<String, Object> patchModel(AdminPrincipal actor, String modelId, Map<String, Object> body,
                                          String idempotencyKey) {
        Instant now = Times.millis(clock.instant());
        Map<String, Object> req = new LinkedHashMap<>(body == null ? Map.of() : body);
        req.put("modelId", modelId);
        return idempotency.run(actor.adminId(), "model.patch." + modelId, idempotencyKey, req, () -> {
            List<Map<String, Object>> rows = jdbc.queryForList(
                    "SELECT * FROM v5_admin_model WHERE model_id = ?", modelId);
            if (rows.isEmpty()) throw new DomainException(ErrorCode.NOT_FOUND, "找不到模型");
            if (body != null && body.containsKey("capabilities")) {
                Object caps = body.get("capabilities");
                if (caps instanceof List<?> list) {
                    for (Object item : list) {
                        if (item instanceof Map<?, ?> map) {
                            String status = str(map.get("status")).toUpperCase(Locale.ROOT);
                            if ("LIVE_VERIFIED".equals(status)) {
                                throw new DomainException(ErrorCode.VALIDATION, "不能在无证据时设为 LIVE_VERIFIED");
                            }
                            if (!CAP_STATUS.contains(status)) {
                                throw DomainException.invalid("status", "未知能力状态");
                            }
                        }
                    }
                }
            }
            int version = ((Number) rows.get(0).get("config_version")).intValue() + 1;
            jdbc.update("""
                    UPDATE v5_admin_model SET config_version = ?, updated_at = ?,
                           enabled = COALESCE(?, enabled), status = COALESCE(?, status)
                     WHERE model_id = ?
                    """, version, Timestamp.from(now),
                    body == null ? null : body.get("enabled"),
                    body == null ? null : body.get("status"),
                    modelId);
            audit.record(actor.adminId(), "MODEL_PATCH", "model", modelId, null, idempotencyKey,
                    version - 1, version, null, "SUCCESS", Map.of(), now);
            return Map.of("modelId", modelId, "configVersion", version);
        }, now);
    }

    public List<Map<String, Object>> listRoutes() {
        return jdbc.queryForList("""
                SELECT route_id, task_type, provider_version, model_version, protocol, prompt_version,
                       output_schema_version, budget_policy_version, allowed_execution_modes, timeout_ms,
                       retry_policy, version, status, updated_at
                  FROM v5_admin_model_route ORDER BY task_type, version DESC
                """);
    }

    @Transactional
    public Map<String, Object> putRoute(AdminPrincipal actor, String routeKey, Map<String, Object> body,
                                        String idempotencyKey) {
        Instant now = Times.millis(clock.instant());
        Map<String, Object> req = new LinkedHashMap<>(body == null ? Map.of() : body);
        req.put("routeKey", routeKey);
        return idempotency.run(actor.adminId(), "route.put." + routeKey, idempotencyKey, req, () -> {
            String taskType = str(body.get("taskType"));
            if (taskType.isBlank()) taskType = routeKey;
            String status = str(body.get("status"));
            if (status.isBlank()) status = "DRAFT";
            Object modesRaw = body.get("allowedExecutionModes");
            List<String> modes = modesRaw instanceof List<?> list
                    ? list.stream().map(String::valueOf).toList()
                    : List.of("DETERMINISTIC", "OFFLINE_STUB");
            for (String mode : modes) {
                if (!ALLOWED_MODES.contains(mode.toUpperCase(Locale.ROOT))) {
                    throw DomainException.invalid("allowedExecutionModes",
                            "ADMIN-01 仅允许 DETERMINISTIC|OFFLINE_STUB");
                }
            }
            String protocol = str(body.get("protocol")).toUpperCase(Locale.ROOT);
            if ("PUBLISHED".equals(status) && !protocol.isBlank() && !IMPLEMENTED.contains(protocol)
                    && modes.stream().anyMatch(m -> !"DETERMINISTIC".equalsIgnoreCase(m)
                    && !"OFFLINE_STUB".equalsIgnoreCase(m))) {
                throw DomainException.invalid("protocol", "未实现协议不能发布为可执行路由");
            }
            Integer expected = body.get("expectedVersion") instanceof Number n ? n.intValue() : null;
            List<Map<String, Object>> existing = jdbc.queryForList(
                    "SELECT * FROM v5_admin_model_route WHERE route_id = ?", routeKey);
            int version;
            if (existing.isEmpty()) {
                version = 1;
                jdbc.update("""
                        INSERT INTO v5_admin_model_route (
                          route_id, task_type, provider_version, model_version, protocol, prompt_version,
                          output_schema_version, budget_policy_version, allowed_execution_modes, timeout_ms,
                          retry_policy, version, status, created_at, updated_at)
                        VALUES (?,?,?,?,?,?,?,?,?::jsonb,?,?::jsonb,?,?,?,?)
                        """, routeKey, taskType, body.get("providerVersion"), body.get("modelVersion"), protocol,
                        body.get("promptVersion"), body.get("outputSchemaVersion"), body.get("budgetPolicyVersion"),
                        Json.write(modes), body.get("timeoutMs") instanceof Number n ? n.intValue() : 30000,
                        Json.write(body.get("retryPolicy") == null ? Map.of() : body.get("retryPolicy")),
                        version, status, Timestamp.from(now), Timestamp.from(now));
            } else {
                int current = ((Number) existing.get(0).get("version")).intValue();
                if (expected != null && expected != current) {
                    throw new DomainException(ErrorCode.CONFIG_VERSION_CONFLICT, "路由版本冲突");
                }
                if ("PUBLISHED".equals(status)) {
                    jdbc.update("""
                            UPDATE v5_admin_model_route SET status = 'DISABLED'
                             WHERE task_type = ? AND status = 'PUBLISHED' AND route_id <> ?
                            """, taskType, routeKey);
                }
                version = current + 1;
                jdbc.update("""
                        UPDATE v5_admin_model_route SET task_type = ?, provider_version = ?, model_version = ?,
                               protocol = ?, prompt_version = ?, output_schema_version = ?,
                               budget_policy_version = ?, allowed_execution_modes = ?::jsonb,
                               timeout_ms = COALESCE(?, timeout_ms), retry_policy = COALESCE(?::jsonb, retry_policy),
                               version = ?, status = ?, updated_at = ?
                         WHERE route_id = ?
                        """, taskType, body.get("providerVersion"), body.get("modelVersion"), protocol,
                        body.get("promptVersion"), body.get("outputSchemaVersion"), body.get("budgetPolicyVersion"),
                        Json.write(modes),
                        body.get("timeoutMs") instanceof Number n ? n.intValue() : null,
                        body.get("retryPolicy") == null ? null : Json.write(body.get("retryPolicy")),
                        version, status, Timestamp.from(now), routeKey);
            }
            audit.record(actor.adminId(), "ROUTE_PUT", "model_route", routeKey, null, idempotencyKey,
                    expected, version, null, "SUCCESS", Map.of("status", status), now);
            return Map.of("routeId", routeKey, "taskType", taskType, "version", version, "status", status);
        }, now);
    }

    private static String str(Object v) {
        return v == null ? "" : String.valueOf(v).trim();
    }
}
