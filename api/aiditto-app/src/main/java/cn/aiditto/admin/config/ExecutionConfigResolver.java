package cn.aiditto.admin.config;

import cn.aiditto.admin.support.AdminDigests;
import cn.aiditto.ditto.DittoProperties;
import cn.aiditto.ditto.PromptRegistry;
import cn.aiditto.domain.common.DomainException;
import cn.aiditto.domain.common.ErrorCode;
import cn.aiditto.domain.ditto.DittoToolPolicy;
import cn.aiditto.infra.json.Json;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.Set;

/**
 * Resolves a published ditto.chat route into a frozen config.
 * PromptRegistry.SYSTEM, {@link DittoToolPolicy#ALLOWED}, and the M1–M3 gates
 * (consent, export, budget, no live call, no match publish) stay in code.
 * An admin prompt body may only contribute an overlay digest.
 */
@Service
public class ExecutionConfigResolver {
    public static final String TASK_DITTO_CHAT = "ditto.chat";
    private static final Set<String> IMPLEMENTED = Set.of("OPENAI_CHAT_COMPLETIONS");

    private final JdbcTemplate jdbc;
    private final RuntimeConfigResolver runtime;
    private final DittoProperties properties;

    public ExecutionConfigResolver(JdbcTemplate jdbc, RuntimeConfigResolver runtime, DittoProperties properties) {
        this.jdbc = jdbc;
        this.runtime = runtime;
        this.properties = properties;
    }

    public ResolvedExecutionConfig resolveForNewTask(String taskType) {
        if (!TASK_DITTO_CHAT.equals(taskType)) {
            throw new DomainException(ErrorCode.NOT_IMPLEMENTED, "仅 ditto.chat 可执行");
        }
        List<Map<String, Object>> routes = jdbc.queryForList("""
                SELECT route_id, task_type, provider_version, model_version, protocol, prompt_version,
                       output_schema_version, budget_policy_version,
                       allowed_execution_modes::text AS allowed_execution_modes,
                       timeout_ms, retry_policy::text AS retry_policy, version, status
                  FROM v5_admin_model_route
                 WHERE task_type = ? AND status = 'PUBLISHED'
                """, taskType);
        if (routes.isEmpty()) {
            return floor(intersect(List.of("DETERMINISTIC", "OFFLINE_STUB")));
        }
        if (routes.size() != 1) {
            throw new DomainException(ErrorCode.VALIDATION, "同一任务存在多条已发布路由");
        }
        return fromPublishedRoute(routes.get(0));
    }

    /**
     * Historical turn. Loads the stored JSON only. Does not read the current route.
     */
    public ResolvedExecutionConfig resolveFrozen(String configDigest, String storedJson) {
        boolean noJson = storedJson == null || storedJson.isBlank();
        boolean noDigest = configDigest == null || configDigest.isBlank();
        if (noJson && noDigest) return floor("DETERMINISTIC");
        if (noJson) throw new DomainException(ErrorCode.VALIDATION, "冻结执行配置缺失");
        return ResolvedExecutionConfig.fromStored(storedJson, configDigest);
    }

    /**
     * Keeps frozen provider/model/prompt/route identity, but rebinds executionMode to the
     * current process preference within DETERMINISTIC|OFFLINE_STUB. LIVE stays impossible.
     * Used for new turns on an already-frozen session so OFFLINE_STUB can still be armed
     * after open. Retries must keep calling {@link #resolveFrozen} instead.
     */
    public ResolvedExecutionConfig rebindMode(ResolvedExecutionConfig base) {
        if (base == null) return resolveForNewTask(TASK_DITTO_CHAT);
        String mode = intersect(List.of("DETERMINISTIC", "OFFLINE_STUB"));
        return ResolvedExecutionConfig.seal(
                base.taskType(),
                base.providerId(),
                base.providerVersion(),
                base.modelId(),
                base.modelVersion(),
                base.protocol(),
                base.routeVersion(),
                base.promptKey(),
                base.promptVersion(),
                base.promptDigest(),
                base.outputSchemaVersion(),
                base.budgetPolicyVersion(),
                mode,
                base.timeoutMs(),
                base.retryPolicy());
    }

