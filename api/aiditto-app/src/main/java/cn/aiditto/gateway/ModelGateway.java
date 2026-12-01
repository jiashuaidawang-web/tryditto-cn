package cn.aiditto.gateway;

import cn.aiditto.ai.LlmGateway;
import cn.aiditto.ai.LlmProperties;
import cn.aiditto.ai.LlmRequest;
import cn.aiditto.ai.LlmResult;

/**
 * Purpose-routed facade over {@link LlmGateway}. Does not choose a production model winner.
 * Paid live calls stay off unless {@code aiditto.model-gateway.paid-calls-enabled=true}.
 */
public final class ModelGateway {
    private final LlmGateway llm;
    private final LlmProperties llmProperties;
    private final ModelGatewayProperties props;

    public ModelGateway(LlmGateway llm, LlmProperties llmProperties, ModelGatewayProperties props) {
        this.llm = llm;
        this.llmProperties = llmProperties;
        this.props = props;
    }

    public LlmResult call(ModelTask task, LlmRequest request) {
        if (task == null) throw new IllegalArgumentException("task");
        if (request == null) throw new IllegalArgumentException("request");
        if (!props.allows(task)) {
            throw new IllegalStateException("model task not allowed: " + task.routeKey());
        }
        if (llmProperties.live() && !props.paidCallsEnabled()) {
            throw new IllegalStateException("paid model calls are disabled by model gateway");
        }
        String point = task.routeKey() + ":" + request.callPoint();
        LlmRequest routed = new LlmRequest(
                point,
                request.promptVersion(),
                request.system(),
                request.user(),
                request.maxTokens(),
                request.temperature(),
                request.jsonMode(),
                request.disableThinking());
        return llm.call(routed);
    }
}
