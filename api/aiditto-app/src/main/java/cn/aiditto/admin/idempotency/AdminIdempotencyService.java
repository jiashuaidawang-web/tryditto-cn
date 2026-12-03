package cn.aiditto.admin.idempotency;

import cn.aiditto.admin.support.AdminDigests;
import cn.aiditto.domain.common.DomainException;
import cn.aiditto.domain.common.ErrorCode;
import cn.aiditto.infra.json.Json;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

import java.sql.Timestamp;
import java.time.Duration;
import java.time.Instant;
import java.util.Map;
import java.util.function.Supplier;

/**
 * Claim-before-side-effect idempotency for admin mutations.
 *
 * <p>Callers should invoke {@link #run} inside the same transaction as the business write.
 * The winner inserts {@code IN_PROGRESS}, runs the action, then marks {@code COMPLETED}
 * before returning, so commit persists the effect and the stored response together.
 * A thrown exception marks {@code FAILED} and is rethrown; the caller transaction rolls
 * that mark back with the business write, and a retry may claim the key again.
 * No JVM lock is used. A committed {@code IN_PROGRESS} row older than two minutes
 * (a peer that died after committing the claim) may be reclaimed.
 * A fresh {@code IN_PROGRESS} row returns {@link ErrorCode#RUN_IN_PROGRESS} without sleeping,
 * because sleeping while the caller transaction holds the row cannot observe a peer update.
 */
@Service
public class AdminIdempotencyService {
    private static final Duration STALE_CLAIM = Duration.ofMinutes(2);

    private final JdbcTemplate jdbc;

