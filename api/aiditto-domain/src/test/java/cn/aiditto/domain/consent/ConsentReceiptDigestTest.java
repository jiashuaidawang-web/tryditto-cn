package cn.aiditto.domain.consent;

import org.junit.jupiter.api.Test;

import java.time.Instant;
import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

class ConsentReceiptDigestTest {
    @Test
    void statementDigestIsSha256OfExactText() {
        String text = "DEV/TEST ONLY. hello";
        assertThat(ConsentReceiptDigest.statementDigest(text))
                .isEqualTo(ConsentReceiptDigest.sha256Hex(text))
                .hasSize(64);
    }

    @Test
    void receiptDigestChangesWhenCanonicalFieldChanges() {
        Instant t = Instant.parse("2026-03-02T00:00:00Z");
        String a = ConsentReceiptDigest.receiptDigest(
                "r1", 1L, ConsentPurpose.PERSONAL_LEARNING, ConsentStatus.GRANTED, 1,
                "pol", "a".repeat(64), List.of("own_feedback"), "USER", t, t, null, null);
        String b = ConsentReceiptDigest.receiptDigest(
                "r1", 1L, ConsentPurpose.PERSONAL_LEARNING, ConsentStatus.REVOKED, 1,
                "pol", "a".repeat(64), List.of("own_feedback"), "USER", t, t, null, t);
        assertThat(a).isNotEqualTo(b);
    }

    @Test
    void requestDigestSeparatesSameKeyDifferentBodies() {
        String grant = ConsentReceiptDigest.requestDigest(ConsentStatus.GRANTED, "p1", "a".repeat(64));
        String revoke = ConsentReceiptDigest.requestDigest(ConsentStatus.REVOKED, "p1", "a".repeat(64));
        assertThat(grant).isNotEqualTo(revoke);
    }

    @Test
    void scopesCanonicalRejectsUnknownAndIsOrderIndependent() {
        assertThat(ConsentReceiptDigest.scopesCanonical(List.of("own_feedback", "own_exposure")))
                .isEqualTo(ConsentReceiptDigest.scopesCanonical(List.of("own_exposure", "own_feedback")));
        assertThatThrownBy(() -> ConsentReceiptDigest.scopesCanonical(List.of("own_feedback\"hack")))
                .isInstanceOf(IllegalArgumentException.class);
        assertThat(ConsentDataScope.normalizeWires(List.of("own_feedback")))
                .isNotEqualTo(ConsentDataScope.normalizeWires(List.of("own_exposure")));
    }

    @Test
    void digestVersionIsDocumented() {
        assertThat(ConsentReceiptDigest.DIGEST_VERSION).isEqualTo("v5-consent-digest-1");
    }
}
