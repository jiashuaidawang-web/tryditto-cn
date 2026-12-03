package cn.aiditto.admin.prompt;

import cn.aiditto.admin.AdminProperties;
import cn.aiditto.admin.audit.AdminAuditService;
import cn.aiditto.admin.auth.AdminPrincipal;
import cn.aiditto.admin.idempotency.AdminIdempotencyService;
import cn.aiditto.admin.support.AdminDigests;
import cn.aiditto.domain.common.DomainException;
import cn.aiditto.domain.common.ErrorCode;
import cn.aiditto.infra.web.Times;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.dao.DataIntegrityViolationException;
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
import java.util.Optional;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Admin prompt versions are an overlay catalog.
 *
 * <p>Drafts never affect runtime. A published {@code body_text} is stored as an overlay only.
 * Runtime must still apply {@code PromptRegistry.SYSTEM} as a prefix and floor. This catalog
 * cannot override the tool allowlist ({@code DittoToolPolicy}), M1/M2/M3 gates, or those
 * hard safety SYSTEM constraints. Output schema rows stay read-only.
 * Semantic accuracy remains UNRESOLVED; {@code PRODUCTION_PROMPT_APPROVAL} is not semantic acceptance.
 */
@Service
public class AdminPromptService {
    static final String DEV_CONFIG_PUBLISH = "DEV_CONFIG_PUBLISH";
    static final String PRODUCTION_PROMPT_APPROVAL = "PRODUCTION_PROMPT_APPROVAL";
    private static final Set<String> NON_PROD = Set.of("local", "ci", "isolated");
    private static final Set<String> ALLOWED_VARS = Set.of("clarificationTarget");
    private static final Pattern PLACEHOLDER = Pattern.compile("\\{([^{}]*)\\}");
    private static final Pattern VERSION_TOKEN = Pattern.compile("^[A-Za-z0-9][A-Za-z0-9._-]{0,95}$");

    private final JdbcTemplate jdbc;
    private final AdminIdempotencyService idempotency;
    private final AdminAuditService audit;
    private final AdminProperties properties;
    private final Clock clock;
    private final String integrationEnvironment;

    public AdminPromptService(JdbcTemplate jdbc, AdminIdempotencyService idempotency, AdminAuditService audit,
                              AdminProperties properties, Clock clock,
                              @Value("${aiditto.integration.environment:}") String integrationEnvironment) {
        this.jdbc = jdbc;
        this.idempotency = idempotency;
        this.audit = audit;
        this.properties = properties;
        this.clock = clock;
        this.integrationEnvironment = integrationEnvironment == null ? "" : integrationEnvironment.trim();
    }

    public List<Map<String, Object>> list() {
        return jdbc.queryForList("""
                SELECT prompt_key, version, task_type, schema_id, body_digest, status, updated_at
                  FROM v5_admin_prompt_version ORDER BY prompt_key, version
                """);
    }

    public List<Map<String, Object>> versions(String promptKey) {
        return jdbc.queryForList("""
                SELECT prompt_key, version, task_type, schema_id, body_digest, status, updated_at
                  FROM v5_admin_prompt_version WHERE prompt_key = ? ORDER BY version
                """, promptKey);
    }

    public Map<String, Object> getVersion(String promptKey, String version) {
        Map<String, Object> row = require(promptKey, version);
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("promptKey", row.get("prompt_key"));
        body.put("version", row.get("version"));
        body.put("taskType", row.get("task_type"));
        body.put("schemaId", row.get("schema_id"));
        body.put("bodyDigest", row.get("body_digest"));
        body.put("bodyText", row.get("body_text"));
        body.put("status", row.get("status"));
        body.put("updatedAt", row.get("updated_at"));
        body.put("semanticAccuracy", "UNRESOLVED");
        body.put("overlayOnly", true);
        return body;
    }

    /**
     * Published overlay for runtime readers. Drafts are excluded.
     * Callers must prefix {@code PromptRegistry.SYSTEM}; this body is not a replacement system prompt.
     * ExecutionConfigResolver is not present yet, so Ditto keeps its hard-coded floor until that resolver exists.
     */
    public Optional<PublishedPrompt> loadPublished(String promptKey) {
        List<Map<String, Object>> rows = jdbc.queryForList("""
                SELECT prompt_key, version, task_type, schema_id, body_digest, body_text
                  FROM v5_admin_prompt_version
                 WHERE prompt_key = ? AND status = 'PUBLISHED'
                """, promptKey);
        if (rows.isEmpty()) return Optional.empty();
        Map<String, Object> row = rows.get(0);
        return Optional.of(new PublishedPrompt(
                str(row.get("prompt_key")),
                str(row.get("version")),
                str(row.get("task_type")),
                row.get("schema_id") == null ? null : str(row.get("schema_id")),
                str(row.get("body_digest")),
                row.get("body_text") == null ? null : String.valueOf(row.get("body_text"))));
    }

