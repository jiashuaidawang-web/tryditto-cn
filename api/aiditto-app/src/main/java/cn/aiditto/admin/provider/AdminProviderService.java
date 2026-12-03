package cn.aiditto.admin.provider;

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
import java.util.Map;
import java.util.Set;

@Service
public class AdminProviderService {
    private static final Set<String> CONTENT_KEYS = Set.of(
            "providerName", "baseUrl", "credentialRef", "timeoutMs", "enabled",
            "regionNote", "dataProcessingNote", "protocolTypes");

    private final JdbcTemplate jdbc;
    private final AdminUrlValidator urls;
    private final AdminIdempotencyService idempotency;
    private final AdminAuditService audit;
    private final Clock clock;

    public AdminProviderService(JdbcTemplate jdbc, AdminUrlValidator urls, AdminIdempotencyService idempotency,
                                AdminAuditService audit, Clock clock) {
        this.jdbc = jdbc;
        this.urls = urls;
        this.idempotency = idempotency;
        this.audit = audit;
        this.clock = clock;
    }

    public List<Map<String, Object>> list() {
        List<Map<String, Object>> rows = jdbc.queryForList("""
                SELECT provider_id, provider_name, protocol_types, base_url, credential_ref, timeout_ms,
                       enabled, config_version, current_revision, region_note, data_processing_note, status, updated_at
                  FROM v5_admin_provider ORDER BY provider_id
                """);
        for (Map<String, Object> row : rows) {
            int current = num(row.get("current_revision"));
            row.put("revision", current);
            Integer draft = jdbc.query("""
                    SELECT MAX(revision) FROM v5_admin_provider_revision
                     WHERE provider_id = ? AND status = 'DRAFT'
                    """, rs -> rs.next() ? (Integer) rs.getObject(1) : null, row.get("provider_id"));
            if (draft != null && draft != current) row.put("draftRevision", draft);
        }
        return rows;
    }

    @Transactional
    public Map<String, Object> create(AdminPrincipal actor, Map<String, Object> body, String idempotencyKey) {
        Instant now = Times.millis(clock.instant());
        return idempotency.run(actor.adminId(), "provider.create", idempotencyKey, body, () -> {
            String providerId = str(body.get("providerId"));
            String name = str(body.get("providerName"));
            String baseUrl = str(body.get("baseUrl"));
            String credentialRef = str(body.get("credentialRef"));
            if (providerId.isBlank() || name.isBlank()) throw DomainException.invalid("providerId", "缺少 providerId");
            String host = urls.validateProviderBaseUrl(baseUrl);
            urls.validateCredentialRef(credentialRef, host);
            Object protocols = body.get("protocolTypes") == null ? List.of("OPENAI_CHAT_COMPLETIONS") : body.get("protocolTypes");
            int timeout = body.get("timeoutMs") instanceof Number n ? n.intValue() : 30000;
            Integer exists = jdbc.queryForObject(
                    "SELECT COUNT(*) FROM v5_admin_provider WHERE provider_id = ?", Integer.class, providerId);
            if (exists != null && exists > 0) throw DomainException.invalid("providerId", "provider 已存在");
            ProviderContent content = new ProviderContent(name, Json.write(protocols), baseUrl, credentialRef, timeout,
                    false, emptyToNull(str(body.get("regionNote"))), emptyToNull(str(body.get("dataProcessingNote"))));
            jdbc.update("""
                    INSERT INTO v5_admin_provider (
                      provider_id, provider_name, protocol_types, base_url, credential_ref, timeout_ms,
                      enabled, config_version, current_revision, region_note, data_processing_note, status,
                      created_at, updated_at)
                    VALUES (?,?,?::jsonb,?,?,?,FALSE,1,1,?,?, 'DRAFT', ?, ?)
                    """, providerId, name, content.protocolsJson(), baseUrl, credentialRef, timeout,
                    content.regionNote(), content.dataNote(), Timestamp.from(now), Timestamp.from(now));
            insertRevision(providerId, 1, content, "DRAFT", now);
            audit.record(actor.adminId(), "PROVIDER_CREATE", "provider", providerId, null, idempotencyKey,
                    null, 1, null, "SUCCESS", Map.of("baseUrl", baseUrl, "credentialRef", credentialRef), now);
            return publicView(providerId);
        }, now);
    }

