package cn.aiditto.domain.consent;

import java.time.Instant;
import java.util.List;

/**
 * Current purpose-consent projection for one user and one purpose.
 * Missing row is represented as {@link ConsentStatus#UNKNOWN} with version 0.
 */
public record PurposeConsent(
        long userId,
        ConsentPurpose purpose,
        ConsentStatus status,
        int consentVersion,
        String policyVersion,
        String statementDigest,
        List<String> allowedDataScopes,
        String currentReceiptId,
        String receiptDigest,
        Instant grantedAt,
        Instant effectiveAt,
        Instant revokedAt,
        Instant expiresAt,
        Instant updatedAt) {

    public PurposeConsent {
        if (purpose == null) throw new IllegalArgumentException("purpose");
        if (status == null) throw new IllegalArgumentException("status");
        if (consentVersion < 0) throw new IllegalArgumentException("consentVersion");
        allowedDataScopes = allowedDataScopes == null ? List.of() : List.copyOf(allowedDataScopes);
    }

    public static PurposeConsent unknown(long userId, ConsentPurpose purpose) {
        return new PurposeConsent(userId, purpose, ConsentStatus.UNKNOWN, 0,
                null, null, List.of(), null, null, null, null, null, null, null);
    }

    /** Effective start for GRANTED rows; falls back to grantedAt when effectiveAt is unset (pre-V28). */
    public Instant effectiveOrGrantedAt() {
        if (effectiveAt != null) return effectiveAt;
        return grantedAt;
    }
}
