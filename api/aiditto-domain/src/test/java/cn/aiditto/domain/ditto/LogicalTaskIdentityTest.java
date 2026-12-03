package cn.aiditto.domain.ditto;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotEquals;

class LogicalTaskIdentityTest {

    @Test
    void sameInputAndContextReuseTheSameKey() {
        String first = LogicalTaskIdentity.key(7L, "a".repeat(64), "ditto-chat-prompt-1", "ditto-routing-1",
                "b".repeat(64), 3, "relationshipLooking", "ds_one");
        String second = LogicalTaskIdentity.key(7L, "a".repeat(64), "ditto-chat-prompt-1", "ditto-routing-1",
                "b".repeat(64), 3, "relationshipLooking", "ds_one");
        assertEquals(first, second);
        assertEquals(64, first.length());
        assertEquals("ditto-logical-task-2", LogicalTaskIdentity.VERSION);
    }

    @Test
    void differentTargetKnowledgeRevisionOrSessionChangeTheKey() {
        String baseline = LogicalTaskIdentity.key(7L, "a".repeat(64), "ditto-chat-prompt-1", "ditto-routing-1",
                "b".repeat(64), 3, "relationshipLooking", "ds_one");
        assertNotEquals(baseline, LogicalTaskIdentity.key(7L, "a".repeat(64), "ditto-chat-prompt-1", "ditto-routing-1",
                "b".repeat(64), 3, "firstDateBudget", "ds_one"));
        assertNotEquals(baseline, LogicalTaskIdentity.key(7L, "a".repeat(64), "ditto-chat-prompt-1", "ditto-routing-1",
                "b".repeat(64), 4, "relationshipLooking", "ds_one"));
        assertNotEquals(baseline, LogicalTaskIdentity.key(7L, "a".repeat(64), "ditto-chat-prompt-1", "ditto-routing-1",
                "b".repeat(64), 3, "relationshipLooking", "ds_two"));
        assertNotEquals(baseline, LogicalTaskIdentity.key(7L, "a".repeat(64), "ditto-chat-prompt-1", "ditto-routing-1",
                "c".repeat(64), 3, "relationshipLooking", "ds_one"));
    }
}
