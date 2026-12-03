package cn.aiditto.admin.overview;

import cn.aiditto.admin.rbac.AdminAccess;
import cn.aiditto.gateway.ModelGatewayProperties;
import cn.aiditto.integration.ProductIntegrationSettings;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.LinkedHashMap;
import java.util.Map;

@RestController
@RequestMapping("/api/v5/admin/overview")
public class AdminOverviewController {
    private final JdbcTemplate jdbc;
    private final ProductIntegrationSettings integration;
    private final ModelGatewayProperties gateway;

    public AdminOverviewController(JdbcTemplate jdbc, ProductIntegrationSettings integration,
                                   ModelGatewayProperties gateway) {
        this.jdbc = jdbc;
        this.integration = integration;
        this.gateway = gateway;
    }

    @GetMapping
    Map<String, Object> overview() {
        AdminAccess.require("overview.read");
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("users", count("SELECT COUNT(*) FROM \"user\""));
        body.put("dittoSessions", count("SELECT COUNT(*) FROM v5_ditto_session"));
        body.put("dittoTurns", count("SELECT COUNT(*) FROM v5_ditto_turn"));
        body.put("pendingProposals", countOr("SELECT COUNT(*) FROM v5_knowledge_proposal WHERE proposal_state = 'PENDING'", "NO_DATA"));
        body.put("budgetAccounts", count("SELECT COUNT(*) FROM v5_budget_account"));
        body.put("syntheticInvocations", count("SELECT COUNT(*) FROM v5_model_invocation WHERE synthetic = TRUE"));
        body.put("failedTurns", count("SELECT COUNT(*) FROM v5_ditto_turn WHERE state LIKE 'FAILED%'"));
        body.put("integrationMode", integration.mode().name());
        body.put("paidCallsEnabled", gateway.paidCallsEnabled());
        body.put("publishesMatch", false);
        body.put("productionRelease", "NO-GO");
        body.put("semanticAccuracy", "UNRESOLVED");
        body.put("productEffectiveness", "NOT_RUN");
        body.put("matchLabAdmitted", false);
        return body;
    }

    private long count(String sql) {
        Long n = jdbc.queryForObject(sql, Long.class);
        return n == null ? 0L : n;
    }

    private Object countOr(String sql, String missing) {
        try {
            return count(sql);
        } catch (Exception e) {
            return missing;
        }
    }
}
