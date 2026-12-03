package cn.aiditto.admin.task;

import cn.aiditto.admin.rbac.AdminAccess;
import cn.aiditto.domain.common.DomainException;
import cn.aiditto.domain.common.ErrorCode;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestMethod;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/v5/admin/tasks")
public class AdminTaskController {
    private final JdbcTemplate jdbc;

    public AdminTaskController(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    @GetMapping("/ditto/sessions")
    List<Map<String, Object>> sessions() {
        AdminAccess.require("tasks.ditto.read");
        return jdbc.queryForList("""
                SELECT session_id, owner_user_id AS user_id, purpose, state, turn_count, max_turns,
                       logical_budget_key AS budget_key, created_at, updated_at, stopped_at, expires_at
                  FROM v5_ditto_session WHERE 1=1
                """ + AdminAccess.subjectFilterSql("owner_user_id") + " ORDER BY created_at DESC LIMIT 100");
    }

    @GetMapping("/ditto/sessions/{sessionId}")
    Map<String, Object> session(@PathVariable String sessionId) {
        AdminAccess.require("tasks.ditto.read");
        List<Map<String, Object>> rows = jdbc.queryForList("""
                SELECT session_id, owner_user_id AS user_id, purpose, state, turn_count, max_turns,
                       logical_budget_key AS budget_key, created_at, updated_at, stopped_at, expires_at,
                       current_target
                  FROM v5_ditto_session WHERE session_id = ?
                """, sessionId);
        if (rows.isEmpty()) throw new DomainException(ErrorCode.NOT_FOUND, "找不到会话");
        AdminAccess.requireGlobalOrSubject(asLong(rows.get(0).get("user_id")));
        Map<String, Object> body = new LinkedHashMap<>(rows.get(0));
        body.put("messageBodiesOmitted", true);
        body.put("commands", Map.of(
                "retry", "NOT_IMPLEMENTED",
                "restore", "HARD_BAN",
                "markSuccess", "HARD_BAN",
                "reason", "ADMIN-01 read-only task surface"));
        return body;
    }

    @GetMapping("/ditto/sessions/{sessionId}/turns")
    List<Map<String, Object>> turns(@PathVariable String sessionId) {
        AdminAccess.require("tasks.ditto.read");
        requireVisibleSession(sessionId);
        return jdbc.queryForList("""
                SELECT turn_id, session_id, state, execution_mode, failure_code, started_at, completed_at,
                       logical_task_key, run_id, model_version
                  FROM v5_ditto_turn WHERE session_id = ?
                """ + AdminAccess.subjectFilterSql("owner_user_id") + " ORDER BY started_at", sessionId);
    }

    @GetMapping("/ditto/tool-audit")
    List<Map<String, Object>> toolAudit() {
        AdminAccess.require("tasks.ditto.read");
        return jdbc.queryForList("""
                SELECT audit_id, turn_id, owner_user_id, tool_name, outcome, reason_code, recorded_at
                  FROM v5_ditto_tool_audit WHERE 1=1
                """ + AdminAccess.subjectFilterSql("owner_user_id") + " ORDER BY recorded_at DESC LIMIT 100");
    }

    @RequestMapping(value = "/workflows/**", method = {
            RequestMethod.GET, RequestMethod.POST, RequestMethod.PUT, RequestMethod.PATCH, RequestMethod.DELETE
    })
    @ResponseStatus(HttpStatus.NOT_IMPLEMENTED)
    Map<String, Object> workflows() {
        throw new DomainException(ErrorCode.NOT_IMPLEMENTED, "工作流任务中心尚未实现");
    }

    @RequestMapping(value = {
            "/ditto/sessions/{sessionId}/restore",
            "/ditto/sessions/{sessionId}/retry",
            "/ditto/turns/{turnId}/mark-success",
            "/ditto/turns/{turnId}/claim",
            "/ditto/budget/reset"
    }, method = {RequestMethod.POST, RequestMethod.PUT, RequestMethod.PATCH})
    Map<String, Object> hardBanMutations() {
        AdminAccess.hardBan("禁止恢复/重试/双声明/标记成功/重置预算");
        return Map.of();
    }

    private void requireVisibleSession(String sessionId) {
        List<Long> owners = jdbc.query(
                "SELECT owner_user_id FROM v5_ditto_session WHERE session_id = ?",
                (rs, n) -> rs.getLong(1), sessionId);
        if (owners.isEmpty()) throw new DomainException(ErrorCode.NOT_FOUND, "找不到会话");
        AdminAccess.requireGlobalOrSubject(owners.get(0));
    }

    private static long asLong(Object value) {
        if (value instanceof Number number) return number.longValue();
        throw new DomainException(ErrorCode.INTERNAL, "用户标识无效");
    }
}
