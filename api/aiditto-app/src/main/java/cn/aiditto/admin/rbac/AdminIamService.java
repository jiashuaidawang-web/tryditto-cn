package cn.aiditto.admin.rbac;

import cn.aiditto.admin.audit.AdminAuditService;
import cn.aiditto.admin.auth.AdminPrincipal;
import cn.aiditto.admin.auth.AdminSessionService;
import cn.aiditto.admin.idempotency.AdminIdempotencyService;
import cn.aiditto.domain.common.DomainException;
import cn.aiditto.domain.common.ErrorCode;
import cn.aiditto.infra.web.Times;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.sql.Timestamp;
import java.time.Clock;
import java.time.Instant;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

@Service
public class AdminIamService {
    private static final Set<String> ASSIGNABLE = Set.of(
            "SUPER_ADMIN", "AI_CONFIG_ADMIN", "BUDGET_ADMIN", "READ_ONLY", "SECURITY_AUDITOR");

    private final JdbcTemplate jdbc;
    private final PasswordEncoder passwords;
    private final AdminIdempotencyService idempotency;
    private final AdminAuditService audit;
    private final AdminSessionService sessions;
    private final Clock clock;

    public AdminIamService(JdbcTemplate jdbc, PasswordEncoder passwords, AdminIdempotencyService idempotency,
                           AdminAuditService audit, AdminSessionService sessions, Clock clock) {
        this.jdbc = jdbc;
        this.passwords = passwords;
        this.idempotency = idempotency;
        this.audit = audit;
        this.sessions = sessions;
        this.clock = clock;
    }

    public List<Map<String, Object>> listAdministrators() {
        List<Map<String, Object>> rows = jdbc.queryForList("""
                SELECT admin_id, username, display_name, status, created_at, updated_at, disabled_at
                  FROM v5_admin_principal ORDER BY admin_id
                """);
        for (Map<String, Object> row : rows) {
            long id = ((Number) row.get("admin_id")).longValue();
            row.put("roles", jdbc.queryForList(
                    "SELECT role_code FROM v5_admin_principal_role WHERE admin_id = ? ORDER BY role_code",
                    String.class, id));
        }
        return rows;
    }

    @Transactional
    public Map<String, Object> createAdministrator(AdminPrincipal actor, String username, String displayName,
                                                   String password, List<String> roles, String idempotencyKey) {
        Instant now = Times.millis(clock.instant());
        Map<String, Object> req = Map.of(
                "username", username == null ? "" : username,
                "displayName", displayName == null ? "" : displayName,
                "roles", roles == null ? List.of() : roles);
        return idempotency.run(actor.adminId(), "iam.create", idempotencyKey, req, () -> {
            if (username == null || username.isBlank()) throw DomainException.invalid("username", "用户名不能为空");
            if (password == null || password.length() < 8) throw DomainException.invalid("password", "密码至少 8 位");
            List<String> roleList = normalizeRoles(roles);
            Integer exists = jdbc.queryForObject(
                    "SELECT COUNT(*) FROM v5_admin_principal WHERE username = ?", Integer.class, username.trim());
            if (exists != null && exists > 0) throw DomainException.invalid("username", "用户名已存在");
            Long adminId = jdbc.queryForObject("""
                    INSERT INTO v5_admin_principal (username, display_name, status, created_at, updated_at)
                    VALUES (?,?, 'ACTIVE', ?, ?) RETURNING admin_id
                    """, Long.class, username.trim(),
                    displayName == null || displayName.isBlank() ? username.trim() : displayName.trim(),
                    Timestamp.from(now), Timestamp.from(now));
            jdbc.update("""
                    INSERT INTO v5_admin_credential (admin_id, password_hash, algorithm, failed_attempts, password_updated_at)
                    VALUES (?, ?, 'BCRYPT', 0, ?)
                    """, adminId, passwords.encode(password), Timestamp.from(now));
            for (String role : roleList) {
                jdbc.update("INSERT INTO v5_admin_principal_role (admin_id, role_code) VALUES (?,?)", adminId, role);
            }
            audit.record(actor.adminId(), "IAM_CREATE", "admin_principal", String.valueOf(adminId),
                    null, idempotencyKey, null, null, null, "SUCCESS",
                    Map.of("username", username.trim(), "roles", roleList), now);
            Map<String, Object> body = new LinkedHashMap<>();
            body.put("adminId", adminId);
            body.put("username", username.trim());
            body.put("displayName", displayName == null || displayName.isBlank() ? username.trim() : displayName.trim());
            body.put("status", "ACTIVE");
            body.put("roles", roleList);
            return body;
        }, now);
    }

