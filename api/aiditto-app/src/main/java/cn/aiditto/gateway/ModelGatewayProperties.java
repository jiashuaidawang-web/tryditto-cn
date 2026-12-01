package cn.aiditto.gateway;

import org.springframework.boot.context.properties.ConfigurationProperties;

import java.util.Arrays;
import java.util.LinkedHashSet;
import java.util.Locale;
import java.util.Set;
import java.util.stream.Collectors;

/**
 * Purpose allowlist and paid-call kill switch for the V5 Model Gateway facade.
 * Default denies paid live calls until explicitly enabled.
 */
@ConfigurationProperties(prefix = "aiditto.model-gateway")
public class ModelGatewayProperties {
    private boolean paidCallsEnabled = false;
    private String allowedTasks = "knowledge.extract,ditto.chat,relationship.assess,date.suggest,feedback.understand,evidence.review";

    public boolean paidCallsEnabled() {
        return paidCallsEnabled;
    }

    public void setPaidCallsEnabled(boolean paidCallsEnabled) {
        this.paidCallsEnabled = paidCallsEnabled;
    }

    public String getAllowedTasks() {
        return allowedTasks;
    }

    public void setAllowedTasks(String allowedTasks) {
        this.allowedTasks = allowedTasks;
    }

    public Set<String> allowedTaskKeys() {
        if (allowedTasks == null || allowedTasks.isBlank()) return Set.of();
        return Arrays.stream(allowedTasks.split(","))
                .map(s -> s.trim().toLowerCase(Locale.ROOT))
                .filter(s -> !s.isEmpty())
                .collect(Collectors.toCollection(LinkedHashSet::new));
    }

    public boolean allows(ModelTask task) {
        return task != null && allowedTaskKeys().contains(task.routeKey().toLowerCase(Locale.ROOT));
    }
}
