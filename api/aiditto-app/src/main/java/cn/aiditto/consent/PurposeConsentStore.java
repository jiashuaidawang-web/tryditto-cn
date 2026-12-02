package cn.aiditto.consent;

import cn.aiditto.domain.consent.ConsentPurpose;
import cn.aiditto.domain.consent.ConsentReceipt;
import cn.aiditto.domain.consent.ConsentStatus;
import cn.aiditto.domain.consent.PurposeConsent;
import cn.aiditto.infra.json.Json;
import cn.aiditto.infra.web.Times;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;

import java.sql.Timestamp;
import java.time.Instant;
import java.util.List;
import java.util.Optional;

@Component
public class PurposeConsentStore {
    private final JdbcTemplate jdbc;

    public PurposeConsentStore(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    public PurposeConsent current(long userId, ConsentPurpose purpose) {
        List<PurposeConsent> rows = jdbc.query("""
                SELECT user_id, purpose, status, consent_version, policy_version, statement_digest,
                       allowed_scopes, current_receipt_id, receipt_digest, granted_at, effective_at,
                       revoked_at, expires_at, updated_at
                FROM v5_purpose_consent
                WHERE user_id = ? AND purpose = ?
                """, (rs, n) -> new PurposeConsent(
                rs.getLong("user_id"),
                ConsentPurpose.parse(rs.getString("purpose")),
                ConsentStatus.valueOf(rs.getString("status")),
                rs.getInt("consent_version"),
                rs.getString("policy_version"),
                rs.getString("statement_digest"),
                scopes(rs.getObject("allowed_scopes")),
                rs.getString("current_receipt_id"),
                rs.getString("receipt_digest"),
                instant(rs.getTimestamp("granted_at")),
                instant(rs.getTimestamp("effective_at")),
                instant(rs.getTimestamp("revoked_at")),
                instant(rs.getTimestamp("expires_at")),
                instant(rs.getTimestamp("updated_at"))), userId, purpose.name());
        return rows.isEmpty() ? PurposeConsent.unknown(userId, purpose) : rows.get(0);
    }

    public List<PurposeConsent> listWritable(long userId) {
        return List.of(
                current(userId, ConsentPurpose.PERSONAL_LEARNING),
                current(userId, ConsentPurpose.GLOBAL_MODEL_TRAINING),
                current(userId, ConsentPurpose.MODEL_PROCESSING));
    }

    public void saveCurrent(PurposeConsent consent) {
        jdbc.update("""
                INSERT INTO v5_purpose_consent
                    (user_id, purpose, status, consent_version, policy_version, statement_digest,
                     allowed_scopes, current_receipt_id, receipt_digest, granted_at, effective_at,
                     revoked_at, expires_at, updated_at)
                VALUES (?,?,?,?,?,?,CAST(? AS JSONB),?,?,?,?,?,?,?,?)
                ON CONFLICT (user_id, purpose) DO UPDATE SET
                    status = EXCLUDED.status,
                    consent_version = EXCLUDED.consent_version,
                    policy_version = EXCLUDED.policy_version,
                    statement_digest = EXCLUDED.statement_digest,
                    allowed_scopes = EXCLUDED.allowed_scopes,
                    current_receipt_id = EXCLUDED.current_receipt_id,
                    receipt_digest = EXCLUDED.receipt_digest,
                    granted_at = EXCLUDED.granted_at,
                    effective_at = EXCLUDED.effective_at,
                    revoked_at = EXCLUDED.revoked_at,
                    expires_at = EXCLUDED.expires_at,
                    updated_at = EXCLUDED.updated_at
                """, consent.userId(), consent.purpose().name(), consent.status().name(),
                consent.consentVersion(), consent.policyVersion(), consent.statementDigest(),
                Json.write(consent.allowedDataScopes()), consent.currentReceiptId(),
                consent.receiptDigest(), ts(consent.grantedAt()), ts(consent.effectiveAt()),
                ts(consent.revokedAt()), ts(consent.expiresAt()), ts(consent.updatedAt()));
    }

    public void insertReceipt(ConsentReceipt receipt) {
        jdbc.update("""
                INSERT INTO v5_consent_receipt
                    (receipt_id, user_id, purpose, status, consent_version, policy_version,
                     statement_digest, allowed_scopes, "source", issued_at, effective_at, expires_at,
                     revoked_at, recorded_at, receipt_digest, idempotency_key)
                VALUES (?,?,?,?,?,?,?,CAST(? AS JSONB),?,?,?,?,?,?,?,?)
                """, receipt.receiptId(), receipt.userId(), receipt.purpose().name(),
                receipt.status().name(), receipt.consentVersion(), receipt.policyVersion(),
                receipt.statementDigest(), Json.write(receipt.allowedDataScopes()),
                receipt.source(), ts(receipt.issuedAt()), ts(receipt.effectiveAt()),
                ts(receipt.expiresAt()), ts(receipt.revokedAt()), ts(receipt.recordedAt()),
                receipt.receiptDigest(), receipt.idempotencyKey());
    }

    public Optional<ConsentReceipt> findReceipt(String receiptId) {
        List<ConsentReceipt> rows = jdbc.query("""
                SELECT receipt_id, user_id, purpose, status, consent_version, policy_version,
                       statement_digest, allowed_scopes, "source", issued_at, effective_at, expires_at,
                       revoked_at, recorded_at, receipt_digest, idempotency_key
                FROM v5_consent_receipt WHERE receipt_id = ?
                """, (rs, n) -> mapReceipt(rs), receiptId);
        return rows.stream().findFirst();
    }

    public List<ConsentReceipt> history(long userId, ConsentPurpose purpose) {
        return jdbc.query("""
                SELECT receipt_id, user_id, purpose, status, consent_version, policy_version,
                       statement_digest, allowed_scopes, "source", issued_at, effective_at, expires_at,
                       revoked_at, recorded_at, receipt_digest, idempotency_key
                FROM v5_consent_receipt
                WHERE user_id = ? AND purpose = ?
                ORDER BY consent_version ASC, recorded_at ASC
                """, (rs, n) -> mapReceipt(rs), userId, purpose.name());
    }

    public Optional<IdempotencyRow> findIdempotency(long userId, ConsentPurpose purpose, String key) {
        List<IdempotencyRow> rows = jdbc.query("""
                SELECT user_id, purpose, idempotency_key, request_digest, receipt_id
                FROM v5_consent_idempotency
                WHERE user_id = ? AND purpose = ? AND idempotency_key = ?
                """, (rs, n) -> new IdempotencyRow(
                rs.getLong("user_id"),
                ConsentPurpose.parse(rs.getString("purpose")),
                rs.getString("idempotency_key"),
                rs.getString("request_digest"),
                rs.getString("receipt_id")), userId, purpose.name(), key);
        return rows.stream().findFirst();
    }

    public void saveIdempotency(long userId, ConsentPurpose purpose, String key,
                                String requestDigest, String receiptId, Instant now) {
        jdbc.update("""
                INSERT INTO v5_consent_idempotency
                    (user_id, purpose, idempotency_key, request_digest, receipt_id, recorded_at)
                VALUES (?,?,?,?,?,?)
                """, userId, purpose.name(), key, requestDigest, receiptId, ts(now));
    }

    public record IdempotencyRow(
            long userId, ConsentPurpose purpose, String key, String requestDigest, String receiptId) {}

    private static ConsentReceipt mapReceipt(java.sql.ResultSet rs) throws java.sql.SQLException {
        return new ConsentReceipt(
                rs.getString("receipt_id"),
                rs.getLong("user_id"),
                ConsentPurpose.parse(rs.getString("purpose")),
                ConsentStatus.valueOf(rs.getString("status")),
                rs.getInt("consent_version"),
                rs.getString("policy_version"),
                rs.getString("statement_digest"),
                scopes(rs.getObject("allowed_scopes")),
                rs.getString("source"),
                instant(rs.getTimestamp("issued_at")),
                instant(rs.getTimestamp("effective_at")),
                instant(rs.getTimestamp("expires_at")),
                instant(rs.getTimestamp("revoked_at")),
                instant(rs.getTimestamp("recorded_at")),
                rs.getString("receipt_digest"),
                rs.getString("idempotency_key"));
    }

    private static List<String> scopes(Object raw) {
        if (raw == null) return List.of();
        return Json.readStringList(raw.toString());
    }

    private static Timestamp ts(Instant instant) {
        return instant == null ? null : Timestamp.from(Times.millis(instant));
    }

    private static Instant instant(Timestamp timestamp) {
        return timestamp == null ? null : timestamp.toInstant();
    }
}
