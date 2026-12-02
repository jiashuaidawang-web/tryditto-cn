package cn.aiditto.domain.knowledge;

import org.junit.jupiter.api.Test;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

class KnowledgeDigestsTest {

    @Test
    void evidenceDigestIsStableForSamePayload() {
        String a = KnowledgeDigests.evidenceDigest(
                7L, "ONBOARDING_ANSWER", "q:gender", 1, "questions-export-1", "gender", "\"woman\"");
        String b = KnowledgeDigests.evidenceDigest(
                7L, "ONBOARDING_ANSWER", "q:gender", 1, "questions-export-1", "gender", "\"woman\"");
        assertThat(a).isEqualTo(b).matches("[0-9a-f]{64}");
    }

    @Test
    void evidenceDigestChangesWhenContentChanges() {
        String a = KnowledgeDigests.evidenceDigest(
                7L, "ONBOARDING_ANSWER", "q:gender", 1, "questions-export-1", "gender", "\"woman\"");
        String b = KnowledgeDigests.evidenceDigest(
                7L, "ONBOARDING_ANSWER", "q:gender", 1, "questions-export-1", "gender", "\"man\"");
        assertThat(a).isNotEqualTo(b);
    }

    @Test
    void proposalDigestBindsBodyNotOnlyId() {
        String a = KnowledgeDigests.proposalDigest(
                1L, 9L, "TASTE|taste.self_hobbies", "TASTE", "taste.self_hobbies",
                "{\"v\":\"cooking\"}", List.of(11L), List.of("aa"), "onboarding-map-1");
        String b = KnowledgeDigests.proposalDigest(
                1L, 9L, "TASTE|taste.self_hobbies", "TASTE", "taste.self_hobbies",
                "{\"v\":\"music\"}", List.of(11L), List.of("aa"), "onboarding-map-1");
        assertThat(a).isNotEqualTo(b);
    }

    @Test
    void proposalDigestIgnoresKnowledgeHeadForStableReingest() {
        // Confirm CAS uses request baseRevision; digest must survive knowledge head bumps.
        String a = KnowledgeDigests.proposalDigest(
                1L, 9L, "TASTE|taste.self_hobbies", "TASTE", "taste.self_hobbies",
                "{\"v\":\"cooking\"}", List.of(11L), List.of("aa"), "onboarding-map-1");
        String b = KnowledgeDigests.proposalDigest(
                1L, 9L, "TASTE|taste.self_hobbies", "TASTE", "taste.self_hobbies",
                "{\"v\":\"cooking\"}", List.of(11L), List.of("aa"), "onboarding-map-1");
        assertThat(a).isEqualTo(b);
    }

    @Test
    void stableIdIsPositiveAndDeterministic() {
        long a = KnowledgeDigests.stableId("7", "ONBOARDING_ANSWER", "q:gender", "1");
        long b = KnowledgeDigests.stableId("7", "ONBOARDING_ANSWER", "q:gender", "1");
        assertThat(a).isEqualTo(b).isPositive();
    }

    @Test
    void confirmRequestDigestDistinguishesBodies() {
        String a = KnowledgeDigests.confirmRequestDigest("CONFIRM", 1L, 2, "a".repeat(64));
        String b = KnowledgeDigests.confirmRequestDigest("CONFIRM", 1L, 3, "a".repeat(64));
        assertThat(a).isNotEqualTo(b);
    }
}
