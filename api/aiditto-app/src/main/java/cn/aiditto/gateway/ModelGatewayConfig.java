package cn.aiditto.gateway;

import cn.aiditto.ai.LlmGateway;
import cn.aiditto.ai.LlmProperties;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration
@EnableConfigurationProperties(ModelGatewayProperties.class)
public class ModelGatewayConfig {
    @Bean
    ModelGateway modelGateway(LlmGateway llm, LlmProperties llmProperties, ModelGatewayProperties props) {
        return new ModelGateway(llm, llmProperties, props);
    }
}
