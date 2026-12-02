package cn.aiditto.domain.knowledge;

import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;

class KnowledgeTrustTest {
    @Test
    void unconfirmedNeverTrusted() {
        assertThat(KnowledgeTrust.trustedForMatching(ConfirmationState.UNCONFIRMED, EpistemicState.OBSERVED)).isFalse();
        assertThat(KnowledgeTrust.trustedForMatching(ConfirmationState.USER_REJECTED, EpistemicState.OBSERVED)).isFalse();
    }

    @Test
    void confirmedObservedOrInferredMayBeTrusted() {
        assertThat(KnowledgeTrust.trustedForMatching(ConfirmationState.USER_CONFIRMED, EpistemicState.OBSERVED)).isTrue();
        assertThat(KnowledgeTrust.trustedForMatching(ConfirmationState.USER_CONFIRMED, EpistemicState.INFERRED)).isTrue();
        assertThat(KnowledgeTrust.trustedForMatching(ConfirmationState.USER_CONFIRMED, EpistemicState.UNKNOWN)).isFalse();
        assertThat(KnowledgeTrust.trustedForMatching(ConfirmationState.USER_CONFIRMED, EpistemicState.CONFLICTED)).isFalse();
    }

    @Test
    void matchSnapshotRequiresConfirmationLineageAndWhitelist() {
        assertThat(KnowledgeTrust.trustedForMatchSnapshot(
                ConfirmationState.USER_CONFIRMED, EpistemicState.OBSERVED, "ACTIVE", 9L, "persona.gender"))
                .isTrue();
        assertThat(KnowledgeTrust.trustedForMatchSnapshot(
                ConfirmationState.USER_CONFIRMED, EpistemicState.INFERRED, "ACTIVE", 9L, "taste.self_hobbies"))
                .isTrue();
        assertThat(KnowledgeTrust.trustedForMatchSnapshot(
                ConfirmationState.USER_CONFIRMED, EpistemicState.OBSERVED, "ACTIVE", null, "persona.gender"))
                .isFalse();
        assertThat(KnowledgeTrust.trustedForMatchSnapshot(
                ConfirmationState.USER_CONFIRMED, EpistemicState.OBSERVED, "ACTIVE", 0L, "persona.gender"))
                .isFalse();
        assertThat(KnowledgeTrust.trustedForMatchSnapshot(
                ConfirmationState.USER_CONFIRMED, EpistemicState.OBSERVED, "SUPERSEDED", 9L, "persona.gender"))
                .isFalse();
        assertThat(KnowledgeTrust.trustedForMatchSnapshot(
                ConfirmationState.USER_CONFIRMED, EpistemicState.OBSERVED, "REVOKED", 9L, "persona.gender"))
                .isFalse();
        assertThat(KnowledgeTrust.trustedForMatchSnapshot(
                ConfirmationState.UNCONFIRMED, EpistemicState.OBSERVED, "ACTIVE", 9L, "persona.gender"))
                .isFalse();
        assertThat(KnowledgeTrust.trustedForMatchSnapshot(
                ConfirmationState.USER_CONFIRMED, EpistemicState.OBSERVED, "ACTIVE", 9L, "persona.display_name"))
                .isFalse();
        assertThat(KnowledgeTrust.trustedForMatchSnapshot(
                ConfirmationState.USER_CONFIRMED, EpistemicState.OBSERVED, "ACTIVE", 9L, "ops.school_email"))
                .isFalse();
        assertThat(KnowledgeTrust.trustedForMatchSnapshot(
                ConfirmationState.USER_CONFIRMED, EpistemicState.UNKNOWN, "ACTIVE", 9L, "persona.gender"))
                .isFalse();
    }
}
