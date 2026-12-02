package cn.aiditto.domain.consent;

/** Independent consent purposes. One purpose never implies another (R09-15). */
public enum ConsentPurpose {
    MATCH,
    PERSONAL_LEARNING,
    GLOBAL_MODEL_TRAINING,
    MODEL_PROCESSING;

    public boolean writableViaV5() {
        return this != MATCH;
    }

    public static ConsentPurpose parse(String raw) {
        if (raw == null || raw.isBlank()) {
            throw new IllegalArgumentException("purpose");
        }
        return valueOf(raw.trim().toUpperCase());
    }
}
