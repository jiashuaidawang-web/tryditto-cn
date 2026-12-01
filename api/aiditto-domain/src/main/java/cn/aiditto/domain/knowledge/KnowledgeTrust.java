package cn.aiditto.domain.knowledge;

/**
 * Trusted knowledge for matching must be user-confirmed (or a deterministic onboarding map
 * that the person already answered). Free-text LLM candidates stay untrusted.
 */
public final class KnowledgeTrust {
    private KnowledgeTrust() {}

    public static boolean trustedForMatching(ConfirmationState confirmation, EpistemicState epistemic) {
        if (confirmation != ConfirmationState.USER_CONFIRMED) return false;
        return epistemic == EpistemicState.OBSERVED || epistemic == EpistemicState.INFERRED;
    }
}
