package cn.aiditto.admin.auth;

import java.util.List;
import java.util.Set;

/** Authenticated V5 admin actor. Distinct from H5 {@code AuthUser}. */
public record AdminPrincipal(
        long adminId,
        String username,
        String displayName,
        String status,
        long sessionId,
        List<String> roles,
        Set<String> permissions,
        DataScopeType scopeType,
        Set<Long> subjectUserIds) {

    public AdminPrincipal {
        roles = roles == null ? List.of() : List.copyOf(roles);
        permissions = permissions == null ? Set.of() : Set.copyOf(permissions);
        if (scopeType == null) scopeType = DataScopeType.NONE;
        subjectUserIds = subjectUserIds == null ? Set.of() : Set.copyOf(subjectUserIds);
    }

    public boolean hasPermission(String code) {
        return permissions.contains(code);
    }

    public boolean active() {
        return "ACTIVE".equals(status);
    }
}