    public List<Map<String, Object>> listSchemas() {
        return jdbc.queryForList("""
                SELECT schema_id, version, digest, summary, task_binding, semantic_accuracy, created_at
                  FROM v5_admin_output_schema ORDER BY schema_id, version
                """);
    }

    public List<Map<String, Object>> schema(String schemaId) {
        return jdbc.queryForList("""
                SELECT schema_id, version, digest, summary, task_binding, semantic_accuracy, created_at
                  FROM v5_admin_output_schema WHERE schema_id = ? ORDER BY version
                """, schemaId);
    }

    @Transactional
    public Map<String, Object> createDraft(AdminPrincipal actor, String promptKey, String version, String bodyText,
                                           String taskType, String schemaId, String idempotencyKey) {
        Instant now = Times.millis(clock.instant());
        Map<String, Object> req = new LinkedHashMap<>();
        req.put("promptKey", promptKey);
        req.put("version", version);
        req.put("bodyText", bodyText);
        req.put("taskType", taskType);
        req.put("schemaId", schemaId);
        return idempotency.run(actor.adminId(), "prompt.draft." + promptKey, idempotencyKey, req, () -> {
            String key = requireKey(promptKey);
            validateTemplate(bodyText);
            String task = requireTask(taskType);
            String schema = requireSchema(schemaId);
            String ver = version == null || version.isBlank() ? nextDraftVersion(key) : requireVersion(version);
            String digest = AdminDigests.sha256Hex(bodyText);
            try {
                jdbc.update("""
                        INSERT INTO v5_admin_prompt_version
                          (prompt_key, version, task_type, schema_id, body_digest, body_text, status, created_at, updated_at)
                        VALUES (?,?,?,?,?,?,'DRAFT',?,?)
                        """, key, ver, task, schema, digest, bodyText, Timestamp.from(now), Timestamp.from(now));
            } catch (DataIntegrityViolationException e) {
                throw DomainException.invalid("version", "该 prompt 版本已存在");
            }
            audit.record(actor.adminId(), "PROMPT_DRAFT", "prompt", key, null, idempotencyKey,
                    null, null, null, "SUCCESS", Map.of("version", ver, "bodyDigest", digest, "affectsRuntime", false), now);
            Map<String, Object> body = new LinkedHashMap<>();
            body.put("promptKey", key);
            body.put("version", ver);
            body.put("status", "DRAFT");
            body.put("bodyDigest", digest);
            body.put("affectsRuntime", false);
            body.put("semanticAccuracy", "UNRESOLVED");
            return body;
        }, now);
    }

    @Transactional
    public Map<String, Object> validate(AdminPrincipal actor, String promptKey, String version) {
        Instant now = Times.millis(clock.instant());
        Map<String, Object> row = require(promptKey, version);
        String status = str(row.get("status"));
        if (!"DRAFT".equals(status) && !"VALIDATED".equals(status)) {
            throw DomainException.invalid("version", "只能校验 DRAFT");
        }
        String bodyText = row.get("body_text") == null ? "" : String.valueOf(row.get("body_text"));
        validateTemplate(bodyText);
        jdbc.update("""
                UPDATE v5_admin_prompt_version SET status = 'VALIDATED', updated_at = ?
                 WHERE prompt_key = ? AND version = ?
                """, Timestamp.from(now), promptKey, version);
        audit.record(actor.adminId(), "PROMPT_VALIDATE", "prompt", promptKey, null, null,
                null, null, null, "SUCCESS", Map.of("version", version), now);
        return Map.of("promptKey", promptKey, "version", version, "status", "VALIDATED",
                "semanticAccuracy", "UNRESOLVED");
    }

