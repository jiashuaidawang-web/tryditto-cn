package cn.aiditto.domain.consent;

import java.time.Instant;
import java.util.List;

/** Immutable historical consent receipt. Digest is server-issued over canonical fields. */
public record ConsentReceipt(
        String receiptId,
        long userId,
        ConsentPurpose purpose,
        ConsentStatus status,
        int consentVersion,
        String policyVersion,
        String statementDigest,
        List<String> allowedDataScopes,
        String source,
        Instant issuedAt,
        Instant effectiveAt,
        Instant expiresAt,
        Instant revokedAt,
        Instant recordedAt,
        String receiptDigest,
        String idempotencyKey) {

    public ConsentReceipt {
        if (receiptId == null || receiptId.isBlank()) throw new IllegalArgumentException("receiptId");
        if (purpose == null) throw new IllegalArgumentException("purpose");
        if (status == null) throw new IllegalArgumentException("status");
        if (consentVersion < 1) throw new IllegalArgumentException("consentVersion");
        if (policyVersion == null || policyVersion.isBlank()) throw new IllegalArgumentException("policyVersion");
        if (statementDigest == null || statementDigest.isBlank()) throw new IllegalArgumentException("statementDigest");
        if (source == null || source.isBlank()) throw new IllegalArgumentException("source");
        if (issuedAt == null || effectiveAt == null || recordedAt == null) {
            throw new IllegalArgumentException("timestamps");
        }
        if (receiptDigest == null || !receiptDigest.matches("^[0-9a-f]{64}$")) {
            throw new IllegalArgumentException("receiptDigest");
        }
        allowedDataScopes = allowedDataScopes == null ? List.of() : List.copyOf(allowedDataScopes);
    }
}