    @Transactional
    public Map<String, Object> patchAdministrator(AdminPrincipal actor, long adminId, String status,
                                                  List<String> roles, String idempotencyKey) {
        Instant now = Times.millis(clock.instant());
        Map<String, Object> req = new LinkedHashMap<>();
        req.put("adminId", adminId);
        req.put("status", status);
        req.put("roles", roles);
        return idempotency.run(actor.adminId(), "iam.patch." + adminId, idempotencyKey, req, () -> {
            Integer exists = jdbc.queryForObject(
                    "SELECT COUNT(*) FROM v5_admin_principal WHERE admin_id = ?", Integer.class, adminId);
            if (exists == null || exists == 0) throw new DomainException(ErrorCode.NOT_FOUND, "找不到管理员");
            if (status != null && !status.isBlank()) {
                if (!"ACTIVE".equals(status) && !"DISABLED".equals(status)) {
                    throw DomainException.invalid("status", "状态只能是 ACTIVE 或 DISABLED");
                }
                Timestamp disabledAt = "DISABLED".equals(status) ? Timestamp.from(now) : null;
                jdbc.update("""
                        UPDATE v5_admin_principal SET status = ?, updated_at = ?, disabled_at = ?
                         WHERE admin_id = ?
                        """, status, Timestamp.from(now), disabledAt, adminId);
                if ("DISABLED".equals(status)) sessions.revokeAllForAdmin(adminId, now);
            } else if (roles == null) {
                throw DomainException.invalid("status", "至少提供 status 或 roles");
            }
            if (roles != null) {
                List<String> roleList = normalizeRoles(roles);
                jdbc.update("DELETE FROM v5_admin_principal_role WHERE admin_id = ?", adminId);
                for (String role : roleList) {
                    jdbc.update("INSERT INTO v5_admin_principal_role (admin_id, role_code) VALUES (?,?)", adminId, role);
                }
            }
            audit.record(actor.adminId(), "IAM_PATCH", "admin_principal", String.valueOf(adminId),
                    null, idempotencyKey, null, null, null, "SUCCESS", req, now);
            Map<String, Object> body = new LinkedHashMap<>();
            body.put("adminId", adminId);
            body.put("status", status);
            body.put("roles", roles);
            return body;
        }, now);
    }

    public List<Map<String, Object>> listRoles() {
        List<Map<String, Object>> roles = jdbc.queryForList("""
                SELECT role_code, display_name, catalog_only FROM v5_admin_role ORDER BY role_code
                """);
        for (Map<String, Object> role : roles) {
            role.put("permissions", jdbc.queryForList(
                    "SELECT perm_code FROM v5_admin_role_permission WHERE role_code = ? ORDER BY perm_code",
                    String.class, role.get("role_code")));
        }
        return roles;
    }

    private static List<String> normalizeRoles(List<String> roles) {
        if (roles == null || roles.isEmpty()) throw DomainException.invalid("roles", "至少指定一个角色");
        List<String> out = new ArrayList<>();
        for (String role : roles) {
            if (role == null || role.isBlank()) continue;
            String code = role.trim();
            if (!ASSIGNABLE.contains(code)) {
                throw DomainException.invalid("roles", "不可分配角色 " + code);
            }
            if (!out.contains(code)) out.add(code);
        }
        if (out.isEmpty()) throw DomainException.invalid("roles", "至少指定一个角色");
        return out;
    }
}