    @Transactional
    public Map<String, Object> approve(AdminPrincipal actor, String promptKey, String version, String idempotencyKey) {
        Instant now = Times.millis(clock.instant());
        Map<String, Object> req = Map.of("promptKey", promptKey, "version", version);
        return idempotency.run(actor.adminId(), "prompt.approve." + promptKey + "." + version, idempotencyKey, req, () -> {
            lockAll(promptKey);
            Map<String, Object> row = require(promptKey, version);
            String status = str(row.get("status"));
            if ("APPROVED".equals(status)) {
                return approvalBody(promptKey, version, "APPROVED");
            }
            if (!"DRAFT".equals(status) && !"VALIDATED".equals(status)) {
                throw DomainException.invalid("version", "当前状态不能审批");
            }
            String bodyText = row.get("body_text") == null ? "" : String.valueOf(row.get("body_text"));
            validateTemplate(bodyText);
            jdbc.update("""
                    UPDATE v5_admin_prompt_version SET status = 'APPROVED', updated_at = ?
                     WHERE prompt_key = ? AND version = ?
                    """, Timestamp.from(now), promptKey, version);
            audit.record(actor.adminId(), "PROMPT_APPROVE", "prompt", promptKey, null, idempotencyKey,
                    null, null, null, "SUCCESS",
                    Map.of("version", version, "releaseKind", PRODUCTION_PROMPT_APPROVAL, "semanticAcceptance", false), now);
            return approvalBody(promptKey, version, "APPROVED");
        }, now);
    }

    @Transactional
    public Map<String, Object> publish(AdminPrincipal actor, String promptKey, String expectedCurrent,
                                       String draftVersion, String changeReason, String idempotencyKey) {
        Instant now = Times.millis(clock.instant());
        Map<String, Object> req = new LinkedHashMap<>();
        req.put("promptKey", promptKey);
        req.put("expectedCurrent", expectedCurrent == null ? "" : expectedCurrent);
        req.put("draftVersion", draftVersion);
        req.put("changeReason", changeReason);
        return idempotency.run(actor.adminId(), "prompt.publish." + promptKey, idempotencyKey, req, () -> {
            if (draftVersion == null || draftVersion.isBlank()) {
                throw DomainException.invalid("draftVersion", "缺少草稿版本");
            }
            if (changeReason == null || changeReason.isBlank()) {
                throw DomainException.invalid("changeReason", "发布需要说明原因");
            }
            String key = requireKey(promptKey);
            List<Map<String, Object>> locked = lockAll(key);
            String actual = publishedVersion(locked);
            String expected = expectedCurrent == null ? "" : expectedCurrent.trim();
            if (!expected.equals(actual)) {
                throw new DomainException(ErrorCode.CONFIG_VERSION_CONFLICT, "prompt 版本冲突");
            }
            Map<String, Object> draft = requireLocked(locked, draftVersion);
            String status = str(draft.get("status"));
            boolean dev = nonProd();
            if (dev) {
                if (!"DRAFT".equals(status) && !"VALIDATED".equals(status) && !"APPROVED".equals(status)) {
                    throw DomainException.invalid("draftVersion", "草稿状态不可发布");
                }
            } else if (!"APPROVED".equals(status)) {
                throw DomainException.invalid("draftVersion", "当前环境需要先审批后才能发布");
            }
            String bodyText = draft.get("body_text") == null ? "" : String.valueOf(draft.get("body_text"));
            validateTemplate(bodyText);
            supersedePublished(key, now);
            int updated = jdbc.update("""
                    UPDATE v5_admin_prompt_version SET status = 'PUBLISHED', updated_at = ?
                     WHERE prompt_key = ? AND version = ? AND status IN ('DRAFT', 'VALIDATED', 'APPROVED')
                    """, Timestamp.from(now), key, draftVersion);
            if (updated != 1) throw new DomainException(ErrorCode.CONFIG_VERSION_CONFLICT, "prompt 版本冲突");
            String releaseKind = dev ? DEV_CONFIG_PUBLISH : PRODUCTION_PROMPT_APPROVAL;
            audit.record(actor.adminId(), "PROMPT_PUBLISH", "prompt", key, null, idempotencyKey,
                    null, null, changeReason, "SUCCESS",
                    Map.of("version", draftVersion, "previous", actual, "releaseKind", releaseKind,
                            "semanticAcceptance", false), now);
            Map<String, Object> body = new LinkedHashMap<>();
            body.put("promptKey", key);
            body.put("version", draftVersion);
            body.put("previousVersion", actual.isEmpty() ? null : actual);
            body.put("status", "PUBLISHED");
            body.put("releaseKind", releaseKind);
            body.put("semanticAccuracy", "UNRESOLVED");
            body.put("semanticAcceptance", false);
            body.put("overlayOnly", true);
            return body;
        }, now);
    }

