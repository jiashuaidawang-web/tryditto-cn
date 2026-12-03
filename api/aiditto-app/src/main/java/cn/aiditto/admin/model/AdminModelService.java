package cn.aiditto.admin.model;

import cn.aiditto.admin.audit.AdminAuditService;
import cn.aiditto.admin.auth.AdminPrincipal;
import cn.aiditto.admin.budget.AdminBudgetService;
import cn.aiditto.admin.config.ExecutionConfigResolver;
import cn.aiditto.admin.idempotency.AdminIdempotencyService;
import cn.aiditto.admin.support.AdminDigests;
import cn.aiditto.domain.common.DomainException;
import cn.aiditto.domain.common.ErrorCode;
import cn.aiditto.infra.json.Json;
import cn.aiditto.infra.web.Times;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.sql.Timestamp;
import java.time.Clock;
import java.time.Instant;
import java.util.ArrayList;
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
    private static final Set<String> MODEL_CONTENT_KEYS = Set.of(
            "modelVersion", "protocolBinding", "capabilitySet", "contextWindow", "maxOutputTokens",
            "reasoningPolicy", "structuredOutputSupport", "toolCallingSupport", "streamSupport",
            "embeddingSupport", "priceVersionRef", "enabled");

    private final JdbcTemplate jdbc;
    private final AdminBudgetService budgets;
    private final ExecutionConfigResolver executionConfig;
    private final AdminIdempotencyService idempotency;
    private final AdminAuditService audit;
    private final Clock clock;

    public AdminModelService(JdbcTemplate jdbc, AdminBudgetService budgets, ExecutionConfigResolver executionConfig,
                             AdminIdempotencyService idempotency, AdminAuditService audit, Clock clock) {
        this.jdbc = jdbc;
        this.budgets = budgets;
        this.executionConfig = executionConfig;
        this.idempotency = idempotency;
        this.audit = audit;
        this.clock = clock;
    }

    public List<Map<String, Object>> listModels() {
        List<Map<String, Object>> models = jdbc.queryForList("""
                SELECT model_id, provider_id, model_version, protocol_binding, capability_set, context_window,
                       max_output_tokens, reasoning_policy, structured_output_support, tool_calling_support,
                       stream_support, embedding_support, price_version_ref, enabled, config_version,
                       current_revision, status, updated_at
                  FROM v5_admin_model ORDER BY model_id
                """);
        for (Map<String, Object> model : models) {
            int current = num(model.get("current_revision"));
            model.put("revision", current);
            model.put("capabilities", jdbc.queryForList("""
                    SELECT protocol, capability, status, note FROM v5_admin_model_capability WHERE model_id = ?
                    """, model.get("model_id")));
            Integer draft = jdbc.query("""
                    SELECT MAX(revision) FROM v5_admin_model_revision
                     WHERE model_id = ? AND status = 'DRAFT'
                    """, rs -> rs.next() ? (Integer) rs.getObject(1) : null, model.get("model_id"));
            if (draft != null && draft != current) model.put("draftRevision", draft);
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
                if (body.get("enabled") instanceof Boolean b && b) {
                    throw DomainException.invalid("protocolBinding", "未实现协议不能启用");
                }
            }
            Integer provider = jdbc.queryForObject(
                    "SELECT COUNT(*) FROM v5_admin_provider WHERE provider_id = ?", Integer.class, providerId);
            if (provider == null || provider == 0) throw new DomainException(ErrorCode.NOT_FOUND, "找不到 provider");
            ModelContent content = new ModelContent(
                    providerId, str(body.get("modelVersion")), protocol,
                    Json.write(body.get("capabilitySet") == null ? Map.of() : body.get("capabilitySet")),
                    intOrNull(body.get("contextWindow")), intOrNull(body.get("maxOutputTokens")),
                    emptyToNull(str(body.get("reasoningPolicy"))),
                    Boolean.TRUE.equals(body.get("structuredOutputSupport")),
                    Boolean.TRUE.equals(body.get("toolCallingSupport")),
                    Boolean.TRUE.equals(body.get("streamSupport")),
                    Boolean.TRUE.equals(body.get("embeddingSupport")),
                    emptyToNull(str(body.get("priceVersionRef"))),
                    false);
            jdbc.update("""
                    INSERT INTO v5_admin_model (
                      model_id, provider_id, model_version, protocol_binding, capability_set,
                      context_window, max_output_tokens, reasoning_policy,
                      structured_output_support, tool_calling_support, stream_support, embedding_support,
                      price_version_ref, enabled, config_version, current_revision, status, created_at, updated_at)
                    VALUES (?,?,?,?,?::jsonb,?,?,?,?,?,?,?,?,FALSE,1,1,'DRAFT',?,?)
                    """, modelId, providerId, content.modelVersion(), protocol, content.capabilityJson(),
                    content.contextWindow(), content.maxOutputTokens(), content.reasoningPolicy(),
                    content.structuredOutput(), content.toolCalling(), content.stream(), content.embedding(),
                    content.priceVersionRef(), Timestamp.from(now), Timestamp.from(now));
            insertModelRevision(modelId, 1, content, "DRAFT", now);
            audit.record(actor.adminId(), "MODEL_CREATE", "model", modelId, null, idempotencyKey,
                    null, 1, null, "SUCCESS", Map.of("protocol", protocol), now);
            Map<String, Object> created = new LinkedHashMap<>();
            created.put("modelId", modelId);
            created.put("status", "DRAFT");
            created.put("revision", 1);
            created.put("currentRevision", 1);
            return created;
        }, now);
    }

    @Transactional
    public Map<String, Object> patchModel(AdminPrincipal actor, String modelId, Map<String, Object> body,
                                          String idempotencyKey) {
        Instant now = Times.millis(clock.instant());
        Map<String, Object> req = new LinkedHashMap<>(body == null ? Map.of() : body);
        req.put("modelId", modelId);
        return idempotency.run(actor.adminId(), "model.patch." + modelId, idempotencyKey, req, () ->
                applyModel(actor, modelId, req, idempotencyKey, now, false), now);
    }

    @Transactional
    public Map<String, Object> publishModel(AdminPrincipal actor, String modelId, Map<String, Object> body,
                                            String idempotencyKey) {
        Instant now = Times.millis(clock.instant());
        Map<String, Object> req = new LinkedHashMap<>(body == null ? Map.of() : body);
        req.put("modelId", modelId);
        req.put("status", "PUBLISHED");
        return idempotency.run(actor.adminId(), "model.publish." + modelId, idempotencyKey, req, () ->
                applyModel(actor, modelId, req, idempotencyKey, now, true), now);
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
        if (body == null) throw DomainException.invalid("body", "缺少路由");
        Map<String, Object> req = new LinkedHashMap<>(body);
        req.put("routeKey", routeKey);
        return idempotency.run(actor.adminId(), "route.put." + routeKey, idempotencyKey, req, () ->
                putRouteLocked(actor, routeKey, body, idempotencyKey, now), now);
    }

    @Transactional
    public Map<String, Object> rollbackRoute(AdminPrincipal actor, String routeKey, Map<String, Object> body,
                                             String idempotencyKey) {
        Instant now = Times.millis(clock.instant());
        Map<String, Object> req = new LinkedHashMap<>(body == null ? Map.of() : body);
        req.put("routeKey", routeKey);
        return idempotency.run(actor.adminId(), "route.rollback." + routeKey, idempotencyKey, req, () ->
                rollbackLocked(actor, routeKey, req, idempotencyKey, now), now);
    }

    private Map<String, Object> applyModel(AdminPrincipal actor, String modelId, Map<String, Object> body,
                                           String idempotencyKey, Instant now, boolean forcePublish) {
        rejectIllegalCapabilities(body);
        Map<String, Object> identity = lockModel(modelId);
        ensureModelRevision(modelId, identity, now);
        int head = maxModelRevision(modelId);
        Integer expected = expectedRevision(body);
        if (expected != null && expected != head) {
            throw new DomainException(ErrorCode.CONFIG_VERSION_CONFLICT, "模型修订版本冲突");
        }
        Map<String, Object> headRow = modelRevision(modelId, head);
        ModelContent content = mergeModel(headRow, body);
        String requested = forcePublish ? "PUBLISHED" : requestedStatus(body, str(headRow.get("status")));
        if ("PUBLISHED".equals(requested) && !IMPLEMENTED.contains(content.protocol())) {
            throw DomainException.invalid("protocolBinding", "未实现协议不能发布");
        }
        boolean contentChange = hasAny(body, MODEL_CONTENT_KEYS) || body.containsKey("status");
        if (!contentChange) {
            int version = num(identity.get("config_version")) + 1;
            jdbc.update("""
                    UPDATE v5_admin_model SET config_version = ?, updated_at = ? WHERE model_id = ?
                    """, version, Timestamp.from(now), modelId);
            audit.record(actor.adminId(), "MODEL_PATCH", "model", modelId, null, idempotencyKey,
                    version - 1, version, null, "SUCCESS", Map.of(), now);
            return modelView(modelId, version, head);
        }
        if ("DRAFT".equals(str(headRow.get("status")))) {
            if (updateModelDraft(modelId, head, content) != 1) {
                throw new DomainException(ErrorCode.CONFIG_VERSION_CONFLICT, "模型修订版本冲突");
            }
            mirrorModel(modelId, content, "DISABLED".equals(requested) ? "DISABLED" : "DRAFT",
                    head, num(identity.get("config_version")) + 1, now);
            audit.record(actor.adminId(), "MODEL_PATCH", "model", modelId, null, idempotencyKey,
                    head, head, null, "SUCCESS", Map.of("revision", head), now);
            if ("PUBLISHED".equals(requested)) return publishModelRevision(actor, modelId, head, idempotencyKey, now);
            return modelView(modelId, num(identity.get("config_version")) + 1, head);
        }
        if ("PUBLISHED".equals(requested) && !hasAny(body, MODEL_CONTENT_KEYS)
                && "PUBLISHED".equals(str(headRow.get("status")))) {
            return modelView(modelId, num(identity.get("config_version")), head);
        }
        int next = head + 1;
        insertModelRevision(modelId, next, content, "DRAFT", now);
        audit.record(actor.adminId(), "MODEL_PATCH", "model", modelId, null, idempotencyKey,
                head, next, null, "SUCCESS", Map.of("revision", next, "draft", true), now);
        if ("PUBLISHED".equals(requested)) return publishModelRevision(actor, modelId, next, idempotencyKey, now);
        jdbc.update("UPDATE v5_admin_model SET updated_at = ? WHERE model_id = ?", Timestamp.from(now), modelId);
        Map<String, Object> pending = modelView(modelId, num(identity.get("config_version")), head);
        pending.put("draftRevision", next);
        return pending;
    }

    private Map<String, Object> publishModelRevision(AdminPrincipal actor, String modelId, int revision,
                                                     String idempotencyKey, Instant now) {
        Map<String, Object> draft = modelRevision(modelId, revision);
        if (!"DRAFT".equals(str(draft.get("status")))) {
            throw new DomainException(ErrorCode.CONFIG_VERSION_CONFLICT, "模型修订版本冲突");
        }
        ModelContent content = contentOfModel(draft).withEnabled(false);
        if (!IMPLEMENTED.contains(content.protocol())) {
            throw DomainException.invalid("protocolBinding", "未实现协议不能发布");
        }
        jdbc.update("""
                UPDATE v5_admin_model_revision SET status = 'SUPERSEDED'
                 WHERE model_id = ? AND status = 'PUBLISHED'
                """, modelId);
        int published = jdbc.update("""
                UPDATE v5_admin_model_revision
                   SET status = 'PUBLISHED', enabled = FALSE, digest = ?
                 WHERE model_id = ? AND revision = ? AND status = 'DRAFT'
                """, content.digest(), modelId, revision);
        if (published != 1) throw new DomainException(ErrorCode.CONFIG_VERSION_CONFLICT, "模型修订版本冲突");
        Map<String, Object> identity = lockModel(modelId);
        int configVersion = Math.max(revision, num(identity.get("config_version")));
        mirrorModel(modelId, content, "PUBLISHED", revision, configVersion, now);
        audit.record(actor.adminId(), "MODEL_PUBLISH", "model", modelId, null, idempotencyKey,
                null, revision, null, "SUCCESS", Map.of("revision", revision), now);
        return modelView(modelId, configVersion, revision);
    }

    private Map<String, Object> putRouteLocked(AdminPrincipal actor, String routeKey, Map<String, Object> body,
                                               String idempotencyKey, Instant now) {
        String taskHint = str(body.get("taskType"));
        if (taskHint.isBlank()) {
            taskHint = jdbc.query("""
                    SELECT task_type FROM v5_admin_model_route WHERE route_id = ?
                    """, rs -> rs.next() ? rs.getString(1) : "", routeKey);
            if (taskHint == null || taskHint.isBlank()) taskHint = routeKey;
        }
        lockTask(taskHint);
        List<Map<String, Object>> existing = jdbc.queryForList(
                "SELECT * FROM v5_admin_model_route WHERE route_id = ? FOR UPDATE", routeKey);
        Map<String, Object> current = existing.isEmpty() ? null : existing.get(0);
        String taskType = firstNonBlank(str(body.get("taskType")), current == null ? "" : str(current.get("task_type")), routeKey);
        if (!taskType.equals(taskHint)) lockTask(taskType);
        String status = str(body.get("status"));
        if (status.isBlank()) {
            status = current != null && "PUBLISHED".equals(str(current.get("status"))) ? "DRAFT" : "DRAFT";
            if (current != null && !body.containsKey("status") && "DRAFT".equals(str(current.get("status")))) {
                status = "DRAFT";
            }
        }
        if (!Set.of("DRAFT", "PUBLISHED", "DISABLED").contains(status)) {
            throw DomainException.invalid("status", "路由状态只能是 DRAFT|PUBLISHED|DISABLED");
        }
        List<String> modes = modesOf(body, current);
        for (String mode : modes) {
            if (!ALLOWED_MODES.contains(mode)) {
                throw DomainException.invalid("allowedExecutionModes", "ADMIN-01 仅允许 DETERMINISTIC|OFFLINE_STUB");
            }
        }
        String protocol = firstNonBlank(str(body.get("protocol")).toUpperCase(Locale.ROOT),
                current == null ? "" : str(current.get("protocol")).toUpperCase(Locale.ROOT));
        String budgetPolicyVersion = resolveBudgetPolicyVersion(taskType,
                body.containsKey("budgetPolicyVersion") ? body.get("budgetPolicyVersion")
                        : current == null ? null : current.get("budget_policy_version"));
        RouteContent content = new RouteContent(
                taskType,
                picked(body, "providerVersion", current, "provider_version"),
                picked(body, "modelVersion", current, "model_version"),
                protocol,
                picked(body, "promptVersion", current, "prompt_version"),
                picked(body, "outputSchemaVersion", current, "output_schema_version"),
                budgetPolicyVersion == null ? "" : budgetPolicyVersion,
                Json.write(modes),
                timeoutOf(body, current),
                retryOf(body, current));
        executionConfig.assertKnownVersions(content.providerVersion(), content.modelVersion(),
                content.promptVersion(), content.schemaVersion());
        if ("PUBLISHED".equals(status)) validatePublishable(content);
        Integer expected = body.get("expectedVersion") instanceof Number n ? n.intValue() : null;
        if (current == null) {
            supersedeIfPublishing(taskType, status, now);
            insertRoute(routeKey, content, 1, status, now);
            audit.record(actor.adminId(), "ROUTE_PUT", "model_route", routeKey, null, idempotencyKey,
                    expected, 1, null, "SUCCESS", Map.of("status", status), now);
            return routeResult(routeKey, taskType, 1, status, content.budgetPolicyVersion());
        }
        int version = num(current.get("version"));
        if (expected != null && expected != version) {
            throw new DomainException(ErrorCode.CONFIG_VERSION_CONFLICT, "路由版本冲突");
        }
        String existingStatus = str(current.get("status"));
        if ("DRAFT".equals(existingStatus)) {
            if ("PUBLISHED".equals(status)) supersedePublished(taskType, routeKey, now);
            int next = version + 1;
            int updated = jdbc.update("""
                    UPDATE v5_admin_model_route
                       SET task_type = ?, provider_version = ?, model_version = ?, protocol = ?,
                           prompt_version = ?, output_schema_version = ?, budget_policy_version = ?,
                           allowed_execution_modes = ?::jsonb, timeout_ms = ?, retry_policy = ?::jsonb,
                           version = ?, status = ?, updated_at = ?
                     WHERE route_id = ? AND status = 'DRAFT' AND version = ?
                    """, content.taskType(), emptyToNull(content.providerVersion()), emptyToNull(content.modelVersion()),
                    emptyToNull(content.protocol()), emptyToNull(content.promptVersion()),
                    emptyToNull(content.schemaVersion()), emptyToNull(content.budgetPolicyVersion()),
                    content.modesJson(), content.timeoutMs(), content.retryJson(), next, status,
                    Timestamp.from(now), routeKey, version);
            if (updated != 1) throw new DomainException(ErrorCode.CONFIG_VERSION_CONFLICT, "路由版本冲突");
            audit.record(actor.adminId(), "ROUTE_PUT", "model_route", routeKey, null, idempotencyKey,
                    version, next, null, "SUCCESS", Map.of("status", status), now);
            return routeResult(routeKey, taskType, next, status, content.budgetPolicyVersion());
        }
        int next = maxRouteVersion(taskType) + 1;
        String newId = family(routeKey) + ":" + next;
        if (newId.length() > 96) throw DomainException.invalid("routeId", "route_id 过长");
        if ("PUBLISHED".equals(status) || "DISABLED".equals(status)) {
            supersedePublished(taskType, "", now);
        }
        String storedStatus = "DISABLED".equals(status) ? "DISABLED" : status;
        try {
            insertRoute(newId, content, next, storedStatus, now);
        } catch (DuplicateKeyException ex) {
            throw new DomainException(ErrorCode.CONFIG_VERSION_CONFLICT, "路由版本冲突");
        }
        audit.record(actor.adminId(), "ROUTE_PUT", "model_route", newId, null, idempotencyKey,
                version, next, null, "SUCCESS", Map.of("status", storedStatus, "previousRouteId", routeKey), now);
        return routeResult(newId, taskType, next, storedStatus, content.budgetPolicyVersion());
    }

    private Map<String, Object> rollbackLocked(AdminPrincipal actor, String routeKey, Map<String, Object> body,
                                               String idempotencyKey, Instant now) {
        Map<String, Object> hinted = jdbc.queryForList(
                "SELECT task_type FROM v5_admin_model_route WHERE route_id = ?", routeKey)
                .stream().findFirst().orElse(Map.of());
        String taskType = firstNonBlank(str(body.get("taskType")), str(hinted.get("task_type")), routeKey);
        lockTask(taskType);
        List<Map<String, Object>> published = jdbc.queryForList("""
                SELECT * FROM v5_admin_model_route
                 WHERE task_type = ? AND status = 'PUBLISHED' FOR UPDATE
                """, taskType);
        if (published.isEmpty()) throw new DomainException(ErrorCode.NOT_FOUND, "没有可回滚的已发布路由");
        Map<String, Object> current = published.get(0);
        int currentVersion = num(current.get("version"));
        if (body.get("expectedVersion") instanceof Number n && n.intValue() != currentVersion) {
            throw new DomainException(ErrorCode.CONFIG_VERSION_CONFLICT, "路由版本冲突");
        }
        Map<String, Object> source = previousRoute(taskType, currentVersion, str(current.get("route_id")), body);
        RouteContent content = contentOfRoute(source);
        validatePublishable(content);
        int next = maxRouteVersion(taskType) + 1;
        String newId = family(routeKey) + ":" + next;
        if (newId.length() > 96) throw DomainException.invalid("routeId", "route_id 过长");
        supersedePublished(taskType, "", now);
        try {
            insertRoute(newId, content, next, "PUBLISHED", now);
        } catch (DuplicateKeyException ex) {
            throw new DomainException(ErrorCode.CONFIG_VERSION_CONFLICT, "路由版本冲突");
        }
        audit.record(actor.adminId(), "ROUTE_ROLLBACK", "model_route", newId, null, idempotencyKey,
                currentVersion, next, null, "SUCCESS",
                Map.of("sourceRouteId", source.get("route_id"), "sourceVersion", source.get("version")), now);
        return routeResult(newId, taskType, next, "PUBLISHED", content.budgetPolicyVersion());
    }

    private Map<String, Object> previousRoute(String taskType, int currentVersion, String currentId,
                                              Map<String, Object> body) {
        if (body.get("targetVersion") instanceof Number n) {
            int target = n.intValue();
            if (target == currentVersion) throw DomainException.invalid("targetVersion", "不能回滚到当前版本");
            List<Map<String, Object>> rows = jdbc.queryForList("""
                    SELECT * FROM v5_admin_model_route
                     WHERE task_type = ? AND version = ? AND route_id <> ?
                     ORDER BY updated_at DESC
                    """, taskType, target, currentId);
            if (rows.isEmpty()) throw new DomainException(ErrorCode.NOT_FOUND, "找不到要回滚的路由版本");
            return rows.get(0);
        }
        List<Map<String, Object>> rows = jdbc.queryForList("""
                SELECT * FROM v5_admin_model_route
                 WHERE task_type = ? AND version < ? AND route_id <> ?
                   AND status IN ('SUPERSEDED', 'DISABLED', 'PUBLISHED')
                 ORDER BY version DESC
                 LIMIT 1
                """, taskType, currentVersion, currentId);
        if (rows.isEmpty()) throw new DomainException(ErrorCode.NOT_FOUND, "没有更早的路由版本");
        return rows.get(0);
    }

    private void validatePublishable(RouteContent content) {
        if (content.protocol().isBlank() || "NOT_IMPLEMENTED".equals(content.protocol())
                || !IMPLEMENTED.contains(content.protocol())) {
            throw DomainException.invalid("protocol", "未实现协议不能发布为可执行路由");
        }
        if (content.budgetPolicyVersion().isBlank()) {
            throw DomainException.invalid("budgetPolicyVersion", "发布路由必须引用已发布的预算策略");
        }
        executionConfig.requireExecutableReferences(
                content.providerVersion(), content.modelVersion(), content.protocol(),
                content.promptVersion(), content.schemaVersion(), content.budgetPolicyVersion());
    }

    private void supersedeIfPublishing(String taskType, String status, Instant now) {
        if ("PUBLISHED".equals(status)) supersedePublished(taskType, "", now);
    }

    private void supersedePublished(String taskType, String exceptRouteId, Instant now) {
        jdbc.update("""
                UPDATE v5_admin_model_route
                   SET status = 'SUPERSEDED', updated_at = ?
                 WHERE task_type = ? AND status = 'PUBLISHED' AND route_id <> ?
                """, Timestamp.from(now), taskType, exceptRouteId == null ? "" : exceptRouteId);
    }

    private void insertRoute(String routeId, RouteContent content, int version, String status, Instant now) {
        jdbc.update("""
                INSERT INTO v5_admin_model_route (
                  route_id, task_type, provider_version, model_version, protocol, prompt_version,
                  output_schema_version, budget_policy_version, allowed_execution_modes, timeout_ms,
                  retry_policy, version, status, created_at, updated_at)
                VALUES (?,?,?,?,?,?,?,?,?::jsonb,?,?::jsonb,?,?,?,?)
                """, routeId, content.taskType(), emptyToNull(content.providerVersion()),
                emptyToNull(content.modelVersion()), emptyToNull(content.protocol()),
                emptyToNull(content.promptVersion()), emptyToNull(content.schemaVersion()),
                emptyToNull(content.budgetPolicyVersion()), content.modesJson(), content.timeoutMs(),
                content.retryJson(), version, status, Timestamp.from(now), Timestamp.from(now));
    }

    private void lockTask(String taskType) {
        jdbc.update("INSERT INTO v5_admin_route_task_lock (task_type) VALUES (?) ON CONFLICT DO NOTHING", taskType);
        jdbc.queryForObject(
                "SELECT task_type FROM v5_admin_route_task_lock WHERE task_type = ? FOR UPDATE",
                String.class, taskType);
    }

    private int maxRouteVersion(String taskType) {
        Integer max = jdbc.queryForObject(
                "SELECT COALESCE(MAX(version), 0) FROM v5_admin_model_route WHERE task_type = ?",
                Integer.class, taskType);
        return max == null ? 0 : max;
    }

    /**
     * A supplied ref must name a published policy. ditto.chat routes with no ref
     * store the published default as {@code policyId@version} when one exists.
     */
    private String resolveBudgetPolicyVersion(String taskType, Object raw) {
        String supplied = str(raw);
        if (!supplied.isBlank()) {
            String published = budgets.publishedDittoChatPolicyRef();
            if (published == null || !published.equals(supplied)) {
                if (!isPublishedPolicyRef(supplied)) {
                    throw DomainException.invalid("budgetPolicyVersion", "没有已发布的预算策略 " + supplied);
                }
            }
            return supplied;
        }
        if ("ditto.chat".equals(taskType)) return budgets.publishedDittoChatPolicyRef();
        return null;
    }

    private boolean isPublishedPolicyRef(String ref) {
        int at = ref.lastIndexOf('@');
        if (at <= 0 || at == ref.length() - 1) {
            throw DomainException.invalid("budgetPolicyVersion", "需要 policyId@version");
        }
        String policyId = ref.substring(0, at);
        int version;
        try {
            version = Integer.parseInt(ref.substring(at + 1));
        } catch (NumberFormatException e) {
            throw DomainException.invalid("budgetPolicyVersion", "需要 policyId@version");
        }
        Integer count = jdbc.queryForObject("""
                SELECT COUNT(*) FROM v5_admin_budget_policy
                 WHERE policy_id = ? AND version = ? AND status = 'PUBLISHED'
                """, Integer.class, policyId, version);
        return count != null && count > 0;
    }

    private void ensureModelRevision(String modelId, Map<String, Object> identity, Instant now) {
        if (maxModelRevision(modelId) > 0) return;
        insertModelRevision(modelId, 1, contentOfModel(identity),
                "PUBLISHED".equals(str(identity.get("status"))) ? "PUBLISHED" : "DRAFT", now);
    }

    private int updateModelDraft(String modelId, int revision, ModelContent content) {
        return jdbc.update("""
                UPDATE v5_admin_model_revision
                   SET provider_id = ?, model_version = ?, protocol_binding = ?, capability_set = ?::jsonb,
                       context_window = ?, max_output_tokens = ?, reasoning_policy = ?,
                       structured_output_support = ?, tool_calling_support = ?, stream_support = ?,
                       embedding_support = ?, price_version_ref = ?, enabled = ?, digest = ?
                 WHERE model_id = ? AND revision = ? AND status = 'DRAFT'
                """, content.providerId(), content.modelVersion(), content.protocol(), content.capabilityJson(),
                content.contextWindow(), content.maxOutputTokens(), content.reasoningPolicy(),
                content.structuredOutput(), content.toolCalling(), content.stream(), content.embedding(),
                content.priceVersionRef(), content.enabled(), content.digest(), modelId, revision);
    }

    private void insertModelRevision(String modelId, int revision, ModelContent content, String status, Instant now) {
        ModelContent stored = "PUBLISHED".equals(status) ? content.withEnabled(false) : content;
        jdbc.update("""
                INSERT INTO v5_admin_model_revision (
                  model_id, revision, provider_id, model_version, protocol_binding, capability_set,
                  context_window, max_output_tokens, reasoning_policy,
                  structured_output_support, tool_calling_support, stream_support, embedding_support,
                  price_version_ref, enabled, status, digest, created_at)
                VALUES (?,?,?,?,?,?::jsonb,?,?,?,?,?,?,?,?,?,?,?,?)
                """, modelId, revision, stored.providerId(), stored.modelVersion(), stored.protocol(),
                stored.capabilityJson(), stored.contextWindow(), stored.maxOutputTokens(), stored.reasoningPolicy(),
                stored.structuredOutput(), stored.toolCalling(), stored.stream(), stored.embedding(),
                stored.priceVersionRef(), stored.enabled(), status, stored.digest(), Timestamp.from(now));
    }

    private void mirrorModel(String modelId, ModelContent content, String status, int revision,
                             int configVersion, Instant now) {
        boolean enabled = "PUBLISHED".equals(status) ? false : content.enabled();
        jdbc.update("""
                UPDATE v5_admin_model
                   SET provider_id = ?, model_version = ?, protocol_binding = ?, capability_set = ?::jsonb,
                       context_window = ?, max_output_tokens = ?, reasoning_policy = ?,
                       structured_output_support = ?, tool_calling_support = ?, stream_support = ?,
                       embedding_support = ?, price_version_ref = ?, enabled = ?, config_version = ?,
                       current_revision = ?, status = ?, updated_at = ?
                 WHERE model_id = ?
                """, content.providerId(), content.modelVersion(), content.protocol(), content.capabilityJson(),
                content.contextWindow(), content.maxOutputTokens(), content.reasoningPolicy(),
                content.structuredOutput(), content.toolCalling(), content.stream(), content.embedding(),
                content.priceVersionRef(), enabled, configVersion, revision, status, Timestamp.from(now), modelId);
    }

    private ModelContent mergeModel(Map<String, Object> head, Map<String, Object> body) {
        ModelContent base = contentOfModel(head);
        String protocol = body.containsKey("protocolBinding")
                ? str(body.get("protocolBinding")).toUpperCase(Locale.ROOT) : base.protocol();
        boolean enabled = body.containsKey("enabled") ? Boolean.TRUE.equals(body.get("enabled")) : base.enabled();
        if ("PUBLISHED".equals(str(body.get("status")))) enabled = false;
        if (!IMPLEMENTED.contains(protocol) && enabled) {
            throw DomainException.invalid("protocolBinding", "未实现协议不能启用");
        }
        return new ModelContent(
                base.providerId(),
                body.containsKey("modelVersion") ? str(body.get("modelVersion")) : base.modelVersion(),
                protocol,
                body.containsKey("capabilitySet") ? Json.write(body.get("capabilitySet")) : base.capabilityJson(),
                body.containsKey("contextWindow") ? intOrNull(body.get("contextWindow")) : base.contextWindow(),
                body.containsKey("maxOutputTokens") ? intOrNull(body.get("maxOutputTokens")) : base.maxOutputTokens(),
                body.containsKey("reasoningPolicy") ? emptyToNull(str(body.get("reasoningPolicy"))) : base.reasoningPolicy(),
                body.containsKey("structuredOutputSupport") ? Boolean.TRUE.equals(body.get("structuredOutputSupport")) : base.structuredOutput(),
                body.containsKey("toolCallingSupport") ? Boolean.TRUE.equals(body.get("toolCallingSupport")) : base.toolCalling(),
                body.containsKey("streamSupport") ? Boolean.TRUE.equals(body.get("streamSupport")) : base.stream(),
                body.containsKey("embeddingSupport") ? Boolean.TRUE.equals(body.get("embeddingSupport")) : base.embedding(),
                body.containsKey("priceVersionRef") ? emptyToNull(str(body.get("priceVersionRef"))) : base.priceVersionRef(),
                enabled);
    }

    private void rejectIllegalCapabilities(Map<String, Object> body) {
        if (body == null || !body.containsKey("capabilities")) return;
        Object caps = body.get("capabilities");
        if (!(caps instanceof List<?> list)) return;
        for (Object item : list) {
            if (item instanceof Map<?, ?> map) {
                String status = str(map.get("status")).toUpperCase(Locale.ROOT);
                if ("LIVE_VERIFIED".equals(status)) {
                    throw new DomainException(ErrorCode.VALIDATION, "不能在无证据时设为 LIVE_VERIFIED");
                }
                if (!CAP_STATUS.contains(status)) throw DomainException.invalid("status", "未知能力状态");
            }
        }
    }

    private Map<String, Object> lockModel(String modelId) {
        List<Map<String, Object>> rows = jdbc.queryForList(
                "SELECT * FROM v5_admin_model WHERE model_id = ? FOR UPDATE", modelId);
        if (rows.isEmpty()) throw new DomainException(ErrorCode.NOT_FOUND, "找不到模型");
        return rows.get(0);
    }

    private Map<String, Object> modelRevision(String modelId, int revision) {
        List<Map<String, Object>> rows = jdbc.queryForList(
                "SELECT * FROM v5_admin_model_revision WHERE model_id = ? AND revision = ?", modelId, revision);
        if (rows.isEmpty()) throw new DomainException(ErrorCode.NOT_FOUND, "找不到模型修订");
        return rows.get(0);
    }

    private int maxModelRevision(String modelId) {
        Integer max = jdbc.queryForObject(
                "SELECT COALESCE(MAX(revision), 0) FROM v5_admin_model_revision WHERE model_id = ?",
                Integer.class, modelId);
        return max == null ? 0 : max;
    }

    private static Map<String, Object> modelView(String modelId, int configVersion, int revision) {
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("modelId", modelId);
        body.put("configVersion", configVersion);
        body.put("revision", revision);
        body.put("currentRevision", revision);
        return body;
    }

    private static Map<String, Object> routeResult(String routeId, String taskType, int version, String status,
                                                   String budgetPolicyVersion) {
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("routeId", routeId);
        result.put("taskType", taskType);
        result.put("version", version);
        result.put("status", status);
        result.put("budgetPolicyVersion", budgetPolicyVersion == null || budgetPolicyVersion.isBlank() ? null : budgetPolicyVersion);
        return result;
    }

    private static ModelContent contentOfModel(Map<String, Object> row) {
        return new ModelContent(
                str(row.get("provider_id")),
                str(row.get("model_version")),
                str(row.get("protocol_binding")).toUpperCase(Locale.ROOT),
                jsonText(row.get("capability_set"), "{}"),
                intOrNull(row.get("context_window")),
                intOrNull(row.get("max_output_tokens")),
                emptyToNull(str(row.get("reasoning_policy"))),
                Boolean.TRUE.equals(row.get("structured_output_support")),
                Boolean.TRUE.equals(row.get("tool_calling_support")),
                Boolean.TRUE.equals(row.get("stream_support")),
                Boolean.TRUE.equals(row.get("embedding_support")),
                emptyToNull(str(row.get("price_version_ref"))),
                Boolean.TRUE.equals(row.get("enabled")));
    }

    private static RouteContent contentOfRoute(Map<String, Object> row) {
        return new RouteContent(
                str(row.get("task_type")),
                str(row.get("provider_version")),
                str(row.get("model_version")),
                str(row.get("protocol")).toUpperCase(Locale.ROOT),
                str(row.get("prompt_version")),
                str(row.get("output_schema_version")),
                str(row.get("budget_policy_version")),
                jsonText(row.get("allowed_execution_modes"), "[\"DETERMINISTIC\",\"OFFLINE_STUB\"]"),
                row.get("timeout_ms") instanceof Number n ? n.intValue() : 30000,
                jsonText(row.get("retry_policy"), "{}"));
    }

    private static List<String> modesOf(Map<String, Object> body, Map<String, Object> current) {
        if (body.get("allowedExecutionModes") instanceof List<?> list) {
            List<String> modes = new ArrayList<>();
            for (Object item : list) modes.add(String.valueOf(item).trim().toUpperCase(Locale.ROOT));
            return modes;
        }
        if (current != null && current.get("allowed_execution_modes") != null) {
            Object parsed;
            try {
                parsed = Json.readPlain(jsonText(current.get("allowed_execution_modes"), "[]"));
            } catch (RuntimeException ex) {
                parsed = List.of();
            }
            if (parsed instanceof List<?> list) {
                List<String> modes = new ArrayList<>();
                for (Object item : list) modes.add(String.valueOf(item).trim().toUpperCase(Locale.ROOT));
                if (!modes.isEmpty()) return modes;
            }
        }
        return List.of("DETERMINISTIC", "OFFLINE_STUB");
    }

    private static int timeoutOf(Map<String, Object> body, Map<String, Object> current) {
        if (body.get("timeoutMs") instanceof Number n) return n.intValue();
        if (current != null && current.get("timeout_ms") instanceof Number n) return n.intValue();
        return 30000;
    }

    private static String retryOf(Map<String, Object> body, Map<String, Object> current) {
        if (body.containsKey("retryPolicy")) {
            return Json.write(body.get("retryPolicy") == null ? Map.of() : body.get("retryPolicy"));
        }
        if (current != null && current.get("retry_policy") != null) return jsonText(current.get("retry_policy"), "{}");
        return "{}";
    }

    private static String picked(Map<String, Object> body, String camel, Map<String, Object> current, String column) {
        if (body.containsKey(camel)) return str(body.get(camel));
        return current == null ? "" : str(current.get(column));
    }

    private static String family(String routeKey) {
        int at = routeKey.lastIndexOf(':');
        if (at > 0 && routeKey.substring(at + 1).matches("\\d+")) return routeKey.substring(0, at);
        return routeKey;
    }

    private static String firstNonBlank(String... values) {
        for (String value : values) {
            if (value != null && !value.isBlank()) return value;
        }
        return "";
    }

    private static boolean hasAny(Map<String, Object> body, Set<String> keys) {
        for (String key : keys) {
            if (body.containsKey(key)) return true;
        }
        return false;
    }

    private static String requestedStatus(Map<String, Object> body, String fallback) {
        if (!body.containsKey("status")) return fallback;
        String status = str(body.get("status"));
        return status.isBlank() ? fallback : status;
    }

    private static Integer expectedRevision(Map<String, Object> body) {
        if (body.get("expectedRevision") instanceof Number n) return n.intValue();
        if (body.get("expectedVersion") instanceof Number n) return n.intValue();
        return null;
    }

    private static String jsonText(Object value, String fallback) {
        if (value == null) return fallback;
        String as = String.valueOf(value).trim();
        if (as.startsWith("[") || as.startsWith("{")) return as;
        return Json.write(value);
    }

    private static String emptyToNull(String value) {
        return value == null || value.isBlank() ? null : value;
    }

    private static Integer intOrNull(Object value) {
        if (value == null) return null;
        if (value instanceof Number n) return n.intValue();
        String raw = String.valueOf(value).trim();
        if (raw.isEmpty() || "null".equalsIgnoreCase(raw)) return null;
        return Integer.parseInt(raw);
    }

    private static int num(Object value) {
        if (value instanceof Number n) return n.intValue();
        return Integer.parseInt(String.valueOf(value).trim());
    }

    private static String str(Object v) {
        return v == null ? "" : String.valueOf(v).trim();
    }

    private record RouteContent(String taskType, String providerVersion, String modelVersion, String protocol,
                                String promptVersion, String schemaVersion, String budgetPolicyVersion,
                                String modesJson, int timeoutMs, String retryJson) {}

    private record ModelContent(String providerId, String modelVersion, String protocol, String capabilityJson,
                                Integer contextWindow, Integer maxOutputTokens, String reasoningPolicy,
                                boolean structuredOutput, boolean toolCalling, boolean stream, boolean embedding,
                                String priceVersionRef, boolean enabled) {
        ModelContent withEnabled(boolean value) {
            return new ModelContent(providerId, modelVersion, protocol, capabilityJson, contextWindow,
                    maxOutputTokens, reasoningPolicy, structuredOutput, toolCalling, stream, embedding,
                    priceVersionRef, value);
        }

        String digest() {
            Map<String, Object> body = new LinkedHashMap<>();
            body.put("providerId", providerId);
            body.put("modelVersion", modelVersion);
            body.put("protocol", protocol);
            body.put("capabilitySet", Json.readPlain(capabilityJson));
            body.put("contextWindow", contextWindow);
            body.put("maxOutputTokens", maxOutputTokens);
            body.put("reasoningPolicy", reasoningPolicy);
            body.put("structuredOutputSupport", structuredOutput);
            body.put("toolCallingSupport", toolCalling);
            body.put("streamSupport", stream);
            body.put("embeddingSupport", embedding);
            body.put("priceVersionRef", priceVersionRef);
            body.put("enabled", enabled);
            return AdminDigests.requestDigest(body);
        }
    }
}
