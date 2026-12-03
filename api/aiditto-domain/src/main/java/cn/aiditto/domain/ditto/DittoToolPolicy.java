package cn.aiditto.domain.ditto;

import java.util.Locale;
import java.util.Map;
import java.util.Set;

/** Read-only tool allowlist. Unknown names and owner overrides are rejected. */
public final class DittoToolPolicy {
    public static final Set<String> ALLOWED = Set.of(
            "read_own_knowledge",
            "read_own_session",
            "read_own_proposals");

    public record Decision(boolean allowed, String reasonCode) {}

    private DittoToolPolicy() {}

    public static Decision decide(String name, Map<String, Object> arguments, long authenticatedOwnerId) {
        String tool = name == null ? "" : name.trim().toLowerCase(Locale.ROOT);
        if (!ALLOWED.contains(tool)) {
            return new Decision(false, "TOOL_NOT_ALLOWED");
        }
        if (arguments != null) {
            for (String key : new String[] {"userId", "ownerUserId", "subjectUserId"}) {
                Object raw = arguments.get(key);
                if (raw == null) continue;
                long claimed;
                try {
                    claimed = Long.parseLong(String.valueOf(raw));
                } catch (NumberFormatException e) {
                    return new Decision(false, "TOOL_OWNER_OVERRIDE");
                }
                if (claimed != authenticatedOwnerId) {
                    return new Decision(false, "TOOL_OWNER_OVERRIDE");
                }
            }
        }
        return new Decision(true, "ALLOWED");
    }
}
