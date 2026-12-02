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
                "{\"v\":\"cooking\"}", List.of(ref(11L, "aa")), "onboarding-map-1", 1, 0);
        String b = KnowledgeDigests.proposalDigest(
                1L, 9L, "TASTE|taste.self_hobbies", "TASTE", "taste.self_hobbies",
                "{\"v\":\"music\"}", List.of(ref(11L, "aa")), "onboarding-map-1", 1, 0);
        assertThat(a).isNotEqualTo(b);
    }

    @Test
    void proposalDigestIgnoresKnowledgeHeadForStableReingest() {
        String a = KnowledgeDigests.proposalDigest(
                1L, 9L, "TASTE|taste.self_hobbies", "TASTE", "taste.self_hobbies",
                "{\"v\":\"cooking\"}", List.of(ref(11L, "aa")), "onboarding-map-1", 1, 0);
        String b = KnowledgeDigests.proposalDigest(
                1L, 9L, "TASTE|taste.self_hobbies", "TASTE", "taste.self_hobbies",
                "{\"v\":\"cooking\"}", List.of(ref(11L, "bb")), "onboarding-map-1", 1, 0);
        String same = KnowledgeDigests.proposalDigest(
                1L, 9L, "TASTE|taste.self_hobbies", "TASTE", "taste.self_hobbies",
                "{\"v\":\"cooking\"}", List.of(ref(11L, "aa")), "onboarding-map-1", 1, 0);
        assertThat(a).isEqualTo(same);
        assertThat(a).isNotEqualTo(b);
    }

    @Test
    void proposalDigestUsesPairedRefsNotIndependentSort() {
        EvidenceRef first = ref(1L, "bbbb");
        EvidenceRef second = ref(2L, "aaaa");
        String forward = KnowledgeDigests.proposalDigest(
                3L, 9L, "TASTE|taste.self_hobbies", "TASTE", "taste.self_hobbies",
                "{}", List.of(first, second), "onboarding-map-1", 1, 0);
        String reversed = KnowledgeDigests.proposalDigest(
                3L, 9L, "TASTE|taste.self_hobbies", "TASTE", "taste.self_hobbies",
                "{}", List.of(second, first), "onboarding-map-1", 1, 0);
        EvidenceRef swapped = ref(1L, "aaaa");
        String swappedPairs = KnowledgeDigests.proposalDigest(
                3L, 9L, "TASTE|taste.self_hobbies", "TASTE", "taste.self_hobbies",
                "{}", List.of(swapped, ref(2L, "bbbb")), "onboarding-map-1", 1, 0);
        assertThat(forward).isEqualTo(reversed);
        assertThat(forward).isNotEqualTo(swappedPairs);
        assertThat(KnowledgeDigests.PROPOSAL_DIGEST_VERSION).isEqualTo("v5-proposal-digest-4");
        assertThat(KnowledgeDigests.SNAPSHOT_DIGEST_VERSION).isEqualTo("v5-snapshot-digest-2");
    }

    @Test
    void proposalDigestBindsSourceAndTargetRevisions() {
        String base = KnowledgeDigests.proposalDigest(
                1L, 9L, "TASTE|taste.self_hobbies", "TASTE", "taste.self_hobbies",
                "{\"v\":\"cooking\"}", List.of(ref(11L, "aa")), "onboarding-map-1", 1, 0);
        String otherSource = KnowledgeDigests.proposalDigest(
                1L, 9L, "TASTE|taste.self_hobbies", "TASTE", "taste.self_hobbies",
                "{\"v\":\"cooking\"}", List.of(ref(11L, "aa")), "onboarding-map-1", 2, 0);
        String otherTarget = KnowledgeDigests.proposalDigest(
                1L, 9L, "TASTE|taste.self_hobbies", "TASTE", "taste.self_hobbies",
                "{\"v\":\"cooking\"}", List.of(ref(11L, "aa")), "onboarding-map-1", 1, 4);
        assertThat(base).isNotEqualTo(otherSource);
        assertThat(base).isNotEqualTo(otherTarget);
    }

    @Test
    void snapshotDigestBindsConfirmationRefs() {
        EvidenceRef evidence = ref(4L, "abcd");
        String withConfirmation = KnowledgeDigests.snapshotDigest(
                8L, 9L, "MATCH", 2, List.of(1L), List.of("1@2"), List.of(evidence), List.of(70L),
                1, "matching_consent:9:v1", "policy", "map", "schema", "dict",
                "2026-01-01T00:00:00.000Z", "{\"claims\":[]}", MatchProjectionWhitelist.VERSION);
        String without = KnowledgeDigests.snapshotDigest(
                8L, 9L, "MATCH", 2, List.of(1L), List.of("1@2"), List.of(evidence), List.of(),
                1, "matching_consent:9:v1", "policy", "map", "schema", "dict",
                "2026-01-01T00:00:00.000Z", "{\"claims\":[]}", MatchProjectionWhitelist.VERSION);
        assertThat(withConfirmation).isNotEqualTo(without);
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

    private static EvidenceRef ref(long id, String digest) {
        return new EvidenceRef(
                id, 9L, "ONBOARDING_ANSWER", "onboarding_answer:hobbies", 1,
                "questions-export-1", digest, KnowledgeDigests.EVIDENCE_DIGEST_VERSION, "SELF_KNOWLEDGE");
    }
}
