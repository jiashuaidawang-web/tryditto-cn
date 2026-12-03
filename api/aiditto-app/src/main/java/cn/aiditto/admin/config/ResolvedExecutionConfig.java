package cn.aiditto.admin.config;

import cn.aiditto.admin.support.AdminDigests;
import cn.aiditto.domain.common.DomainException;
import cn.aiditto.domain.common.ErrorCode;
import cn.aiditto.infra.json.Json;

import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Frozen execution settings for one ditto.chat turn.
 * {@code configDigest} is sha256 of the canonical field object and does not include itself.
 * LIVE is never a stored mode.
 */
public record ResolvedExecutionConfig(
        String taskType,
        String providerId,
        String providerVersion,
        String modelId,
        String modelVersion,
        String protocol,
        String routeVersion,
        String promptKey,
        String promptVersion,
        String promptDigest,
        String outputSchemaVersion,
        String budgetPolicyVersion,
        String executionMode,
        int timeoutMs,
        Map<String, Object> retryPolicy,
        String configDigest) {

    public ResolvedExecutionConfig {
        retryPolicy = copyRetry(retryPolicy);
    }

    public static ResolvedExecutionConfig seal(
            String taskType,
            String providerId,
            String providerVersion,
            String modelId,
            String modelVersion,
            String protocol,
            String routeVersion,
            String promptKey,
            String promptVersion,
            String promptDigest,
            String outputSchemaVersion,
            String budgetPolicyVersion,
            String executionMode,
            int timeoutMs,
            Map<String, Object> retryPolicy) {
        String mode = "LIVE".equalsIgnoreCase(executionMode) ? "DETERMINISTIC" : text(executionMode);
        Map<String, Object> fields = canonical(
                taskType, providerId, providerVersion, modelId, modelVersion, protocol, routeVersion,
                promptKey, promptVersion, promptDigest, outputSchemaVersion, budgetPolicyVersion,
                mode, timeoutMs, retryPolicy);
        String digest = AdminDigests.sha256Hex(Json.canonicalWrite(fields));
        return new ResolvedExecutionConfig(
                text(taskType), text(providerId), text(providerVersion), text(modelId), text(modelVersion),
                text(protocol), text(routeVersion), text(promptKey), text(promptVersion), text(promptDigest),
                text(outputSchemaVersion), text(budgetPolicyVersion), mode, timeoutMs,
                copyRetry(retryPolicy), digest);
    }

    /**
     * Rebuilds a turn's stored config. Does not read the current route.
     * A stored LIVE mode is coerced to DETERMINISTIC before the digest is checked.
     */
    public static ResolvedExecutionConfig fromStored(String json, String expectedDigest) {
        Map<String, Object> raw;
        try {
            raw = Json.readMap(json);
        } catch (RuntimeException ex) {
            throw new DomainException(ErrorCode.VALIDATION, "冻结执行配置无法读取");
        }
        if (raw == null) throw new DomainException(ErrorCode.VALIDATION, "冻结执行配置无法读取");
        String mode = text(raw.get("executionMode"));
        boolean live = "LIVE".equalsIgnoreCase(mode);
        if (live) mode = "DETERMINISTIC";
        int timeout = raw.get("timeoutMs") instanceof Number n ? n.intValue() : 30_000;
        ResolvedExecutionConfig sealed = seal(
                text(raw.get("taskType")),
                text(raw.get("providerId")),
                text(raw.get("providerVersion")),
                text(raw.get("modelId")),
                text(raw.get("modelVersion")),
                text(raw.get("protocol")),
                text(raw.get("routeVersion")),
                text(raw.get("promptKey")),
                text(raw.get("promptVersion")),
                text(raw.get("promptDigest")),
                text(raw.get("outputSchemaVersion")),
                text(raw.get("budgetPolicyVersion")),
                mode,
                timeout,
                retryOf(raw.get("retryPolicy")));
        if (!live) {
            assertDigest(text(raw.get("configDigest")), sealed.configDigest());
            assertDigest(expectedDigest == null ? "" : expectedDigest.trim(), sealed.configDigest());
        }
        return sealed;
    }

    public String json() {
        Map<String, Object> body = new LinkedHashMap<>(canonical(
                taskType, providerId, providerVersion, modelId, modelVersion, protocol, routeVersion,
                promptKey, promptVersion, promptDigest, outputSchemaVersion, budgetPolicyVersion,
                executionMode, timeoutMs, retryPolicy));
        body.put("configDigest", configDigest);
        return Json.write(body);
    }

    private static void assertDigest(String presented, String actual) {
        if (presented == null || presented.isBlank()) return;
        if (!presented.trim().equalsIgnoreCase(actual)) {
            throw new DomainException(ErrorCode.VALIDATION, "冻结执行配置摘要不一致");
        }
    }

    private static Map<String, Object> canonical(
            String taskType,
            String providerId,
            String providerVersion,
            String modelId,
            String modelVersion,
            String protocol,
            String routeVersion,
            String promptKey,
            String promptVersion,
            String promptDigest,
            String outputSchemaVersion,
            String budgetPolicyVersion,
            String executionMode,
            int timeoutMs,
            Map<String, Object> retryPolicy) {
        Map<String, Object> fields = new LinkedHashMap<>();
        fields.put("taskType", text(taskType));
        fields.put("providerId", text(providerId));
        fields.put("providerVersion", text(providerVersion));
        fields.put("modelId", text(modelId));
        fields.put("modelVersion", text(modelVersion));
        fields.put("protocol", text(protocol));
        fields.put("routeVersion", text(routeVersion));
        fields.put("promptKey", text(promptKey));
        fields.put("promptVersion", text(promptVersion));
        fields.put("promptDigest", text(promptDigest));
        fields.put("outputSchemaVersion", text(outputSchemaVersion));
        fields.put("budgetPolicyVersion", text(budgetPolicyVersion));
        fields.put("executionMode", text(executionMode));
        fields.put("timeoutMs", timeoutMs);
        fields.put("retryPolicy", copyRetry(retryPolicy));
        return fields;
    }

    @SuppressWarnings("unchecked")
    private static Map<String, Object> retryOf(Object raw) {
        if (!(raw instanceof Map<?, ?> map)) return Map.of();
        return copyRetry((Map<String, Object>) map);
    }

    private static Map<String, Object> copyRetry(Map<String, Object> retryPolicy) {
        if (retryPolicy == null || retryPolicy.isEmpty()) return Map.of();
        LinkedHashMap<String, Object> copy = new LinkedHashMap<>();
        for (Map.Entry<String, Object> entry : retryPolicy.entrySet()) {
            if (entry.getKey() != null && entry.getValue() != null) copy.put(entry.getKey(), entry.getValue());
        }
        return copy.isEmpty() ? Map.of() : Collections.unmodifiableMap(copy);
    }

    private static String text(Object value) {
        return value == null ? "" : String.valueOf(value).trim();
    }
}