    @Transactional
    public Map<String, Object> rollback(AdminPrincipal actor, String promptKey, String sourceVersion,
                                        String expectedCurrent, String changeReason, String idempotencyKey) {
        Instant now = Times.millis(clock.instant());
        Map<String, Object> req = new LinkedHashMap<>();
        req.put("promptKey", promptKey);
        req.put("sourceVersion", sourceVersion);
        req.put("expectedCurrent", expectedCurrent == null ? "" : expectedCurrent);
        req.put("changeReason", changeReason);
        return idempotency.run(actor.adminId(), "prompt.rollback." + promptKey, idempotencyKey, req, () -> {
            if (sourceVersion == null || sourceVersion.isBlank()) {
                throw DomainException.invalid("sourceVersion", "缺少历史版本");
            }
            if (changeReason == null || changeReason.isBlank()) {
                throw DomainException.invalid("changeReason", "回滚需要说明原因");
            }
            String key = requireKey(promptKey);
            List<Map<String, Object>> locked = lockAll(key);
            String actual = publishedVersion(locked);
            String expected = expectedCurrent == null ? "" : expectedCurrent.trim();
            if (!expected.equals(actual)) {
                throw new DomainException(ErrorCode.CONFIG_VERSION_CONFLICT, "prompt 版本冲突");
            }
            Map<String, Object> source = requireLocked(locked, sourceVersion);
            String bodyText = source.get("body_text") == null ? "" : String.valueOf(source.get("body_text"));
            validateTemplate(bodyText);
            String newVersion = nextRollbackVersion(key, locked);
            String digest = AdminDigests.sha256Hex(bodyText);
            supersedePublished(key, now);
            jdbc.update("""
                    INSERT INTO v5_admin_prompt_version
                      (prompt_key, version, task_type, schema_id, body_digest, body_text, status, created_at, updated_at)
                    VALUES (?,?,?,?,?,?,'PUBLISHED',?,?)
                    """, key, newVersion, source.get("task_type"), source.get("schema_id"), digest, bodyText,
                    Timestamp.from(now), Timestamp.from(now));
            String releaseKind = nonProd() ? DEV_CONFIG_PUBLISH : PRODUCTION_PROMPT_APPROVAL;
            audit.record(actor.adminId(), "PROMPT_ROLLBACK", "prompt", key, null, idempotencyKey,
                    null, null, changeReason, "SUCCESS",
                    Map.of("version", newVersion, "sourceVersion", sourceVersion, "releaseKind", releaseKind,
                            "semanticAcceptance", false), now);
            Map<String, Object> body = new LinkedHashMap<>();
            body.put("promptKey", key);
            body.put("version", newVersion);
            body.put("sourceVersion", sourceVersion);
            body.put("previousVersion", actual.isEmpty() ? null : actual);
            body.put("status", "PUBLISHED");
            body.put("releaseKind", releaseKind);
            body.put("semanticAccuracy", "UNRESOLVED");
            body.put("semanticAcceptance", false);
            body.put("overlayOnly", true);
            return body;
        }, now);
    }

    private Map<String, Object> approvalBody(String promptKey, String version, String status) {
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("promptKey", promptKey);
        body.put("version", version);
        body.put("status", status);
        body.put("releaseKind", PRODUCTION_PROMPT_APPROVAL);
        body.put("semanticAccuracy", "UNRESOLVED");
        body.put("semanticAcceptance", false);
        body.put("formalApprovalRequired", !nonProd());
        body.put("note", "PRODUCTION_PROMPT_APPROVAL is not semantic acceptance");
        return body;
    }

    private boolean nonProd() {
        String env = properties.environment();
        if (env.isBlank()) env = integrationEnvironment.toLowerCase(Locale.ROOT);
        return NON_PROD.contains(env);
    }

    private List<Map<String, Object>> lockAll(String promptKey) {
        return jdbc.queryForList("""
                SELECT prompt_key, version, task_type, schema_id, body_digest, body_text, status
                  FROM v5_admin_prompt_version
                 WHERE prompt_key = ?
                 ORDER BY version
                   FOR UPDATE
                """, promptKey);
    }

    private static String publishedVersion(List<Map<String, Object>> rows) {
        String found = "";
        for (Map<String, Object> row : rows) {
            if ("PUBLISHED".equals(str(row.get("status")))) {
                if (!found.isEmpty()) {
                    throw new DomainException(ErrorCode.CONFIG_VERSION_CONFLICT, "存在多个已发布 prompt");
                }
                found = str(row.get("version"));
            }
        }
        return found;
    }

    private void supersedePublished(String promptKey, Instant now) {
        jdbc.update("""
                UPDATE v5_admin_prompt_version SET status = 'SUPERSEDED', updated_at = ?
                 WHERE prompt_key = ? AND status = 'PUBLISHED'
                """, Timestamp.from(now), promptKey);
    }

