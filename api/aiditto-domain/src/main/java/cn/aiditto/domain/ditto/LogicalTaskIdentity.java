package cn.aiditto.domain.ditto;

import cn.aiditto.domain.knowledge.KnowledgeDigests;

/**
 * Versioned logical-task identity for Message Ditto budget and retry reuse.
 * v1 hashed only task type, subject, purpose, input digest, prompt, and routing.
 * v2 also binds context digest, knowledge revision, clarification target, and session.
 * Historical v1 rows are not rewritten; new reservations use {@link #VERSION}.
 */
public final class LogicalTaskIdentity {
    /** Current algorithm. Changing the bound fields requires a new version string. */
    public static final String VERSION = "ditto-logical-task-2";
    public static final String TASK_TYPE = "ditto.chat";
    public static final String PURPOSE = "ONBOARDING_EXTEND";

    private LogicalTaskIdentity() {}

    public static String key(
            long subjectUserId,
            String inputDigest,
            String promptVersion,
            String routingVersion,
            String contextDigest,
            int knowledgeRevision,
            String clarificationTarget,
            String sessionId) {
        return KnowledgeDigests.sha256Hex(String.join("\n",
                VERSION,
                TASK_TYPE,
                Long.toString(subjectUserId),
                PURPOSE,
                nullToEmpty(inputDigest),
                nullToEmpty(promptVersion),
                nullToEmpty(routingVersion),
                nullToEmpty(contextDigest),
                Integer.toString(knowledgeRevision),
                nullToEmpty(clarificationTarget),
                nullToEmpty(sessionId)));
    }

    private static String nullToEmpty(String value) {
        return value == null ? "" : value.trim();
    }
}
