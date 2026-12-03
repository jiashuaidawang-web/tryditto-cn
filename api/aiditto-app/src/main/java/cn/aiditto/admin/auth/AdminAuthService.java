package cn.aiditto.admin.auth;

import cn.aiditto.admin.AdminProperties;
import cn.aiditto.admin.audit.AdminAuditService;
import cn.aiditto.domain.common.DomainException;
import cn.aiditto.domain.common.ErrorCode;
import cn.aiditto.infra.web.Times;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.sql.Timestamp;
import java.time.Clock;
import java.time.Duration;
import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

@Service
public class AdminAuthService {
    private static final Set<String> BOOTSTRAP_ENVS = Set.of("local", "ci", "isolated");

    private final JdbcTemplate jdbc;
    private final PasswordEncoder passwords;
    private final AdminSessionService sessions;
    private final AdminProperties properties;
    private final AdminAuditService audit;
    private final Clock clock;
    private final String integrationEnvironment;

    public AdminAuthService(JdbcTemplate jdbc, PasswordEncoder passwords, AdminSessionService sessions,
                            AdminProperties properties, AdminAuditService audit, Clock clock,
                            @Value("${aiditto.integration.environment:}") String integrationEnvironment) {
        this.jdbc = jdbc;
        this.passwords = passwords;
        this.sessions = sessions;
        this.properties = properties;
        this.audit = audit;
        this.clock = clock;
        this.integrationEnvironment = integrationEnvironment == null ? "" : integrationEnvironment.trim();
    }

    @Transactional
    public Map<String, Object> login(String username, String password, String ipHint) {
        Instant now = Times.millis(clock.instant());
        if (username == null || username.isBlank() || password == null || password.isBlank()) {
            throw DomainException.invalid("username", "用户名或密码不能为空");
        }
        List<Map<String, Object>> rows = jdbc.queryForList("""
                SELECT p.admin_id, p.username, p.display_name, p.status,
                       c.password_hash, c.failed_attempts, c.locked_until
                  FROM v5_admin_principal p
                  JOIN v5_admin_credential c ON c.admin_id = p.admin_id
                 WHERE p.username = ?
                """, username.trim());
        if (rows.isEmpty()) {
            recordAttempt(username, false, "UNKNOWN_USER", ipHint, now);
            throw new DomainException(ErrorCode.UNAUTHENTICATED, "用户名或密码错误");
        }
        Map<String, Object> row = rows.get(0);
        long adminId = ((Number) row.get("admin_id")).longValue();
        if (!"ACTIVE".equals(String.valueOf(row.get("status")))) {
            recordAttempt(username, false, "DISABLED", ipHint, now);
            throw new DomainException(ErrorCode.FORBIDDEN, "管理员已停用");
        }
        Timestamp lockedUntil = (Timestamp) row.get("locked_until");
        if (lockedUntil != null && lockedUntil.toInstant().isAfter(now)) {
            recordAttempt(username, false, "LOCKED", ipHint, now);
            throw new DomainException(ErrorCode.ADMIN_LOCKED);
        }
        String hash = String.valueOf(row.get("password_hash"));
        if (!passwords.matches(password, hash)) {
            int failures = ((Number) row.get("failed_attempts")).intValue() + 1;
            Timestamp lock = null;
            if (failures >= properties.maxLoginFailures()) {
                lock = Timestamp.from(now.plus(Duration.ofMinutes(properties.lockoutMinutes())));
                failures = 0;
            }
            jdbc.update("UPDATE v5_admin_credential SET failed_attempts = ?, locked_until = ? WHERE admin_id = ?",
                    failures, lock, adminId);
            recordAttempt(username, false, "BAD_PASSWORD", ipHint, now);
            if (lock != null) throw new DomainException(ErrorCode.ADMIN_LOCKED);
            throw new DomainException(ErrorCode.UNAUTHENTICATED, "用户名或密码错误");
        }
        jdbc.update("UPDATE v5_admin_credential SET failed_attempts = 0, locked_until = NULL WHERE admin_id = ?", adminId);
        recordAttempt(username, true, "OK", ipHint, now);
        AdminSessionService.Issued issued = sessions.issue(adminId, now);
        AdminPrincipal principal = sessions.resolve(issued.token()).orElseThrow();
        audit.record(adminId, "AUTH_LOGIN", "admin_session", String.valueOf(issued.sessionId()),
                null, null, null, null, null, "SUCCESS", Map.of("username", username), now);
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("token", issued.token());
        body.put("expiresAt", issued.expiresAt().toString());
        body.put("admin", adminView(principal));
        return body;
    }

    @Transactional
    public void logout(AdminPrincipal principal) {
        Instant now = Times.millis(clock.instant());
        sessions.revoke(principal.sessionId(), now);
        audit.record(principal.adminId(), "AUTH_LOGOUT", "admin_session", String.valueOf(principal.sessionId()),
                null, null, null, null, null, "SUCCESS", Map.of(), now);
    }

