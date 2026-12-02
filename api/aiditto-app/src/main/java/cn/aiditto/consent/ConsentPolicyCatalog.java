package cn.aiditto.consent;

import cn.aiditto.domain.consent.ConsentPurpose;
import cn.aiditto.domain.consent.ConsentReceiptDigest;
import cn.aiditto.domain.integration.ProductIntegrationGate;
import cn.aiditto.infra.json.Json;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.env.Environment;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;

import java.util.List;
import java.util.Optional;

/** Server-maintained purpose-consent policies. Client digests must match stored authority. */
@Component
public class ConsentPolicyCatalog {
    private final JdbcTemplate jdbc;
    private final Environment environment;
    private final String integrationEnvironment;

    public ConsentPolicyCatalog(
            JdbcTemplate jdbc,
            Environment environment,
            @Value("${aiditto.integration.environment:}") String integrationEnvironment) {
        this.jdbc = jdbc;
        this.environment = environment;
        this.integrationEnvironment = integrationEnvironment == null ? "" : integrationEnvironment;
    }

    /**
     * @param storedStatementDigest digest as stored in DB (authority for integrity)
     * @param computedStatementDigest SHA-256 of statementText (must match stored for grants)
     */
    public record Policy(
            ConsentPurpose purpose,
            String policyVersion,
            String statementText,
            String storedStatementDigest,
            String computedStatementDigest,
            List<String> allowedDataScopes,
            boolean markedDev,
            boolean active) {

        /** Digest clients should confirm — equals stored when integrity holds. */
        public String statementDigest() {
            return storedStatementDigest;
        }

        public boolean digestIntegrityOk() {
            return storedStatementDigest != null
                    && storedStatementDigest.equalsIgnoreCase(computedStatementDigest);
        }
    }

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

    /** IT-only override: {@code true}/{@code false} force production detection; {@code null} clears. */
    private volatile Boolean productionRuntimeOverride;

    public boolean productionRuntime() {
        if (productionRuntimeOverride != null) return productionRuntimeOverride;
        return ProductIntegrationGate.production(
                String.join(",", environment.getActiveProfiles()), integrationEnvironment);
    }

    /** IT hook — forces production-runtime policy isolation without starting a prod profile. */
    public void overrideProductionRuntimeForTest(Boolean forced) {
        this.productionRuntimeOverride = forced;
    }

    /** Rejects client digests that do not match stored statement authority. Fail-closed. */
    public Policy requireMatchingGrantPolicy(ConsentPurpose purpose, String policyVersion, String statementDigest) {
        Policy policy = find(purpose, policyVersion)
                .orElseThrow(() -> new cn.aiditto.domain.common.DomainException(
                        cn.aiditto.domain.common.ErrorCode.CONSENT_POLICY_MISMATCH,
                        "政策版本不存在: " + policyVersion));
        if (!policy.active()) {
            throw new cn.aiditto.domain.common.DomainException(
                    cn.aiditto.domain.common.ErrorCode.CONSENT_POLICY_MISMATCH, "政策版本已过期");
        }
        if (!policy.digestIntegrityOk()) {
            throw new cn.aiditto.domain.common.DomainException(
                    cn.aiditto.domain.common.ErrorCode.CONSENT_POLICY_MISMATCH, "政策存储摘要与正文不一致");
        }
        if (statementDigest == null || !policy.storedStatementDigest().equalsIgnoreCase(statementDigest)) {
            throw new cn.aiditto.domain.common.DomainException(
                    cn.aiditto.domain.common.ErrorCode.CONSENT_POLICY_MISMATCH, "声明摘要不匹配");
        }
        if (policy.markedDev() && productionRuntime()) {
            throw new cn.aiditto.domain.common.DomainException(
                    cn.aiditto.domain.common.ErrorCode.CONSENT_POLICY_MISMATCH,
                    "DEV/TEST 政策不得在生产环境授予");
        }
        return policy;
    }

    private static Policy map(String purpose, String version, String text, String digest,
                              Object scopes, boolean markedDev, boolean active) {
        List<String> list = scopes == null ? List.of() : Json.readStringList(scopes.toString());
        String computed = ConsentReceiptDigest.statementDigest(text == null ? "" : text);
        String stored = digest == null ? "" : digest.toLowerCase();
        return new Policy(ConsentPurpose.parse(purpose), version, text, stored, computed, list, markedDev, active);
    }
}