    @Transactional
    public Map<String, Object> patch(AdminPrincipal actor, String providerId, Map<String, Object> body,
                                     String idempotencyKey) {
        Instant now = Times.millis(clock.instant());
        Map<String, Object> req = new LinkedHashMap<>(body == null ? Map.of() : body);
        req.put("providerId", providerId);
        return idempotency.run(actor.adminId(), "provider.patch." + providerId, idempotencyKey, req, () ->
                apply(actor, providerId, req, idempotencyKey, now, false), now);
    }

    @Transactional
    public Map<String, Object> publish(AdminPrincipal actor, String providerId, Map<String, Object> body,
                                       String idempotencyKey) {
        Instant now = Times.millis(clock.instant());
        Map<String, Object> req = new LinkedHashMap<>(body == null ? Map.of() : body);
        req.put("providerId", providerId);
        req.put("status", "PUBLISHED");
        return idempotency.run(actor.adminId(), "provider.publish." + providerId, idempotencyKey, req, () ->
                apply(actor, providerId, req, idempotencyKey, now, true), now);
    }

    @Transactional
    public Map<String, Object> connectTest(AdminPrincipal actor, String providerId, String idempotencyKey) {
        Instant now = Times.millis(clock.instant());
        Map<String, Object> req = Map.of("providerId", providerId, "transport", "OFFLINE_STUB");
        return idempotency.run(actor.adminId(), "provider.connect." + providerId, idempotencyKey, req, () -> {
            Map<String, Object> provider = require(providerId);
            String host = urls.validateProviderBaseUrl(str(provider.get("base_url")));
            urls.validateCredentialRef(str(provider.get("credential_ref")), host);
            String description = "OFFLINE_STUB config validation; providerTransportAttempts=0 means no live socket";
            Map<String, Object> detail = new LinkedHashMap<>();
            detail.put("transport", "FakeTransport");
            detail.put("result", "OFFLINE_STUB");
            detail.put("mode", "OFFLINE_STUB");
            detail.put("description", description);
            detail.put("message", description);
            detail.put("liveSocketOpened", false);
            detail.put("liveNetworkTest", false);
            detail.put("paidCallAttempted", false);
            detail.put("providerTransportAttempts", 0);
            jdbc.update("""
                    INSERT INTO v5_admin_connect_test (provider_id, result_code, transport, detail_json, recorded_at, recorded_by)
                    VALUES (?,?,?,?,?,?)
                    """, providerId, "OFFLINE_STUB", "FakeTransport", Json.write(detail),
                    Timestamp.from(now), actor.adminId());
            audit.record(actor.adminId(), "PROVIDER_CONNECT_TEST", "provider", providerId, null, idempotencyKey,
                    null, null, null, "SUCCESS", Map.of("transport", "FakeTransport", "providerTransportAttempts", 0), now);
            Map<String, Object> body = new LinkedHashMap<>();
            body.put("providerId", providerId);
            body.put("resultCode", "OFFLINE_STUB");
            body.put("transport", "FakeTransport");
            body.put("mode", "OFFLINE_STUB");
            body.put("description", description);
            body.put("message", description);
            body.put("liveSocketOpened", false);
            body.put("liveNetworkTest", false);
            body.put("providerTransportAttempts", 0);
            return body;
        }, now);
    }

