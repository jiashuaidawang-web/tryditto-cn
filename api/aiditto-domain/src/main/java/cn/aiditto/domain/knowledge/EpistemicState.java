package cn.aiditto.domain.knowledge;

/** How strongly a claim is known. Model confidence is not this value. */
public enum EpistemicState {
    OBSERVED,
    INFERRED,
    UNKNOWN,
    CONFLICTED
}
