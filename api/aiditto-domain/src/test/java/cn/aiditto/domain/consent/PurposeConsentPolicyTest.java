package cn.aiditto.domain.consent;

import org.junit.jupiter.api.Test;

import java.time.Instant;
import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

class PurposeConsentPolicyTest {
    private static final Instant T0 = Instant.parse("2026-03-02T00:00:00Z");
    private static final Instant T1 = Instant.parse("2026-03-02T01:00:00Z");
    private static final Instant BEFORE = Instant.parse("2026-03-01T23:00:00Z");

    @Test
    void missingUnknownRevokedExpiredFailClosed() {
        PurposeConsent missing = PurposeConsent.unknown(1L, ConsentPurpose.PERSONAL_LEARNING);
        assertThat(PurposeConsentPolicy.allows(missing, T0)).isFalse();
        assertThat(PurposeConsentPolicy.denyReason(missing, T0)).contains(ConsentDenyReason.MISSING);

        PurposeConsent revoked = PurposeConsentPolicy.applyRevoke(missing, "r1", "p", "d".repeat(64),
                List.of(), "a".repeat(64), T0);
        assertThat(PurposeConsentPolicy.allows(revoked, T0)).isFalse();
        assertThat(PurposeConsentPolicy.denyReason(revoked, T0)).contains(ConsentDenyReason.REVOKED);

        PurposeConsent granted = PurposeConsentPolicy.applyGrant(missing, "r2", "p", "d".repeat(64),
                List.of("own_feedback"), "b".repeat(64), T0);
        assertThat(PurposeConsentPolicy.allows(granted, T0)).isTrue();

        PurposeConsent expired = new PurposeConsent(1L, ConsentPurpose.GLOBAL_MODEL_TRAINING,
                ConsentStatus.GRANTED, 1, "p", "d".repeat(64), List.of("own_feedback"),
                "r3", "c".repeat(64), T0, T0, null, T0, T0);
        assertThat(PurposeConsentPolicy.denyReason(expired, T1)).contains(ConsentDenyReason.EXPIRED);
    }

    @Test
    void notYetEffectiveBeforeEffectiveAt() {
        PurposeConsent granted = PurposeConsentPolicy.applyGrant(
                PurposeConsent.unknown(1L, ConsentPurpose.PERSONAL_LEARNING),
                "r", "p", "d".repeat(64), List.of("own_feedback"), "b".repeat(64), T0);
        assertThat(PurposeConsentPolicy.denyReason(granted, BEFORE)).contains(ConsentDenyReason.NOT_YET_EFFECTIVE);
        assertThat(PurposeConsentPolicy.allows(granted, T0)).isTrue();
    }

    @Test
    void expiresAtBoundaryIsExpired() {
        PurposeConsent granted = new PurposeConsent(1L, ConsentPurpose.PERSONAL_LEARNING,
                ConsentStatus.GRANTED, 1, "p", "d".repeat(64), List.of("own_feedback"),
                "r", "b".repeat(64), T0, T0, null, T1, T0);
        assertThat(PurposeConsentPolicy.denyReason(granted, T1)).contains(ConsentDenyReason.EXPIRED);
    }

    @Test
    void grantedWithoutReceiptIsDenied() {
        PurposeConsent orphan = new PurposeConsent(1L, ConsentPurpose.PERSONAL_LEARNING,
                ConsentStatus.GRANTED, 1, "p", "d".repeat(64), List.of("own_feedback"),
                null, "b".repeat(64), T0, T0, null, null, T0);
        assertThat(PurposeConsentPolicy.denyReason(orphan, T0)).contains(ConsentDenyReason.MISSING_RECEIPT);
    }

    @Test
    void scopesMustBeSubset() {
        assertThat(PurposeConsentPolicy.denyScopes(List.of(), List.of("own_feedback")))
                .contains(ConsentDenyReason.EMPTY_SCOPE);
        assertThat(PurposeConsentPolicy.denyScopes(List.of("own_feedback"), List.of("own_exposure")))
                .contains(ConsentDenyReason.SCOPE_NOT_ALLOWED);
        assertThat(PurposeConsentPolicy.denyScopes(List.of("not_a_scope"), List.of("own_feedback")))
                .contains(ConsentDenyReason.UNKNOWN_SCOPE);
        assertThat(PurposeConsentPolicy.denyScopes(List.of("own_feedback"), List.of("own_feedback", "own_exposure")))
                .isEmpty();
    }

    @Test
    void purposesStayIndependentOnProjection() {
        PurposeConsent learning = PurposeConsentPolicy.applyGrant(
                PurposeConsent.unknown(9L, ConsentPurpose.PERSONAL_LEARNING),
                "r-l", "v5-personal-learning-dev-v1", "d".repeat(64),
                List.of("own_feedback"), "e".repeat(64), T0);
        PurposeConsent training = PurposeConsent.unknown(9L, ConsentPurpose.GLOBAL_MODEL_TRAINING);
        assertThat(PurposeConsentPolicy.allows(learning, T0)).isTrue();
        assertThat(PurposeConsentPolicy.allows(training, T0)).isFalse();
    }

    @Test
    void matchPurposeIsNotWritableThroughThisPolicy() {
        PurposeConsent match = PurposeConsent.unknown(1L, ConsentPurpose.MATCH);
        assertThat(PurposeConsentPolicy.denyReason(match, T0)).contains(ConsentDenyReason.MATCH_USE_LEGACY);
    }

    @Test
    void oldGrantedReceiptCannotBypassCurrentRevoke() {
        PurposeConsent unknown = PurposeConsent.unknown(3L, ConsentPurpose.GLOBAL_MODEL_TRAINING);
        PurposeConsent granted = PurposeConsentPolicy.applyGrant(unknown, "old", "pol", "s".repeat(64),
                List.of("own_exposure"), "f".repeat(64), T0);
        String digest = ConsentReceiptDigest.receiptDigest(
                "old", 3L, ConsentPurpose.GLOBAL_MODEL_TRAINING, ConsentStatus.GRANTED, 1,
                "pol", "s".repeat(64), List.of("own_exposure"), "USER", T0, T0, null, null);
        ConsentReceipt old = new ConsentReceipt(
                "old", 3L, ConsentPurpose.GLOBAL_MODEL_TRAINING, ConsentStatus.GRANTED, 1,
                "pol", "s".repeat(64), List.of("own_exposure"), "USER",
                T0, T0, null, null, T0, digest, "k1");
        PurposeConsent revoked = PurposeConsentPolicy.applyRevoke(granted, "new", "pol", "s".repeat(64),
                List.of("own_exposure"), "g".repeat(64), T1);
        assertThat(PurposeConsentPolicy.oldReceiptCannotBypassCurrentRevoke(revoked, old, T1)).isTrue();
        assertThat(PurposeConsentPolicy.allows(revoked, T1)).isFalse();
    }

    @Test
    void receiptDigestMismatchIsRejected() {
        Instant now = T0;
        ConsentReceipt forged = new ConsentReceipt(
                "r", 1L, ConsentPurpose.PERSONAL_LEARNING, ConsentStatus.GRANTED, 1,
                "pol", "s".repeat(64), List.of("own_feedback"), "USER",
                now, now, null, null, now, "0".repeat(64), null);
        assertThat(PurposeConsentPolicy.denyReasonForReceipt(
                forged, ConsentPurpose.PERSONAL_LEARNING, now, null))
                .contains(ConsentDenyReason.RECEIPT_DIGEST_MISMATCH);
    }
}