    /**
     * Draft or publish writes: a non-blank version string must name a real row.
     */
    public void assertKnownVersions(String providerVersion, String modelVersion, String promptVersion,
                                    String schemaVersion) {
        if (present(providerVersion) && !providerKnown(providerVersion)) {
            throw DomainException.invalid("providerVersion", "未知 provider 版本");
        }
        if (present(modelVersion) && !modelKnown(modelVersion)) {
            throw DomainException.invalid("modelVersion", "未知 model 版本");
        }
        if (present(promptVersion) && !promptKnown(promptVersion)) {
            throw DomainException.invalid("promptVersion", "未知 prompt 版本");
        }
        if (present(schemaVersion) && !schemaKnown(schemaVersion)) {
            throw DomainException.invalid("outputSchemaVersion", "未知 schema 版本");
        }
    }

    /**
     * Publish-time check. Referenced provider/model revisions and prompt/schema/budget
     * versions must already be legally published. NOT_IMPLEMENTED is not executable.
     */
    public void requireExecutableReferences(String providerVersion, String modelVersion, String protocol,
                                            String promptVersion, String schemaVersion, String budgetPolicyVersion) {
        String proto = protocol == null ? "" : protocol.trim().toUpperCase(Locale.ROOT);
        if (proto.isBlank() || "NOT_IMPLEMENTED".equals(proto) || !IMPLEMENTED.contains(proto)) {
            throw DomainException.invalid("protocol", "未实现协议不能发布为可执行路由");
        }
        Map<String, Object> provider = requireProvider(providerVersion, true);
        Map<String, Object> model = requireModel(modelVersion, true);
        String modelProtocol = text(model.get("protocol_binding")).toUpperCase(Locale.ROOT);
        if (!IMPLEMENTED.contains(modelProtocol)) {
            throw DomainException.invalid("modelVersion", "模型协议未实现，不能作为可执行版本");
        }
        if (!proto.equals(modelProtocol)) {
            throw DomainException.invalid("protocol", "路由协议与模型修订不一致");
        }
        if (!protocolsContain(provider.get("protocol_types"), proto)) {
            throw DomainException.invalid("providerVersion", "provider 修订未声明该协议");
        }
        requirePrompt(promptVersion, true);
        requireSchema(schemaVersion);
        requireBudget(budgetPolicyVersion, true);
    }

    private ResolvedExecutionConfig fromPublishedRoute(Map<String, Object> route) {
        String protocol = text(route.get("protocol")).toUpperCase(Locale.ROOT);
        String providerVersion = text(route.get("provider_version"));
        String modelVersion = text(route.get("model_version"));
        String promptVersion = text(route.get("prompt_version"));
        String schemaVersion = text(route.get("output_schema_version"));
        String budgetVersion = text(route.get("budget_policy_version"));
        requireExecutableReferences(providerVersion, modelVersion, protocol, promptVersion, schemaVersion, budgetVersion);
        Map<String, Object> provider = requireProvider(providerVersion, true);
        Map<String, Object> model = requireModel(modelVersion, true);
        Map<String, Object> prompt = requirePrompt(promptVersion, true);
        String mode = intersect(readModes(text(route.get("allowed_execution_modes"))));
        int timeout = route.get("timeout_ms") instanceof Number n ? n.intValue() : 30_000;
        String providerId = text(provider.get("provider_id"));
        int providerRevision = number(provider.get("revision"));
        String overlay = text(prompt.get("body_digest"));
        return ResolvedExecutionConfig.seal(
                TASK_DITTO_CHAT,
                providerId,
                providerId + "@" + providerRevision,
                text(model.get("model_id")),
                text(model.get("model_version")),
                protocol,
                String.valueOf(number(route.get("version"))),
                text(prompt.get("prompt_key")),
                text(prompt.get("version")),
                boundPromptDigest(overlay),
                schemaVersion,
                budgetVersion,
                mode,
                timeout,
                readRetry(text(route.get("retry_policy"))));
    }

    private ResolvedExecutionConfig floor(String mode) {
        boolean stub = "OFFLINE_STUB".equals(mode);
        return ResolvedExecutionConfig.seal(
                TASK_DITTO_CHAT,
                stub ? "offline-stub" : "none",
                "none",
                stub ? "offline-stub" : "none",
                stub ? PromptRegistry.STUB_MODEL_VERSION : PromptRegistry.MODEL_VERSION_NONE,
                "NONE",
                PromptRegistry.ROUTING,
                PromptRegistry.KEY,
                PromptRegistry.VERSION,
                boundPromptDigest(""),
                PromptRegistry.OUTPUT_SCHEMA,
                "none",
                mode,
                30_000,
                Map.of());
    }

