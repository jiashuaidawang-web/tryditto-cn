package cn.aiditto.domain.knowledge;

/**
 * Trusted knowledge for matching must be user-confirmed with observed/inferred epistemic state,
 * an active lifecycle, a confirmation lineage, and a MATCH projection allow-list hit.
 * Free-text LLM candidates stay untrusted. Isolated USER_CONFIRMED rows without confirmationId fail-closed.
 */
public final class KnowledgeTrust {
    private KnowledgeTrust() {}

    public static boolean trustedForMatching(ConfirmationState confirmation, EpistemicState epistemic) {
        if (confirmation != ConfirmationState.USER_CONFIRMED) return false;
        return epistemic == EpistemicState.OBSERVED || epistemic == EpistemicState.INFERRED;
    }

    public static boolean trustedForMatchSnapshot(
            ConfirmationState confirmation,
            EpistemicState epistemic,
            String lifecycleState,
            Long confirmationId,
            String canonicalPredicate) {
        if (!trustedForMatching(confirmation, epistemic)) return false;
        if (lifecycleState == null || !"ACTIVE".equals(lifecycleState)) return false;
        if (confirmationId == null || confirmationId <= 0) return false;
        return MatchProjectionWhitelist.allows(canonicalPredicate);
    }
}
