package cn.aiditto.admin.audit;

import cn.aiditto.admin.rbac.AdminAccess;
import cn.aiditto.infra.json.Json;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

import java.sql.Timestamp;
import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@Service
public class AdminAuditService {
    private final JdbcTemplate jdbc;

    public AdminAuditService(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    public void record(Long adminId, String action, String resourceType, String resourceId,
                       String requestId, String idempotencyKey, Integer previousVersion, Integer newVersion,
                       String changeReason, String result, Map<String, Object> diff, Instant now) {
        String diffJson = diff == null || diff.isEmpty() ? null : Json.write(redact(diff));
        jdbc.update("""
                INSERT INTO v5_admin_audit_event (
                  admin_id, action, resource_type, resource_id, request_id, idempotency_key,
                  previous_version, new_version, change_reason, result, recorded_at, diff_json)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?::jsonb)
                """,
                adminId, action, resourceType, resourceId, requestId, idempotencyKey,
                previousVersion, newVersion, changeReason, result, Timestamp.from(now), diffJson);
    }

    public List<Map<String, Object>> list(Long adminId, String action, String resourceType, int limit) {
        int lim = Math.min(100, Math.max(1, limit));
        StringBuilder sql = new StringBuilder("""
                SELECT event_id, admin_id, action, resource_type, resource_id, request_id, idempotency_key,
                       previous_version, new_version, change_reason, result, recorded_at, diff_json
                  FROM v5_admin_audit_event WHERE 1=1
                """);
        List<Object> args = new java.util.ArrayList<>();
        if (adminId != null) {
            sql.append(" AND admin_id = ?");
            args.add(adminId);
        }
        if (action != null && !action.isBlank()) {
            sql.append(" AND action = ?");
            args.add(action);
        }
        if (resourceType != null && !resourceType.isBlank()) {
            sql.append(" AND resource_type = ?");
            args.add(resourceType);
        }
        sql.append(AdminAccess.auditEventFilterSql());
        sql.append(" ORDER BY recorded_at DESC LIMIT ?");
        args.add(lim);
        return jdbc.queryForList(sql.toString(), args.toArray());
    }

    private static Map<String, Object> redact(Map<String, Object> in) {
        Map<String, Object> out = new LinkedHashMap<>();
        for (Map.Entry<String, Object> e : in.entrySet()) {
            String k = e.getKey() == null ? "" : e.getKey().toLowerCase();
            if (k.contains("password") || k.contains("secret") || k.contains("api_key")
                    || k.contains("apikey") || k.contains("token") || k.contains("credential")) {
                out.put(e.getKey(), "[REDACTED]");
            } else {
                out.put(e.getKey(), e.getValue());
            }
        }
        return out;
    }
}