    /**
     * Process preference intersected with the published runtime policy and the route allowlist.
     * LIVE is dropped. OFFLINE_STUB wins only when every allowlist still contains it.
     */
    private String intersect(List<String> routeModes) {
        LinkedHashSet<String> allowed = new LinkedHashSet<>();
        for (String mode : routeModes) {
            String upper = mode == null ? "" : mode.trim().toUpperCase(Locale.ROOT);
            if ("DETERMINISTIC".equals(upper) || "OFFLINE_STUB".equals(upper)) allowed.add(upper);
        }
        Set<String> policy = runtimeModes();
        if (policy != null) allowed.retainAll(policy);
        if (!allowed.contains("DETERMINISTIC")) allowed.add("DETERMINISTIC");
        String process = properties.executionMode().trim().toUpperCase(Locale.ROOT);
        if ("OFFLINE_STUB".equals(process) && allowed.contains("OFFLINE_STUB")) return "OFFLINE_STUB";
        return "DETERMINISTIC";
    }

    private Set<String> runtimeModes() {
        Optional<Map<String, Object>> effective = runtime.effective(RuntimeConfigResolver.KEY_EXEC_MODE);
        if (effective.isEmpty()) return null;
        Object status = effective.get().get("status");
        if (!"PUBLISHED".equals(status)) return Set.of("DETERMINISTIC");
        Object payload = effective.get().get("payload");
        if (!(payload instanceof Map<?, ?> map)) return null;
        List<String> listed = extractModes(map);
        if (listed.isEmpty()) return null;
        LinkedHashSet<String> out = new LinkedHashSet<>();
        for (String mode : listed) {
            if ("DETERMINISTIC".equals(mode) || "OFFLINE_STUB".equals(mode)) out.add(mode);
        }
        return out.isEmpty() ? Set.of("DETERMINISTIC") : out;
    }

    @SuppressWarnings("unchecked")
    private static List<String> extractModes(Map<?, ?> payload) {
        Object direct = first(payload.get("allowedModes"), payload.get("allowedExecutionModes"));
        if (direct == null && payload.get("value") instanceof Map<?, ?> nested) {
            direct = first(nested.get("allowedModes"), nested.get("allowedExecutionModes"));
        }
        if (!(direct instanceof List<?> list)) return List.of();
        List<String> out = new ArrayList<>();
        for (Object item : list) {
            if (item != null) out.add(String.valueOf(item).trim().toUpperCase(Locale.ROOT));
        }
        return out;
    }

    private static Object first(Object a, Object b) {
        return a != null ? a : b;
    }

    /**
     * Overlay digest is mixed into the code floor. It cannot replace the system instruction
     * or drop a tool from {@link DittoToolPolicy#ALLOWED}.
     */
    static String boundPromptDigest(String overlayDigest) {
        List<String> tools = new ArrayList<>(DittoToolPolicy.ALLOWED);
        tools.sort(String::compareTo);
        Map<String, Object> binding = new LinkedHashMap<>();
        binding.put("systemDigest", PromptRegistry.systemInstructionDigest());
        binding.put("toolAllowlist", tools);
        binding.put("overlayDigest", overlayDigest == null ? "" : overlayDigest.trim().toLowerCase(Locale.ROOT));
        binding.put("gates", List.of("M1", "M2", "M3"));
        return AdminDigests.sha256Hex(Json.canonicalWrite(binding));
    }

    private Map<String, Object> requireProvider(String ref, boolean publishedOnly) {
        if (!present(ref)) throw DomainException.invalid("providerVersion", "未知 provider 版本");
        List<Map<String, Object>> rows = lookupProvider(ref);
        List<Map<String, Object>> legal = legalRevisions(rows, publishedOnly);
        if (legal.size() != 1) {
            throw DomainException.invalid("providerVersion", "未知或未发布的 provider 版本");
        }
        return legal.get(0);
    }

    private Map<String, Object> requireModel(String ref, boolean publishedOnly) {
        if (!present(ref)) throw DomainException.invalid("modelVersion", "未知 model 版本");
        List<Map<String, Object>> legal = legalRevisions(lookupModel(ref), publishedOnly);
        if (legal.size() > 1) {
            List<Map<String, Object>> published = new ArrayList<>();
            for (Map<String, Object> row : legal) {
                if ("PUBLISHED".equals(text(row.get("status")))) published.add(row);
            }
            if (published.size() == 1) return published.get(0);
            throw DomainException.invalid("modelVersion", "model 版本不唯一");
        }
        if (legal.isEmpty()) throw DomainException.invalid("modelVersion", "未知或未发布的 model 版本");
        return legal.get(0);
    }

