package cn.aiditto.gateway;

import cn.aiditto.ai.LlmCallLogger;
import cn.aiditto.ai.LlmGateway;
import cn.aiditto.ai.LlmProperties;
import cn.aiditto.ai.LlmRequest;
import cn.aiditto.ai.LlmResult;
import cn.aiditto.ai.MockLlmModel;
import org.junit.jupiter.api.Test;

import java.util.concurrent.atomic.AtomicLong;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

class ModelGatewayTest {
    @Test
    void mockCallAllowedWhenTaskAllowlisted() {
        ModelGateway gateway = gateway("mock", true, "relationship.assess,ditto.chat");
        LlmResult result = gateway.call(ModelTask.RELATIONSHIP_ASSESS,
                new LlmRequest("unit", "v1", "", "hello", 64, 0, true, true));
        assertThat(result.ok()).isTrue();
    }

    @Test
    void unknownTaskRejected() {
        ModelGateway gateway = gateway("mock", true, "ditto.chat");
        assertThatThrownBy(() -> gateway.call(ModelTask.RELATIONSHIP_ASSESS,
                new LlmRequest("unit", "v1", "", "hello", 64, 0, true, true)))
                .isInstanceOf(IllegalStateException.class)
                .hasMessageContaining("not allowed");
    }

    @Test
    void livePaidCallsFailClosedWhenKillSwitchOff() {
        ModelGateway gateway = gateway("live", false, "ditto.chat");
        assertThatThrownBy(() -> gateway.call(ModelTask.DITTO_CHAT,
                new LlmRequest("unit", "v1", "", "hello", 64, 0, true, true)))
                .isInstanceOf(IllegalStateException.class)
                .hasMessageContaining("paid model calls are disabled");
    }

    private static ModelGateway gateway(String mode, boolean paidEnabled, String allowed) {
        LlmProperties llmProps = new LlmProperties(mode, "http://primary", "key", "mock-primary",
                "", "", "", 1, 1_000L, 0L, 5, "", "");
        AtomicLong ids = new AtomicLong();
        LlmGateway llm = new LlmGateway(new MockLlmModel("mock-primary"), null,
                new LlmCallLogger.InMemory(), llmProps, s -> s != null && !s.isBlank(),
                ids::incrementAndGet, ms -> {});
        ModelGatewayProperties props = new ModelGatewayProperties();
        props.setPaidCallsEnabled(paidEnabled);
        props.setAllowedTasks(allowed);
        return new ModelGateway(llm, llmProps, props);
    }
}
