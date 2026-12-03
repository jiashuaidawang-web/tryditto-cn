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
        Set<String> permissions) {

    public boolean hasPermission(String code) {
        return permissions != null && permissions.contains(code);
    }

    public boolean active() {
        return "ACTIVE".equals(status);
    }
}
