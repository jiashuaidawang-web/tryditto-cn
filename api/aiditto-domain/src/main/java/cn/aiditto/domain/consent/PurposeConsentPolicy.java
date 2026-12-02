package cn.aiditto.domain.consent;

import java.time.Instant;
import java.util.List;
import java.util.Objects;
import java.util.Optional;

/**
 * Pure purpose-consent transitions and fail-closed consumption checks.
 * MATCH is not written through this policy; use {@link ConsentPolicy}.
 */
public final class PurposeConsentPolicy {
    private PurposeConsentPolicy() {}

    public static boolean allows(PurposeConsent consent, Instant asOf) {
        return denyReason(consent, asOf).isEmpty();
    }

    public static Optional<ConsentDenyReason> denyReason(PurposeConsent consent, Instant asOf) {
        Objects.requireNonNull(consent, "consent");
        Objects.requireNonNull(asOf, "asOf");
        if (consent.purpose() == ConsentPurpose.MATCH) {
            return Optional.of(ConsentDenyReason.MATCH_USE_LEGACY);
        }
        return switch (consent.status()) {
            case UNKNOWN -> Optional.of(consent.consentVersion() == 0
                    ? ConsentDenyReason.MISSING
                    : ConsentDenyReason.UNKNOWN);
            case REVOKED -> Optional.of(ConsentDenyReason.REVOKED);
            case GRANTED -> {
                if (consent.expiresAt() != null && !consent.expiresAt().isAfter(asOf)) {
                    yield Optional.of(ConsentDenyReason.EXPIRED);
                }
                yield Optional.empty();
            }
        };
    }

    public static Optional<ConsentDenyReason> denyReasonForReceipt(
            ConsentReceipt receipt, ConsentPurpose expectedPurpose, Instant asOf, String expectedDigest) {
        Objects.requireNonNull(receipt, "receipt");
        Objects.requireNonNull(expectedPurpose, "expectedPurpose");
        Objects.requireNonNull(asOf, "asOf");
        if (receipt.purpose() != expectedPurpose) {
            return Optional.of(ConsentDenyReason.PURPOSE_MISMATCH);
        }
        String recomputed = ConsentReceiptDigest.receiptDigest(
                receipt.receiptId(), receipt.userId(), receipt.purpose(), receipt.status(),
                receipt.consentVersion(), receipt.policyVersion(), receipt.statementDigest(),
                receipt.allowedDataScopes(), receipt.source(), receipt.issuedAt(),
                receipt.effectiveAt(), receipt.expiresAt(), receipt.revokedAt());
        if (!recomputed.equals(receipt.receiptDigest())) {
            return Optional.of(ConsentDenyReason.RECEIPT_DIGEST_MISMATCH);
        }
        if (expectedDigest != null && !expectedDigest.equals(receipt.receiptDigest())) {
            return Optional.of(ConsentDenyReason.RECEIPT_DIGEST_MISMATCH);
        }
        if (receipt.status() != ConsentStatus.GRANTED) {
            return Optional.of(receipt.status() == ConsentStatus.REVOKED
                    ? ConsentDenyReason.REVOKED
                    : ConsentDenyReason.UNKNOWN);
        }
        if (receipt.revokedAt() != null && !receipt.revokedAt().isAfter(asOf)) {
            return Optional.of(ConsentDenyReason.REVOKED);
        }
        if (receipt.expiresAt() != null && !receipt.expiresAt().isAfter(asOf)) {
            return Optional.of(ConsentDenyReason.EXPIRED);
        }
        if (receipt.effectiveAt().isAfter(asOf)) {
            return Optional.of(ConsentDenyReason.UNKNOWN);
        }
        return Optional.empty();
    }

    /** Old grant receipts never override a later revoke on the current projection. */
    public static boolean oldReceiptCannotBypassCurrentRevoke(
            PurposeConsent current, ConsentReceipt oldReceipt, Instant asOf) {
        if (current.status() == ConsentStatus.REVOKED || current.status() == ConsentStatus.UNKNOWN) {
            return denyReasonForReceipt(oldReceipt, current.purpose(), asOf, oldReceipt.receiptDigest()).isEmpty()
                    && !allows(current, asOf);
        }
        return false;
    }

    public static PurposeConsent applyGrant(
            PurposeConsent current,
            String receiptId,
            String policyVersion,
            String statementDigest,
            List<String> scopes,
            String receiptDigest,
            Instant now) {
        Objects.requireNonNull(current, "current");
        int nextVersion = current.consentVersion() + 1;
        return new PurposeConsent(
                current.userId(),
                current.purpose(),
                ConsentStatus.GRANTED,
                nextVersion,
                policyVersion,
                statementDigest,
                scopes,
                receiptId,
                receiptDigest,
                now,
                null,
                null,
                now);
    }

    public static PurposeConsent applyRevoke(
            PurposeConsent current,
            String receiptId,
            String policyVersion,
            String statementDigest,
            List<String> scopes,
            String receiptDigest,
            Instant now) {
        Objects.requireNonNull(current, "current");
        int nextVersion = Math.max(current.consentVersion(), 0) + 1;
        return new PurposeConsent(
                current.userId(),
                current.purpose(),
                ConsentStatus.REVOKED,
                nextVersion,
                policyVersion,
                statementDigest,
                scopes == null ? current.allowedDataScopes() : scopes,
                receiptId,
                receiptDigest,
                current.grantedAt(),
                now,
                current.expiresAt(),
                now);
    }
}