    @Transactional
    public Map<String, Object> bootstrap(boolean force, String ipHint) {
        Instant now = Times.millis(clock.instant());
        if (!properties.bootstrapEnabled()) {
            throw new DomainException(ErrorCode.FORBIDDEN, "未开启管理员引导");
        }
        String env = resolveEnvironment();
        if (!BOOTSTRAP_ENVS.contains(env)) {
            throw new DomainException(ErrorCode.FORBIDDEN, "仅 local/ci/isolated 可引导管理员");
        }
        Integer count = jdbc.queryForObject("SELECT COUNT(*) FROM v5_admin_principal", Integer.class);
        if (count != null && count > 0 && !force) {
            throw new DomainException(ErrorCode.FORBIDDEN, "已有管理员，拒绝引导");
        }
        String username = firstNonBlank(properties.bootstrapUsername(), System.getenv("ADMIN_BOOTSTRAP_USERNAME"));
        String password = firstNonBlank(properties.bootstrapPassword(), System.getenv("ADMIN_BOOTSTRAP_PASSWORD"));
        if (username == null || username.isBlank() || password == null || password.isBlank()) {
            throw DomainException.invalid("bootstrap", "缺少 ADMIN_BOOTSTRAP_USERNAME / ADMIN_BOOTSTRAP_PASSWORD");
        }
        if (password.length() < 8) {
            throw DomainException.invalid("password", "引导密码至少 8 位");
        }
        Long existing = jdbc.query("""
                SELECT admin_id FROM v5_admin_principal WHERE username = ?
                """, rs -> rs.next() ? rs.getLong(1) : null, username);
        long adminId;
        if (existing != null) {
            adminId = existing;
            jdbc.update("""
                    UPDATE v5_admin_principal SET status = 'ACTIVE', display_name = ?, updated_at = ?, disabled_at = NULL
                     WHERE admin_id = ?
                    """, username, Timestamp.from(now), adminId);
            jdbc.update("""
                    UPDATE v5_admin_credential SET password_hash = ?, failed_attempts = 0, locked_until = NULL,
                           password_updated_at = ? WHERE admin_id = ?
                    """, passwords.encode(password), Timestamp.from(now), adminId);
        } else {
            adminId = jdbc.queryForObject("""
                    INSERT INTO v5_admin_principal (username, display_name, status, created_at, updated_at)
                    VALUES (?,?, 'ACTIVE', ?, ?) RETURNING admin_id
                    """, Long.class, username, username, Timestamp.from(now), Timestamp.from(now));
            jdbc.update("""
                    INSERT INTO v5_admin_credential (admin_id, password_hash, algorithm, failed_attempts, password_updated_at)
                    VALUES (?, ?, 'BCRYPT', 0, ?)
                    """, adminId, passwords.encode(password), Timestamp.from(now));
        }
        jdbc.update("DELETE FROM v5_admin_principal_role WHERE admin_id = ?", adminId);
        jdbc.update("INSERT INTO v5_admin_principal_role (admin_id, role_code) VALUES (?, 'SUPER_ADMIN')", adminId);
        audit.record(adminId, "AUTH_BOOTSTRAP", "admin_principal", String.valueOf(adminId),
                null, null, null, null, "bootstrap", "SUCCESS", Map.of("username", username, "force", force), now);
        recordAttempt(username, true, "BOOTSTRAP", ipHint, now);
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("adminId", adminId);
        body.put("username", username);
        body.put("roles", List.of("SUPER_ADMIN"));
        return body;
    }

    public Map<String, Object> me(AdminPrincipal principal, String integrationMode, boolean paidCallsEnabled) {
        Map<String, Object> body = adminView(principal);
        body.put("env", resolveEnvironment());
        body.put("integrationMode", integrationMode);
        body.put("paidCallsEnabled", paidCallsEnabled);
        body.put("productionRelease", "NO-GO");
        body.put("semanticAccuracy", "UNRESOLVED");
        body.put("publishesMatch", false);
        return body;
    }

    private Map<String, Object> adminView(AdminPrincipal principal) {
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("adminId", principal.adminId());
        body.put("username", principal.username());
        body.put("displayName", principal.displayName());
        body.put("status", principal.status());
        body.put("roles", principal.roles());
        body.put("permissionCodes", List.copyOf(principal.permissions()));
        return body;
    }

    private void recordAttempt(String username, boolean success, String reason, String ipHint, Instant now) {
        jdbc.update("""
                INSERT INTO v5_admin_login_attempt (username, success, reason, ip_hint, recorded_at)
                VALUES (?,?,?,?,?)
                """, username, success, reason, ipHint, Timestamp.from(now));
    }

    private String resolveEnvironment() {
        if (!properties.environment().isBlank()) return properties.environment();
        if (!integrationEnvironment.isBlank()) return integrationEnvironment.toLowerCase(Locale.ROOT);
        String env = System.getenv("INTEGRATION_ENVIRONMENT");
        return env == null ? "" : env.trim().toLowerCase(Locale.ROOT);
    }

    private static String firstNonBlank(String a, String b) {
        if (a != null && !a.isBlank()) return a;
        if (b != null && !b.isBlank()) return b;
        return null;
    }
}
