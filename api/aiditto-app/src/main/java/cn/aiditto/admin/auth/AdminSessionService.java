package cn.aiditto.admin.auth;

import cn.aiditto.admin.AdminProperties;
import cn.aiditto.admin.support.AdminDigests;
import cn.aiditto.infra.crypto.Crypto;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

import java.sql.Timestamp;
import java.time.Duration;
import java.time.Instant;
import java.util.Base64;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Optional;
import java.util.Set;

@Service
public class AdminSessionService {
    private final JdbcTemplate jdbc;
    private final Crypto crypto;
    private final AdminProperties properties;
    private final AdminDataScopeStore scopes;

    public AdminSessionService(JdbcTemplate jdbc, Crypto crypto, AdminProperties properties,
                               AdminDataScopeStore scopes) {
        this.jdbc = jdbc;
        this.crypto = crypto;
        this.properties = properties;
        this.scopes = scopes;
    }

    public record Issued(String token, Instant expiresAt, long sessionId) {}

    public Issued issue(long adminId, Instant now) {
        String token = Base64.getUrlEncoder().withoutPadding().encodeToString(crypto.randomBytes(32));
        String hash = AdminDigests.tokenHash(token);
        Instant expires = now.plus(Duration.ofHours(properties.sessionTtlHours()));
        Long sessionId = jdbc.queryForObject("""
                INSERT INTO v5_admin_session (admin_id, token_hash, expires_at, created_at, last_seen_at)
                VALUES (?,?,?,?,?) RETURNING session_id
                """, Long.class, adminId, hash, Timestamp.from(expires), Timestamp.from(now), Timestamp.from(now));
        return new Issued(token, expires, sessionId == null ? 0L : sessionId);
    }

    public Optional<AdminPrincipal> resolve(String token) {
        if (token == null || token.isBlank() || token.length() > 200) return Optional.empty();
        String hash = AdminDigests.tokenHash(token);
        Instant now = Instant.now();
        List<SessionRow> sessions = jdbc.query("""
                SELECT s.session_id, s.admin_id, s.expires_at, s.revoked_at,
                       p.username, p.display_name, p.status
                  FROM v5_admin_session s
                  JOIN v5_admin_principal p ON p.admin_id = s.admin_id
                 WHERE s.token_hash = ?
                """, (rs, n) -> new SessionRow(
                rs.getLong("session_id"), rs.getLong("admin_id"),
                rs.getTimestamp("expires_at").toInstant(),
                rs.getTimestamp("revoked_at") == null ? null : rs.getTimestamp("revoked_at").toInstant(),
                rs.getString("username"), rs.getString("display_name"), rs.getString("status")), hash);
        if (sessions.isEmpty()) return Optional.empty();
        SessionRow s = sessions.get(0);
        if (s.revokedAt() != null || !s.expiresAt().isAfter(now) || !"ACTIVE".equals(s.status())) {
            return Optional.empty();
        }
        jdbc.update("UPDATE v5_admin_session SET last_seen_at = ? WHERE session_id = ?",
                Timestamp.from(now), s.sessionId());
        List<String> roles = jdbc.queryForList(
                "SELECT role_code FROM v5_admin_principal_role WHERE admin_id = ? ORDER BY role_code",
                String.class, s.adminId());
        Set<String> permissions = new LinkedHashSet<>();
        if (!roles.isEmpty()) {
            String placeholders = String.join(",", roles.stream().map(r -> "?").toList());
            List<Object> args = new java.util.ArrayList<>(roles);
            permissions.addAll(jdbc.queryForList(
                    "SELECT DISTINCT perm_code FROM v5_admin_role_permission WHERE role_code IN (" + placeholders + ")",
                    String.class, args.toArray()));
        }
        AdminDataScopeStore.Scope scope = scopes.load(s.adminId());
        return Optional.of(new AdminPrincipal(
                s.adminId(), s.username(), s.displayName(), s.status(), s.sessionId(),
                List.copyOf(roles), Set.copyOf(permissions), scope.type(), scope.subjectUserIds()));
    }

    public void revoke(long sessionId, Instant now) {
        jdbc.update("UPDATE v5_admin_session SET revoked_at = COALESCE(revoked_at, ?) WHERE session_id = ?",
                Timestamp.from(now), sessionId);
    }

    public void revokeAllForAdmin(long adminId, Instant now) {
        jdbc.update("""
                UPDATE v5_admin_session SET revoked_at = COALESCE(revoked_at, ?)
                 WHERE admin_id = ? AND revoked_at IS NULL
                """, Timestamp.from(now), adminId);
    }

    private record SessionRow(long sessionId, long adminId, Instant expiresAt, Instant revokedAt,
                              String username, String displayName, String status) {}
}
