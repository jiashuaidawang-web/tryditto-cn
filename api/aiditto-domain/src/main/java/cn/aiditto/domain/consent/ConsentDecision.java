package cn.aiditto.domain.consent;

import java.time.Instant;
import java.util.Optional;

/** Result of a purpose-consent evaluation. Allowed only when {@link #denyReason()} is empty. */
public record ConsentDecision(
        boolean allowed,
        ConsentDenyReason denyReason,
        ConsentEvaluationMode mode,
        Instant evaluatedAt,
        String boundReceiptId,
        String boundReceiptDigest,
        Integer consentVersion,
        String detail) {

    public static ConsentDecision allow(
            ConsentEvaluationMode mode, Instant at, String receiptId, String digest, Integer version) {
        return new ConsentDecision(true, null, mode, at, receiptId, digest, version, null);
    }

    public static ConsentDecision deny(
            ConsentDenyReason reason, ConsentEvaluationMode mode, Instant at, String detail) {
        return new ConsentDecision(false, reason, mode, at, null, null, null, detail);
    }

    public Optional<ConsentDenyReason> denyReasonOptional() {
        return Optional.ofNullable(denyReason);
    }
}
