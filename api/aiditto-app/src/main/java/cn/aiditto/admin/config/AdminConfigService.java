package cn.aiditto.admin.config;

import cn.aiditto.admin.audit.AdminAuditService;
import cn.aiditto.admin.auth.AdminPrincipal;
import cn.aiditto.admin.idempotency.AdminIdempotencyService;
import cn.aiditto.admin.support.AdminDigests;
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
import java.util.UUID;

@Service
public class AdminConfigService {
    private static final Set<String> HARD_GATE_KEYS = Set.of(
            "paidcallsenabled", "integrationmode", "publishesmatch", "productionrelease",
            "matchlabadmitted", "semanticaccuracy");

    private final JdbcTemplate jdbc;
    private final AdminIdempotencyService idempotency;
    private final AdminAuditService audit;
    private final RuntimeConfigResolver resolver;
    private final Clock clock;

    public AdminConfigService(JdbcTemplate jdbc, AdminIdempotencyService idempotency, AdminAuditService audit,
                              RuntimeConfigResolver resolver, Clock clock) {
        this.jdbc = jdbc;
        this.idempotency = idempotency;
        this.audit = audit;
        this.resolver = resolver;
        this.clock = clock;
    }

    public List<Map<String, Object>> listConfigs() {
        return jdbc.queryForList("""
                SELECT config_key, value_type, schema_id, current_version, description
                  FROM v5_admin_config_item ORDER BY config_key
                """);
    }

    public Map<String, Object> effective(String configKey) {
        return resolver.effective(configKey).orElseGet(() -> {
            Map<String, Object> body = new LinkedHashMap<>();
            body.put("configKey", configKey);
            body.put("version", null);
            body.put("payload", null);
            body.put("status", "NO_PUBLISHED");
            body.put("fallback", "DittoProperties");
            return body;
        });
    }

    @Transactional
    public Map<String, Object> createDraft(AdminPrincipal actor, String configKey, Map<String, Object> payload,
                                           String changeReason, String idempotencyKey) {
        Instant now = Times.millis(clock.instant());
        Map<String, Object> req = Map.of(
                "configKey", configKey,
                "payload", payload == null ? Map.of() : payload,
                "changeReason", changeReason == null ? "" : changeReason);
        return idempotency.run(actor.adminId(), "config.draft." + configKey, idempotencyKey, req, () -> {
            requireKnownKey(configKey);
            validatePayload(configKey, payload);
            Integer max = jdbc.query("""
                    SELECT COALESCE(MAX(version), 0) FROM v5_admin_config_version WHERE config_key = ?
                    """, rs -> rs.next() ? rs.getInt(1) : 0, configKey);
            int version = (max == null ? 0 : max) + 1;
            String digest = AdminDigests.sha256Hex(Json.canonicalWrite(payload));
            jdbc.update("""
                    INSERT INTO v5_admin_config_version
                      (config_key, version, payload, status, digest, change_reason, created_by, created_at)
                    VALUES (?,?,?::jsonb,'DRAFT',?,?,?,?)
                    """, configKey, version, Json.write(payload), digest, changeReason, actor.adminId(), Timestamp.from(now));
            audit.record(actor.adminId(), "CONFIG_DRAFT", "config", configKey, null, idempotencyKey,
                    null, version, changeReason, "SUCCESS", Map.of("version", version), now);
            Map<String, Object> body = new LinkedHashMap<>();
            body.put("draftId", configKey + "@" + version);
            body.put("configKey", configKey);
            body.put("version", version);
            body.put("status", "DRAFT");
            return body;
        }, now);
    }

    @Transactional
    public Map<String, Object> validateDraft(AdminPrincipal actor, String configKey, String draftId) {
        Instant now = Times.millis(clock.instant());
        int version = parseDraftVersion(configKey, draftId);
        Map<String, Object> row = loadVersion(configKey, version);
        if (!"DRAFT".equals(row.get("status")) && !"VALIDATED".equals(row.get("status"))) {
            throw DomainException.invalid("draftId", "只能校验 DRAFT");
        }
        @SuppressWarnings("unchecked")
        Map<String, Object> payload = Json.readMap(String.valueOf(row.get("payload")));
        validatePayload(configKey, payload);
        jdbc.update("""
                UPDATE v5_admin_config_version SET status = 'VALIDATED' WHERE config_key = ? AND version = ?
                """, configKey, version);
        audit.record(actor.adminId(), "CONFIG_VALIDATE", "config", configKey, null, null,
                null, version, null, "SUCCESS", Map.of("version", version), now);
        return Map.of("configKey", configKey, "version", version, "status", "VALIDATED");
    }

