package cn.aiditto.domain.knowledge;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;

/**
 * Versioned deterministic Question → Claim mapping for structured onboarding answers.
 * Free-text questions are evidence-only unless explicitly marked unsupported (UNKNOWN / clarify).
 * Mapping never invents partner hard requirements from self interests.
 */
public final class OnboardingClaimMapping {
    public static final String MAPPING_VERSION = "onboarding-map-1";
    public static final String QUESTIONNAIRE_VERSION = "questions-export-1";

    public enum AnswerKind {
        SINGLE, MULTI, TEXT, LONG_TEXT, DATE, AGE_RANGE, HEIGHT, HEIGHT_RANGE,
        EMAIL, CODE, LOCATION, PHOTOS, INTERSTITIAL, FLAG
    }

    public record MappingSpec(
            String questionId,
            String questionVersion,
            AnswerKind answerKind,
            KnowledgeDimension dimension,
            String canonicalPredicate,
            ClaimOwnerScope ownerScope,
            String targetScope,
            String valueType,
            boolean deterministicCandidate,
            boolean needsClarification,
            String mappingVersion,
            String notes) {}

    public record MappingResult(
            boolean supported,
            boolean createsCandidate,
            KnowledgeDimension dimension,
            String canonicalPredicate,
            ClaimOwnerScope ownerScope,
            String targetScope,
            String valueType,
            ValueStatus valueStatus,
            EpistemicState epistemicState,
            Object value,
            String polarity,
            String reason) {}

    private static final Map<String, MappingSpec> SPECS = buildSpecs();

    private OnboardingClaimMapping() {}

    public static Optional<MappingSpec> spec(String questionId) {
        return Optional.ofNullable(SPECS.get(questionId));
    }

    public static List<MappingSpec> allSpecs() {
        return List.copyOf(SPECS.values());
    }

    public static List<String> unsupportedQuestionIds() {
        List<String> out = new ArrayList<>();
        for (MappingSpec s : SPECS.values()) {
            if (!s.deterministicCandidate()) out.add(s.questionId());
        }
        return List.copyOf(out);
    }

    /**
     * Map an authoritative answer. Missing/null → no candidate (UNKNOWN stays unknown).
     * Self hobby interest never becomes PARTNER_EXPECTATION / hard boundary.
     */
    public static MappingResult mapAnswer(String questionId, Object answer) {
        MappingSpec spec = SPECS.get(questionId);
        if (spec == null) {
            return new MappingResult(false, false, null, null, null, null, null,
                    ValueStatus.UNKNOWN, EpistemicState.UNKNOWN, null, "NEUTRAL", "unmapped question");
        }
        if (!spec.deterministicCandidate()) {
            return new MappingResult(true, false, spec.dimension(), spec.canonicalPredicate(),
                    spec.ownerScope(), spec.targetScope(), spec.valueType(),
                    ValueStatus.UNKNOWN, EpistemicState.UNKNOWN, null, "NEUTRAL",
                    spec.needsClarification() ? "needs_clarification" : "evidence_only");
        }
        if (answer == null) {
            return new MappingResult(true, false, spec.dimension(), spec.canonicalPredicate(),
                    spec.ownerScope(), spec.targetScope(), spec.valueType(),
                    ValueStatus.UNKNOWN, EpistemicState.UNKNOWN, null, "NEUTRAL", "missing_answer");
        }
        if (isWithheldToken(answer)) {
            return new MappingResult(true, false, spec.dimension(), spec.canonicalPredicate(),
                    spec.ownerScope(), spec.targetScope(), spec.valueType(),
                    ValueStatus.WITHHELD, EpistemicState.OBSERVED, null, "NEUTRAL", "withheld");
        }
        if (isNoPreferenceToken(answer)) {
            return new MappingResult(true, true, spec.dimension(), spec.canonicalPredicate(),
                    spec.ownerScope(), spec.targetScope(), spec.valueType(),
                    ValueStatus.NO_PREFERENCE, EpistemicState.OBSERVED, null, "NEUTRAL",
                    "explicit_no_preference");
        }
        return new MappingResult(true, true, spec.dimension(), spec.canonicalPredicate(),
                spec.ownerScope(), spec.targetScope(), spec.valueType(),
                ValueStatus.KNOWN, EpistemicState.OBSERVED, answer, "AFFIRMS", "deterministic");
    }

