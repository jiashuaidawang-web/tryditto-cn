package cn.aiditto.admin.budget;

import cn.aiditto.admin.audit.AdminAuditService;
import cn.aiditto.admin.auth.AdminPrincipal;
import cn.aiditto.admin.idempotency.AdminIdempotencyService;
import cn.aiditto.admin.support.AdminDigests;
import cn.aiditto.ditto.BudgetLedger;
import cn.aiditto.domain.common.DomainException;
import cn.aiditto.domain.common.ErrorCode;
import cn.aiditto.infra.json.Json;
import cn.aiditto.infra.web.Times;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.sql.Timestamp;
import java.time.Clock;
import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@Service
public class AdminBudgetService {
    private final JdbcTemplate jdbc;
    private final BudgetLedger ledger;
    private final AdminIdempotencyService idempotency;
    private final AdminAuditService audit;
    private final Clock clock;

    public AdminBudgetService(JdbcTemplate jdbc, BudgetLedger ledger, AdminIdempotencyService idempotency,
                              AdminAuditService audit, Clock clock) {
        this.jdbc = jdbc;
        this.ledger = ledger;
        this.idempotency = idempotency;
        this.audit = audit;
        this.clock = clock;
    }

    public List<Map<String, Object>> listAccounts() {
        return jdbc.queryForList("""
                SELECT budget_key, budget_version, limit_tokens, consumed_tokens, reserved_tokens, unknown_tokens,
                       blocked, currency, revision_reason, updated_at
                  FROM v5_budget_account ORDER BY budget_key
                """);
    }

    public Map<String, Object> getAccount(String budgetKey) {
        return ledger.find(budgetKey).map(a -> {
            Map<String, Object> body = new LinkedHashMap<>();
            body.put("budgetKey", a.budgetKey());
            body.put("budgetVersion", a.budgetVersion());
            body.put("limitTokens", a.limitTokens());
            body.put("consumedTokens", a.consumedTokens());
            body.put("reservedTokens", a.reservedTokens());
            body.put("unknownTokens", a.unknownTokens());
            body.put("blocked", a.blocked());
            return body;
        }).orElseThrow(() -> new DomainException(ErrorCode.NOT_FOUND, "找不到预算账户"));
    }

    @Transactional
    public Map<String, Object> reviseLimit(AdminPrincipal actor, String budgetKey, Integer expectedBudgetVersion,
                                           Long newLimit, String reason, String idempotencyKey) {
        Instant now = Times.millis(clock.instant());
        Map<String, Object> req = new LinkedHashMap<>();
        req.put("budgetKey", budgetKey);
        req.put("expectedBudgetVersion", expectedBudgetVersion);
        req.put("newLimit", newLimit);
        req.put("reason", reason);
        return idempotency.run(actor.adminId(), "budget.revise." + budgetKey, idempotencyKey, req, () -> {
            if (reason == null || reason.isBlank()) throw DomainException.invalid("reason", "调整预算需要原因");
            if (!reason.startsWith("ADMIN_") && !reason.startsWith("DEV_TEST")) {
                throw DomainException.invalid("reason", "原因必须以 ADMIN_ 或 DEV_TEST 开头");
            }
            if (newLimit == null || newLimit < 1) throw DomainException.invalid("newLimit", "限额无效");
            BudgetLedger.Account before = ledger.find(budgetKey)
                    .orElseThrow(() -> new DomainException(ErrorCode.NOT_FOUND, "找不到预算账户"));
            long consumedBefore = before.consumedTokens();
            long unknownBefore = before.unknownTokens();
            if (expectedBudgetVersion != null && expectedBudgetVersion != before.budgetVersion()) {
                throw new DomainException(ErrorCode.CONFIG_VERSION_CONFLICT, "预算版本冲突");
            }
            int newVersion = before.budgetVersion() + 1;
            ledger.reviseLimit(budgetKey, newVersion, newLimit, reason, now);
            BudgetLedger.Account after = ledger.find(budgetKey).orElseThrow();
            if (after.consumedTokens() != consumedBefore || after.unknownTokens() != unknownBefore) {
                throw new DomainException(ErrorCode.INTERNAL, "预算消耗被意外改写");
            }
            audit.record(actor.adminId(), "BUDGET_REVISE_LIMIT", "budget_account", budgetKey, null, idempotencyKey,
                    before.budgetVersion(), newVersion, reason, "SUCCESS",
                    Map.of("newLimit", newLimit, "consumedUnchanged", consumedBefore), now);
            Map<String, Object> body = new LinkedHashMap<>();
            body.put("budgetKey", budgetKey);
            body.put("budgetVersion", after.budgetVersion());
            body.put("limitTokens", after.limitTokens());
            body.put("consumedTokens", after.consumedTokens());
            body.put("unknownTokens", after.unknownTokens());
            body.put("blocked", after.blocked());
            return body;
        }, now);
    }

