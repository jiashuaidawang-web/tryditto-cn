package cn.aiditto.domain.consent;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;

/**
 * Closed set of purpose-consent data scopes. Unknown wire values are rejected (fail-closed).
 * Canonical form is a sorted JSON array of the wire tokens — no quote-stripping.
 */
public enum ConsentDataScope {
    OWN_PROFILE_FEATURES("own_profile_features"),
    OWN_FEEDBACK("own_feedback"),
    OWN_LEARNING_EVENTS("own_learning_events"),
    OWN_DECISION_FEATURES("own_decision_features"),
    OWN_EXPOSURE("own_exposure"),
    OWN_PROFILE_TEXT("own_profile_text"),
    OWN_QUESTIONNAIRE("own_questionnaire");

    private final String wire;

    ConsentDataScope(String wire) {
        this.wire = wire;
    }

    public String wire() {
        return wire;
    }

    public static ConsentDataScope parse(String raw) {
        if (raw == null || raw.isBlank()) {
            throw new IllegalArgumentException("empty scope");
        }
        String token = raw.trim();
        for (ConsentDataScope scope : values()) {
            if (scope.wire.equals(token) || scope.name().equalsIgnoreCase(token)) {
                return scope;
            }
        }
        throw new IllegalArgumentException("unknown scope: " + raw);
    }

    /** Deduplicate and sort by wire token. Rejects unknown or blank entries. */
    public static List<String> normalizeWires(List<String> raw) {
        if (raw == null || raw.isEmpty()) return List.of();
        Set<ConsentDataScope> set = new LinkedHashSet<>();
        for (String item : raw) {
            set.add(parse(item));
        }
        List<ConsentDataScope> sorted = new ArrayList<>(set);
        sorted.sort(Comparator.comparing(ConsentDataScope::wire));
        return sorted.stream().map(ConsentDataScope::wire).toList();
    }

    public static boolean isSubset(List<String> required, List<String> allowed) {
        if (required == null || required.isEmpty()) return false;
        Set<String> allow = Set.copyOf(normalizeWires(allowed));
        for (String need : normalizeWires(required)) {
            if (!allow.contains(need)) return false;
        }
        return true;
    }

    public static boolean sameSet(List<String> a, List<String> b) {
        return Set.copyOf(normalizeWires(a == null ? List.of() : a))
                .equals(Set.copyOf(normalizeWires(b == null ? List.of() : b)));
    }

    static {
        // Guard uniqueness of wire tokens.
        Set<String> seen = new LinkedHashSet<>();
        for (ConsentDataScope scope : values()) {
            if (!seen.add(scope.wire.toLowerCase(Locale.ROOT))) {
                throw new IllegalStateException("duplicate scope wire: " + scope.wire);
            }
        }
    }
}
