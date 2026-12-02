package cn.aiditto.domain.knowledge;

/**
 * Orthogonal to {@link EpistemicState}. Missing answers are not {@link #NO_PREFERENCE};
 * withheld disclosure is not a concrete value.
 */
public enum ValueStatus {
    KNOWN,
    UNKNOWN,
    UNDETERMINED,
    NO_PREFERENCE,
    WITHHELD,
    NOT_APPLICABLE
}
