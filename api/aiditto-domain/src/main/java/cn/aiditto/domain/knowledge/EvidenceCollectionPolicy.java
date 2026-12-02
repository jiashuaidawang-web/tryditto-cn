package cn.aiditto.domain.knowledge;

import java.util.Locale;
import java.util.Set;

/**
 * Which onboarding questions may create durable V5 evidence rows for intelligence.
 * Contact / verification / acquisition / interstitial are excluded from knowledge evidence.
 */
public final class EvidenceCollectionPolicy {
    public static final String VERSION = "evidence-collect-1";

    private static final Set<String> EXCLUDED = Set.of(
            "schoolEmail",
            "personalEmail",
            "emailVerify",
            "hearAbout",
            "preferencesIntro",
            "photos"
    );

    private EvidenceCollectionPolicy() {}

    public static boolean collects(String questionId) {
        if (questionId == null || questionId.isBlank()) return false;
        return !EXCLUDED.contains(questionId.trim());
    }

    public static boolean isContactOrOps(String questionId) {
        if (questionId == null) return false;
        String q = questionId.trim();
        return EXCLUDED.contains(q) || q.toLowerCase(Locale.ROOT).contains("email");
    }
}
