package cn.aiditto.admin.auth;

import cn.aiditto.admin.AdminProperties;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

import java.sql.Timestamp;
import java.time.Duration;
import java.time.Instant;

/**
 * Persists login failures in a new transaction so a later DomainException
 * cannot roll back {@code failed_attempts}, {@code locked_until}, or the attempt row.
 * Passwords are never written.
 */
@Service
public class AdminLoginFailureService {
    private final JdbcTemplate jdbc;
    private final AdminProperties properties;

    public AdminLoginFailureService(JdbcTemplate jdbc, AdminProperties properties) {
        this.jdbc = jdbc;
        this.properties = properties;
    }

    @Transactional(propagation = Propagation.REQUIRES_NEW)
    public void recordAttempt(String username, boolean success, String reason, String ipHint, Instant now) {
        insertAttempt(username, success, reason, ipHint, now);
    }

    /**
     * Locks the credential row, increments the failure count, and arms {@code locked_until} at the threshold.
     *
     * @return true when the account is locked after this attempt
     */
    @Transactional(propagation = Propagation.REQUIRES_NEW)
    public boolean recordBadPassword(long adminId, String username, String ipHint, Instant now) {
        CredentialRow row = jdbc.query("""
                SELECT failed_attempts, locked_until
                  FROM v5_admin_credential
                 WHERE admin_id = ?
                 FOR UPDATE
                """, rs -> {
            if (!rs.next()) return null;
            Timestamp locked = rs.getTimestamp("locked_until");
            return new CredentialRow(rs.getInt("failed_attempts"), locked == null ? null : locked.toInstant());
        }, adminId);
        if (row == null) {
            insertAttempt(username, false, "UNKNOWN_USER", ipHint, now);
            return false;
        }
        if (row.lockedUntil() != null && row.lockedUntil().isAfter(now)) {
            insertAttempt(username, false, "LOCKED", ipHint, now);
            return true;
        }
        int failures = row.failedAttempts() + 1;
        Timestamp lock = null;
        if (failures >= properties.maxLoginFailures()) {
            lock = Timestamp.from(now.plus(Duration.ofMinutes(properties.lockoutMinutes())));
            failures = 0;
        }
        jdbc.update("""
                UPDATE v5_admin_credential
                   SET failed_attempts = ?, locked_until = ?
                 WHERE admin_id = ?
                """, failures, lock, adminId);
        insertAttempt(username, false, "BAD_PASSWORD", ipHint, now);
        return lock != null;
    }

    private void insertAttempt(String username, boolean success, String reason, String ipHint, Instant now) {
        jdbc.update("""
                INSERT INTO v5_admin_login_attempt (username, success, reason, ip_hint, recorded_at)
                VALUES (?,?,?,?,?)
                """, username, success, reason, ipHint, Timestamp.from(now));
    }

    private record CredentialRow(int failedAttempts, Instant lockedUntil) {}
}