    @Transactional
    public Map<String, Object> publish(AdminPrincipal actor, String configKey, Integer expectedVersion,
                                       Integer draftVersion, String changeReason, String idempotencyKey) {
        Instant now = Times.millis(clock.instant());
        Map<String, Object> req = new LinkedHashMap<>();
        req.put("configKey", configKey);
        req.put("expectedVersion", expectedVersion);
        req.put("draftVersion", draftVersion);
        req.put("changeReason", changeReason);
        return idempotency.run(actor.adminId(), "config.publish." + configKey, idempotencyKey, req, () -> {
            requireKnownKey(configKey);
            if (draftVersion == null) throw DomainException.invalid("draftVersion", "缺少草稿版本");
            if (changeReason == null || changeReason.isBlank()) {
                throw DomainException.invalid("changeReason", "发布需要说明原因");
            }
            Map<String, Object> draft = loadVersion(configKey, draftVersion);
            String status = String.valueOf(draft.get("status"));
            if (!"DRAFT".equals(status) && !"VALIDATED".equals(status) && !"APPROVED".equals(status)) {
                throw DomainException.invalid("draftVersion", "草稿状态不可发布");
            }
            @SuppressWarnings("unchecked")
            Map<String, Object> payload = Json.readMap(String.valueOf(draft.get("payload")));
            validatePayload(configKey, payload);

            Integer current = jdbc.query("""
                    SELECT current_version FROM v5_admin_config_item WHERE config_key = ? FOR UPDATE
                    """, rs -> rs.next() ? (Integer) rs.getObject(1) : null, configKey);
            int expected = expectedVersion == null ? 0 : expectedVersion;
            int actual = current == null ? 0 : current;
            if (actual != expected) {
                throw new DomainException(ErrorCode.CONFIG_VERSION_CONFLICT,
                        "期望版本 " + expected + " 与当前 " + actual + " 不一致");
            }
            if (current != null) {
                jdbc.update("""
                        UPDATE v5_admin_config_version SET status = 'SUPERSEDED'
                         WHERE config_key = ? AND version = ? AND status = 'PUBLISHED'
                        """, configKey, current);
            }
            jdbc.update("""
                    UPDATE v5_admin_config_version SET status = 'PUBLISHED'
                     WHERE config_key = ? AND version = ?
                    """, configKey, draftVersion);
            jdbc.update("UPDATE v5_admin_config_item SET current_version = ? WHERE config_key = ?",
                    draftVersion, configKey);
            String releaseId = "rel_" + UUID.randomUUID().toString().replace("-", "").substring(0, 16);
            jdbc.update("""
                    INSERT INTO v5_admin_config_release (
                      release_id, config_key, version, previous_version, expected_version, idempotency_key,
                      published_by, published_at, change_reason, result, rollback_of_version)
                    VALUES (?,?,?,?,?,?,?,?,?,'SUCCESS',NULL)
                    """, releaseId, configKey, draftVersion, current, expected, idempotencyKey,
                    actor.adminId(), Timestamp.from(now), changeReason);
            resolver.invalidateAfterCommit(configKey);
            audit.record(actor.adminId(), "CONFIG_PUBLISH", "config", configKey, null, idempotencyKey,
                    current, draftVersion, changeReason, "SUCCESS", Map.of("releaseId", releaseId), now);
            Map<String, Object> body = new LinkedHashMap<>();
            body.put("releaseId", releaseId);
            body.put("configKey", configKey);
            body.put("version", draftVersion);
            body.put("previousVersion", current);
            return body;
        }, now);
    }

