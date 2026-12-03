package cn.aiditto.ditto;

import cn.aiditto.domain.knowledge.KnowledgeDigests;

/**
 * Versioned prompt for ditto.chat. The text is a control instruction.
 * User messages are never copied into it. Presence is not semantic acceptance.
 */
public final class PromptRegistry {
    public static final String KEY = "ditto.chat";
    public static final String VERSION = "ditto-chat-prompt-1";
    public static final String OUTPUT_SCHEMA = "ditto-output-1";
    public static final String CONTEXT_POLICY = "ditto-context-policy-1";
    public static final String ROUTING = "ditto-routing-1";
    public static final String MODEL_VERSION_NONE = "none";
    public static final String STUB_MODEL_VERSION = "offline-stub-1";

    static final String SYSTEM = """
            You help understand only the current user.
            Stay on the single clarification target.
            Separate observed facts from inferences.
            UNKNOWN is allowed and must stay unknown.
            Do not invent the user's words.
            Do not confirm, authorize, or accept on the user's behalf.
            Do not publish a match.
            Do not read another person's profile.
            Do not change hard boundaries.
            Proposal drafts need evidence message references.
            Do not request hidden tools or secrets.
            """;

    private PromptRegistry() {}

    public static String systemInstructionDigest() {
        return KnowledgeDigests.sha256Hex(SYSTEM);
    }
}