    private Map<String, Object> apply(AdminPrincipal actor, String providerId, Map<String, Object> body,
                                      String idempotencyKey, Instant now, boolean forcePublish) {
        Map<String, Object> identity = lockProvider(providerId);
        ensureRevision(providerId, identity, now);
        int head = maxRevision(providerId);
        Integer expected = expectedRevision(body);
        if (expected != null && expected != head) {
            throw new DomainException(ErrorCode.CONFIG_VERSION_CONFLICT, "provider 修订版本冲突");
        }
        Map<String, Object> headRow = revision(providerId, head);
        ProviderContent content = merge(headRow, body);
        String requested = forcePublish ? "PUBLISHED" : requestedStatus(body, str(headRow.get("status")));
        boolean contentChange = hasContentChange(body);
        if ("DRAFT".equals(str(headRow.get("status")))) {
            if (updateDraft(providerId, head, content) != 1) {
                throw new DomainException(ErrorCode.CONFIG_VERSION_CONFLICT, "provider 修订版本冲突");
            }
            mirrorIdentity(providerId, content, "DISABLED".equals(requested) ? "DISABLED" : "DRAFT",
                    head, num(identity.get("config_version")) + 1, now);
            audit.record(actor.adminId(), "PROVIDER_PATCH", "provider", providerId, null, idempotencyKey,
                    head, head, null, "SUCCESS", Map.of("revision", head), now);
            if ("PUBLISHED".equals(requested)) return publishRevision(actor, providerId, head, idempotencyKey, now);
            return publicView(providerId);
        }
        if ("DISABLED".equals(requested)) {
            supersedePublished(providerId);
            jdbc.update("""
                    UPDATE v5_admin_provider
                       SET status = 'DISABLED', enabled = FALSE, updated_at = ?
                     WHERE provider_id = ?
                    """, Timestamp.from(now), providerId);
            return publicView(providerId);
        }
        if ("PUBLISHED".equals(requested) && !contentChange && "PUBLISHED".equals(str(headRow.get("status")))) {
            return publicView(providerId);
        }
        int next = head + 1;
        insertRevision(providerId, next, content, "DRAFT", now);
        audit.record(actor.adminId(), "PROVIDER_PATCH", "provider", providerId, null, idempotencyKey,
                head, next, null, "SUCCESS", Map.of("revision", next, "draft", true), now);
        if ("PUBLISHED".equals(requested)) return publishRevision(actor, providerId, next, idempotencyKey, now);
        jdbc.update("UPDATE v5_admin_provider SET updated_at = ? WHERE provider_id = ?",
                Timestamp.from(now), providerId);
        return publicView(providerId);
    }

    private Map<String, Object> publishRevision(AdminPrincipal actor, String providerId, int revision,
                                                String idempotencyKey, Instant now) {
        Map<String, Object> draft = revision(providerId, revision);
        if (!"DRAFT".equals(str(draft.get("status")))) {
            throw new DomainException(ErrorCode.CONFIG_VERSION_CONFLICT, "provider 修订版本冲突");
        }
        ProviderContent content = contentOf(draft).withEnabled(false);
        String digest = content.digest();
        supersedePublished(providerId);
        int published = jdbc.update("""
                UPDATE v5_admin_provider_revision
                   SET status = 'PUBLISHED', enabled = FALSE, digest = ?
                 WHERE provider_id = ? AND revision = ? AND status = 'DRAFT'
                """, digest, providerId, revision);
        if (published != 1) throw new DomainException(ErrorCode.CONFIG_VERSION_CONFLICT, "provider 修订版本冲突");
        int configVersion = Math.max(revision, num(lockProvider(providerId).get("config_version")));
        mirrorIdentity(providerId, content, "PUBLISHED", revision, configVersion, now);
        audit.record(actor.adminId(), "PROVIDER_PUBLISH", "provider", providerId, null, idempotencyKey,
                null, revision, null, "SUCCESS", Map.of("revision", revision), now);
        return publicView(providerId);
    }

    private void ensureRevision(String providerId, Map<String, Object> identity, Instant now) {
        if (maxRevision(providerId) > 0) return;
        insertRevision(providerId, 1, contentOfIdentity(identity),
                "PUBLISHED".equals(str(identity.get("status"))) ? "PUBLISHED" : "DRAFT", now);
    }

    private int updateDraft(String providerId, int revision, ProviderContent content) {
        return jdbc.update("""
                UPDATE v5_admin_provider_revision
                   SET provider_name = ?, protocol_types = ?::jsonb, base_url = ?, credential_ref = ?,
                       timeout_ms = ?, enabled = ?, region_note = ?, data_processing_note = ?, digest = ?
                 WHERE provider_id = ? AND revision = ? AND status = 'DRAFT'
                """, content.name(), content.protocolsJson(), content.baseUrl(), content.credentialRef(),
                content.timeoutMs(), content.enabled(), content.regionNote(), content.dataNote(), content.digest(),
                providerId, revision);
    }

