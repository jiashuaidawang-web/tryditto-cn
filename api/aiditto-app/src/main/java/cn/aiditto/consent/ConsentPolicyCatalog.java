package cn.aiditto.consent;

import cn.aiditto.domain.consent.ConsentPurpose;
import cn.aiditto.domain.consent.ConsentReceiptDigest;
import cn.aiditto.infra.json.Json;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;

import java.sql.Timestamp;
import java.time.Instant;
import java.util.List;
import java.util.Optional;

/** Server-maintained purpose-consent policies. Client digests must match these rows. */
@Component
public class ConsentPolicyCatalog {
    private final JdbcTemplate jdbc;

    public ConsentPolicyCatalog(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    public record Policy(
            ConsentPurpose purpose,
            String policyVersion,
            String statementText,
            String statementDigest,
            List<String> allowedDataScopes,
            boolean markedDev,
            boolean active) {}

    public Optional<Policy> active(ConsentPurpose purpose) {
        List<Policy> rows = jdbc.query("""
                SELECT purpose, policy_version, statement_text, statement_digest, allowed_scopes, marked_dev, active
                FROM v5_consent_policy
                WHERE purpose = ? AND active = TRUE
                ORDER BY recorded_at DESC
                LIMIT 1
                """, (rs, n) -> map(rs.getString("purpose"), rs.getString("policy_version"),
                rs.getString("statement_text"), rs.getString("statement_digest"),
                rs.getObject("allowed_scopes"), rs.getBoolean("marked_dev"), rs.getBoolean("active")),
                purpose.name());
        return rows.stream().findFirst();
    }

    public Optional<Policy> find(ConsentPurpose purpose, String policyVersion) {
        List<Policy> rows = jdbc.query("""
                SELECT purpose, policy_version, statement_text, statement_digest, allowed_scopes, marked_dev, active
                FROM v5_consent_policy
                WHERE purpose = ? AND policy_version = ?
                """, (rs, n) -> map(rs.getString("purpose"), rs.getString("policy_version"),
                rs.getString("statement_text"), rs.getString("statement_digest"),
                rs.getObject("allowed_scopes"), rs.getBoolean("marked_dev"), rs.getBoolean("active")),
                purpose.name(), policyVersion);
        return rows.stream().findFirst();
    }

    public List<Policy> listActive() {
        return jdbc.query("""
                SELECT purpose, policy_version, statement_text, statement_digest, allowed_scopes, marked_dev, active
                FROM v5_consent_policy
                WHERE active = TRUE
                ORDER BY purpose
                """, (rs, n) -> map(rs.getString("purpose"), rs.getString("policy_version"),
                rs.getString("statement_text"), rs.getString("statement_digest"),
                rs.getObject("allowed_scopes"), rs.getBoolean("marked_dev"), rs.getBoolean("active")));
    }

    /** Rejects client digests that do not match the stored statement text. */
    public Policy requireMatchingGrantPolicy(ConsentPurpose purpose, String policyVersion, String statementDigest) {
        Policy policy = find(purpose, policyVersion)
                .orElseThrow(() -> new cn.aiditto.domain.common.DomainException(
                        cn.aiditto.domain.common.ErrorCode.CONSENT_POLICY_MISMATCH,
                        "政策版本不存在: " + policyVersion));
        if (!policy.active()) {
            throw new cn.aiditto.domain.common.DomainException(
                    cn.aiditto.domain.common.ErrorCode.CONSENT_POLICY_MISMATCH, "政策版本已过期");
        }
        String expected = ConsentReceiptDigest.statementDigest(policy.statementText());
        if (!expected.equals(policy.statementDigest()) || !expected.equalsIgnoreCase(statementDigest)) {
            throw new cn.aiditto.domain.common.DomainException(
                    cn.aiditto.domain.common.ErrorCode.CONSENT_POLICY_MISMATCH, "声明摘要不匹配");
        }
        return policy;
    }

    private static Policy map(String purpose, String version, String text, String digest,
                              Object scopes, boolean markedDev, boolean active) {
        List<String> list = scopes == null ? List.of() : Json.readStringList(scopes.toString());
        String recomputed = ConsentReceiptDigest.statementDigest(text);
        return new Policy(ConsentPurpose.parse(purpose), version, text, recomputed, list, markedDev, active);
    }

    static Timestamp ts(Instant instant) {
        return instant == null ? null : Timestamp.from(instant);
    }
}
