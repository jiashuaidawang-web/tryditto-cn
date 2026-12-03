package cn.aiditto.domain.ditto;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

/**
 * Structural checks for candidate model output. A passing schema is not semantic accuracy.
 * Trusted confirmation, active lifecycle, and foreign user ids are never accepted from the model.
 */
public final class DittoOutputContract {
    public static final String SCHEMA_VERSION = "ditto-output-1";

    private static final Set<String> BANNED_KEYS = Set.of(
            "confirmationstate", "lifecyclestate", "userid", "actor", "consent",
            "publishesmatch", "finalrecommendation", "snapshot");

    public record Draft(
            String dimension,
            String canonicalPredicate,
            Object value,
            String valueStatus,
            String ownerScope,
            String targetScope,
            String epistemicState,
            List<String> evidenceMessageRefs,
            String inferenceNote) {}

    public record ToolRequest(String name, Map<String, Object> arguments) {}

    public record Parsed(
            boolean schemaValid,
            String failure,
            String reply,
            String clarificationTarget,
            String clarificationQuestion,
            List<Draft> proposalDrafts,
            List<ToolRequest> toolRequests,
            boolean stopSuggestion,
            List<String> reasonCodes) {}

    private DittoOutputContract() {}

    @SuppressWarnings("unchecked")
    public static Parsed parse(Map<String, Object> raw) {
        if (raw == null) return invalid("empty");
        if (containsBanned(raw)) return invalid("banned-control-field");
        Object reply = raw.get("reply");
        if (!(reply instanceof String text) || text.isBlank()) return invalid("reply");
        List<Draft> drafts = new ArrayList<>();
        Object draftRaw = raw.get("proposalDrafts");
        if (draftRaw != null) {
            if (!(draftRaw instanceof List<?> list)) return invalid("proposalDrafts");
            for (Object item : list) {
                if (!(item instanceof Map<?, ?> map)) return invalid("proposalDraft");
                Map<String, Object> row = (Map<String, Object>) map;
                if (containsBanned(row)) return invalid("draft-control-field");
                String status = text(row.get("valueStatus"));
                String epistemic = text(row.get("epistemicState"));
                if ("USER_CONFIRMED".equalsIgnoreCase(status) || "ACTIVE".equalsIgnoreCase(status)) {
                    return invalid("draft-trusted-state");
                }
                if (epistemic.isBlank() || "USER_CONFIRMED".equalsIgnoreCase(epistemic)) {
                    return invalid("epistemic");
                }
                drafts.add(new Draft(
                        text(row.get("dimension")),
                        text(row.get("canonicalPredicate")),
                        row.get("value"),
                        status,
                        text(row.get("ownerScope")),
                        text(row.get("targetScope")),
                        epistemic.toUpperCase(Locale.ROOT),
                        stringList(row.get("evidenceMessageRefs")),
                        row.get("inferenceNote") == null ? null : String.valueOf(row.get("inferenceNote"))));
            }
        }
        List<ToolRequest> tools = new ArrayList<>();
        Object toolRaw = raw.get("toolRequests");
        if (toolRaw != null) {
            if (!(toolRaw instanceof List<?> list)) return invalid("toolRequests");
            for (Object item : list) {
                if (!(item instanceof Map<?, ?> map)) return invalid("toolRequest");
                Map<String, Object> row = (Map<String, Object>) map;
                Object args = row.get("arguments");
                Map<String, Object> arguments = args instanceof Map<?, ?> m ? (Map<String, Object>) m : Map.of();
                tools.add(new ToolRequest(text(row.get("name")), arguments));
            }
        }
        boolean stop = Boolean.TRUE.equals(raw.get("stopSuggestion"));
        return new Parsed(true, null, text, text(raw.get("clarificationTarget")),
                text(raw.get("clarificationQuestion")), List.copyOf(drafts), List.copyOf(tools),
                stop, stringList(raw.get("reasonCodes")));
    }

    private static boolean containsBanned(Map<String, Object> raw) {
        for (String key : raw.keySet()) {
            if (BANNED_KEYS.contains(key.toLowerCase(Locale.ROOT).replace("_", ""))) return true;
            Object value = raw.get(key);
            if (value instanceof String s && "USER_CONFIRMED".equalsIgnoreCase(s)) return true;
        }
        return false;
    }

    private static Parsed invalid(String failure) {
        return new Parsed(false, failure, "", "", "", List.of(), List.of(), false, List.of());
    }

    private static String text(Object value) {
        return value == null ? "" : String.valueOf(value).trim();
    }

    private static List<String> stringList(Object value) {
        if (!(value instanceof List<?> list)) return List.of();
        List<String> out = new ArrayList<>();
        for (Object item : list) {
            if (item != null) out.add(String.valueOf(item));
        }
        return List.copyOf(out);
    }

    public static Map<String, Object> fixture(
            String reply, String target, String question, List<Draft> drafts, List<ToolRequest> tools) {
        Map<String, Object> raw = new LinkedHashMap<>();
        raw.put("reply", reply);
        raw.put("clarificationTarget", target);
        raw.put("clarificationQuestion", question);
        raw.put("proposalDrafts", drafts);
        raw.put("toolRequests", tools);
        raw.put("stopSuggestion", false);
        raw.put("reasonCodes", List.of("OFFLINE_STUB"));
        return raw;
    }
}
