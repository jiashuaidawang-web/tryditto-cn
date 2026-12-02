package cn.aiditto.domain.knowledge;

import org.junit.jupiter.api.Test;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

class OnboardingClaimMappingTest {

    @Test
    void selfHobbiesAreSelfTasteNotPartnerHardRequirement() {
        var result = OnboardingClaimMapping.mapAnswer("hobbies", List.of("cooking", "music"));
        assertThat(result.createsCandidate()).isTrue();
        assertThat(result.dimension()).isEqualTo(KnowledgeDimension.TASTE);
        assertThat(result.ownerScope()).isEqualTo(ClaimOwnerScope.SELF);
        assertThat(result.targetScope()).isEqualTo("SELF");
        assertThat(result.canonicalPredicate()).doesNotContain("requires");
        assertThat(result.valueStatus()).isEqualTo(ValueStatus.KNOWN);
        assertThat(result.epistemicState()).isEqualTo(EpistemicState.OBSERVED);
    }

    @Test
    void partnerGenderExpectationStaysPartnerScope() {
        var result = OnboardingClaimMapping.mapAnswer("expectedGender", List.of("woman"));
        assertThat(result.ownerScope()).isEqualTo(ClaimOwnerScope.PARTNER_EXPECTATION);
        assertThat(result.targetScope()).isEqualTo("PARTNER");
    }

    @Test
    void missingAnswerDoesNotBecomeNoPreference() {
        var result = OnboardingClaimMapping.mapAnswer("firstDateBudget", null);
        assertThat(result.createsCandidate()).isFalse();
        assertThat(result.valueStatus()).isEqualTo(ValueStatus.UNKNOWN);
        assertThat(result.reason()).isEqualTo("missing_answer");
    }

    @Test
    void withheldIsObservedWithheldNotInventedValue() {
        var result = OnboardingClaimMapping.mapAnswer("politics", "prefer_not_to_say");
        assertThat(result.createsCandidate()).isFalse();
        assertThat(result.valueStatus()).isEqualTo(ValueStatus.WITHHELD);
        assertThat(result.epistemicState()).isEqualTo(EpistemicState.OBSERVED);
        assertThat(result.value()).isNull();
    }

    @Test
    void explicitNoPreferenceIsDistinct() {
        var result = OnboardingClaimMapping.mapAnswer("expectedEthnicity", "no_preference");
        assertThat(result.createsCandidate()).isTrue();
        assertThat(result.valueStatus()).isEqualTo(ValueStatus.NO_PREFERENCE);
        assertThat(result.value()).isNull();
    }

    @Test
    void freeTextDealbreakersStayEvidenceOnly() {
        var result = OnboardingClaimMapping.mapAnswer("dealbreakers", "must never smoke indoors");
        assertThat(result.createsCandidate()).isFalse();
        assertThat(result.valueStatus()).isEqualTo(ValueStatus.UNKNOWN);
        assertThat(result.reason()).isEqualTo("needs_clarification");
    }

    @Test
    void deterministicMappingIsReproducible() {
        var a = OnboardingClaimMapping.mapAnswer("educationLevel", "masters");
        var b = OnboardingClaimMapping.mapAnswer("educationLevel", "masters");
        assertThat(a).isEqualTo(b);
        assertThat(OnboardingClaimMapping.MAPPING_VERSION).isEqualTo("onboarding-map-1");
    }

    @Test
    void unsupportedListIncludesFreeTextQuestions() {
        assertThat(OnboardingClaimMapping.unsupportedQuestionIds())
                .contains("dealbreakers", "occupation", "firstMessage", "cookingSignatureDish");
    }
}
