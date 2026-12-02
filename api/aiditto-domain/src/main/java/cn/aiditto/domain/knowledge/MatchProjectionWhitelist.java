package cn.aiditto.domain.knowledge;

import java.util.Locale;
import java.util.Set;

/**
 * Versioned MATCH knowledge projection allow-list (M2-FINAL / P0-05).
 * MATCH consent is necessary but not sufficient — predicates must also be listed here.
 * Contact / verification / ops / withheld / free-text dealbreakers stay out.
 */
public final class MatchProjectionWhitelist {
    public static final String VERSION = "match-projection-1";

    private static final Set<String> ALLOWED = Set.of(
            "persona.is_student",
            "persona.gender",
            "persona.birthday",
            "persona.school_year",
            "persona.education_level",
            "persona.height_cm",
            "persona.location_area",
            "taste.self_hobbies",
            "taste.cooking_style",
            "taste.music_sound",
            "taste.travel_style",
            "taste.reading_genres",
            "taste.gym_style",
            "taste.gaming_genres",
            "taste.movies_content",
            "taste.art_mediums",
            "taste.expected_gender",
            "taste.expected_age_range",
            "taste.expected_height_range",
            "taste.first_date_budget",
            "taste.education_importance",
            "intent.relationship_looking",
            "matching.style"
    );

    /** Explicit denials for sensitive / contact / ops predicates. */
    private static final Set<String> DENIED = Set.of(
            "persona.display_name",
            "persona.ethnicity",
            "persona.position",
            "persona.politics",
            "persona.religion",
            "ops.school_email",
            "ops.personal_email",
            "ops.email_verify",
            "ops.hear_about",
            "persona.occupation",
            "boundary.dealbreakers_text",
            "voice.first_message",
            "persona.photo_count",
            "ui.preferences_intro",
            "taste.expected_ethnicity",
            "taste.expected_position",
            "taste.politics_importance",
            "taste.religion_importance",
            "coach.dating_help"
    );

    private MatchProjectionWhitelist() {}

    public static boolean allows(String canonicalPredicate) {
        if (canonicalPredicate == null || canonicalPredicate.isBlank()) return false;
        String p = canonicalPredicate.trim().toLowerCase(Locale.ROOT);
        if (DENIED.contains(p)) return false;
        return ALLOWED.contains(p);
    }

    public static boolean denies(String canonicalPredicate) {
        if (canonicalPredicate == null) return true;
        return DENIED.contains(canonicalPredicate.trim().toLowerCase(Locale.ROOT))
                || !allows(canonicalPredicate);
    }
}
