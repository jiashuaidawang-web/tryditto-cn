package cn.aiditto.ditto;

import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.context.annotation.Configuration;

@Configuration
@EnableConfigurationProperties(DittoProperties.class)
public class DittoConfig {
}
