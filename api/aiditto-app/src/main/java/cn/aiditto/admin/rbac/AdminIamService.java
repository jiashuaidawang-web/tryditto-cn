package cn.aiditto.admin.rbac;

import cn.aiditto.admin.audit.AdminAuditService;
import cn.aiditto.admin.auth.AdminDataScopeStore;
import cn.aiditto.admin.auth.AdminPrincipal;
import cn.aiditto.admin.auth.AdminSessionService;
import cn.aiditto.admin.auth.DataScopeType;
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
import java.util.LinkedHashSet;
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
    private final AdminDataScopeStore scopes;
    private final Clock clock;

    public AdminIamService(JdbcTemplate jdbc, PasswordEncoder passwords, AdminIdempotencyService idempotency,
                           AdminAuditService audit, AdminSessionService sessions, AdminDataScopeStore scopes,
                           Clock clock) {
        this.jdbc = jdbc;
        this.passwords = passwords;
        this.idempotency = idempotency;
        this.audit = audit;
        this.sessions = sessions;
        this.scopes = scopes;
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
            AdminDataScopeStore.Scope scope = scopes.load(id);
            row.put("scopeType", scope.type().name());
            row.put("subjectUserIds", scope.subjectUserIds().stream().sorted().toList());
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
            DataScopeType scopeType = roleList.contains("SUPER_ADMIN")
                    ? DataScopeType.GLOBAL_READ : DataScopeType.NONE;
            scopes.assign(adminId, scopeType);
            audit.record(actor.adminId(), "IAM_CREATE", "admin_principal", String.valueOf(adminId),
                    null, idempotencyKey, null, null, null, "SUCCESS",
                    Map.of("username", username.trim(), "roles", roleList, "scopeType", scopeType.name()), now);
            Map<String, Object> body = new LinkedHashMap<>();
            body.put("adminId", adminId);
            body.put("username", username.trim());
            body.put("displayName", displayName == null || displayName.isBlank() ? username.trim() : displayName.trim());
            body.put("status", "ACTIVE");
            body.put("roles", roleList);
            body.put("scopeType", scopeType.name());
            body.put("subjectUserIds", List.of());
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
                List<String> previous = jdbc.queryForList(
                        "SELECT role_code FROM v5_admin_principal_role WHERE admin_id = ?", String.class, adminId);
                boolean wasSuper = previous.contains("SUPER_ADMIN");
                jdbc.update("DELETE FROM v5_admin_principal_role WHERE admin_id = ?", adminId);
                for (String role : roleList) {
                    jdbc.update("INSERT INTO v5_admin_principal_role (admin_id, role_code) VALUES (?,?)", adminId, role);
                }
                if (roleList.contains("SUPER_ADMIN")) {
                    scopes.assign(adminId, DataScopeType.GLOBAL_READ);
                } else if (wasSuper) {
                    scopes.assign(adminId, DataScopeType.NONE);
                }
            }
            audit.record(actor.adminId(), "IAM_PATCH", "admin_principal", String.valueOf(adminId),
                    null, idempotencyKey, null, null, null, "SUCCESS", req, now);
            AdminDataScopeStore.Scope scope = scopes.load(adminId);
            Map<String, Object> body = new LinkedHashMap<>();
            body.put("adminId", adminId);
            body.put("status", status);
            body.put("roles", roles);
            body.put("scopeType", scope.type().name());
            body.put("subjectUserIds", scope.subjectUserIds().stream().sorted().toList());
            return body;
        }, now);
    }

    @Transactional
    public Map<String, Object> setDataScope(AdminPrincipal actor, long adminId, String scopeType,
                                            Object subjectUserIds, String idempotencyKey) {
        if (!actor.roles().contains("SUPER_ADMIN") || !actor.hasPermission("users.scope.manage")) {
            throw new DomainException(ErrorCode.FORBIDDEN, "仅超级管理员可分配数据范围");
        }
        Instant now = Times.millis(clock.instant());
        DataScopeType type = DataScopeType.parse(scopeType);
        List<Long> subjects = type == DataScopeType.SUBJECT_SET
                ? normalizeSubjectIds(subjectUserIds) : List.of();
        Map<String, Object> req = new LinkedHashMap<>();
        req.put("adminId", adminId);
        req.put("scopeType", type.name());
        req.put("subjectUserIds", subjects);
        return idempotency.run(actor.adminId(), "iam.data-scope." + adminId, idempotencyKey, req, () -> {
            Integer exists = jdbc.queryForObject(
                    "SELECT COUNT(*) FROM v5_admin_principal WHERE admin_id = ?", Integer.class, adminId);
            if (exists == null || exists == 0) throw new DomainException(ErrorCode.NOT_FOUND, "找不到管理员");
            if (type == DataScopeType.SUBJECT_SET) scopes.replaceSubjects(adminId, subjects);
            else scopes.assign(adminId, type);
            audit.record(actor.adminId(), "DATA_SCOPE_SET", "admin_data_scope", String.valueOf(adminId),
                    null, idempotencyKey, null, null, null, "SUCCESS", req, now);
            Map<String, Object> body = new LinkedHashMap<>();
            body.put("adminId", adminId);
            body.put("scopeType", type.name());
            body.put("subjectUserIds", subjects);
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

    private static List<Long> normalizeSubjectIds(Object raw) {
        if (!(raw instanceof List<?> list)) {
            throw DomainException.invalid("subjectUserIds", "需要用户 ID 列表");
        }
        LinkedHashSet<Long> ids = new LinkedHashSet<>();
        for (Object item : list) {
            long id = subjectId(item);
            if (id <= 0) throw DomainException.invalid("subjectUserIds", "用户 ID 无效");
            ids.add(id);
            if (ids.size() > 200) throw DomainException.invalid("subjectUserIds", "主体过多");
        }
        return ids.stream().sorted().toList();
    }

    private static long subjectId(Object item) {
        if (item instanceof Number number) return number.longValue();
        if (item instanceof String text) {
            try {
                return Long.parseLong(text.trim());
            } catch (NumberFormatException ex) {
                throw DomainException.invalid("subjectUserIds", "用户 ID 无效");
            }
        }
        throw DomainException.invalid("subjectUserIds", "用户 ID 无效");
    }
}