    public AdminIdempotencyService(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    public Map<String, Object> run(long adminId, String scope, String idempotencyKey, Object requestBody,
                                   Supplier<Map<String, Object>> action, Instant now) {
        requireKey(idempotencyKey);
        String digest = AdminDigests.requestDigest(requestBody);
        int inserted = insertInProgress(adminId, scope, idempotencyKey, digest, now);
        if (inserted == 1) {
            return executeClaimed(adminId, scope, idempotencyKey, digest, action, now);
        }
        return resolveExisting(adminId, scope, idempotencyKey, digest, action, now);
    }

    private Map<String, Object> resolveExisting(long adminId, String scope, String idempotencyKey, String digest,
                                                Supplier<Map<String, Object>> action, Instant now) {
        Row row = lockRow(adminId, scope, idempotencyKey);
        if (row == null) {
            int inserted = insertInProgress(adminId, scope, idempotencyKey, digest, now);
            if (inserted == 1) {
                return executeClaimed(adminId, scope, idempotencyKey, digest, action, now);
            }
            throw new DomainException(ErrorCode.RUN_IN_PROGRESS, "相同幂等键的请求仍在处理");
        }
        if (!digest.equalsIgnoreCase(row.requestDigest())) {
            throw new DomainException(ErrorCode.IDEMPOTENCY_CONFLICT);
        }
        return switch (row.status()) {
            case "COMPLETED" -> readCompleted(row);
            case "FAILED" -> {
                if (reclaimFailed(adminId, scope, idempotencyKey, digest, now) != 1) {
                    throw new DomainException(ErrorCode.RUN_IN_PROGRESS, "相同幂等键的请求仍在处理");
                }
                yield executeClaimed(adminId, scope, idempotencyKey, digest, action, now);
            }
            case "IN_PROGRESS" -> {
                if (row.recordedAt().isBefore(now.minus(STALE_CLAIM))
                        && reclaimStale(adminId, scope, idempotencyKey, digest, now) == 1) {
                    yield executeClaimed(adminId, scope, idempotencyKey, digest, action, now);
                }
                throw new DomainException(ErrorCode.RUN_IN_PROGRESS, "相同幂等键的请求仍在处理");
            }
            default -> throw new DomainException(ErrorCode.INTERNAL, "幂等状态无效");
        };
    }

    private Map<String, Object> executeClaimed(long adminId, String scope, String idempotencyKey, String digest,
                                               Supplier<Map<String, Object>> action, Instant now) {
        try {
            Map<String, Object> response = action.get();
            if (response == null) {
                throw new DomainException(ErrorCode.INTERNAL, "幂等操作没有返回结果");
            }
            int updated = jdbc.update("""
                    UPDATE v5_admin_idempotency
                       SET status = 'COMPLETED', response_json = ?, recorded_at = ?
                     WHERE admin_id = ? AND scope = ? AND idempotency_key = ?
                       AND status = 'IN_PROGRESS' AND request_digest = ?
                    """, Json.write(response), Timestamp.from(now), adminId, scope, idempotencyKey, digest);
            if (updated != 1) {
                throw new DomainException(ErrorCode.RUN_IN_PROGRESS, "幂等记录未能完成");
            }
            return response;
        } catch (RuntimeException ex) {
            try {
                markFailed(adminId, scope, idempotencyKey, digest, now);
            } catch (RuntimeException markEx) {
                ex.addSuppressed(markEx);
            }
            throw ex;
        }
    }

    private int insertInProgress(long adminId, String scope, String idempotencyKey, String digest, Instant now) {
        return jdbc.update("""
                INSERT INTO v5_admin_idempotency
                  (admin_id, scope, idempotency_key, request_digest, response_json, recorded_at, status)
                VALUES (?,?,?,?,NULL,?, 'IN_PROGRESS')
                ON CONFLICT (admin_id, scope, idempotency_key) DO NOTHING
                """, adminId, scope, idempotencyKey, digest, Timestamp.from(now));
    }

    private int reclaimFailed(long adminId, String scope, String key, String digest, Instant now) {
        return jdbc.update("""
                UPDATE v5_admin_idempotency
                   SET status = 'IN_PROGRESS', response_json = NULL, recorded_at = ?
                 WHERE admin_id = ? AND scope = ? AND idempotency_key = ?
                   AND status = 'FAILED' AND request_digest = ?
                """, Timestamp.from(now), adminId, scope, key, digest);
    }

    private int reclaimStale(long adminId, String scope, String key, String digest, Instant now) {
        Timestamp staleBefore = Timestamp.from(now.minus(STALE_CLAIM));
        return jdbc.update("""
                UPDATE v5_admin_idempotency
                   SET status = 'IN_PROGRESS', response_json = NULL, recorded_at = ?
                 WHERE admin_id = ? AND scope = ? AND idempotency_key = ?
                   AND status = 'IN_PROGRESS' AND request_digest = ?
                   AND recorded_at < ?
                """, Timestamp.from(now), adminId, scope, key, digest, staleBefore);
    }

    private void markFailed(long adminId, String scope, String key, String digest, Instant now) {
        jdbc.update("""
                UPDATE v5_admin_idempotency
                   SET status = 'FAILED', response_json = NULL, recorded_at = ?
                 WHERE admin_id = ? AND scope = ? AND idempotency_key = ?
                   AND status = 'IN_PROGRESS' AND request_digest = ?
                """, Timestamp.from(now), adminId, scope, key, digest);
    }

    private Row lockRow(long adminId, String scope, String key) {
        return jdbc.query("""
                SELECT request_digest, response_json, status, recorded_at
                  FROM v5_admin_idempotency
                 WHERE admin_id = ? AND scope = ? AND idempotency_key = ?
                 FOR UPDATE
                """, rs -> {
            if (!rs.next()) return null;
            Timestamp recorded = rs.getTimestamp("recorded_at");
            String digest = rs.getString("request_digest");
            return new Row(
                    digest == null ? "" : digest.trim(),
                    rs.getString("response_json"),
                    rs.getString("status") == null ? "" : rs.getString("status").trim(),
                    recorded == null ? Instant.EPOCH : recorded.toInstant());
        }, adminId, scope, key);
    }

    private static Map<String, Object> readCompleted(Row row) {
        if (row.responseJson() == null || row.responseJson().isBlank()) {
            throw new DomainException(ErrorCode.INTERNAL, "幂等记录已完成但缺少响应");
        }
        return Json.readMap(row.responseJson());
    }

    private static void requireKey(String key) {
        if (key == null || key.isBlank() || key.length() > 128) {
            throw DomainException.invalid("Idempotency-Key", "缺少幂等键");
        }
    }

    private record Row(String requestDigest, String responseJson, String status, Instant recordedAt) {}
}
