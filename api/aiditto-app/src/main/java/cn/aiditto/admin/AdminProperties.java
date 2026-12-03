package cn.aiditto.admin;

import org.springframework.boot.context.properties.ConfigurationProperties;

import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.stream.Collectors;

@ConfigurationProperties(prefix = "aiditto.admin")
public class AdminProperties {
    private boolean bootstrapEnabled = false;
    private int sessionTtlHours = 8;
    private int maxLoginFailures = 5;
    private int lockoutMinutes = 15;
    private String allowedCredentialRefs = "DITTO_LONGCAT_API_KEY";
    /** ref=host pairs. A credential ref may be used only with its bound destination host. */
    private String allowedCredentialBindings = "DITTO_LONGCAT_API_KEY=api.longcat.chat";
    private String allowedProviderHosts = "api.longcat.chat";
    /** Extra HTTPS ports. 443 and the default port (-1) are always allowed. */
    private String allowedProviderPorts = "";
    private String bootstrapUsername = "";
    private String bootstrapPassword = "";
    private String environment = "";

    public boolean isBootstrapEnabled() {
        return bootstrapEnabled;
    }

    public void setBootstrapEnabled(boolean bootstrapEnabled) {
        this.bootstrapEnabled = bootstrapEnabled;
    }

    public boolean bootstrapEnabled() {
        return bootstrapEnabled;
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

    public int getMaxLoginFailures() {
        return maxLoginFailures;
    }

    public void setMaxLoginFailures(int maxLoginFailures) {
        this.maxLoginFailures = maxLoginFailures;
    }

    public int maxLoginFailures() {
        return Math.max(1, maxLoginFailures);
    }

    public int getLockoutMinutes() {
        return lockoutMinutes;
    }

    public void setLockoutMinutes(int lockoutMinutes) {
        this.lockoutMinutes = lockoutMinutes;
    }

    public int lockoutMinutes() {
        return Math.max(1, lockoutMinutes);
    }

    public String getAllowedCredentialRefs() {
        return allowedCredentialRefs;
    }

    public void setAllowedCredentialRefs(String allowedCredentialRefs) {
        this.allowedCredentialRefs = allowedCredentialRefs;
    }

    public Set<String> allowedCredentialRefs() {
        return split(allowedCredentialRefs);
    }

    public String getAllowedCredentialBindings() {
        return allowedCredentialBindings;
    }

    public void setAllowedCredentialBindings(String allowedCredentialBindings) {
        this.allowedCredentialBindings = allowedCredentialBindings;
    }

    /**
     * Static ref-to-host map. Values are destination hosts only.
     * This method does not read environment variables and never returns secret material.
     */
    public Map<String, String> credentialBindings() {
        Map<String, String> bindings = new LinkedHashMap<>();
        for (String part : split(allowedCredentialBindings)) {
            int eq = part.indexOf('=');
            if (eq <= 0 || eq >= part.length() - 1) continue;
            String ref = part.substring(0, eq).trim();
            String host = part.substring(eq + 1).trim().toLowerCase(Locale.ROOT);
            if (!ref.isEmpty() && !host.isEmpty()) bindings.put(ref, host);
        }
        return bindings;
    }

    public String getAllowedProviderHosts() {
        return allowedProviderHosts;
    }

    public void setAllowedProviderHosts(String allowedProviderHosts) {
        this.allowedProviderHosts = allowedProviderHosts;
    }

    public Set<String> allowedProviderHosts() {
        return split(allowedProviderHosts).stream()
                .map(h -> h.toLowerCase(Locale.ROOT))
                .collect(Collectors.toCollection(LinkedHashSet::new));
    }

    public String getAllowedProviderPorts() {
        return allowedProviderPorts;
    }

    public void setAllowedProviderPorts(String allowedProviderPorts) {
        this.allowedProviderPorts = allowedProviderPorts;
    }

    /** HTTPS ports accepted on a provider base URL. Always includes the default port and 443. */
    public Set<Integer> allowedProviderPorts() {
        Set<Integer> ports = new LinkedHashSet<>();
        ports.add(-1);
        ports.add(443);
        for (String part : split(allowedProviderPorts)) {
            try {
                ports.add(Integer.parseInt(part));
            } catch (NumberFormatException ignored) {
                // Ignore malformed entries; they never widen the default allowlist by themselves.
            }
        }
        return ports;
    }

    public String getBootstrapUsername() {
        return bootstrapUsername;
    }

    public void setBootstrapUsername(String bootstrapUsername) {
        this.bootstrapUsername = bootstrapUsername;
    }

    public String bootstrapUsername() {
        return bootstrapUsername == null ? "" : bootstrapUsername.trim();
    }

    public String getBootstrapPassword() {
        return bootstrapPassword;
    }

    public void setBootstrapPassword(String bootstrapPassword) {
        this.bootstrapPassword = bootstrapPassword;
    }

    public String bootstrapPassword() {
        return bootstrapPassword == null ? "" : bootstrapPassword;
    }

    public String getEnvironment() {
        return environment;
    }

    public void setEnvironment(String environment) {
        this.environment = environment;
    }

    public String environment() {
        if (environment != null && !environment.isBlank()) return environment.trim().toLowerCase(Locale.ROOT);
        return "";
    }

    private static Set<String> split(String raw) {
        if (raw == null || raw.isBlank()) return Set.of();
        return Arrays.stream(raw.split(","))
                .map(String::trim)
                .filter(s -> !s.isEmpty())
                .collect(Collectors.toCollection(LinkedHashSet::new));
    }
}
