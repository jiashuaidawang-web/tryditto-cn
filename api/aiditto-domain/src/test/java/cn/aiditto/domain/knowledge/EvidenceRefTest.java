package cn.aiditto.domain.knowledge;

import org.junit.jupiter.api.Test;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

class EvidenceRefTest {

    @Test
    void canonicalLineBindsIdWithDigest() {
        EvidenceRef ref = new EvidenceRef(
                7L, 3L, "ONBOARDING_ANSWER", "onboarding_answer:gender", 2,
                "questions-export-1", "AB", KnowledgeDigests.EVIDENCE_DIGEST_VERSION, "SELF_KNOWLEDGE");
        assertThat(ref.contentDigest()).isEqualTo("ab");
        assertThat(ref.canonicalLine()).contains("7|3|ONBOARDING_ANSWER|onboarding_answer:gender|2|");
        assertThat(ref.canonicalLine()).contains("|ab|");
    }

    @Test
    void listSortsPairedLinesSoSwappedDigestsStayDistinct() {
        EvidenceRef lowIdHighDigest = ref(1L, "ffff");
        EvidenceRef highIdLowDigest = ref(2L, "0000");
        String paired = EvidenceRef.canonicalList(List.of(lowIdHighDigest, highIdLowDigest));
        String reordered = EvidenceRef.canonicalList(List.of(highIdLowDigest, lowIdHighDigest));
        String swapped = EvidenceRef.canonicalList(List.of(ref(1L, "0000"), ref(2L, "ffff")));
        assertThat(paired).isEqualTo(reordered);
        assertThat(paired).isNotEqualTo(swapped);
        assertThat(paired).contains("1|9|");
        assertThat(paired).contains("|ffff|");
        assertThat(swapped).contains("1|9|");
        assertThat(swapped).contains("|0000|");
    }

    private static EvidenceRef ref(long id, String digest) {
        return new EvidenceRef(
                id, 9L, "ONBOARDING_ANSWER", "onboarding_answer:gender", 1,
                "questions-export-1", digest, KnowledgeDigests.EVIDENCE_DIGEST_VERSION, "SELF_KNOWLEDGE");
    }
}