    private Map<String, Object> requirePrompt(String version, boolean publishedOnly) {
        if (!present(version)) throw DomainException.invalid("promptVersion", "未知 prompt 版本");
        List<Map<String, Object>> rows = jdbc.queryForList("""
                SELECT prompt_key, version, body_digest, status, task_type
                  FROM v5_admin_prompt_version
                 WHERE version = ? OR prompt_key || '@' || version = ?
                """, version, version);
        List<Map<String, Object>> legal = new ArrayList<>();
        for (Map<String, Object> row : rows) {
            String status = text(row.get("status"));
            if ("PUBLISHED".equals(status) || (!publishedOnly && "SUPERSEDED".equals(status))) legal.add(row);
        }
        if (legal.isEmpty()) throw DomainException.invalid("promptVersion", "未知或未发布的 prompt 版本");
        for (Map<String, Object> row : legal) {
            if (TASK_DITTO_CHAT.equals(text(row.get("prompt_key")))) return row;
        }
        if (legal.size() == 1) return legal.get(0);
        throw DomainException.invalid("promptVersion", "prompt 版本不唯一");
    }

    private void requireSchema(String version) {
        if (!schemaKnown(version)) throw DomainException.invalid("outputSchemaVersion", "未知 schema 版本");
    }

    private void requireBudget(String ref, boolean publishedOnly) {
        if (!present(ref) || "none".equalsIgnoreCase(ref)) {
            throw DomainException.invalid("budgetPolicyVersion", "未知 budget policy 版本");
        }
        int at = ref.lastIndexOf('@');
        if (at <= 0 || at == ref.length() - 1) {
            throw DomainException.invalid("budgetPolicyVersion", "未知 budget policy 版本");
        }
        String policyId = ref.substring(0, at);
        int version;
        try {
            version = Integer.parseInt(ref.substring(at + 1));
        } catch (NumberFormatException ex) {
            throw DomainException.invalid("budgetPolicyVersion", "未知 budget policy 版本");
        }
        Integer count = jdbc.queryForObject("""
                SELECT COUNT(*) FROM v5_admin_budget_policy
                 WHERE policy_id = ? AND version = ?
                   AND status IN ('PUBLISHED', 'SUPERSEDED')
                """, Integer.class, policyId, version);
        if (publishedOnly) {
            count = jdbc.queryForObject("""
                    SELECT COUNT(*) FROM v5_admin_budget_policy
                     WHERE policy_id = ? AND version = ? AND status = 'PUBLISHED'
                    """, Integer.class, policyId, version);
        }
        if (count == null || count == 0) {
            throw DomainException.invalid("budgetPolicyVersion", "未知或未发布的 budget policy 版本");
        }
    }

    private List<Map<String, Object>> lookupProvider(String ref) {
        if (ref.contains("@")) {
            String id = ref.substring(0, ref.indexOf('@'));
            Integer revision = tryInt(ref.substring(ref.indexOf('@') + 1));
            if (revision == null) return List.of();
            return jdbc.queryForList("""
                    SELECT * FROM v5_admin_provider_revision
                     WHERE provider_id = ? AND revision = ?
                    """, id, revision);
        }
        if (ref.matches("(?i)^[0-9a-f]{64}$")) {
            return jdbc.queryForList("""
                    SELECT * FROM v5_admin_provider_revision WHERE lower(trim(digest)) = lower(?)
                    """, ref);
        }
        return jdbc.queryForList("""
                SELECT * FROM v5_admin_provider_revision
                 WHERE provider_id = ? AND status = 'PUBLISHED'
                """, ref);
    }

    private List<Map<String, Object>> lookupModel(String ref) {
        if (ref.contains("@")) {
            String id = ref.substring(0, ref.indexOf('@'));
            Integer revision = tryInt(ref.substring(ref.indexOf('@') + 1));
            if (revision == null) return List.of();
            return jdbc.queryForList("""
                    SELECT * FROM v5_admin_model_revision WHERE model_id = ? AND revision = ?
                    """, id, revision);
        }
        if (ref.matches("(?i)^[0-9a-f]{64}$")) {
            return jdbc.queryForList("""
                    SELECT * FROM v5_admin_model_revision WHERE lower(trim(digest)) = lower(?)
                    """, ref);
        }
        return jdbc.queryForList("""
                SELECT * FROM v5_admin_model_revision
                 WHERE model_id = ? OR model_version = ?
                """, ref, ref);
    }