    private Map<String, Object> require(String promptKey, String version) {
        List<Map<String, Object>> rows = jdbc.queryForList("""
                SELECT prompt_key, version, task_type, schema_id, body_digest, body_text, status, updated_at
                  FROM v5_admin_prompt_version WHERE prompt_key = ? AND version = ?
                """, promptKey, version);
        if (rows.isEmpty()) throw new DomainException(ErrorCode.NOT_FOUND, "找不到 prompt 版本");
        return rows.get(0);
    }

    private static Map<String, Object> requireLocked(List<Map<String, Object>> rows, String version) {
        for (Map<String, Object> row : rows) {
            if (version.equals(str(row.get("version")))) return row;
        }
        throw new DomainException(ErrorCode.NOT_FOUND, "找不到 prompt 版本");
    }

    private String nextDraftVersion(String promptKey) {
        Integer n = jdbc.queryForObject(
                "SELECT COUNT(*) FROM v5_admin_prompt_version WHERE prompt_key = ?", Integer.class, promptKey);
        int seq = (n == null ? 0 : n) + 1;
        String candidate = "draft-" + seq;
        while (versionExists(promptKey, candidate)) {
            seq++;
            candidate = "draft-" + seq;
        }
        return candidate;
    }

    private String nextRollbackVersion(String promptKey, List<Map<String, Object>> locked) {
        int seq = locked.size() + 1;
        String candidate = "rb" + seq;
        while (versionExists(promptKey, candidate) || containsVersion(locked, candidate)) {
            seq++;
            candidate = "rb" + seq;
        }
        return candidate;
    }

    private static boolean containsVersion(List<Map<String, Object>> rows, String version) {
        for (Map<String, Object> row : rows) {
            if (version.equals(str(row.get("version")))) return true;
        }
        return false;
    }

    private boolean versionExists(String promptKey, String version) {
        Integer n = jdbc.queryForObject(
                "SELECT COUNT(*) FROM v5_admin_prompt_version WHERE prompt_key = ? AND version = ?",
                Integer.class, promptKey, version);
        return n != null && n > 0;
    }

    private String requireSchema(String schemaId) {
        if (schemaId == null || schemaId.isBlank()) throw DomainException.invalid("schemaId", "缺少 schemaId");
        String id = schemaId.trim();
        if (id.length() > 96) throw DomainException.invalid("schemaId", "schemaId 过长");
        Integer n = jdbc.queryForObject(
                "SELECT COUNT(*) FROM v5_admin_output_schema WHERE schema_id = ?", Integer.class, id);
        if (n == null || n == 0) throw DomainException.invalid("schemaId", "未知输出 schema");
        return id;
    }

    private static String requireKey(String promptKey) {
        if (promptKey == null || !VERSION_TOKEN.matcher(promptKey).matches()) {
            throw DomainException.invalid("promptKey", "promptKey 无效");
        }
        return promptKey;
    }

    private static String requireVersion(String version) {
        String token = version.trim();
        if (!VERSION_TOKEN.matcher(token).matches()) throw DomainException.invalid("version", "version 无效");
        return token;
    }

    private static String requireTask(String taskType) {
        if (taskType == null || taskType.isBlank() || taskType.trim().length() > 64) {
            throw DomainException.invalid("taskType", "taskType 无效");
        }
        return taskType.trim();
    }

    static void validateTemplate(String bodyText) {
        if (bodyText == null || bodyText.isBlank()) throw DomainException.invalid("bodyText", "正文不能为空");
        if (bodyText.contains("${") || bodyText.contains("{{") || bodyText.contains("}}")) {
            throw DomainException.invalid("bodyText", "不允许 ${} 或 {{}} 模板");
        }
        Matcher matcher = PLACEHOLDER.matcher(bodyText);
        while (matcher.find()) {
            String name = matcher.group(1);
            if (!ALLOWED_VARS.contains(name)) {
                throw DomainException.invalid("bodyText", "未知模板变量 {" + name + "}");
            }
        }
        String stripped = bodyText.replace("{clarificationTarget}", "");
        if (stripped.indexOf('{') >= 0 || stripped.indexOf('}') >= 0) {
            throw DomainException.invalid("bodyText", "模板括号不合法");
        }
    }

    private static String str(Object value) {
        return value == null ? "" : String.valueOf(value).trim();
    }

    /**
     * Published admin overlay. {@code bodyText} must not replace {@code PromptRegistry.SYSTEM}.
     */
    public record PublishedPrompt(String promptKey, String version, String taskType, String schemaId,
                                  String bodyDigest, String bodyText) {}
}
