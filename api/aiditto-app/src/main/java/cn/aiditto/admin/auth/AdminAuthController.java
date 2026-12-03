package cn.aiditto.admin.auth;

import cn.aiditto.admin.rbac.AdminAccess;
import cn.aiditto.gateway.ModelGatewayProperties;
import cn.aiditto.infra.web.ClientIp;
import cn.aiditto.integration.ProductIntegrationSettings;
import jakarta.servlet.http.HttpServletRequest;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;

@RestController
@RequestMapping("/api/v5/admin")
public class AdminAuthController {
    private final AdminAuthService auth;
    private final ProductIntegrationSettings integration;
    private final ModelGatewayProperties gateway;

    public AdminAuthController(AdminAuthService auth, ProductIntegrationSettings integration,
                               ModelGatewayProperties gateway) {
        this.auth = auth;
        this.integration = integration;
        this.gateway = gateway;
    }

    public record LoginRequest(String username, String password) {}

    public record BootstrapRequest(Boolean force) {}

    @PostMapping("/auth/login")
    Map<String, Object> login(@RequestBody LoginRequest body, HttpServletRequest req) {
        return auth.login(body == null ? null : body.username(), body == null ? null : body.password(),
                ClientIp.of(req));
    }

    @PostMapping("/auth/logout")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    void logout() {
        auth.logout(AdminAccess.require("auth.me"));
    }

    @GetMapping("/me")
    Map<String, Object> me() {
        return auth.me(AdminAccess.require("auth.me"), integration.mode().name(), gateway.paidCallsEnabled());
    }

    @PostMapping("/auth/bootstrap")
    Map<String, Object> bootstrap(@RequestBody(required = false) BootstrapRequest body, HttpServletRequest req) {
        boolean force = body != null && Boolean.TRUE.equals(body.force());
        return auth.bootstrap(force, ClientIp.of(req));
    }
}
