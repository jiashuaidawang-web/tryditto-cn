package cn.aiditto.admin.audit;

import cn.aiditto.admin.rbac.AdminAccess;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/v5/admin/audit-events")
public class AdminAuditController {
    private final AdminAuditService audit;

    public AdminAuditController(AdminAuditService audit) {
        this.audit = audit;
    }

    @GetMapping
    List<Map<String, Object>> list(@RequestParam(required = false) Long adminId,
                                   @RequestParam(required = false) String action,
                                   @RequestParam(required = false) String resourceType,
                                   @RequestParam(defaultValue = "50") int limit) {
        AdminAccess.require("audit.read");
        return audit.list(adminId, action, resourceType, limit);
    }
}
