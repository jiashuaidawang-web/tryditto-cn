package cn.aiditto.admin.safety;

import cn.aiditto.admin.rbac.AdminAccess;
import cn.aiditto.gateway.ModelGatewayProperties;
import cn.aiditto.integration.ProductIntegrationSettings;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.LinkedHashMap;
import java.util.Map;

@RestController
@RequestMapping("/api/v5/admin/safety-gates")
public class AdminSafetyController {
    private final ProductIntegrationSettings integration;
    private final ModelGatewayProperties gateway;
    private final boolean demoMode;
    private final boolean matchLabEnabled;

    public AdminSafetyController(ProductIntegrationSettings integration, ModelGatewayProperties gateway,
                                 @Value("${aiditto.demo-mode:false}") boolean demoMode,
                                 @Value("${aiditto.match-lab.enabled:false}") boolean matchLabEnabled) {
        this.integration = integration;
        this.gateway = gateway;
        this.demoMode = demoMode;
        this.matchLabEnabled = matchLabEnabled;
    }

    @GetMapping
    Map<String, Object> gates() {
        AdminAccess.require("safety.gates.read");
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("integrationMode", integration.mode().name());
        body.put("publishesMatch", false);
        body.put("paidCallsEnabled", gateway.paidCallsEnabled());
        body.put("matchLabAdmitted", false);
        body.put("matchLabEnabled", matchLabEnabled);
        body.put("budgetLedgerForced", true);
        body.put("demoMode", demoMode);
        body.put("productionRelease", "NO-GO");
        body.put("semanticAccuracy", "UNRESOLVED");
        body.put("productEffectiveness", "NOT_RUN");
        return body;
    }
}
