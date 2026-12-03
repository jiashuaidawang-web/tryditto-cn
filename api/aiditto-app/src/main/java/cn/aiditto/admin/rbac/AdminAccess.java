package cn.aiditto.admin.rbac;

import cn.aiditto.admin.auth.AdminPrincipal;
import cn.aiditto.admin.auth.DataScopeType;
import cn.aiditto.domain.common.DomainException;
import cn.aiditto.domain.common.ErrorCode;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContextHolder;

import java.util.Set;

public final class AdminAccess {
    private AdminAccess() {}

    public static AdminPrincipal require() {
        Authentication auth = SecurityContextHolder.getContext().getAuthentication();
        if (auth == null || !(auth.getPrincipal() instanceof AdminPrincipal principal)) {
            throw new DomainException(ErrorCode.UNAUTHENTICATED);
        }
        if (!principal.active()) {
            throw new DomainException(ErrorCode.FORBIDDEN, "管理员已停用");
        }
        return principal;
    }

    public static AdminPrincipal require(String permission) {
        AdminPrincipal principal = require();
        if (!principal.hasPermission(permission)) {
            throw new DomainException(ErrorCode.FORBIDDEN, "缺少权限 " + permission);
        }
        return principal;
    }

    /** Authenticated principal who may read this subject user: global scope, or the id is in the subject set. */
    public static AdminPrincipal requireGlobalOrSubject(long userId) {
        AdminPrincipal principal = require();
        assertCanReadUser(principal, userId);
        return principal;
    }

    public static void assertCanReadUser(long userId) {
        assertCanReadUser(require(), userId);
    }

    public static void assertCanReadUser(AdminPrincipal principal, long userId) {
        if (!canReadUser(principal, userId)) {
            throw new DomainException(ErrorCode.FORBIDDEN, "超出数据范围");
        }
    }

    /**
     * SQL fragment restricting {@code column} to the caller's subjects.
     * Empty for {@link DataScopeType#GLOBAL_READ}. {@code AND 1=0} when the caller can see no subjects.
     * {@code column} must be a fixed identifier, never request input.
     */
    public static String subjectFilterSql(String column) {
        if (column == null || !column.matches("[A-Za-z_][A-Za-z0-9_]*")) {
            throw new IllegalArgumentException("column");
        }
        AdminPrincipal principal = require();
        return switch (principal.scopeType()) {
            case GLOBAL_READ -> "";
            case NONE -> " AND 1=0";
            case SUBJECT_SET -> inList(column, principal.subjectUserIds());
        };
    }

    /**
     * Subject user ids for {@link DataScopeType#SUBJECT_SET}.
     * Empty for global and none — callers must not treat an empty set as global.
     */
    public static Set<Long> allowedSubjects() {
        AdminPrincipal principal = require();
        if (principal.scopeType() != DataScopeType.SUBJECT_SET) return Set.of();
        return principal.subjectUserIds();
    }

    /**
     * Budget keys from {@code DittoConversationFlow} are {@code user:{userId}:purpose:...}.
     * Keys that do not encode a subject user are visible only to {@link DataScopeType#GLOBAL_READ}.
     */
    public static String budgetAccountFilterSql() {
        AdminPrincipal principal = require();
        return switch (principal.scopeType()) {
            case GLOBAL_READ -> "";
            case NONE -> " AND 1=0";
            case SUBJECT_SET -> budgetKeyLikes(allowedSubjects());
        };
    }

    public static void assertCanReadBudgetKey(String budgetKey) {
        AdminPrincipal principal = require();
        if (principal.scopeType() == DataScopeType.GLOBAL_READ) return;
        Long subject = encodedBudgetSubject(budgetKey);
        if (subject != null && principal.scopeType() == DataScopeType.SUBJECT_SET
                && principal.subjectUserIds().contains(subject)) {
            return;
        }
        throw new DomainException(ErrorCode.FORBIDDEN, "超出数据范围");
    }

    /**
     * Global sees every audit event. Subject scope sees events tied to those users
     * (user resource id, or a budget key {@code user:{id}:...}). None sees only the caller's own events.
     */
    public static String auditEventFilterSql() {
        AdminPrincipal principal = require();
        return switch (principal.scopeType()) {
            case GLOBAL_READ -> "";
            case NONE -> " AND admin_id = " + principal.adminId();
            case SUBJECT_SET -> auditSubjectTie(principal.subjectUserIds());
        };
    }

    public static void hardBan(String detail) {
        throw new DomainException(ErrorCode.HARD_BAN, detail == null ? "该操作被硬性禁止" : detail);
    }

    static Long encodedBudgetSubject(String budgetKey) {
        if (budgetKey == null || !budgetKey.startsWith("user:")) return null;
        int end = budgetKey.indexOf(':', "user:".length());
        if (end < 0) return null;
        String raw = budgetKey.substring("user:".length(), end);
        if (raw.isEmpty() || !raw.chars().allMatch(Character::isDigit)) return null;
        try {
            return Long.parseLong(raw);
        } catch (NumberFormatException ex) {
            return null;
        }
    }

    private static boolean canReadUser(AdminPrincipal principal, long userId) {
        return switch (principal.scopeType()) {
            case GLOBAL_READ -> true;
            case SUBJECT_SET -> principal.subjectUserIds().contains(userId);
            case NONE -> false;
        };
    }

    private static String inList(String column, Set<Long> ids) {
        if (ids.isEmpty()) return " AND 1=0";
        StringBuilder sql = new StringBuilder(" AND ").append(column).append(" IN (");
        boolean first = true;
        for (Long id : ids) {
            if (!first) sql.append(',');
            first = false;
            sql.append(id);
        }
        return sql.append(')').toString();
    }

    private static String budgetKeyLikes(Set<Long> ids) {
        if (ids.isEmpty()) return " AND 1=0";
        StringBuilder sql = new StringBuilder(" AND (");
        boolean first = true;
        for (Long id : ids) {
            if (!first) sql.append(" OR ");
            first = false;
            sql.append("budget_key LIKE 'user:").append(id).append(":%'");
        }
        return sql.append(')').toString();
    }

    private static String auditSubjectTie(Set<Long> ids) {
        if (ids.isEmpty()) return " AND 1=0";
        StringBuilder sql = new StringBuilder(" AND (");
        boolean first = true;
        for (Long id : ids) {
            if (!first) sql.append(" OR ");
            first = false;
            sql.append("(resource_type = 'user' AND resource_id = '").append(id).append("')");
            sql.append(" OR (resource_type = 'budget_account' AND resource_id LIKE 'user:")
                    .append(id).append(":%')");
        }
        return sql.append(')').toString();
    }
}