    @Transactional
    public Map<String, Object> setBlocked(AdminPrincipal actor, String budgetKey, boolean blocked, String reason,
                                          String idempotencyKey) {
        Instant now = Times.millis(clock.instant());
        Map<String, Object> req = Map.of("budgetKey", budgetKey, "blocked", blocked, "reason", reason == null ? "" : reason);
        return idempotency.run(actor.adminId(), "budget.block." + budgetKey, idempotencyKey, req, () -> {
            ledger.setBlocked(budgetKey, blocked, reason == null ? "ADMIN_PAUSE" : reason, now);
            audit.record(actor.adminId(), "BUDGET_SET_BLOCKED", "budget_account", budgetKey, null, idempotencyKey,
                    null, null, reason, "SUCCESS", Map.of("blocked", blocked), now);
            return getAccount(budgetKey);
        }, now);
    }

    public List<Map<String, Object>> listPolicies() {
        return jdbc.queryForList("""
                SELECT policy_id, version, payload, status, digest, change_reason, created_at, updated_at
                  FROM v5_admin_budget_policy ORDER BY policy_id, version DESC
                """);
    }

    @Transactional
    public Map<String, Object> createPolicy(AdminPrincipal actor, Map<String, Object> body, String idempotencyKey) {
        Instant now = Times.millis(clock.instant());
        return idempotency.run(actor.adminId(), "budget.policy.create", idempotencyKey, body, () -> {
            String policyId = String.valueOf(body.getOrDefault("policyId", "default"));
            Map<String, Object> payload = payloadMap(body.get("payload"));
            Integer max = jdbc.query("""
                    SELECT COALESCE(MAX(version), 0) FROM v5_admin_budget_policy WHERE policy_id = ?
                    """, rs -> rs.next() ? rs.getInt(1) : 0, policyId);
            int version = (max == null ? 0 : max) + 1;
            String digest = AdminDigests.sha256Hex(Json.canonicalWrite(payload));
            jdbc.update("""
                    INSERT INTO v5_admin_budget_policy
                      (policy_id, version, payload, status, digest, change_reason, created_by, created_at, updated_at)
                    VALUES (?,?,?::jsonb,'DRAFT',?,?,?,?,?)
                    """, policyId, version, Json.write(payload), digest, body.get("changeReason"),
                    actor.adminId(), Timestamp.from(now), Timestamp.from(now));
            return Map.of("policyId", policyId, "version", version, "status", "DRAFT");
        }, now);
    }

    @Transactional
    public Map<String, Object> publishPolicy(AdminPrincipal actor, String policyId, Integer expectedVersion,
                                             Integer draftVersion, String changeReason, String idempotencyKey) {
        Instant now = Times.millis(clock.instant());
        Map<String, Object> req = Map.of("policyId", policyId, "expectedVersion", expectedVersion,
                "draftVersion", draftVersion, "changeReason", changeReason == null ? "" : changeReason);
        return idempotency.run(actor.adminId(), "budget.policy.publish." + policyId, idempotencyKey, req, () -> {
            if (draftVersion == null) throw DomainException.invalid("draftVersion", "缺少草稿版本");
            Integer published = jdbc.query("""
                    SELECT version FROM v5_admin_budget_policy WHERE policy_id = ? AND status = 'PUBLISHED'
                    """, rs -> rs.next() ? rs.getInt(1) : null, policyId);
            int expected = expectedVersion == null ? 0 : expectedVersion;
            int actual = published == null ? 0 : published;
            if (actual != expected) throw new DomainException(ErrorCode.CONFIG_VERSION_CONFLICT, "策略版本冲突");
            if (published != null) {
                jdbc.update("""
                        UPDATE v5_admin_budget_policy SET status = 'SUPERSEDED'
                         WHERE policy_id = ? AND version = ?
                        """, policyId, published);
            }
            jdbc.update("""
                    UPDATE v5_admin_budget_policy SET status = 'PUBLISHED', change_reason = ?, updated_at = ?
                     WHERE policy_id = ? AND version = ?
                    """, changeReason, Timestamp.from(now), policyId, draftVersion);
            audit.record(actor.adminId(), "BUDGET_POLICY_PUBLISH", "budget_policy", policyId, null, idempotencyKey,
                    published, draftVersion, changeReason, "SUCCESS", Map.of(), now);
            return Map.of("policyId", policyId, "version", draftVersion, "status", "PUBLISHED");
        }, now);
    }

    public List<Map<String, Object>> listInvocations(Boolean synthetic) {
        if (synthetic == null) {
            return jdbc.queryForList("""
                    SELECT invocation_id, reservation_id, logical_task_key, attempt_no, provider_id, route_key,
                           synthetic, recorded_at
                      FROM v5_model_invocation ORDER BY recorded_at DESC LIMIT 100
                    """);
        }
        return jdbc.queryForList("""
                SELECT invocation_id, reservation_id, logical_task_key, attempt_no, provider_id, route_key,
                       synthetic, recorded_at
                  FROM v5_model_invocation WHERE synthetic = ? ORDER BY recorded_at DESC LIMIT 100
                """, synthetic);
    }

    public List<Map<String, Object>> listCostLedger() {
        return jdbc.queryForList("""
                SELECT ledger_id, reservation_id, logical_task_key, cost_micros, currency, price_status,
                       usage_evidence, recorded_at
                  FROM v5_cost_ledger ORDER BY recorded_at DESC LIMIT 100
                """);
    }

    @SuppressWarnings("unchecked")
    private static Map<String, Object> payloadMap(Object raw) {
        if (raw instanceof Map<?, ?> m) return (Map<String, Object>) m;
        return Map.of();
    }
}
