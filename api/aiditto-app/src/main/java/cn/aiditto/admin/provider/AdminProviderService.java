package cn.aiditto.admin.provider;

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
import java.util.Map;

@Service
public class AdminProviderService {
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
        return jdbc.queryForList("""
                SELECT provider_id, provider_name, protocol_types, base_url, credential_ref, timeout_ms,
                       enabled, config_version, region_note, data_processing_note, status, updated_at
                  FROM v5_admin_provider ORDER BY provider_id
                """);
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
            urls.validateProviderBaseUrl(baseUrl);
            urls.validateCredentialRef(credentialRef);
            Object protocols = body.get("protocolTypes") == null ? List.of("OPENAI_CHAT_COMPLETIONS") : body.get("protocolTypes");
            int timeout = body.get("timeoutMs") instanceof Number n ? n.intValue() : 30000;
            Integer exists = jdbc.queryForObject(
                    "SELECT COUNT(*) FROM v5_admin_provider WHERE provider_id = ?", Integer.class, providerId);
            if (exists != null && exists > 0) throw DomainException.invalid("providerId", "provider 已存在");
            jdbc.update("""
                    INSERT INTO v5_admin_provider (
                      provider_id, provider_name, protocol_types, base_url, credential_ref, timeout_ms,
                      enabled, config_version, region_note, data_processing_note, status, created_at, updated_at)
                    VALUES (?,?,?::jsonb,?,?,?,FALSE,1,?,?, 'DRAFT', ?, ?)
                    """, providerId, name, Json.write(protocols), baseUrl, credentialRef, timeout,
                    body.get("regionNote"), body.get("dataProcessingNote"), Timestamp.from(now), Timestamp.from(now));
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
        return idempotency.run(actor.adminId(), "provider.patch." + providerId, idempotencyKey, req, () -> {
            Map<String, Object> existing = require(providerId);
            String baseUrl = body.containsKey("baseUrl") ? str(body.get("baseUrl")) : str(existing.get("base_url"));
            String credentialRef = body.containsKey("credentialRef") ? str(body.get("credentialRef"))
                    : str(existing.get("credential_ref"));
            urls.validateProviderBaseUrl(baseUrl);
            urls.validateCredentialRef(credentialRef);
            int version = ((Number) existing.get("config_version")).intValue() + 1;
            String status = body.containsKey("status") ? str(body.get("status")) : str(existing.get("status"));
            boolean enabled = body.containsKey("enabled") ? Boolean.TRUE.equals(body.get("enabled"))
                    : Boolean.TRUE.equals(existing.get("enabled"));
            if ("PUBLISHED".equals(status) && enabled) {
                // ADMIN-01: publishing metadata is fine; never implies live paid.
                enabled = false;
            }
            jdbc.update("""
                    UPDATE v5_admin_provider
                       SET provider_name = COALESCE(?, provider_name),
                           base_url = ?, credential_ref = ?, timeout_ms = COALESCE(?, timeout_ms),
                           enabled = ?, config_version = ?, status = ?, updated_at = ?
                     WHERE provider_id = ?
                    """,
                    body.get("providerName"), baseUrl, credentialRef,
                    body.get("timeoutMs") instanceof Number n ? n.intValue() : null,
                    enabled, version, status, Timestamp.from(now), providerId);
            audit.record(actor.adminId(), "PROVIDER_PATCH", "provider", providerId, null, idempotencyKey,
                    ((Number) existing.get("config_version")).intValue(), version, null, "SUCCESS",
                    Map.of("credentialRef", credentialRef), now);
            return publicView(providerId);
        }, now);
    }

    @Transactional
    public Map<String, Object> connectTest(AdminPrincipal actor, String providerId, String idempotencyKey) {
        Instant now = Times.millis(clock.instant());
        Map<String, Object> req = Map.of("providerId", providerId, "transport", "OFFLINE_STUB");
        return idempotency.run(actor.adminId(), "provider.connect." + providerId, idempotencyKey, req, () -> {
            Map<String, Object> provider = require(providerId);
            urls.validateProviderBaseUrl(str(provider.get("base_url")));
            Map<String, Object> detail = new LinkedHashMap<>();
            detail.put("transport", "FakeTransport");
            detail.put("result", "OFFLINE_STUB");
            detail.put("liveSocketOpened", false);
            detail.put("paidCallAttempted", false);
            detail.put("providerTransportAttempts", 0);
            jdbc.update("""
                    INSERT INTO v5_admin_connect_test (provider_id, result_code, transport, detail_json, recorded_at, recorded_by)
                    VALUES (?,?,?,?,?,?)
                    """, providerId, "OFFLINE_STUB", "FakeTransport", Json.write(detail),
                    Timestamp.from(now), actor.adminId());
            audit.record(actor.adminId(), "PROVIDER_CONNECT_TEST", "provider", providerId, null, idempotencyKey,
                    null, null, null, "SUCCESS", Map.of("transport", "FakeTransport"), now);
            Map<String, Object> body = new LinkedHashMap<>();
            body.put("providerId", providerId);
            body.put("resultCode", "OFFLINE_STUB");
            body.put("transport", "FakeTransport");
            body.put("liveSocketOpened", false);
            body.put("providerTransportAttempts", 0);
            return body;
        }, now);
    }

    private Map<String, Object> require(String providerId) {
        List<Map<String, Object>> rows = jdbc.queryForList(
                "SELECT * FROM v5_admin_provider WHERE provider_id = ?", providerId);
        if (rows.isEmpty()) throw new DomainException(ErrorCode.NOT_FOUND, "找不到 provider");
        return rows.get(0);
    }

    private Map<String, Object> publicView(String providerId) {
        Map<String, Object> row = require(providerId);
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("providerId", row.get("provider_id"));
        body.put("providerName", row.get("provider_name"));
        body.put("protocolTypes", row.get("protocol_types"));
        body.put("baseUrl", row.get("base_url"));
        body.put("credentialRef", row.get("credential_ref"));
        body.put("timeoutMs", row.get("timeout_ms"));
        body.put("enabled", row.get("enabled"));
        body.put("configVersion", row.get("config_version"));
        body.put("status", row.get("status"));
        body.put("updatedAt", row.get("updated_at"));
        // Never echo secrets / raw keys.
        return body;
    }

    private static String str(Object v) {
        return v == null ? "" : String.valueOf(v).trim();
    }
}
