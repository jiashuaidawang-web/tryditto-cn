package cn.aiditto.ditto;

import org.springframework.boot.context.properties.ConfigurationProperties;

/**
 * Development and test controls for Message Ditto.
 * Turn caps and the execution mode are not a production budget or model policy.
 */
@ConfigurationProperties(prefix = "aiditto.ditto")
public class DittoProperties {
    private String executionMode = "DETERMINISTIC";
    private int maxTurns = 8;
    private int maxToolCalls = 2;
    private int sessionTtlHours = 168;
    private boolean gatewayProbeEnabled = false;
    private int reserveTokens = 200;

    public String getExecutionMode() {
        return executionMode;
    }

    public void setExecutionMode(String executionMode) {
        this.executionMode = executionMode;
    }

    public String executionMode() {
        return executionMode == null || executionMode.isBlank() ? "DETERMINISTIC" : executionMode.trim();
    }

    public int getMaxTurns() {
        return maxTurns;
    }

    public void setMaxTurns(int maxTurns) {
        this.maxTurns = maxTurns;
    }

    public int maxTurns() {
        return Math.max(1, maxTurns);
    }

    public int getMaxToolCalls() {
        return maxToolCalls;
    }

    public void setMaxToolCalls(int maxToolCalls) {
        this.maxToolCalls = maxToolCalls;
    }

    public int maxToolCalls() {
        return Math.max(1, maxToolCalls);
    }

    public int getSessionTtlHours() {
        return sessionTtlHours;
    }

    public void setSessionTtlHours(int sessionTtlHours) {
        this.sessionTtlHours = sessionTtlHours;
    }

    public int sessionTtlHours() {
        return Math.max(1, sessionTtlHours);
    }

    public boolean isGatewayProbeEnabled() {
        return gatewayProbeEnabled;
    }

    public void setGatewayProbeEnabled(boolean gatewayProbeEnabled) {
        this.gatewayProbeEnabled = gatewayProbeEnabled;
    }

    public int getReserveTokens() {
        return reserveTokens;
    }

    public void setReserveTokens(int reserveTokens) {
        this.reserveTokens = reserveTokens;
    }

    public int reserveTokens() {
        return Math.max(1, reserveTokens);
    }
}
