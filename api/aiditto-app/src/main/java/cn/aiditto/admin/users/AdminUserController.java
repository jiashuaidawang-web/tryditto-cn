package cn.aiditto.admin.users;

import cn.aiditto.admin.rbac.AdminAccess;
import cn.aiditto.domain.common.DomainException;
import cn.aiditto.domain.common.ErrorCode;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestMethod;
import org.springframework.web.bind.annotation.RestController;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/v5/admin/users")
public class AdminUserController {
    private final JdbcTemplate jdbc;

    public AdminUserController(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    @GetMapping
    List<Map<String, Object>> list() {
        AdminAccess.require("users.read");
        return jdbc.query("""
                SELECT id, status, role, created_at FROM \"user\" ORDER BY id DESC LIMIT 100
                """, (rs, n) -> {
            Map<String, Object> row = new LinkedHashMap<>();
            long id = rs.getLong("id");
            row.put("userId", id);
            row.put("maskedId", "u_" + Long.toUnsignedString(id, 16));
            row.put("status", rs.getString("status"));
            row.put("role", rs.getString("role"));
            row.put("createdAt", rs.getTimestamp("created_at"));
            row.put("consentStatus", "SEE_DETAIL");
            return row;
        });
    }

    @GetMapping("/{userId}")
    Map<String, Object> detail(@PathVariable long userId) {
        AdminAccess.require("users.read");
        List<Map<String, Object>> rows = jdbc.queryForList(
                "SELECT id, status, role, created_at FROM \"user\" WHERE id = ?", userId);
        if (rows.isEmpty()) throw new DomainException(ErrorCode.NOT_FOUND, "找不到用户");
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("userId", userId);
        body.put("maskedId", "u_" + Long.toUnsignedString(userId, 16));
        body.put("status", rows.get(0).get("status"));
        body.put("role", rows.get(0).get("role"));
        body.put("createdAt", rows.get(0).get("created_at"));
        body.put("fullMessages", "OMITTED");
        body.put("proxyActions", "HARD_BAN");
        return body;
    }

    @RequestMapping(value = {
            "/{userId}/consents/grant",
            "/{userId}/consents/revoke",
            "/{userId}/knowledge/confirm",
            "/{userId}/snapshots/consume"
    }, method = {RequestMethod.POST, RequestMethod.PUT, RequestMethod.PATCH})
    Map<String, Object> hardBan() {
        AdminAccess.hardBan("禁止代用户授权/确认/消费快照");
        return Map.of();
    }
}