    @Transactional
    public Map<String, Object> rollback(AdminPrincipal actor, String releaseId, String changeReason,
                                        String idempotencyKey) {
        Instant now = Times.millis(clock.instant());
        Map<String, Object> req = Map.of("releaseId", releaseId, "changeReason", changeReason == null ? "" : changeReason);
        return idempotency.run(actor.adminId(), "config.rollback." + releaseId, idempotencyKey, req, () -> {
            List<Map<String, Object>> releases = jdbc.queryForList("""
                    SELECT release_id, config_key, version FROM v5_admin_config_release WHERE release_id = ?
                    """, releaseId);
            if (releases.isEmpty()) throw new DomainException(ErrorCode.NOT_FOUND, "找不到发布记录");
            Map<String, Object> release = releases.get(0);
            String configKey = String.valueOf(release.get("config_key"));
            int targetVersion = ((Number) release.get("version")).intValue();
            Map<String, Object> target = loadVersion(configKey, targetVersion);
            @SuppressWarnings("unchecked")
            Map<String, Object> payload = Json.readMap(String.valueOf(target.get("payload")));
            Integer current = jdbc.query("""
                    SELECT current_version FROM v5_admin_config_item WHERE config_key = ? FOR UPDATE
                    """, rs -> rs.next() ? (Integer) rs.getObject(1) : null, configKey);
            Integer max = jdbc.query("""
                    SELECT COALESCE(MAX(version), 0) FROM v5_admin_config_version WHERE config_key = ?
                    """, rs -> rs.next() ? rs.getInt(1) : 0, configKey);
            int newVersion = (max == null ? 0 : max) + 1;
            String digest = AdminDigests.sha256Hex(Json.canonicalWrite(payload));
            String reason = changeReason == null || changeReason.isBlank()
                    ? "rollback to " + targetVersion : changeReason;
            jdbc.update("""
                    INSERT INTO v5_admin_config_version
                      (config_key, version, payload, status, digest, change_reason, created_by, created_at)
                    VALUES (?,?,?::jsonb,'PUBLISHED',?,?,?,?)
                    """, configKey, newVersion, Json.write(payload), digest, reason, actor.adminId(), Timestamp.from(now));
            if (current != null) {
                jdbc.update("""
                        UPDATE v5_admin_config_version SET status = 'SUPERSEDED'
                         WHERE config_key = ? AND version = ? AND status = 'PUBLISHED'
                        """, configKey, current);
            }
            jdbc.update("UPDATE v5_admin_config_item SET current_version = ? WHERE config_key = ?",
                    newVersion, configKey);
            String newReleaseId = "rel_" + UUID.randomUUID().toString().replace("-", "").substring(0, 16);
            jdbc.update("""
                    INSERT INTO v5_admin_config_release (
                      release_id, config_key, version, previous_version, expected_version, idempotency_key,
                      published_by, published_at, change_reason, result, rollback_of_version)
                    VALUES (?,?,?,?,?,?,?,?,?,'SUCCESS',?)
                    """, newReleaseId, configKey, newVersion, current, current, idempotencyKey,
                    actor.adminId(), Timestamp.from(now), reason, targetVersion);
            resolver.invalidateAfterCommit(configKey);
            audit.record(actor.adminId(), "CONFIG_ROLLBACK", "config", configKey, null, idempotencyKey,
                    current, newVersion, reason, "SUCCESS",
                    Map.of("releaseId", newReleaseId, "rollbackOf", targetVersion), now);
            Map<String, Object> body = new LinkedHashMap<>();
            body.put("releaseId", newReleaseId);
            body.put("configKey", configKey);
            body.put("version", newVersion);
            body.put("rollbackOfVersion", targetVersion);
            body.put("previousVersion", current);
            return body;
        }, now);
    }

    public List<Map<String, Object>> listReleases(String configKey) {
        if (configKey == null || configKey.isBlank()) {
            return jdbc.queryForList("""
                    SELECT release_id, config_key, version, previous_version, expected_version, idempotency_key,
                           published_by, published_at, change_reason, result, rollback_of_version
                      FROM v5_admin_config_release ORDER BY published_at DESC LIMIT 100
                    """);
        }
        return jdbc.queryForList("""
                SELECT release_id, config_key, version, previous_version, expected_version, idempotency_key,
                       published_by, published_at, change_reason, result, rollback_of_version
                  FROM v5_admin_config_release WHERE config_key = ? ORDER BY published_at DESC LIMIT 100
                """, configKey);
    }

