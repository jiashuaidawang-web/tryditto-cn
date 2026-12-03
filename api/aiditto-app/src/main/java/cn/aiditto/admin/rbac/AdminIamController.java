package cn.aiditto.admin.rbac;

import cn.aiditto.admin.auth.AdminPrincipal;
import cn.aiditto.domain.common.DomainException;
import cn.aiditto.domain.common.ErrorCode;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/v5/admin")
public class AdminIamController {
    private final AdminIamService iam;

    public AdminIamController(AdminIamService iam) {
        this.iam = iam;
    }

    public record CreateAdminRequest(String username, String displayName, String password, List<String> roles) {}

    @GetMapping("/administrators")
    List<Map<String, Object>> list() {
        AdminAccess.require("iam.admins.read");
        return iam.listAdministrators();
    }

    @PostMapping("/administrators")
    Map<String, Object> create(@RequestBody CreateAdminRequest body,
                               @RequestHeader(value = "Idempotency-Key", required = false) String idem) {
        AdminPrincipal actor = AdminAccess.require("iam.admins.write");
        return iam.createAdministrator(actor, body.username(), body.displayName(), body.password(), body.roles(), idem);
    }

    @PatchMapping("/administrators/{adminId}")
    Map<String, Object> patch(@PathVariable long adminId, @RequestBody Map<String, Object> body,
                              @RequestHeader(value = "Idempotency-Key", required = false) String idem) {
        AdminPrincipal actor = AdminAccess.require("iam.admins.write");
        String status = body == null || body.get("status") == null ? null : String.valueOf(body.get("status"));
        @SuppressWarnings("unchecked")
        List<String> roles = body != null && body.get("roles") instanceof List<?> list
                ? (List<String>) list : null;
        return iam.patchAdministrator(actor, adminId, status, roles, idem);
    }

    @PutMapping("/administrators/{adminId}/data-scope")
    Map<String, Object> setDataScope(@PathVariable long adminId, @RequestBody Map<String, Object> body,
                                     @RequestHeader(value = "Idempotency-Key", required = false) String idem) {
        AdminPrincipal actor = AdminAccess.require("users.scope.manage");
        if (actor.roles() == null || !actor.roles().contains("SUPER_ADMIN")) {
            throw new DomainException(ErrorCode.FORBIDDEN, "仅超级管理员可分配数据范围");
        }
        String scopeType = body == null || body.get("scopeType") == null ? null : String.valueOf(body.get("scopeType"));
        Object subjects = body == null ? null : body.get("subjectUserIds");
        return iam.setDataScope(actor, adminId, scopeType, subjects, idem);
    }

    @GetMapping("/roles")
    List<Map<String, Object>> roles() {
        AdminAccess.require("iam.roles.read");
        return iam.listRoles();
    }
}
