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
    static final String CONSENT_STATUS_NOTE =
            "Stored M1 purpose-consent status only. Not a current consumption grant.";

    private final JdbcTemplate jdbc;

    public AdminUserController(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    @GetMapping
    List<Map<String, Object>> list() {
        AdminAccess.require("users.read");
        String sql = """
                SELECT id, status, role, created_at FROM \"user\" WHERE 1=1
                """ + AdminAccess.subjectFilterSql("id") + " ORDER BY id DESC LIMIT 100";
        return jdbc.query(sql, (rs, n) -> {
            Map<String, Object> row = new LinkedHashMap<>();
            long id = rs.getLong("id");
            row.put("userId", id);
            row.put("maskedId", maskedId(id));
            row.put("maskedIdIsAnonymization", false);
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
        AdminAccess.assertCanReadUser(userId);
        List<Map<String, Object>> rows = jdbc.queryForList(
                "SELECT id, status, role, created_at FROM \"user\" WHERE id = ?", userId);
        if (rows.isEmpty()) throw new DomainException(ErrorCode.NOT_FOUND, "找不到用户");
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("userId", userId);
        body.put("maskedId", maskedId(userId));
        body.put("maskedIdIsAnonymization", false);
        body.put("status", rows.get(0).get("status"));
        body.put("role", rows.get(0).get("role"));
        body.put("createdAt", rows.get(0).get("created_at"));
        body.put("purposeConsentStatus", purposeConsentStatus(userId));
        body.put("purposeConsentStatusNote", CONSENT_STATUS_NOTE);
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

    /** Reversible encoding of the numeric id. This is not anonymization. */
    private static String maskedId(long userId) {
        return "u_" + Long.toUnsignedString(userId, 16);
    }

    /** Status projection only. Does not call consumption authorization. */
    private Map<String, String> purposeConsentStatus(long userId) {
        Map<String, String> status = new LinkedHashMap<>();
        status.put("PERSONAL_LEARNING", "UNKNOWN");
        status.put("GLOBAL_MODEL_TRAINING", "UNKNOWN");
        status.put("MODEL_PROCESSING", "UNKNOWN");
        List<Map<String, Object>> rows = jdbc.queryForList(
                "SELECT purpose, status FROM v5_purpose_consent WHERE user_id = ?", userId);
        for (Map<String, Object> row : rows) {
            String purpose = String.valueOf(row.get("purpose"));
            if (status.containsKey(purpose)) status.put(purpose, String.valueOf(row.get("status")));
        }
        return status;
    }
}