    private void requireKnownKey(String configKey) {
        Integer n = jdbc.queryForObject(
                "SELECT COUNT(*) FROM v5_admin_config_item WHERE config_key = ?", Integer.class, configKey);
        if (n == null || n == 0) throw new DomainException(ErrorCode.NOT_FOUND, "未知配置键");
    }

    private Map<String, Object> loadVersion(String configKey, int version) {
        List<Map<String, Object>> rows = jdbc.queryForList("""
                SELECT config_key, version, payload::text AS payload, status, digest, change_reason
                  FROM v5_admin_config_version WHERE config_key = ? AND version = ?
                """, configKey, version);
        if (rows.isEmpty()) throw new DomainException(ErrorCode.NOT_FOUND, "找不到配置版本");
        return rows.get(0);
    }

    private static int parseDraftVersion(String configKey, String draftId) {
        if (draftId == null || draftId.isBlank()) throw DomainException.invalid("draftId", "缺少草稿");
        String prefix = configKey + "@";
        if (!draftId.startsWith(prefix)) throw DomainException.invalid("draftId", "草稿标识不匹配");
        try {
            return Integer.parseInt(draftId.substring(prefix.length()));
        } catch (NumberFormatException e) {
            throw DomainException.invalid("draftId", "草稿标识无效");
        }
    }

    private void validatePayload(String configKey, Map<String, Object> payload) {
        if (payload == null || payload.isEmpty()) throw DomainException.invalid("payload", "载荷不能为空");
        for (String key : payload.keySet()) {
            String norm = key == null ? "" : key.toLowerCase(Locale.ROOT).replace("_", "");
            if (HARD_GATE_KEYS.contains(norm)) {
                throw new DomainException(ErrorCode.FORBIDDEN, "HARD_GATE_FORBIDDEN: " + key);
            }
        }
        Object value = payload.get("value");
        switch (configKey) {
            case RuntimeConfigResolver.KEY_MAX_TURNS -> {
                int v = asInt(value);
                if (v < 1 || v > 32) throw DomainException.invalid("value", "max_turns 范围 1–32");
            }
            case RuntimeConfigResolver.KEY_MAX_TOOL_CALLS -> {
                int v = asInt(value);
                if (v < 0 || v > 8) throw DomainException.invalid("value", "max_tool_calls 范围 0–8");
            }
            case RuntimeConfigResolver.KEY_NEW_SESSIONS -> {
                if (!(value instanceof Boolean) && value != null
                        && !"true".equalsIgnoreCase(String.valueOf(value))
                        && !"false".equalsIgnoreCase(String.valueOf(value))) {
                    throw DomainException.invalid("value", "需要布尔值");
                }
            }
            case RuntimeConfigResolver.KEY_EXEC_MODE -> {
                // object policy; reject live paid modes
                String text = Json.write(value == null ? payload : value).toLowerCase(Locale.ROOT);
                if (text.contains("\"live\"") || text.contains("paid")) {
                    throw new DomainException(ErrorCode.FORBIDDEN, "HARD_GATE_FORBIDDEN: live/paid mode");
                }
            }
            default -> {
            }
        }
        if (payload.containsKey("paidCallsEnabled") && Boolean.TRUE.equals(payload.get("paidCallsEnabled"))) {
            throw new DomainException(ErrorCode.FORBIDDEN, "HARD_GATE_FORBIDDEN: paidCallsEnabled");
        }
        Object mode = payload.get("integrationMode");
        if (mode != null) {
            String m = String.valueOf(mode).toUpperCase(Locale.ROOT);
            if (m.contains("PILOT") || m.contains("V5_SHADOW") || m.equals("V5_MATCH")) {
                throw new DomainException(ErrorCode.FORBIDDEN, "HARD_GATE_FORBIDDEN: integrationMode");
            }
        }
    }

    private static int asInt(Object value) {
        if (value instanceof Number n) return n.intValue();
        try {
            return Integer.parseInt(String.valueOf(value));
        } catch (Exception e) {
            throw DomainException.invalid("value", "需要整数");
        }
    }
}
