package cn.aiditto.admin.budget;

import cn.aiditto.admin.auth.AdminPrincipal;
import cn.aiditto.admin.rbac.AdminAccess;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/v5/admin")
public class AdminBudgetController {
    private final AdminBudgetService budgets;

    public AdminBudgetController(AdminBudgetService budgets) {
        this.budgets = budgets;
    }

    public record ReviseRequest(Integer expectedBudgetVersion, Long newLimit, String reason) {}

    public record BlockRequest(boolean blocked, String reason) {}

    public record PublishPolicyRequest(Integer expectedVersion, Integer draftVersion, String changeReason) {}

    @GetMapping("/budget-accounts")
    List<Map<String, Object>> accounts() {
        AdminAccess.require("budget.accounts.read");
        return budgets.listAccounts();
    }

    @GetMapping("/budget-accounts/{budgetKey}")
    Map<String, Object> account(@PathVariable String budgetKey) {
        AdminAccess.require("budget.accounts.read");
        return budgets.getAccount(budgetKey);
    }

    @PostMapping("/budget-accounts/{budgetKey}/revise-limit")
    Map<String, Object> revise(@PathVariable String budgetKey, @RequestBody ReviseRequest body,
                               @RequestHeader(value = "Idempotency-Key", required = false) String idem) {
        AdminPrincipal actor = AdminAccess.require("budget.accounts.revise_limit");
        return budgets.reviseLimit(actor, budgetKey, body.expectedBudgetVersion(), body.newLimit(), body.reason(), idem);
    }

    @PostMapping("/budget-accounts/{budgetKey}/set-blocked")
    Map<String, Object> block(@PathVariable String budgetKey, @RequestBody BlockRequest body,
                              @RequestHeader(value = "Idempotency-Key", required = false) String idem) {
        AdminPrincipal actor = AdminAccess.require("budget.accounts.revise_limit");
        return budgets.setBlocked(actor, budgetKey, body.blocked(), body.reason(), idem);
    }

    @GetMapping("/budget-policies")
    List<Map<String, Object>> policies() {
        AdminAccess.require("budget.policies.read");
        return budgets.listPolicies();
    }

    @PostMapping("/budget-policies")
    Map<String, Object> createPolicy(@RequestBody Map<String, Object> body,
                                     @RequestHeader(value = "Idempotency-Key", required = false) String idem) {
        AdminPrincipal actor = AdminAccess.require("budget.policies.write");
        return budgets.createPolicy(actor, body, idem);
    }

    @PostMapping("/budget-policies/{policyId}/publish")
    Map<String, Object> publishPolicy(@PathVariable String policyId, @RequestBody PublishPolicyRequest body,
                                      @RequestHeader(value = "Idempotency-Key", required = false) String idem) {
        AdminPrincipal actor = AdminAccess.require("budget.policies.write");
        return budgets.publishPolicy(actor, policyId, body.expectedVersion(), body.draftVersion(),
                body.changeReason(), idem);
    }

    @GetMapping("/model-invocations")
    List<Map<String, Object>> invocations(@RequestParam(required = false) Boolean synthetic) {
        AdminAccess.require("budget.invocations.read");
        return budgets.listInvocations(synthetic);
    }

    @GetMapping("/cost-ledger")
    List<Map<String, Object>> cost() {
        AdminAccess.require("budget.cost.read");
        return budgets.listCostLedger();
    }

    // UNKNOWN_CHARGE is not clearable from admin. There is no clear-unknown endpoint.
}
