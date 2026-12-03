package cn.aiditto.admin.budget;

import cn.aiditto.admin.audit.AdminAuditService;
import cn.aiditto.admin.auth.AdminPrincipal;
import cn.aiditto.admin.idempotency.AdminIdempotencyService;
import cn.aiditto.admin.rbac.AdminAccess;
import cn.aiditto.admin.support.AdminDigests;
import cn.aiditto.ditto.BudgetLedger;
import cn.aiditto.domain.common.DomainException;
import cn.aiditto.domain.common.ErrorCode;
import cn.aiditto.infra.json.Json;
import cn.aiditto.infra.web.Times;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.sql.Timestamp;
import java.time.Clock;
import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

@Service
public class AdminBudgetService {
    static final String DITTO_CHAT_POLICY = "ditto.chat";
    private static final Set<String> POLICY_KEYS = Set.of(
            "limitTokens", "unit", "scopeType", "currency", "metadata");
    private static final Set<String> SCOPE_TYPES = Set.of("USER_PURPOSE", "GLOBAL_TASK");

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
                  FROM v5_budget_account WHERE 1=1
                """ + AdminAccess.budgetAccountFilterSql() + " ORDER BY budget_key");
    }

    public Map<String, Object> getAccount(String budgetKey) {
        AdminAccess.assertCanReadBudgetKey(budgetKey);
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
        AdminAccess.assertCanReadBudgetKey(budgetKey);
        return idempotency.run(actor.adminId(), "budget.revise." + budgetKey, idempotencyKey, req, () -> {
            AdminAccess.assertCanReadBudgetKey(budgetKey);
            if (expectedBudgetVersion == null) {
                throw DomainException.invalid("expectedBudgetVersion", "缺少期望预算版本");
            }
            if (reason == null || reason.isBlank()) throw DomainException.invalid("reason", "调整预算需要原因");
            if (!reason.startsWith("ADMIN_") && !reason.startsWith("DEV_TEST")) {
                throw DomainException.invalid("reason", "原因必须以 ADMIN_ 或 DEV_TEST 开头");
            }
            if (newLimit == null || newLimit < 1) throw DomainException.invalid("newLimit", "限额无效");
            BudgetLedger.Account before = ledger.find(budgetKey)
                    .orElseThrow(() -> new DomainException(ErrorCode.NOT_FOUND, "找不到预算账户"));
            long consumedBefore = before.consumedTokens();
            long unknownBefore = before.unknownTokens();
            if (expectedBudgetVersion != before.budgetVersion()) {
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
        AdminAccess.assertCanReadBudgetKey(budgetKey);
        return idempotency.run(actor.adminId(), "budget.block." + budgetKey, idempotencyKey, req, () -> {
            AdminAccess.assertCanReadBudgetKey(budgetKey);
            // BudgetLedger.reserve refuses a blocked account, so this pauses new reserves.
            // It does not clear UNKNOWN_CHARGE or consumed tokens.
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
            if (policyId.isBlank() || policyId.length() > 64) {
                throw DomainException.invalid("policyId", "policyId 无效");
            }
            Map<String, Object> payload = validatePolicyPayload(body.get("payload"));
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
        Map<String, Object> req = new LinkedHashMap<>();
        req.put("policyId", policyId);
        req.put("expectedVersion", expectedVersion);
        req.put("draftVersion", draftVersion);
        req.put("changeReason", changeReason == null ? "" : changeReason);
        return idempotency.run(actor.adminId(), "budget.policy.publish." + policyId, idempotencyKey, req, () -> {
            if (draftVersion == null) throw DomainException.invalid("draftVersion", "缺少草稿版本");
            List<Map<String, Object>> locked = jdbc.queryForList("""
                    SELECT version, status, payload::text AS payload
                      FROM v5_admin_budget_policy
                     WHERE policy_id = ?
                     ORDER BY version
                       FOR UPDATE
                    """, policyId);
            Integer published = null;
            Map<String, Object> draft = null;
            for (Map<String, Object> row : locked) {
                int version = ((Number) row.get("version")).intValue();
                if ("PUBLISHED".equals(String.valueOf(row.get("status")))) {
                    if (published != null) {
                        throw new DomainException(ErrorCode.CONFIG_VERSION_CONFLICT, "存在多个已发布策略");
                    }
                    published = version;
                }
                if (version == draftVersion) draft = row;
            }
            int expected = expectedVersion == null ? 0 : expectedVersion;
            int actual = published == null ? 0 : published;
            if (actual != expected) throw new DomainException(ErrorCode.CONFIG_VERSION_CONFLICT, "策略版本冲突");
            if (draft == null) throw new DomainException(ErrorCode.NOT_FOUND, "找不到策略草稿");
            String draftStatus = String.valueOf(draft.get("status"));
            if (!"DRAFT".equals(draftStatus) && !"VALIDATED".equals(draftStatus) && !"APPROVED".equals(draftStatus)) {
                throw DomainException.invalid("draftVersion", "草稿状态不可发布");
            }
            Map<String, Object> payload = validatePolicyPayload(readPayload(draft.get("payload")));
            if (published != null) {
                jdbc.update("""
                        UPDATE v5_admin_budget_policy SET status = 'SUPERSEDED'
                         WHERE policy_id = ? AND version = ? AND status = 'PUBLISHED'
                        """, policyId, published);
            }
            int updated;
            try {
                updated = jdbc.update("""
                        UPDATE v5_admin_budget_policy SET status = 'PUBLISHED', change_reason = ?, updated_at = ?
                         WHERE policy_id = ? AND version = ? AND status IN ('DRAFT', 'VALIDATED', 'APPROVED')
                        """, changeReason, Timestamp.from(now), policyId, draftVersion);
            } catch (DataIntegrityViolationException e) {
                throw new DomainException(ErrorCode.CONFIG_VERSION_CONFLICT, "策略版本冲突");
            }
            if (updated != 1) throw new DomainException(ErrorCode.CONFIG_VERSION_CONFLICT, "策略版本冲突");
            String policyRef = policyId + "@" + draftVersion;
            boolean dittoDefault = dittoChatDefault(policyId, payload);
            if (dittoDefault) {
                jdbc.update("""
                        UPDATE v5_admin_model_route
                           SET budget_policy_version = ?
                         WHERE task_type = 'ditto.chat'
                        """, policyRef);
            }
            audit.record(actor.adminId(), "BUDGET_POLICY_PUBLISH", "budget_policy", policyId, null, idempotencyKey,
                    published, draftVersion, changeReason, "SUCCESS",
                    Map.of("policyRef", policyRef, "dittoChatDefault", dittoDefault, "monetaryCharge", false), now);
            Map<String, Object> result = new LinkedHashMap<>();
            result.put("policyId", policyId);
            result.put("version", draftVersion);
            result.put("status", "PUBLISHED");
            result.put("policyRef", policyRef);
            result.put("monetaryCharge", false);
            if (dittoDefault) {
                result.put("budgetPolicyVersion", policyRef);
                result.put("appliesToNewAccountsOnly", true);
            }
            return result;
        }, now);
    }

    /**
     * Opens a budget account for a new subject from the published ditto.chat default policy.
     * An existing account is returned unchanged: consumed, unknown, and limit are not reset.
     * The policy currency is a synthetic token limit, not a cash charge.
     */
    @Transactional
    public Map<String, Object> ensureAccountFromPolicy(long userId, String purpose) {
        if (userId < 1) throw DomainException.invalid("userId", "用户无效");
        if (purpose == null || !purpose.matches("[A-Z][A-Z0-9_]{0,31}")) {
            throw DomainException.invalid("purpose", "purpose 无效");
        }
        PublishedPolicy policy = requireDittoChatPolicy();
        String budgetKey = "user:" + userId + ":purpose:" + purpose + ":task:ditto.chat";
        List<Map<String, Object>> existing = jdbc.queryForList("""
                SELECT budget_key, budget_version, limit_tokens, consumed_tokens, reserved_tokens, unknown_tokens,
                       blocked, policy_ref
                  FROM v5_budget_account WHERE budget_key = ? FOR UPDATE
                """, budgetKey);
        if (!existing.isEmpty()) {
            return accountBinding(existing.get(0), policy.ref(), false);
        }
        Instant now = Times.millis(clock.instant());
        String reason = "ADMIN_POLICY_" + policy.ref();
        if (reason.length() > 160) reason = "ADMIN_POLICY_BIND";
        try {
            jdbc.update("""
                    INSERT INTO v5_budget_account (
                      budget_key, budget_version, limit_tokens, consumed_tokens, reserved_tokens, unknown_tokens,
                      blocked, currency, revision_reason, updated_at, policy_ref)
                    VALUES (?,?,?,0,0,0,FALSE,'USD',?,?,?)
                    """, budgetKey, policy.version(), policy.limitTokens(), reason, Timestamp.from(now), policy.ref());
        } catch (DataIntegrityViolationException e) {
            List<Map<String, Object>> raced = jdbc.queryForList("""
                    SELECT budget_key, budget_version, limit_tokens, consumed_tokens, reserved_tokens, unknown_tokens,
                           blocked, policy_ref
                      FROM v5_budget_account WHERE budget_key = ?
                    """, budgetKey);
            if (raced.isEmpty()) throw e;
            return accountBinding(raced.get(0), policy.ref(), false);
        }
        Map<String, Object> created = new LinkedHashMap<>();
        created.put("budget_key", budgetKey);
        created.put("budget_version", policy.version());
        created.put("limit_tokens", policy.limitTokens());
        created.put("consumed_tokens", 0L);
        created.put("unknown_tokens", 0L);
        created.put("blocked", false);
        created.put("policy_ref", policy.ref());
        return accountBinding(created, policy.ref(), true);
    }

    /** Published ditto.chat default policy as {@code policyId@version}, or null when none is published. */
    public String publishedDittoChatPolicyRef() {
        PublishedPolicy policy = findDittoChatPolicy();
        return policy == null ? null : policy.ref();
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

    private PublishedPolicy requireDittoChatPolicy() {
        PublishedPolicy policy = findDittoChatPolicy();
        if (policy == null) throw new DomainException(ErrorCode.NOT_FOUND, "没有已发布的 ditto.chat 预算策略");
        return policy;
    }

    private PublishedPolicy findDittoChatPolicy() {
        List<Map<String, Object>> rows = jdbc.queryForList("""
                SELECT policy_id, version, payload::text AS payload
                  FROM v5_admin_budget_policy
                 WHERE status = 'PUBLISHED'
                 ORDER BY policy_id, version DESC
                """);
        PublishedPolicy fallback = null;
        for (Map<String, Object> row : rows) {
            String policyId = String.valueOf(row.get("policy_id"));
            int version = ((Number) row.get("version")).intValue();
            Map<String, Object> payload = readPayload(row.get("payload"));
            if (!dittoChatDefault(policyId, payload)) continue;
            try {
                validatePolicyPayload(payload);
            } catch (DomainException ex) {
                if (DITTO_CHAT_POLICY.equals(policyId)) throw ex;
                continue;
            }
            PublishedPolicy candidate = new PublishedPolicy(policyId, version, positiveLong(payload.get("limitTokens")));
            if (DITTO_CHAT_POLICY.equals(policyId)) return candidate;
            if (fallback == null) fallback = candidate;
        }
        return fallback;
    }

    private static boolean dittoChatDefault(String policyId, Map<String, Object> payload) {
        if (DITTO_CHAT_POLICY.equals(policyId) || "default".equals(policyId)) return true;
        Object metadata = payload.get("metadata");
        if (metadata instanceof Map<?, ?> meta) {
            return "ditto.chat".equals(String.valueOf(meta.get("taskType")));
        }
        return false;
    }

    private Map<String, Object> accountBinding(Map<String, Object> row, String publishedPolicyRef, boolean created) {
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("budgetKey", row.get("budget_key"));
        body.put("budgetVersion", row.get("budget_version"));
        body.put("limitTokens", row.get("limit_tokens"));
        body.put("consumedTokens", row.get("consumed_tokens"));
        body.put("unknownTokens", row.get("unknown_tokens"));
        body.put("blocked", row.get("blocked"));
        body.put("created", created);
        body.put("policyRef", row.get("policy_ref"));
        body.put("publishedPolicyRef", publishedPolicyRef);
        body.put("consumedUnchanged", !created);
        body.put("monetaryCharge", false);
        body.put("usage", "SYNTHETIC");
        return body;
    }

    @SuppressWarnings("unchecked")
    private static Map<String, Object> validatePolicyPayload(Object raw) {
        if (!(raw instanceof Map<?, ?> map)) throw DomainException.invalid("payload", "payload 必须是对象");
        Map<String, Object> payload = (Map<String, Object>) map;
        if (payload.isEmpty()) throw DomainException.invalid("payload", "payload 不能为空");
        for (String key : payload.keySet()) {
            if (!POLICY_KEYS.contains(key)) throw DomainException.invalid("payload", "不允许的字段 " + key);
        }
        if (!payload.containsKey("limitTokens") || !payload.containsKey("unit") || !payload.containsKey("scopeType")) {
            throw DomainException.invalid("payload", "缺少 limitTokens、unit 或 scopeType");
        }
        positiveLong(payload.get("limitTokens"));
        if (!"TOKENS".equals(payload.get("unit"))) throw DomainException.invalid("unit", "unit 必须是 TOKENS");
        if (!SCOPE_TYPES.contains(String.valueOf(payload.get("scopeType")))) {
            throw DomainException.invalid("scopeType", "scopeType 必须是 USER_PURPOSE 或 GLOBAL_TASK");
        }
        if (payload.containsKey("currency") && !"SYNTHETIC".equals(payload.get("currency"))) {
            throw DomainException.invalid("currency", "currency 只能是 SYNTHETIC，不能当成真实金额");
        }
        validateMetadata(payload.get("metadata"));
        return payload;
    }

    private static void validateMetadata(Object raw) {
        if (raw == null) return;
        if (!(raw instanceof Map<?, ?> map)) throw DomainException.invalid("metadata", "metadata 必须是对象");
        if (map.size() > 8) throw DomainException.invalid("metadata", "metadata 字段过多");
        for (Map.Entry<?, ?> entry : map.entrySet()) {
            String key = String.valueOf(entry.getKey());
            if (!key.matches("[A-Za-z][A-Za-z0-9_]{0,32}")) {
                throw DomainException.invalid("metadata", "metadata 键无效");
            }
            Object value = entry.getValue();
            if (value == null) continue;
            if (value instanceof String text) {
                if (text.length() > 128) throw DomainException.invalid("metadata", "metadata 值过长");
                continue;
            }
            if (value instanceof Boolean) continue;
            if (value instanceof Number number) {
                double asDouble = number.doubleValue();
                if (asDouble != number.longValue()) throw DomainException.invalid("metadata", "metadata 数字必须是整数");
                continue;
            }
            throw DomainException.invalid("metadata", "metadata 只允许标量");
        }
    }

    private static long positiveLong(Object raw) {
        if (!(raw instanceof Number number)) {
            throw DomainException.invalid("limitTokens", "limitTokens 必须是正整数");
        }
        long value = number.longValue();
        if (number.doubleValue() != value || value <= 0) {
            throw DomainException.invalid("limitTokens", "limitTokens 必须是正整数");
        }
        return value;
    }

    private static Map<String, Object> readPayload(Object raw) {
        if (raw instanceof Map<?, ?> map) {
            Map<String, Object> copy = new LinkedHashMap<>();
            for (Map.Entry<?, ?> entry : map.entrySet()) copy.put(String.valueOf(entry.getKey()), entry.getValue());
            return copy;
        }
        if (raw instanceof String text && !text.isBlank()) return Json.readMap(text);
        throw DomainException.invalid("payload", "payload 无效");
    }

    private record PublishedPolicy(String policyId, int version, long limitTokens) {
        String ref() {
            return policyId + "@" + version;
        }
    }
}