    private static boolean isWithheldToken(Object answer) {
        if (answer instanceof String s) {
            String t = s.trim().toLowerCase(Locale.ROOT);
            return t.equals("prefer_not_to_say") || t.equals("withheld") || t.equals("暂不披露");
        }
        return false;
    }

    private static boolean isNoPreferenceToken(Object answer) {
        if (answer instanceof String s) {
            String t = s.trim().toLowerCase(Locale.ROOT);
            return t.equals("no_preference") || t.equals("no preference") || t.equals("无偏好")
                    || t.equals("nopref");
        }
        if (answer instanceof List<?> list && list.size() == 1 && list.get(0) instanceof String s) {
            return isNoPreferenceToken(s);
        }
        return false;
    }

    private static Map<String, MappingSpec> buildSpecs() {
        Map<String, MappingSpec> m = new LinkedHashMap<>();
        // Identity / eligibility — limited persona projections only; no invented traits.
        put(m, "isStudent", AnswerKind.SINGLE, KnowledgeDimension.PERSONA, "persona.is_student",
                ClaimOwnerScope.SELF, "SELF", "BOOLEAN", true, false, "student eligibility");
        put(m, "name", AnswerKind.TEXT, KnowledgeDimension.PERSONA, "persona.display_name",
                ClaimOwnerScope.SELF, "SELF", "TEXT", true, false, "display name");
        put(m, "gender", AnswerKind.SINGLE, KnowledgeDimension.PERSONA, "persona.gender",
                ClaimOwnerScope.SELF, "SELF", "ENUM", true, false, "self gender");
        put(m, "expectedGender", AnswerKind.MULTI, KnowledgeDimension.TASTE, "taste.expected_gender",
                ClaimOwnerScope.PARTNER_EXPECTATION, "PARTNER", "ENUM_SET", true, false,
                "partner gender preference — not a self trait");
        put(m, "birthday", AnswerKind.DATE, KnowledgeDimension.PERSONA, "persona.birthday",
                ClaimOwnerScope.SELF, "SELF", "DATE", true, false, "birthday / age eligibility");
        // Self hobbies → TASTE self interest. NEVER partner hard requirement.
        put(m, "hobbies", AnswerKind.MULTI, KnowledgeDimension.TASTE, "taste.self_hobbies",
                ClaimOwnerScope.SELF, "SELF", "ENUM_SET", true, false,
                "self interests; must not become partner REQUIRES");
        // Structured hobby branches (self taste)
        hobbyMulti(m, "cookingStyle", "taste.cooking_style");
        hobbyMulti(m, "musicSound", "taste.music_sound");
        hobbyMulti(m, "travelStyle", "taste.travel_style");
        hobbyMulti(m, "readingGenres", "taste.reading_genres");
        hobbyMulti(m, "gymTrainingStyle", "taste.gym_style");
        hobbyMulti(m, "gamingGenres", "taste.gaming_genres");
        hobbyMulti(m, "moviesContent", "taste.movies_content");
        hobbyMulti(m, "artMediums", "taste.art_mediums");
        // Free-text hobby details — evidence only
        hobbyText(m, "cookingSignatureDish", "taste.cooking_signature_dish");
        hobbyText(m, "musicNowPlaying", "taste.music_now_playing");
        hobbyText(m, "travelNext", "taste.travel_next");
        hobbyText(m, "readingLastBook", "taste.reading_last_book");
        hobbyText(m, "gymTrainingFor", "taste.gym_training_for");
        hobbyText(m, "gamingNowPlaying", "taste.gaming_now_playing");
        hobbyText(m, "moviesLastWatch", "taste.movies_last_watch");
        hobbyText(m, "artMake", "taste.art_make");
        // Sensitive / preference structured
        put(m, "ethnicity", AnswerKind.MULTI, KnowledgeDimension.PERSONA, "persona.ethnicity",
                ClaimOwnerScope.SELF, "SELF", "ENUM_SET", true, false, "self ethnicity");
        put(m, "expectedEthnicity", AnswerKind.MULTI, KnowledgeDimension.TASTE, "taste.expected_ethnicity",
                ClaimOwnerScope.PARTNER_EXPECTATION, "PARTNER", "ENUM_SET", true, false,
                "partner ethnicity preference");
        put(m, "expectedAgeRange", AnswerKind.AGE_RANGE, KnowledgeDimension.TASTE, "taste.expected_age_range",
                ClaimOwnerScope.PARTNER_EXPECTATION, "PARTNER", "RANGE", true, false, "soft age preference");
        put(m, "expectedPosition", AnswerKind.MULTI, KnowledgeDimension.TASTE, "taste.expected_position",
                ClaimOwnerScope.PARTNER_EXPECTATION, "PARTNER", "ENUM_SET", true, false, "partner position pref");
        put(m, "position", AnswerKind.SINGLE, KnowledgeDimension.PERSONA, "persona.position",
                ClaimOwnerScope.SELF, "SELF", "ENUM", true, false, "self position");
        put(m, "height", AnswerKind.HEIGHT, KnowledgeDimension.PERSONA, "persona.height_cm",
                ClaimOwnerScope.SELF, "SELF", "NUMBER", true, false, "self height");
        put(m, "heightRange", AnswerKind.HEIGHT_RANGE, KnowledgeDimension.TASTE, "taste.expected_height_range",
                ClaimOwnerScope.PARTNER_EXPECTATION, "PARTNER", "RANGE", true, false, "partner height pref");
        // Contact / ops — evidence only, not matching knowledge
        put(m, "schoolEmail", AnswerKind.EMAIL, KnowledgeDimension.PERSONA, "ops.school_email",
                ClaimOwnerScope.SELF, "SELF", "TEXT", false, false, "contact ops — not match feature");
        put(m, "personalEmail", AnswerKind.EMAIL, KnowledgeDimension.PERSONA, "ops.personal_email",
                ClaimOwnerScope.SELF, "SELF", "TEXT", false, false, "contact ops — not match feature");
        put(m, "emailVerify", AnswerKind.CODE, KnowledgeDimension.PERSONA, "ops.email_verify",
                ClaimOwnerScope.SELF, "SELF", "TEXT", false, false, "verification step");
        put(m, "location", AnswerKind.LOCATION, KnowledgeDimension.PERSONA, "persona.location_area",
                ClaimOwnerScope.SELF, "SELF", "LOCATION", true, false, "area for date feasibility later");
        put(m, "photos", AnswerKind.PHOTOS, KnowledgeDimension.PERSONA, "persona.photo_count",
                ClaimOwnerScope.SELF, "SELF", "NUMBER", false, false, "media count — not semantic claim");
        put(m, "preferencesIntro", AnswerKind.INTERSTITIAL, KnowledgeDimension.PERSONA, "ui.preferences_intro",
                ClaimOwnerScope.SELF, "SELF", "NONE", false, false, "UI interstitial");
        put(m, "relationshipLooking", AnswerKind.MULTI, KnowledgeDimension.INTENT, "intent.relationship_looking",
                ClaimOwnerScope.RELATIONSHIP_INTENT, "SELF", "ENUM_SET", true, false, "relationship intent");
        put(m, "matchingStyle", AnswerKind.SINGLE, KnowledgeDimension.MATCHING_POLICY, "matching.style",
                ClaimOwnerScope.SELF, "SELF", "ENUM", true, false, "matching policy preference");
        put(m, "schoolYear", AnswerKind.SINGLE, KnowledgeDimension.PERSONA, "persona.school_year",
                ClaimOwnerScope.SELF, "SELF", "ENUM", true, false, "school year");
        put(m, "hearAbout", AnswerKind.SINGLE, KnowledgeDimension.PERSONA, "ops.hear_about",
                ClaimOwnerScope.SELF, "SELF", "ENUM", false, false, "acquisition — not match feature");
        put(m, "occupation", AnswerKind.LONG_TEXT, KnowledgeDimension.PERSONA, "persona.occupation",
                ClaimOwnerScope.SELF, "SELF", "TEXT", false, true, "free text — evidence only");
        put(m, "firstDateBudget", AnswerKind.SINGLE, KnowledgeDimension.TASTE, "taste.first_date_budget",
                ClaimOwnerScope.SELF, "SELF", "ENUM", true, false, "budget preference not hard cap");
        put(m, "dealbreakers", AnswerKind.LONG_TEXT, KnowledgeDimension.BOUNDARY, "boundary.dealbreakers_text",
                ClaimOwnerScope.SELF, "SELF", "TEXT", false, true,
                "free text hard-boundary candidates need clarification; never auto hard");
        put(m, "educationLevel", AnswerKind.SINGLE, KnowledgeDimension.PERSONA, "persona.education_level",
                ClaimOwnerScope.SELF, "SELF", "ENUM", true, false, "education fact");
        put(m, "educationImportance", AnswerKind.SINGLE, KnowledgeDimension.TASTE, "taste.education_importance",
                ClaimOwnerScope.PARTNER_EXPECTATION, "PARTNER", "ENUM", true, false,
                "importance is not automatic hard boundary");
        put(m, "politics", AnswerKind.SINGLE, KnowledgeDimension.PERSONA, "persona.politics",
                ClaimOwnerScope.SELF, "SELF", "ENUM", true, false, "self politics");
        put(m, "politicsImportance", AnswerKind.SINGLE, KnowledgeDimension.TASTE, "taste.politics_importance",
                ClaimOwnerScope.PARTNER_EXPECTATION, "PARTNER", "ENUM", true, false, "importance soft");
        put(m, "religion", AnswerKind.MULTI, KnowledgeDimension.PERSONA, "persona.religion",
                ClaimOwnerScope.SELF, "SELF", "ENUM_SET", true, false, "self religion");
        put(m, "religionImportance", AnswerKind.SINGLE, KnowledgeDimension.TASTE, "taste.religion_importance",
                ClaimOwnerScope.PARTNER_EXPECTATION, "PARTNER", "ENUM", true, false, "importance soft");
        put(m, "firstMessage", AnswerKind.LONG_TEXT, KnowledgeDimension.VOICE, "voice.first_message",
                ClaimOwnerScope.COMMUNICATION, "SELF", "TEXT", false, true, "voice free text — evidence only");
        put(m, "datingHelp", AnswerKind.MULTI, KnowledgeDimension.COACH_NEEDS, "coach.dating_help",
                ClaimOwnerScope.SELF, "SELF", "ENUM_SET", true, false, "coach needs");
        return Map.copyOf(m);
    }

    private static void hobbyMulti(Map<String, MappingSpec> m, String id, String predicate) {
        put(m, id, AnswerKind.MULTI, KnowledgeDimension.TASTE, predicate,
                ClaimOwnerScope.SELF, "SELF", "ENUM_SET", true, false, "self hobby branch");
    }

    private static void hobbyText(Map<String, MappingSpec> m, String id, String predicate) {
        put(m, id, AnswerKind.TEXT, KnowledgeDimension.TASTE, predicate,
                ClaimOwnerScope.SELF, "SELF", "TEXT", false, true, "free text hobby — evidence only");
    }

    private static void put(
            Map<String, MappingSpec> m,
            String questionId,
            AnswerKind kind,
            KnowledgeDimension dimension,
            String predicate,
            ClaimOwnerScope owner,
            String target,
            String valueType,
            boolean deterministic,
            boolean clarify,
            String notes) {
        m.put(questionId, new MappingSpec(
                questionId, QUESTIONNAIRE_VERSION, kind, dimension, predicate, owner, target, valueType,
                deterministic, clarify, MAPPING_VERSION, notes));
    }
}