    private static List<Map<String, Object>> legalRevisions(List<Map<String, Object>> rows, boolean publishedOnly) {
        List<Map<String, Object>> legal = new ArrayList<>();
        for (Map<String, Object> row : rows) {
            String status = text(row.get("status"));
            if ("PUBLISHED".equals(status) || (!publishedOnly && "SUPERSEDED".equals(status))) legal.add(row);
        }
        return legal;
    }

    private boolean providerKnown(String ref) {
        if (ref.contains("@")) {
            String id = ref.substring(0, ref.indexOf('@'));
            Integer revision = tryInt(ref.substring(ref.indexOf('@') + 1));
            if (revision == null) return false;
            return count("""
                    SELECT COUNT(*) FROM v5_admin_provider_revision WHERE provider_id = ? AND revision = ?
                    """, id, revision) > 0;
        }
        if (count("SELECT COUNT(*) FROM v5_admin_provider WHERE provider_id = ?", ref) > 0) return true;
        return count("SELECT COUNT(*) FROM v5_admin_provider_revision WHERE provider_id = ?", ref) > 0;
    }

    private boolean modelKnown(String ref) {
        if (ref.contains("@")) {
            String id = ref.substring(0, ref.indexOf('@'));
            Integer revision = tryInt(ref.substring(ref.indexOf('@') + 1));
            if (revision == null) return false;
            return count("""
                    SELECT COUNT(*) FROM v5_admin_model_revision WHERE model_id = ? AND revision = ?
                    """, id, revision) > 0;
        }
        if (count("SELECT COUNT(*) FROM v5_admin_model WHERE model_id = ? OR model_version = ?", ref, ref) > 0) {
            return true;
        }
        return count("""
                SELECT COUNT(*) FROM v5_admin_model_revision WHERE model_id = ? OR model_version = ?
                """, ref, ref) > 0;
    }

    private boolean promptKnown(String version) {
        return count("""
                SELECT COUNT(*) FROM v5_admin_prompt_version
                 WHERE version = ? OR prompt_key || '@' || version = ?
                """, version, version) > 0;
    }

    private boolean schemaKnown(String version) {
        if (!present(version)) return false;
        return count("""
                SELECT COUNT(*) FROM v5_admin_output_schema
                 WHERE version = ? OR schema_id = ? OR schema_id || '@' || version = ?
                """, version, version, version) > 0;
    }

    private int count(String sql, Object... args) {
        Integer n = jdbc.queryForObject(sql, Integer.class, args);
        return n == null ? 0 : n;
    }

    private static boolean protocolsContain(Object raw, String protocol) {
        String text = jsonText(raw);
        try {
            Object parsed = Json.readPlain(text);
            if (parsed instanceof List<?> list) {
                for (Object item : list) {
                    if (protocol.equalsIgnoreCase(String.valueOf(item))) return true;
                }
                return false;
            }
        } catch (RuntimeException ignored) {
            // Fall through to a textual contains check for driver-specific JSON values.
        }
        return text.toUpperCase(Locale.ROOT).contains(protocol);
    }

    private static String jsonText(Object raw) {
        if (raw == null) return "[]";
        String as = String.valueOf(raw).trim();
        if (as.startsWith("[") || as.startsWith("{")) return as;
        return Json.write(raw);
    }

    private static List<String> readModes(String json) {
        if (json == null || json.isBlank()) return List.of("DETERMINISTIC", "OFFLINE_STUB");
        try {
            Object parsed = Json.readPlain(json);
            if (parsed instanceof List<?> list) {
                List<String> out = new ArrayList<>();
                for (Object item : list) out.add(String.valueOf(item));
                return out;
            }
        } catch (RuntimeException ignored) {
            return List.of("DETERMINISTIC");
        }
        return List.of("DETERMINISTIC");
    }

    private static Map<String, Object> readRetry(String json) {
        if (json == null || json.isBlank()) return Map.of();
        try {
            return Json.readMap(json);
        } catch (RuntimeException ex) {
            return Map.of();
        }
    }

    private static boolean present(String value) {
        return value != null && !value.isBlank();
    }

    private static String text(Object value) {
        return value == null ? "" : String.valueOf(value).trim();
    }

    private static int number(Object value) {
        if (value instanceof Number n) return n.intValue();
        return Integer.parseInt(String.valueOf(value).trim());
    }

    private static Integer tryInt(String raw) {
        try {
            return Integer.parseInt(raw.trim());
        } catch (NumberFormatException ex) {
            return null;
        }
    }
}
