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
                Instant effective = consent.effectiveOrGrantedAt();
                if (effective == null || effective.isAfter(asOf)) {
                    yield Optional.of(ConsentDenyReason.NOT_YET_EFFECTIVE);
                }
                if (consent.expiresAt() != null && !consent.expiresAt().isAfter(asOf)) {
                    yield Optional.of(ConsentDenyReason.EXPIRED);
                }
                if (consent.currentReceiptId() == null || consent.currentReceiptId().isBlank()) {
                    yield Optional.of(ConsentDenyReason.MISSING_RECEIPT);
                }
                yield Optional.empty();
            }
        };
    }

    public static Optional<ConsentDenyReason> denyScopes(
            List<String> required, List<String> allowed) {
        if (required == null || required.isEmpty()) {
            return Optional.of(ConsentDenyReason.EMPTY_SCOPE);
        }
        try {
            if (!ConsentDataScope.isSubset(required, allowed == null ? List.of() : allowed)) {
                return Optional.of(ConsentDenyReason.SCOPE_NOT_ALLOWED);
            }
        } catch (IllegalArgumentException ex) {
            return Optional.of(ConsentDenyReason.UNKNOWN_SCOPE);
        }
        return Optional.empty();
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
        if (receipt.effectiveAt() == null || receipt.effectiveAt().isAfter(asOf)) {
            return Optional.of(ConsentDenyReason.NOT_YET_EFFECTIVE);
        }
        return Optional.empty();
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
                current.effectiveOrGrantedAt(),
                now,
                current.expiresAt(),
                now);
    }

    /**
     * Historical GRANTED receipt cannot authorize new consumption after a later revoke
     * (or after a different current version).
     */
    public static boolean oldReceiptCannotBypassCurrentRevoke(
            PurposeConsent current, ConsentReceipt old, Instant asOf) {
        Objects.requireNonNull(current, "current");
        Objects.requireNonNull(old, "old");
        Objects.requireNonNull(asOf, "asOf");
        if (old.userId() != current.userId() || old.purpose() != current.purpose()) {
            return true;
        }
        if (current.status() == ConsentStatus.REVOKED) {
            return true;
        }
        if (current.consentVersion() > old.consentVersion()) {
            return true;
        }
        if (current.currentReceiptId() != null
                && !current.currentReceiptId().equals(old.receiptId())) {
            return true;
        }
        return denyReason(current, asOf).isPresent();
    }
}
