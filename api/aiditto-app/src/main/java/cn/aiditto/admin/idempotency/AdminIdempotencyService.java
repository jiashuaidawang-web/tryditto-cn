package cn.aiditto.admin.idempotency;

import cn.aiditto.admin.support.AdminDigests;
import cn.aiditto.domain.common.DomainException;
import cn.aiditto.domain.common.ErrorCode;
import cn.aiditto.infra.json.Json;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

import java.sql.Timestamp;
import java.time.Instant;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.function.Supplier;

@Service
public class AdminIdempotencyService {
    private final JdbcTemplate jdbc;

    public AdminIdempotencyService(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    public Map<String, Object> run(long adminId, String scope, String idempotencyKey, Object requestBody,
                                   Supplier<Map<String, Object>> action, Instant now) {
        requireKey(idempotencyKey);
        String digest = AdminDigests.requestDigest(requestBody);
        Optional<Row> existing = find(adminId, scope, idempotencyKey);
        if (existing.isPresent()) {
            if (!existing.get().requestDigest().equalsIgnoreCase(digest)) {
                throw new DomainException(ErrorCode.IDEMPOTENCY_CONFLICT);
            }
            return Json.readMap(existing.get().responseJson());
        }
        Map<String, Object> response = action.get();
        jdbc.update("""
                INSERT INTO v5_admin_idempotency (admin_id, scope, idempotency_key, request_digest, response_json, recorded_at)
                VALUES (?,?,?,?,?,?)
                ON CONFLICT (admin_id, scope, idempotency_key) DO NOTHING
                """, adminId, scope, idempotencyKey, digest, Json.write(response), Timestamp.from(now));
        Optional<Row> after = find(adminId, scope, idempotencyKey);
        if (after.isPresent()) {
            if (!after.get().requestDigest().equalsIgnoreCase(digest)) {
                throw new DomainException(ErrorCode.IDEMPOTENCY_CONFLICT);
            }
            return Json.readMap(after.get().responseJson());
        }
        return response;
    }

    private Optional<Row> find(long adminId, String scope, String key) {
        List<Row> rows = jdbc.query("""
                SELECT request_digest, response_json FROM v5_admin_idempotency
                 WHERE admin_id = ? AND scope = ? AND idempotency_key = ?
                """, (rs, n) -> new Row(rs.getString(1), rs.getString(2)), adminId, scope, key);
        return rows.stream().findFirst();
    }

    private static void requireKey(String key) {
        if (key == null || key.isBlank() || key.length() > 128) {
            throw DomainException.invalid("Idempotency-Key", "缺少幂等键");
        }
    }

    private record Row(String requestDigest, String responseJson) {}
}
