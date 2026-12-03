package cn.aiditto.ditto;

import cn.aiditto.domain.common.DomainException;
import cn.aiditto.domain.common.ErrorCode;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Repository;
import org.springframework.transaction.annotation.Transactional;

import java.sql.Timestamp;
import java.time.Instant;
import java.util.List;
import java.util.Optional;

/**
 * PostgreSQL budget ledger. A missing account refuses a paid-shaped call.
 * A new run id, process, provider, or session does not reset consumed tokens.
 * Dev rows are explicit and are not a production price policy.
 */
@Repository
public class BudgetLedger {
    private final JdbcTemplate jdbc;

    public BudgetLedger(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    @Transactional
    public void openDevBudget(String budgetKey, int version, long limitTokens, String reason, Instant now) {
        if (budgetKey == null || budgetKey.isBlank() || version < 1 || limitTokens < 1) {
            throw new DomainException(ErrorCode.VALIDATION, "预算配置不完整");
        }
        if (!allowedBudgetReason(reason)) {
            throw new DomainException(ErrorCode.VALIDATION, "调整预算需要 ADMIN_ 或 DEV_TEST 原因");
        }
        Integer existing = jdbc.queryForObject(
                "SELECT COUNT(*) FROM v5_budget_account WHERE budget_key = ?", Integer.class, budgetKey);
        if (existing != null && existing > 0) return;
        jdbc.update("""
                INSERT INTO v5_budget_account (
                  budget_key, budget_version, limit_tokens, consumed_tokens, reserved_tokens, unknown_tokens,
                  blocked, currency, revision_reason, updated_at)
                VALUES (?,?,?,0,0,0,FALSE,'USD',?,?)
                """, budgetKey, version, limitTokens, reason, Timestamp.from(now));
    }

    @Transactional
    public void reviseLimit(String budgetKey, int newVersion, long newLimit, String reason, Instant now) {
        Account account = lock(budgetKey).orElseThrow(
                () -> new DomainException(ErrorCode.BUDGET_EXCEEDED, "没有预算账本"));
        if (newVersion <= account.budgetVersion()) {
            throw new DomainException(ErrorCode.VALIDATION, "新预算版本必须高于当前版本");
        }
        if (!allowedBudgetReason(reason)) {
            throw new DomainException(ErrorCode.VALIDATION, "调整预算需要 ADMIN_ 或 DEV_TEST 原因");
        }
        jdbc.update("""
                UPDATE v5_budget_account
                   SET budget_version = ?, limit_tokens = ?, revision_reason = ?, updated_at = ?
                 WHERE budget_key = ?
                """, newVersion, newLimit, reason, Timestamp.from(now), budgetKey);
    }

    @Transactional
    public void setBlocked(String budgetKey, boolean blocked, String reason, Instant now) {
        if (!allowedBudgetReason(reason)) {
            throw new DomainException(ErrorCode.VALIDATION, "调整预算需要 ADMIN_ 或 DEV_TEST 原因");
        }
        Account account = lock(budgetKey).orElseThrow(
                () -> new DomainException(ErrorCode.BUDGET_EXCEEDED, "没有预算账本"));
        jdbc.update("""
                UPDATE v5_budget_account
                   SET blocked = ?, revision_reason = ?, updated_at = ?
                 WHERE budget_key = ?
                """, blocked, reason, Timestamp.from(now), account.budgetKey());
    }

    public List<Account> listAccounts() {
        return jdbc.query(ACCOUNT_SELECT + " ORDER BY budget_key", accountMapper());
    }

    public Optional<Account> find(String budgetKey) {
        return lockless(budgetKey);
    }

    private static boolean allowedBudgetReason(String reason) {
        return reason != null && !reason.isBlank()
                && (reason.startsWith("DEV_TEST") || reason.startsWith("ADMIN_"));
    }

    @Transactional
    public Reservation reserve(Reserve request, Instant now) {
        Account account = lock(request.parentBudgetKey()).orElseThrow(
                () -> new DomainException(ErrorCode.BUDGET_EXCEEDED, "没有预算账本"));
        if (account.blocked()) {
            throw new DomainException(ErrorCode.BUDGET_EXCEEDED, "预算已停止后续调用");
        }
        ensureTask(request, now);
        Optional<Reservation> existing = latest(request.logicalTaskKey());
        if (existing.isPresent() && reuses(existing.get().state())) {
            return existing.get().asReused();
        }
        int attempt = existing.map(Reservation::attemptNo).orElse(0) + 1;
        long projected = account.consumedTokens() + account.reservedTokens() + account.unknownTokens()
                + request.reservedTokens();
        if (projected > account.limitTokens()) {
            throw new DomainException(ErrorCode.BUDGET_EXCEEDED, "预算已用尽");
        }
        String reservationId = request.reservationId();
        jdbc.update("""
                INSERT INTO v5_budget_reservation (
                  reservation_id, logical_task_key, parent_budget_key, budget_version, run_id, attempt_no,
                  state, reserved_tokens, cost_micros, currency, price_status, usage_evidence,
                  provider_id, model_version, prompt_version, route_key, overrun_tokens, recorded_at)
                VALUES (?,?,?,?,?,?, 'RESERVED', ?, NULL, 'USD', 'UNAVAILABLE', 'SYNTHETIC_USAGE',
                        ?,?,?,?,0,?)
                """,
                reservationId, request.logicalTaskKey(), request.parentBudgetKey(), account.budgetVersion(),
                request.runId(), attempt, request.reservedTokens(), request.providerId(), request.modelVersion(),
                request.promptVersion(), request.routeKey(), Timestamp.from(now));
        jdbc.update("""
                UPDATE v5_budget_account SET reserved_tokens = reserved_tokens + ?, updated_at = ? WHERE budget_key = ?
                """, request.reservedTokens(), Timestamp.from(now), request.parentBudgetKey());
        return load(reservationId).withReused(false);
    }

    @Transactional
    public void markDispatched(String reservationId, Instant now) {
        Reservation reservation = load(reservationId);
        if ("DISPATCHED".equals(reservation.state()) || "SETTLED".equals(reservation.state())
                || "UNKNOWN_CHARGE".equals(reservation.state())) {
            return;
        }
        if (!"RESERVED".equals(reservation.state())) {
            throw new DomainException(ErrorCode.BUDGET_EXCEEDED, "预留状态不能发送");
        }
        jdbc.update("UPDATE v5_budget_reservation SET state = 'DISPATCHED', recorded_at = ? WHERE reservation_id = ?",
                Timestamp.from(now), reservationId);
        jdbc.update("""
                INSERT INTO v5_model_invocation (
                  invocation_id, reservation_id, logical_task_key, attempt_no, provider_id, route_key, synthetic, recorded_at)
                VALUES (?,?,?,?,?,?,TRUE,?)
                ON CONFLICT (reservation_id, attempt_no) DO NOTHING
                """,
                "inv_" + reservationId, reservationId, reservation.logicalTaskKey(), reservation.attemptNo(),
                reservation.providerId(), reservation.routeKey(), Timestamp.from(now));
    }

    @Transactional
    public void settle(String reservationId, long inputTokens, long outputTokens, String resultCode, Instant now) {
        Reservation reservation = loadForUpdate(reservationId);
        if ("SETTLED".equals(reservation.state())) return;
        if (!"DISPATCHED".equals(reservation.state()) && !"RESERVED".equals(reservation.state())) return;
        Account account = lock(reservation.parentBudgetKey()).orElseThrow();
        long actual = Math.max(0, inputTokens) + Math.max(0, outputTokens);
        long overrun = Math.max(0, actual - reservation.reservedTokens());
        jdbc.update("""
                UPDATE v5_budget_account
                   SET reserved_tokens = reserved_tokens - ?,
                       consumed_tokens = consumed_tokens + ?,
                       blocked = blocked OR ?,
                       updated_at = ?
                 WHERE budget_key = ?
                """, reservation.reservedTokens(), actual, overrun > 0, Timestamp.from(now), account.budgetKey());
        jdbc.update("""
                UPDATE v5_logical_task_budget
                   SET consumed_tokens = consumed_tokens + ?
                 WHERE logical_task_key = ?
                """, actual, reservation.logicalTaskKey());
        jdbc.update("""
                UPDATE v5_budget_reservation
                   SET state = 'SETTLED', actual_input_tokens = ?, actual_output_tokens = ?,
                       price_status = 'UNAVAILABLE', cost_micros = NULL, usage_evidence = 'SYNTHETIC_USAGE',
                       overrun_tokens = ?, result_code = ?, recorded_at = ?
                 WHERE reservation_id = ?
                """, inputTokens, outputTokens, overrun, resultCode, Timestamp.from(now), reservationId);
        jdbc.update("""
                INSERT INTO v5_cost_ledger (
                  ledger_id, reservation_id, logical_task_key, cost_micros, currency, price_status, usage_evidence, recorded_at)
                VALUES (?,?,?,NULL,'USD','UNAVAILABLE','SYNTHETIC_USAGE',?)
                ON CONFLICT (reservation_id) DO NOTHING
                """, "cost_" + reservationId, reservationId, reservation.logicalTaskKey(), Timestamp.from(now));
    }

    @Transactional
    public void cancelBeforeSend(String reservationId, Instant now) {
        Reservation reservation = loadForUpdate(reservationId);
        if (!"RESERVED".equals(reservation.state())) return;
        jdbc.update("""
                UPDATE v5_budget_account
                   SET reserved_tokens = reserved_tokens - ?, updated_at = ?
                 WHERE budget_key = ?
                """, reservation.reservedTokens(), Timestamp.from(now), reservation.parentBudgetKey());
        jdbc.update("""
                UPDATE v5_budget_reservation
                   SET state = 'CANCELED_BEFORE_SEND', result_code = 'CANCELED_BEFORE_SEND', recorded_at = ?
                 WHERE reservation_id = ?
                """, Timestamp.from(now), reservationId);
    }

    @Transactional
    public void markUnknownCharge(String reservationId, Instant now) {
        Reservation reservation = loadForUpdate(reservationId);
        if ("UNKNOWN_CHARGE".equals(reservation.state()) || "SETTLED".equals(reservation.state())) return;
        if (!"DISPATCHED".equals(reservation.state()) && !"RESERVED".equals(reservation.state())) return;
        jdbc.update("""
                UPDATE v5_budget_account
                   SET reserved_tokens = GREATEST(reserved_tokens - ?, 0),
                       unknown_tokens = unknown_tokens + ?,
                       updated_at = ?
                 WHERE budget_key = ?
                """, reservation.reservedTokens(), reservation.reservedTokens(), Timestamp.from(now),
                reservation.parentBudgetKey());
        jdbc.update("""
                UPDATE v5_budget_reservation
                   SET state = 'UNKNOWN_CHARGE', price_status = 'UNKNOWN_CHARGE', cost_micros = NULL,
                       usage_evidence = 'UNKNOWN', result_code = 'TIMEOUT_UNKNOWN_CHARGE', recorded_at = ?
                 WHERE reservation_id = ?
                """, Timestamp.from(now), reservationId);
        jdbc.update("""
                INSERT INTO v5_cost_ledger (
                  ledger_id, reservation_id, logical_task_key, cost_micros, currency, price_status, usage_evidence, recorded_at)
                VALUES (?,?,?,NULL,'USD','UNKNOWN_CHARGE','UNKNOWN',?)
                ON CONFLICT (reservation_id) DO NOTHING
                """, "cost_" + reservationId, reservationId, reservation.logicalTaskKey(), Timestamp.from(now));
    }

    public Reservation get(String reservationId) {
        return load(reservationId);
    }

    private void ensureTask(Reserve request, Instant now) {
        jdbc.update("""
                INSERT INTO v5_logical_task_budget (
                  logical_task_key, parent_budget_key, task_type, subject_user_id, purpose, input_digest,
                  prompt_version, routing_policy_version, consumed_tokens, created_at)
                VALUES (?,?,?,?,?,?,?,?,0,?)
                ON CONFLICT (logical_task_key) DO NOTHING
                """,
                request.logicalTaskKey(), request.parentBudgetKey(), request.taskType(), request.subjectUserId(),
                request.purpose(), request.inputDigest(), request.promptVersion(), request.routingPolicyVersion(),
                Timestamp.from(now));
    }

    private Optional<Account> lock(String budgetKey) {
        List<Account> rows = jdbc.query(ACCOUNT_SELECT + " WHERE budget_key = ? FOR UPDATE",
                accountMapper(), budgetKey);
        return rows.stream().findFirst();
    }

    private Optional<Account> lockless(String budgetKey) {
        List<Account> rows = jdbc.query(ACCOUNT_SELECT + " WHERE budget_key = ?", accountMapper(), budgetKey);
        return rows.stream().findFirst();
    }

    private Reservation load(String reservationId) {
        List<Reservation> rows = jdbc.query(RES_SELECT + " WHERE reservation_id = ?", resMapper(), reservationId);
        return rows.stream().findFirst().orElseThrow(
                () -> new DomainException(ErrorCode.BUDGET_EXCEEDED, "找不到预算预留"));
    }

    private Reservation loadForUpdate(String reservationId) {
        List<Reservation> rows = jdbc.query(RES_SELECT + " WHERE reservation_id = ? FOR UPDATE",
                resMapper(), reservationId);
        return rows.stream().findFirst().orElseThrow(
                () -> new DomainException(ErrorCode.BUDGET_EXCEEDED, "找不到预算预留"));
    }

    private Optional<Reservation> latest(String logicalTaskKey) {
        List<Reservation> rows = jdbc.query(
                RES_SELECT + " WHERE logical_task_key = ? ORDER BY attempt_no DESC LIMIT 1",
                resMapper(), logicalTaskKey);
        return rows.stream().findFirst();
    }

    private static boolean reuses(String state) {
        return "RESERVED".equals(state) || "DISPATCHED".equals(state)
                || "SETTLED".equals(state) || "UNKNOWN_CHARGE".equals(state);
    }

    private static final String ACCOUNT_SELECT = """
            SELECT budget_key, budget_version, limit_tokens, consumed_tokens, reserved_tokens, unknown_tokens, blocked
              FROM v5_budget_account
            """;

    private static org.springframework.jdbc.core.RowMapper<Account> accountMapper() {
        return (rs, n) -> new Account(rs.getString(1), rs.getInt(2), rs.getLong(3), rs.getLong(4),
                rs.getLong(5), rs.getLong(6), rs.getBoolean(7));
    }

    private static final String RES_SELECT = """
            SELECT reservation_id, logical_task_key, parent_budget_key, budget_version, run_id, attempt_no, state,
                   reserved_tokens, actual_input_tokens, actual_output_tokens, cost_micros, price_status,
                   usage_evidence, provider_id, model_version, prompt_version, route_key, overrun_tokens, result_code
              FROM v5_budget_reservation
            """;

    private static org.springframework.jdbc.core.RowMapper<Reservation> resMapper() {
        return (rs, n) -> new Reservation(
                rs.getString("reservation_id"), rs.getString("logical_task_key").trim(),
                rs.getString("parent_budget_key"), rs.getInt("budget_version"), rs.getString("run_id"),
                rs.getInt("attempt_no"), rs.getString("state"), rs.getLong("reserved_tokens"),
                (Long) rs.getObject("actual_input_tokens"), (Long) rs.getObject("actual_output_tokens"),
                (Long) rs.getObject("cost_micros"), rs.getString("price_status"), rs.getString("usage_evidence"),
                rs.getString("provider_id"), rs.getString("model_version"), rs.getString("prompt_version"),
                rs.getString("route_key"), rs.getLong("overrun_tokens"), rs.getString("result_code"), false);
    }

    public record Reserve(
            String reservationId, String logicalTaskKey, String parentBudgetKey, String runId,
            long reservedTokens, String taskType, long subjectUserId, String purpose, String inputDigest,
            String promptVersion, String routingPolicyVersion, String providerId, String modelVersion,
            String routeKey) {}

    public record Account(String budgetKey, int budgetVersion, long limitTokens, long consumedTokens,
                          long reservedTokens, long unknownTokens, boolean blocked) {}

    public record Reservation(
            String reservationId, String logicalTaskKey, String parentBudgetKey, int budgetVersion, String runId,
            int attemptNo, String state, long reservedTokens, Long actualInputTokens, Long actualOutputTokens,
            Long costMicros, String priceStatus, String usageEvidence, String providerId, String modelVersion,
            String promptVersion, String routeKey, long overrunTokens, String resultCode, boolean reused) {
        Reservation asReused() {
            return new Reservation(reservationId, logicalTaskKey, parentBudgetKey, budgetVersion, runId, attemptNo,
                    state, reservedTokens, actualInputTokens, actualOutputTokens, costMicros, priceStatus,
                    usageEvidence, providerId, modelVersion, promptVersion, routeKey, overrunTokens, resultCode, true);
        }

        Reservation withReused(boolean value) {
            return new Reservation(reservationId, logicalTaskKey, parentBudgetKey, budgetVersion, runId, attemptNo,
                    state, reservedTokens, actualInputTokens, actualOutputTokens, costMicros, priceStatus,
                    usageEvidence, providerId, modelVersion, promptVersion, routeKey, overrunTokens, resultCode, value);
        }
    }
}
