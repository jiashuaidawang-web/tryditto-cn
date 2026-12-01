package cn.aiditto.domain.integration;

/**
 * How the product talks to offline V4/V5 engines. The default keeps today's V3 behavior.
 * Shadow and pilot names fail closed so a bad config cannot silently open production.
 */
public enum ProductIntegrationMode {
    LEGACY_ONLY,
    V4_INTEGRATION_TEST,
    V4_SHADOW_TEST,
    /** Isolated V5 engineering tests only. Not a production enablement switch. */
    V5_INTEGRATION_TEST,
    /** Isolated V5 shadow comparisons only. Does not publish matches. */
    V5_SHADOW_TEST;

    public static ProductIntegrationMode parse(String raw) {
        if (raw == null || raw.isBlank()) return LEGACY_ONLY;
        String name = raw.trim();
        if ("V4_SHADOW".equals(name) || "V4_PILOT".equals(name)
                || "V5_SHADOW".equals(name) || "V5_PILOT".equals(name)) {
            throw new IllegalStateException(name + " is not enabled");
        }
        try {
            return valueOf(name);
        } catch (IllegalArgumentException ex) {
            throw new IllegalStateException("unknown integration mode");
        }
    }

    /** This mode never turns on a live model, Qdrant, production matching, V4 learning, or strategy activation. */
    public boolean allowsProductionV4() {
        return false;
    }

    /** V5 production matching stays closed until Production Release Acceptance. */
    public boolean allowsProductionV5() {
        return false;
    }

    /** Shadow and integration tests do not receive feedback, individual, or group learning consent. */
    public boolean grantsFeedbackLearning() {
        return false;
    }

    public boolean isolatedTest() {
        return this == V4_INTEGRATION_TEST || this == V4_SHADOW_TEST
                || this == V5_INTEGRATION_TEST || this == V5_SHADOW_TEST;
    }
}
