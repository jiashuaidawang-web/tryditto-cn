package cn.aiditto.ditto;

import cn.aiditto.domain.knowledge.KnowledgeDigests;
import cn.aiditto.infra.json.Json;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.core.RowMapper;
import org.springframework.stereotype.Repository;

import java.sql.Timestamp;
import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

@Repository
public class DittoSessionStore {
    private final JdbcTemplate jdbc;

    public DittoSessionStore(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    public Optional<SessionRow> findSession(String sessionId) {
        List<SessionRow> rows = jdbc.query("""
                SELECT session_id, owner_user_id, purpose, state, session_version, created_at, updated_at,
                       stopped_at, expires_at, turn_count, max_turns, logical_budget_key, budget_version, current_target
                  FROM v5_ditto_session WHERE session_id = ?
                """, sessionMapper(), sessionId);
        return rows.stream().findFirst();
    }

    public Optional<SessionRow> latestSession(long userId, String purpose) {
        List<SessionRow> rows = jdbc.query("""
                SELECT session_id, owner_user_id, purpose, state, session_version, created_at, updated_at,
                       stopped_at, expires_at, turn_count, max_turns, logical_budget_key, budget_version, current_target
                  FROM v5_ditto_session
                 WHERE owner_user_id = ? AND purpose = ?
                 ORDER BY created_at DESC
                 LIMIT 1
                """, sessionMapper(), userId, purpose);
        return rows.stream().findFirst();
    }

    public void insertSession(SessionRow row) {
        jdbc.update("""
                INSERT INTO v5_ditto_session (
                  session_id, owner_user_id, purpose, state, session_version, created_at, updated_at,
                  stopped_at, expires_at, turn_count, max_turns, logical_budget_key, budget_version, current_target)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                row.sessionId(), row.ownerUserId(), row.purpose(), row.state(), row.sessionVersion(),
                ts(row.createdAt()), ts(row.updatedAt()), ts(row.stoppedAt()), ts(row.expiresAt()),
                row.turnCount(), row.maxTurns(), row.logicalBudgetKey(), row.budgetVersion(), row.currentTarget());
    }

    /** Optional snapshot taken when the session opened. Turns keep their own frozen config. */
    public void freezeSessionConfig(String sessionId, String executionConfigJson, String configDigest) {
        jdbc.update("""
                UPDATE v5_ditto_session
                   SET execution_config_json = CAST(? AS JSONB), config_digest = ?
                 WHERE session_id = ?
                """, executionConfigJson, configDigest, sessionId);
    }

    /** Frozen config captured at session open. Absent for pre-V36 rows. */
    public Optional<FrozenConfig> findSessionFrozenConfig(String sessionId) {
        return jdbc.query("""
                SELECT execution_config_json::text AS execution_config_json, config_digest
                  FROM v5_ditto_session WHERE session_id = ?
                """, rs -> {
            if (!rs.next()) return Optional.empty();
            String json = rs.getString("execution_config_json");
            String digest = trimDigest(rs.getString("config_digest"));
            if (json == null || json.isBlank() || digest == null || digest.isBlank()) {
                return Optional.empty();
            }
            return Optional.of(new FrozenConfig(json, digest));
        }, sessionId);
    }

    public void updateSession(String sessionId, String state, int version, Instant updatedAt, Instant stoppedAt,
                              int turnCount, String currentTarget) {
        jdbc.update("""
                UPDATE v5_ditto_session
                   SET state = ?, session_version = ?, updated_at = ?, stopped_at = ?, turn_count = ?, current_target = ?
                 WHERE session_id = ?
                """, state, version, ts(updatedAt), ts(stoppedAt), turnCount, currentTarget, sessionId);
    }

    public Optional<MessageRow> findMessage(long messageId) {
        List<MessageRow> rows = jdbc.query(MESSAGE_SELECT + " WHERE message_id = ?", messageMapper(), messageId);
        return rows.stream().findFirst();
    }

    public Optional<MessageRow> findByClientId(String sessionId, String clientMessageId) {
        List<MessageRow> rows = jdbc.query(
                MESSAGE_SELECT + " WHERE session_id = ? AND client_message_id = ?",
                messageMapper(), sessionId, clientMessageId);
        return rows.stream().findFirst();
    }

    public List<MessageRow> listMessages(String sessionId) {
        return jdbc.query(MESSAGE_SELECT + " WHERE session_id = ? ORDER BY sequence", messageMapper(), sessionId);
    }

    public int nextSequence(String sessionId) {
        Integer max = jdbc.queryForObject(
                "SELECT COALESCE(MAX(sequence), 0) FROM v5_ditto_message WHERE session_id = ?",
                Integer.class, sessionId);
        return (max == null ? 0 : max) + 1;
    }

    public void insertMessage(MessageRow row) {
        jdbc.update("""
                INSERT INTO v5_ditto_message (
                  message_id, session_id, owner_user_id, role, client_message_id, sequence, content,
                  content_digest, source_type, occurred_at, recorded_at, available_at, provenance,
                  quarantined, revoked_at, execution_mode)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,CAST(? AS JSONB),?,?,?)
                """,
                row.messageId(), row.sessionId(), row.ownerUserId(), row.role(), row.clientMessageId(),
                row.sequence(), row.content(), row.contentDigest(), row.sourceType(),
                ts(row.occurredAt()), ts(row.recordedAt()), ts(row.availableAt()), row.provenanceJson(),
                row.quarantined(), ts(row.revokedAt()), row.executionMode());
    }

    public void revokeMessage(long messageId, Instant at) {
        jdbc.update("UPDATE v5_ditto_message SET revoked_at = ? WHERE message_id = ? AND revoked_at IS NULL",
                ts(at), messageId);
    }

    public Optional<TurnRow> findTurn(long turnId) {
        List<TurnRow> rows = jdbc.query(TURN_SELECT + " WHERE turn_id = ?", turnMapper(), turnId);
        return rows.stream().findFirst();
    }

    public Optional<TurnRow> findTurnForUpdate(long turnId) {
        List<TurnRow> rows = jdbc.query(TURN_SELECT + " WHERE turn_id = ? FOR UPDATE", turnMapper(), turnId);
        return rows.stream().findFirst();
    }

    public Optional<TurnRow> findTurnByMessage(String sessionId, long userMessageId) {
        List<TurnRow> rows = jdbc.query(
                TURN_SELECT + " WHERE session_id = ? AND user_message_id = ?",
                turnMapper(), sessionId, userMessageId);
        return rows.stream().findFirst();
    }

    public Optional<TurnRow> findTurnByMessageForUpdate(String sessionId, long userMessageId) {
        List<TurnRow> rows = jdbc.query(
                TURN_SELECT + " WHERE session_id = ? AND user_message_id = ? FOR UPDATE",
                turnMapper(), sessionId, userMessageId);
        return rows.stream().findFirst();
    }

    public List<TurnRow> listTurns(String sessionId) {
        return jdbc.query(TURN_SELECT + " WHERE session_id = ? ORDER BY started_at", turnMapper(), sessionId);
    }

    public void insertTurn(TurnRow row) {
        jdbc.update("""
                INSERT INTO v5_ditto_turn (
                  turn_id, session_id, owner_user_id, user_message_id, session_version, logical_task_key,
                  run_id, execution_mode, context_digest, context_json, prompt_version, model_version,
                  state, started_at, completed_at, failure_code, reply_message_id, proposal_ids,
                  audit_code, reservation_id, tool_calls, execution_config_json, config_digest)
                VALUES (?,?,?,?,?,?,?,?,?,CAST(? AS JSONB),?,?,?,?,?,?,?,CAST(? AS JSONB),?,?,CAST(? AS JSONB),CAST(? AS JSONB),?)
                """,
                row.turnId(), row.sessionId(), row.ownerUserId(), row.userMessageId(), row.sessionVersion(),
                row.logicalTaskKey(), row.runId(), row.executionMode(), row.contextDigest(), row.contextJson(),
                row.promptVersion(), row.modelVersion(), row.state(), ts(row.startedAt()), ts(row.completedAt()),
                row.failureCode(), row.replyMessageId(), row.proposalIdsJson(), row.auditCode(),
                row.reservationId(), row.toolCallsJson(), row.executionConfigJson(), row.configDigest());
    }

    public boolean bindReservationIfClaimed(long turnId, String runId, String reservationId) {
        int updated = jdbc.update("""
                UPDATE v5_ditto_turn
                   SET reservation_id = ?
                 WHERE turn_id = ? AND state = 'RUNNING' AND run_id = ?
                """, reservationId, turnId, runId);
        return updated == 1;
    }

    public int countRunningTurns(String sessionId) {
        Integer n = jdbc.queryForObject(
                "SELECT COUNT(*) FROM v5_ditto_turn WHERE session_id = ? AND state = 'RUNNING'",
                Integer.class, sessionId);
        return n == null ? 0 : n;
    }

    /**
     * Reclaim a failed turn for one executor. Concurrent reclaimers see 0 rows and must not execute.
     * execution_config_json and config_digest stay on the row so the retry uses the frozen config.
     */
    public boolean reclaimFailedTurn(long turnId, int sessionVersion, String runId, String logicalTaskKey,
                                     String contextDigest, String contextJson, Instant startedAt) {
        int updated = jdbc.update("""
                UPDATE v5_ditto_turn
                   SET state = 'RUNNING', session_version = ?, run_id = ?, logical_task_key = ?,
                       context_digest = ?, context_json = CAST(? AS JSONB), started_at = ?,
                       completed_at = NULL, failure_code = NULL, reply_message_id = NULL,
                       proposal_ids = CAST('[]' AS JSONB), audit_code = NULL, reservation_id = NULL,
                       tool_calls = CAST('[]' AS JSONB)
                 WHERE turn_id = ? AND state = 'FAILED_RECOVERABLE'
                """,
                sessionVersion, runId, logicalTaskKey, contextDigest, contextJson, ts(startedAt), turnId);
        return updated == 1;
    }

    /**
     * Finish a turn only for the claimed run. Prevents double commit across instances.
     */
    public boolean finishTurnIfClaimed(TurnRow row, String expectedRunId) {
        int updated = jdbc.update("""
                UPDATE v5_ditto_turn
                   SET state = ?, completed_at = ?, failure_code = ?, reply_message_id = ?,
                       proposal_ids = CAST(? AS JSONB), audit_code = ?, reservation_id = ?,
                       execution_mode = ?, context_digest = ?, context_json = CAST(? AS JSONB),
                       model_version = ?, tool_calls = CAST(? AS JSONB), logical_task_key = ?
                 WHERE turn_id = ? AND state = 'RUNNING' AND run_id = ?
                """,
                row.state(), ts(row.completedAt()), row.failureCode(), row.replyMessageId(),
                row.proposalIdsJson(), row.auditCode(), row.reservationId(), row.executionMode(),
                row.contextDigest(), row.contextJson(), row.modelVersion(), row.toolCallsJson(),
                row.logicalTaskKey(), row.turnId(), expectedRunId);
        return updated == 1;
    }

    public void updateTurn(TurnRow row) {
        jdbc.update("""
                UPDATE v5_ditto_turn
                   SET state = ?, completed_at = ?, failure_code = ?, reply_message_id = ?,
                       proposal_ids = CAST(? AS JSONB), audit_code = ?, reservation_id = ?,
                       execution_mode = ?, context_digest = ?, context_json = CAST(? AS JSONB),
                       model_version = ?, tool_calls = CAST(? AS JSONB)
                 WHERE turn_id = ?
                """,
                row.state(), ts(row.completedAt()), row.failureCode(), row.replyMessageId(),
                row.proposalIdsJson(), row.auditCode(), row.reservationId(), row.executionMode(),
                row.contextDigest(), row.contextJson(), row.modelVersion(), row.toolCallsJson(), row.turnId());
    }

    public Optional<IdemRow> findIdempotency(long userId, String operation, String key) {
        List<IdemRow> rows = jdbc.query("""
                SELECT user_id, operation, idempotency_key, request_digest, response_json
                  FROM v5_ditto_idempotency
                 WHERE user_id = ? AND operation = ? AND idempotency_key = ?
                """, (rs, n) -> new IdemRow(rs.getLong(1), rs.getString(2), rs.getString(3),
                rs.getString(4).trim(), rs.getString(5)), userId, operation, key);
        return rows.stream().findFirst();
    }

    public void saveIdempotency(long userId, String operation, String key, String digest, String response, Instant at) {
        jdbc.update("""
                INSERT INTO v5_ditto_idempotency (user_id, operation, idempotency_key, request_digest, response_json, recorded_at)
                VALUES (?,?,?,?,CAST(? AS JSONB),?)
                """, userId, operation, key, digest, response, ts(at));
    }

    public boolean skipped(long userId, String questionId) {
        Integer n = jdbc.queryForObject(
                "SELECT COUNT(*) FROM v5_ditto_skip WHERE user_id = ? AND question_id = ?",
                Integer.class, userId, questionId);
        return n != null && n > 0;
    }

    public void skip(long userId, String questionId, String reason, Instant at) {
        jdbc.update("""
                INSERT INTO v5_ditto_skip (user_id, question_id, reason, created_at)
                VALUES (?,?,?,?)
                ON CONFLICT (user_id, question_id) DO NOTHING
                """, userId, questionId, reason, ts(at));
    }

    public void auditTool(long auditId, long turnId, long userId, String name, String outcome, String reason, Instant at) {
        jdbc.update("""
                INSERT INTO v5_ditto_tool_audit (audit_id, turn_id, owner_user_id, tool_name, outcome, reason_code, recorded_at)
                VALUES (?,?,?,?,?,?,?)
                """, auditId, turnId, userId, name, outcome, reason, ts(at));
    }

    public static String contentDigest(String text) {
        return KnowledgeDigests.sha256Hex(text == null ? "" : text);
    }

    public static String provenance(String origin, String executionMode) {
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("origin", origin);
        if (executionMode != null) body.put("executionMode", executionMode);
        return Json.write(body);
    }

    private static Timestamp ts(Instant instant) {
        return instant == null ? null : Timestamp.from(instant);
    }

    private static Instant instant(Timestamp timestamp) {
        return timestamp == null ? null : timestamp.toInstant();
    }

    private static RowMapper<SessionRow> sessionMapper() {
        return (rs, n) -> new SessionRow(
                rs.getString("session_id"), rs.getLong("owner_user_id"), rs.getString("purpose"),
                rs.getString("state"), rs.getInt("session_version"),
                instant(rs.getTimestamp("created_at")), instant(rs.getTimestamp("updated_at")),
                instant(rs.getTimestamp("stopped_at")), instant(rs.getTimestamp("expires_at")),
                rs.getInt("turn_count"), rs.getInt("max_turns"), rs.getString("logical_budget_key"),
                rs.getInt("budget_version"), rs.getString("current_target"));
    }

    private static final String MESSAGE_SELECT = """
            SELECT message_id, session_id, owner_user_id, role, client_message_id, sequence, content,
                   content_digest, source_type, occurred_at, recorded_at, available_at, provenance,
                   quarantined, revoked_at, execution_mode
              FROM v5_ditto_message
            """;

    private static RowMapper<MessageRow> messageMapper() {
        return (rs, n) -> new MessageRow(
                rs.getLong("message_id"), rs.getString("session_id"), rs.getLong("owner_user_id"),
                rs.getString("role"), rs.getString("client_message_id"), rs.getInt("sequence"),
                rs.getString("content"), rs.getString("content_digest").trim(), rs.getString("source_type"),
                instant(rs.getTimestamp("occurred_at")), instant(rs.getTimestamp("recorded_at")),
                instant(rs.getTimestamp("available_at")), rs.getString("provenance"),
                rs.getBoolean("quarantined"), instant(rs.getTimestamp("revoked_at")),
                rs.getString("execution_mode"));
    }

    private static final String TURN_SELECT = """
            SELECT turn_id, session_id, owner_user_id, user_message_id, session_version, logical_task_key,
                   run_id, execution_mode, context_digest, context_json, prompt_version, model_version,
                   state, started_at, completed_at, failure_code, reply_message_id, proposal_ids,
                   audit_code, reservation_id, tool_calls, execution_config_json, config_digest
              FROM v5_ditto_turn
            """;

    private static RowMapper<TurnRow> turnMapper() {
        return (rs, n) -> new TurnRow(
                rs.getLong("turn_id"), rs.getString("session_id"), rs.getLong("owner_user_id"),
                rs.getLong("user_message_id"), rs.getInt("session_version"),
                rs.getString("logical_task_key").trim(), rs.getString("run_id"), rs.getString("execution_mode"),
                rs.getString("context_digest").trim(), rs.getString("context_json"), rs.getString("prompt_version"),
                rs.getString("model_version"), rs.getString("state"),
                instant(rs.getTimestamp("started_at")), instant(rs.getTimestamp("completed_at")),
                rs.getString("failure_code"),
                rs.getObject("reply_message_id") == null ? null : rs.getLong("reply_message_id"),
                rs.getString("proposal_ids"), rs.getString("audit_code"), rs.getString("reservation_id"),
                rs.getString("tool_calls"), rs.getString("execution_config_json"), trimDigest(rs.getString("config_digest")));
    }

    private static String trimDigest(String digest) {
        return digest == null ? null : digest.trim();
    }

    public record SessionRow(
            String sessionId, long ownerUserId, String purpose, String state, int sessionVersion,
            Instant createdAt, Instant updatedAt, Instant stoppedAt, Instant expiresAt,
            int turnCount, int maxTurns, String logicalBudgetKey, int budgetVersion, String currentTarget) {}

    public record FrozenConfig(String executionConfigJson, String configDigest) {}

    public record MessageRow(
            long messageId, String sessionId, long ownerUserId, String role, String clientMessageId,
            int sequence, String content, String contentDigest, String sourceType,
            Instant occurredAt, Instant recordedAt, Instant availableAt, String provenanceJson,
            boolean quarantined, Instant revokedAt, String executionMode) {}

    public record TurnRow(
            long turnId, String sessionId, long ownerUserId, long userMessageId, int sessionVersion,
            String logicalTaskKey, String runId, String executionMode, String contextDigest, String contextJson,
            String promptVersion, String modelVersion, String state, Instant startedAt, Instant completedAt,
            String failureCode, Long replyMessageId, String proposalIdsJson, String auditCode,
            String reservationId, String toolCallsJson, String executionConfigJson, String configDigest) {}

    public record IdemRow(long userId, String operation, String key, String requestDigest, String responseJson) {}
}
