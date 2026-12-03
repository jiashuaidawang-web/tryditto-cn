package cn.aiditto.admin.config;

import cn.aiditto.ditto.DittoProperties;
import cn.aiditto.infra.json.Json;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

import java.util.Map;
import java.util.Optional;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Loads PUBLISHED admin config versions. Drafts never affect runtime.
 * Falls back to {@link DittoProperties} when no published value exists.
 */
@Service
public class RuntimeConfigResolver {
    public static final String KEY_MAX_TURNS = "ditto.message.max_turns";
    public static final String KEY_MAX_TOOL_CALLS = "ditto.message.max_tool_calls";
    public static final String KEY_NEW_SESSIONS = "ditto.message.new_sessions_allowed";
    public static final String KEY_EXEC_MODE = "ditto.message.execution_mode_policy";

    private final JdbcTemplate jdbc;
    private final DittoProperties dittoDefaults;
    private final ConcurrentHashMap<String, Optional<Published>> cache = new ConcurrentHashMap<>();

    public RuntimeConfigResolver(JdbcTemplate jdbc, DittoProperties dittoDefaults) {
        this.jdbc = jdbc;
        this.dittoDefaults = dittoDefaults;
    }

    public int maxTurns() {
        return intValue(KEY_MAX_TURNS, dittoDefaults.maxTurns(), 1, 32);
    }

    public int maxToolCalls() {
        return intValue(KEY_MAX_TOOL_CALLS, dittoDefaults.maxToolCalls(), 0, 8);
    }

    public boolean newSessionsAllowed() {
        return boolValue(KEY_NEW_SESSIONS, true);
    }

    public Optional<Map<String, Object>> effective(String configKey) {
        return load(configKey).map(p -> Map.of(
                "configKey", configKey,
                "version", p.version(),
                "payload", p.payload(),
                "status", "PUBLISHED"));
    }

    public void invalidate(String configKey) {
        if (configKey == null) cache.clear();
        else cache.remove(configKey);
    }

    public void clearCache() {
        cache.clear();
    }

    private int intValue(String key, int fallback, int min, int max) {
        return load(key).map(p -> {
            Object v = p.payload().get("value");
            if (v instanceof Number n) return clamp(n.intValue(), min, max);
            if (v != null) {
                try {
                    return clamp(Integer.parseInt(String.valueOf(v)), min, max);
                } catch (NumberFormatException ignored) {
                    return fallback;
                }
            }
            return fallback;
        }).orElse(fallback);
    }

    private boolean boolValue(String key, boolean fallback) {
        return load(key).map(p -> {
            Object v = p.payload().get("value");
            if (v instanceof Boolean b) return b;
            if (v != null) return Boolean.parseBoolean(String.valueOf(v));
            return fallback;
        }).orElse(fallback);
    }

    private Optional<Published> load(String key) {
        return cache.computeIfAbsent(key, this::loadFromDb);
    }

    private Optional<Published> loadFromDb(String key) {
        Integer current = jdbc.query("""
                SELECT current_version FROM v5_admin_config_item WHERE config_key = ?
                """, rs -> rs.next() ? (Integer) rs.getObject(1) : null, key);
        if (current == null) return Optional.empty();
        return jdbc.query("""
                SELECT version, payload::text FROM v5_admin_config_version
                 WHERE config_key = ? AND version = ? AND status = 'PUBLISHED'
                """, rs -> {
            if (!rs.next()) return Optional.<Published>empty();
            Map<String, Object> payload = Json.readMap(rs.getString(2));
            return Optional.of(new Published(rs.getInt(1), payload));
        }, key, current);
    }

    private static int clamp(int v, int min, int max) {
        return Math.max(min, Math.min(max, v));
    }

    private record Published(int version, Map<String, Object> payload) {}
}
