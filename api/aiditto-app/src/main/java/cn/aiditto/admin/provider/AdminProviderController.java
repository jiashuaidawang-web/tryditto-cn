package cn.aiditto.admin.provider;

import cn.aiditto.admin.auth.AdminPrincipal;
import cn.aiditto.admin.rbac.AdminAccess;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/v5/admin/providers")
public class AdminProviderController {
    private final AdminProviderService providers;

    public AdminProviderController(AdminProviderService providers) {
        this.providers = providers;
    }

    @GetMapping
    List<Map<String, Object>> list() {
        AdminAccess.require("model.providers.read");
        return providers.list();
    }

    @PostMapping
    Map<String, Object> create(@RequestBody Map<String, Object> body,
                               @RequestHeader(value = "Idempotency-Key", required = false) String idem) {
        AdminPrincipal actor = AdminAccess.require("model.providers.write");
        return providers.create(actor, body, idem);
    }

    @PatchMapping("/{providerId}")
    Map<String, Object> patch(@PathVariable String providerId, @RequestBody Map<String, Object> body,
                              @RequestHeader(value = "Idempotency-Key", required = false) String idem) {
        AdminPrincipal actor = AdminAccess.require("model.providers.write");
        return providers.patch(actor, providerId, body, idem);
    }

    @PostMapping("/{providerId}/publish")
    Map<String, Object> publish(@PathVariable String providerId,
                                @RequestBody(required = false) Map<String, Object> body,
                                @RequestHeader(value = "Idempotency-Key", required = false) String idem) {
        AdminPrincipal actor = AdminAccess.require("model.providers.write");
        return providers.publish(actor, providerId, body == null ? Map.of() : body, idem);
    }

    @PostMapping("/{providerId}/connect-tests")
    Map<String, Object> connect(@PathVariable String providerId,
                                @RequestHeader(value = "Idempotency-Key", required = false) String idem) {
        AdminPrincipal actor = AdminAccess.require("model.providers.write");
        return providers.connectTest(actor, providerId, idem);
    }
}