    private void insertRevision(String providerId, int revision, ProviderContent content, String status, Instant now) {
        ProviderContent stored = "PUBLISHED".equals(status) ? content.withEnabled(false) : content;
        jdbc.update("""
                INSERT INTO v5_admin_provider_revision (
                  provider_id, revision, provider_name, protocol_types, base_url, credential_ref, timeout_ms,
                  enabled, region_note, data_processing_note, status, digest, created_at)
                VALUES (?,?,?,?::jsonb,?,?,?,?,?,?,?,?,?)
                """, providerId, revision, stored.name(), stored.protocolsJson(), stored.baseUrl(),
                stored.credentialRef(), stored.timeoutMs(), stored.enabled(), stored.regionNote(), stored.dataNote(),
                status, stored.digest(), Timestamp.from(now));
    }

    private void mirrorIdentity(String providerId, ProviderContent content, String status, int revision,
                                int configVersion, Instant now) {
        boolean enabled = "PUBLISHED".equals(status) ? false : content.enabled();
        jdbc.update("""
                UPDATE v5_admin_provider
                   SET provider_name = ?, protocol_types = ?::jsonb, base_url = ?, credential_ref = ?,
                       timeout_ms = ?, enabled = ?, config_version = ?, current_revision = ?,
                       region_note = ?, data_processing_note = ?, status = ?, updated_at = ?
                 WHERE provider_id = ?
                """, content.name(), content.protocolsJson(), content.baseUrl(), content.credentialRef(),
                content.timeoutMs(), enabled, configVersion, revision, content.regionNote(), content.dataNote(),
                status, Timestamp.from(now), providerId);
    }

    private void supersedePublished(String providerId) {
        jdbc.update("""
                UPDATE v5_admin_provider_revision SET status = 'SUPERSEDED'
                 WHERE provider_id = ? AND status = 'PUBLISHED'
                """, providerId);
    }

    private ProviderContent merge(Map<String, Object> head, Map<String, Object> body) {
        ProviderContent base = contentOf(head);
        String baseUrl = body.containsKey("baseUrl") ? str(body.get("baseUrl")) : base.baseUrl();
        String credentialRef = body.containsKey("credentialRef") ? str(body.get("credentialRef")) : base.credentialRef();
        String host = urls.validateProviderBaseUrl(baseUrl);
        urls.validateCredentialRef(credentialRef, host);
        String name = body.containsKey("providerName") && !str(body.get("providerName")).isBlank()
                ? str(body.get("providerName")) : base.name();
        String protocols = body.containsKey("protocolTypes")
                ? Json.write(body.get("protocolTypes")) : base.protocolsJson();
        int timeout = body.get("timeoutMs") instanceof Number n ? n.intValue() : base.timeoutMs();
        boolean enabled = body.containsKey("enabled") ? Boolean.TRUE.equals(body.get("enabled")) : base.enabled();
        if ("PUBLISHED".equals(str(body.get("status")))) enabled = false;
        String region = body.containsKey("regionNote") ? emptyToNull(str(body.get("regionNote"))) : base.regionNote();
        String note = body.containsKey("dataProcessingNote")
                ? emptyToNull(str(body.get("dataProcessingNote"))) : base.dataNote();
        return new ProviderContent(name, protocols, baseUrl, credentialRef, timeout, enabled, region, note);
    }

    private Map<String, Object> lockProvider(String providerId) {
        List<Map<String, Object>> rows = jdbc.queryForList(
                "SELECT * FROM v5_admin_provider WHERE provider_id = ? FOR UPDATE", providerId);
        if (rows.isEmpty()) throw new DomainException(ErrorCode.NOT_FOUND, "找不到 provider");
        return rows.get(0);
    }

    private Map<String, Object> require(String providerId) {
        List<Map<String, Object>> rows = jdbc.queryForList(
                "SELECT * FROM v5_admin_provider WHERE provider_id = ?", providerId);
        if (rows.isEmpty()) throw new DomainException(ErrorCode.NOT_FOUND, "找不到 provider");
        return rows.get(0);
    }

    private Map<String, Object> revision(String providerId, int revision) {
        List<Map<String, Object>> rows = jdbc.queryForList(
                "SELECT * FROM v5_admin_provider_revision WHERE provider_id = ? AND revision = ?",
                providerId, revision);
        if (rows.isEmpty()) throw new DomainException(ErrorCode.NOT_FOUND, "找不到 provider 修订");
        return rows.get(0);
    }

