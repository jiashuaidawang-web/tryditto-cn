package cn.aiditto.admin.rbac;

import cn.aiditto.admin.auth.AdminPrincipal;
import cn.aiditto.domain.common.DomainException;
import cn.aiditto.domain.common.ErrorCode;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContextHolder;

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

    public static void hardBan(String detail) {
        throw new DomainException(ErrorCode.HARD_BAN, detail == null ? "该操作被硬性禁止" : detail);
    }
}