    private int maxRevision(String providerId) {
        Integer max = jdbc.queryForObject(
                "SELECT COALESCE(MAX(revision), 0) FROM v5_admin_provider_revision WHERE provider_id = ?",
                Integer.class, providerId);
        return max == null ? 0 : max;
    }

    private Map<String, Object> publicView(String providerId) {
        Map<String, Object> identity = require(providerId);
        int current = identity.get("current_revision") == null ? 1 : num(identity.get("current_revision"));
        Map<String, Object> rev = revisionOrNull(providerId, current);
        Map<String, Object> source = rev == null ? identity : rev;
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("providerId", identity.get("provider_id"));
        body.put("providerName", source.getOrDefault("provider_name", identity.get("provider_name")));
        body.put("protocolTypes", source.getOrDefault("protocol_types", identity.get("protocol_types")));
        body.put("baseUrl", source.getOrDefault("base_url", identity.get("base_url")));
        body.put("credentialRef", source.getOrDefault("credential_ref", identity.get("credential_ref")));
        body.put("timeoutMs", source.getOrDefault("timeout_ms", identity.get("timeout_ms")));
        body.put("enabled", source.getOrDefault("enabled", identity.get("enabled")));
        body.put("configVersion", identity.get("config_version"));
        body.put("revision", current);
        body.put("currentRevision", current);
        body.put("status", identity.get("status"));
        body.put("revisionStatus", rev == null ? identity.get("status") : rev.get("status"));
        body.put("updatedAt", identity.get("updated_at"));
        Integer draft = jdbc.query("""
                SELECT MAX(revision) FROM v5_admin_provider_revision
                 WHERE provider_id = ? AND status = 'DRAFT'
                """, rs -> rs.next() ? (Integer) rs.getObject(1) : null, providerId);
        if (draft != null && draft != current) body.put("draftRevision", draft);
        return body;
    }

    private Map<String, Object> revisionOrNull(String providerId, int revision) {
        List<Map<String, Object>> rows = jdbc.queryForList(
                "SELECT * FROM v5_admin_provider_revision WHERE provider_id = ? AND revision = ?",
                providerId, revision);
        return rows.isEmpty() ? null : rows.get(0);
    }

    private static ProviderContent contentOf(Map<String, Object> row) {
        return new ProviderContent(
                str(row.get("provider_name")),
                jsonText(row.get("protocol_types"), "[]"),
                str(row.get("base_url")),
                str(row.get("credential_ref")),
                num(row.get("timeout_ms")),
                Boolean.TRUE.equals(row.get("enabled")),
                emptyToNull(str(row.get("region_note"))),
                emptyToNull(str(row.get("data_processing_note"))));
    }

    private static ProviderContent contentOfIdentity(Map<String, Object> row) {
        return contentOf(row);
    }

    private static boolean hasContentChange(Map<String, Object> body) {
        for (String key : CONTENT_KEYS) {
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

    private static int num(Object value) {
        if (value instanceof Number n) return n.intValue();
        return Integer.parseInt(String.valueOf(value).trim());
    }

    private static String str(Object v) {
        return v == null ? "" : String.valueOf(v).trim();
    }

    private record ProviderContent(String name, String protocolsJson, String baseUrl, String credentialRef,
                                   int timeoutMs, boolean enabled, String regionNote, String dataNote) {
        ProviderContent withEnabled(boolean value) {
            return new ProviderContent(name, protocolsJson, baseUrl, credentialRef, timeoutMs, value, regionNote, dataNote);
        }

        String digest() {
            Map<String, Object> body = new LinkedHashMap<>();
            body.put("providerName", name);
            body.put("protocolTypes", Json.readPlain(protocolsJson));
            body.put("baseUrl", baseUrl);
            body.put("credentialRef", credentialRef);
            body.put("timeoutMs", timeoutMs);
            body.put("enabled", enabled);
            body.put("regionNote", regionNote);
            body.put("dataProcessingNote", dataNote);
            return AdminDigests.requestDigest(body);
        }
    }
}
