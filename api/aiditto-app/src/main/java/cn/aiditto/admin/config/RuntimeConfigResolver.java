package cn.aiditto.admin.config;

import cn.aiditto.admin.support.AdminDigests;
import cn.aiditto.ditto.DittoProperties;
import cn.aiditto.infra.json.Json;
import org.springframework.dao.DataAccessException;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.support.TransactionSynchronization;
import org.springframework.transaction.support.TransactionSynchronizationManager;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Loads PUBLISHED admin config versions. Drafts never affect runtime.
 * Ordinary numeric caps may use a process cache invalidated only after commit.
 * The new-session safety switch is read from the database on every call and fails closed.
 */
@Service
public class RuntimeConfigResolver {
    public static final String KEY_MAX_TURNS = "ditto.message.max_turns";
    public static final String KEY_MAX_TOOL_CALLS = "ditto.message.max_tool_calls";
    public static final String KEY_NEW_SESSIONS = "ditto.message.new_sessions_allowed";
    public static final String KEY_EXEC_MODE = "ditto.message.execution_mode_policy";

    private static final Set<String> SAFETY_KEYS = Set.of(KEY_NEW_SESSIONS);

    private final JdbcTemplate jdbc;
    private final DittoProperties dittoDefaults;
    private final ConcurrentHashMap<String, OrdinaryCached> cache = new ConcurrentHashMap<>();

    public RuntimeConfigResolver(JdbcTemplate jdbc, DittoProperties dittoDefaults) {
        this.jdbc = jdbc;
        this.dittoDefaults = dittoDefaults;
    }

    /**
     * Observability for {@code ditto.message.new_sessions_allowed}.
     * {@link Authority#NEVER_CONFIGURED} and {@link Authority#AUTHORITY_CORRUPT} both deny new sessions.
     */
    public record SafetySwitch(boolean allowed, Authority authority, Integer version, Map<String, Object> payload) {
        public enum Authority {
            PUBLISHED,
            NEVER_CONFIGURED,
            AUTHORITY_CORRUPT
        }

        public static SafetySwitch neverConfigured() {
            return new SafetySwitch(false, Authority.NEVER_CONFIGURED, null, null);
        }

        public static SafetySwitch corrupt(Integer version) {
            return new SafetySwitch(false, Authority.AUTHORITY_CORRUPT, version, null);
        }
    }

    public int maxTurns() {
        return intValue(KEY_MAX_TURNS, dittoDefaults.maxTurns(), 1, 32);
    }

    public int maxToolCalls() {
        return intValue(KEY_MAX_TOOL_CALLS, dittoDefaults.maxToolCalls(), 0, 8);
    }

    public boolean newSessionsAllowed() {
        return safetySwitch().allowed();
    }

    public SafetySwitch safetySwitch() {
        return readSafety(KEY_NEW_SESSIONS);
    }

    public Optional<Map<String, Object>> effective(String configKey) {
        if (isSafetyKey(configKey)) {
            return Optional.of(safetyMetadata(configKey, readSafety(configKey)));
        }
        OrdinaryCached cached = loadOrdinary(configKey);
        if (!cached.present()) return Optional.empty();
        if (!cached.usable()) {
            Map<String, Object> body = new LinkedHashMap<>();
            body.put("configKey", configKey);
            body.put("version", cached.version());
            body.put("payload", null);
            body.put("status", SafetySwitch.Authority.AUTHORITY_CORRUPT.name());
            body.put("authority", SafetySwitch.Authority.AUTHORITY_CORRUPT.name());
            body.put("fallback", "DittoProperties");
            return Optional.of(body);
        }
        return Optional.of(Map.of(
                "configKey", configKey,
                "version", cached.version(),
                "payload", cached.payload(),
                "status", "PUBLISHED"));
    }

    public void invalidate(String configKey) {
        if (configKey == null) cache.clear();
        else cache.remove(configKey);
    }

    /**
     * Drops a cached ordinary key only after the surrounding transaction commits.
     * Safety keys are not cached. When no transaction is active, the write already autocommitted.
     */
    public void invalidateAfterCommit(String configKey) {
        if (isSafetyKey(configKey)) return;
        if (TransactionSynchronizationManager.isSynchronizationActive()) {
            TransactionSynchronizationManager.registerSynchronization(new TransactionSynchronization() {
                @Override
                public void afterCommit() {
                    invalidate(configKey);
                }
            });
            return;
        }
        invalidate(configKey);
    }

    public void clearCache() {
        cache.clear();
    }

    private int intValue(String key, int fallback, int min, int max) {
        OrdinaryCached cached = loadOrdinary(key);
        if (!cached.usable()) return fallback;
        Integer parsed = parseInt(cached.payload().get("value"));
        if (parsed == null) return fallback;
        return clamp(parsed, min, max);
    }

    private OrdinaryCached loadOrdinary(String key) {
        if (isSafetyKey(key)) {
            throw new IllegalArgumentException("safety key is not cached: " + key);
        }
        return cache.computeIfAbsent(key, this::loadOrdinaryFromDb);
    }

    private OrdinaryCached loadOrdinaryFromDb(String key) {
        Integer current = currentVersion(key);
        if (current == null) return OrdinaryCached.absent();
        return jdbc.query("""
                SELECT version, payload::text AS payload, digest
                  FROM v5_admin_config_version
                 WHERE config_key = ? AND version = ? AND status = 'PUBLISHED'
                """, rs -> {
            if (!rs.next()) return OrdinaryCached.corrupt(current);
            Map<String, Object> payload = readPayload(rs.getString("payload"));
            if (payload == null || !digestMatches(rs.getString("digest"), payload)) {
                return OrdinaryCached.corrupt(current);
            }
            if (isIntKey(key) && !legalInt(key, payload.get("value"))) {
                return OrdinaryCached.corrupt(current);
            }
            return OrdinaryCached.ok(rs.getInt("version"), payload);
        }, key, current);
    }

    private SafetySwitch readSafety(String key) {
        try {
            Integer current = currentVersion(key);
            if (current == null) return SafetySwitch.neverConfigured();
            SafetySwitch loaded = jdbc.query("""
                    SELECT version, payload::text AS payload, digest
                      FROM v5_admin_config_version
                     WHERE config_key = ? AND version = ? AND status = 'PUBLISHED'
                    """, rs -> {
                if (!rs.next()) return SafetySwitch.corrupt(current);
                Map<String, Object> payload = readPayload(rs.getString("payload"));
                if (payload == null || !digestMatches(rs.getString("digest"), payload)) {
                    return SafetySwitch.corrupt(current);
                }
                Boolean value = strictBool(payload.get("value"));
                if (value == null) return SafetySwitch.corrupt(rs.getInt("version"));
                return new SafetySwitch(value, SafetySwitch.Authority.PUBLISHED, rs.getInt("version"), payload);
            }, key, current);
            return loaded == null ? SafetySwitch.corrupt(current) : loaded;
        } catch (DataAccessException ex) {
            return SafetySwitch.corrupt(null);
        }
    }

    private Integer currentVersion(String key) {
        return jdbc.query("""
                SELECT current_version FROM v5_admin_config_item WHERE config_key = ?
                """, rs -> rs.next() ? (Integer) rs.getObject(1) : null, key);
    }

    private static Map<String, Object> safetyMetadata(String configKey, SafetySwitch sw) {
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("configKey", configKey);
        body.put("version", sw.version());
        body.put("payload", sw.authority() == SafetySwitch.Authority.PUBLISHED ? sw.payload() : null);
        body.put("status", sw.authority().name());
        body.put("authority", sw.authority().name());
        body.put("newSessionsAllowed", sw.allowed());
        return body;
    }

    private static boolean isSafetyKey(String configKey) {
        return configKey != null && SAFETY_KEYS.contains(configKey);
    }

    private static boolean isIntKey(String key) {
        return KEY_MAX_TURNS.equals(key) || KEY_MAX_TOOL_CALLS.equals(key);
    }

    private static boolean legalInt(String key, Object value) {
        Integer parsed = parseInt(value);
        if (parsed == null) return false;
        int min = KEY_MAX_TURNS.equals(key) ? 1 : 0;
        int max = KEY_MAX_TURNS.equals(key) ? 32 : 8;
        return parsed >= min && parsed <= max;
    }

    private static Map<String, Object> readPayload(String json) {
        if (json == null || json.isBlank()) return null;
        try {
            return Json.readMap(json);
        } catch (RuntimeException ex) {
            return null;
        }
    }

    private static boolean digestMatches(String stored, Map<String, Object> payload) {
        if (stored == null) return false;
        String actual = AdminDigests.sha256Hex(Json.canonicalWrite(payload));
        return stored.trim().equalsIgnoreCase(actual);
    }

    private static Boolean strictBool(Object value) {
        if (value instanceof Boolean b) return b;
        if (value instanceof String s) {
            if ("true".equalsIgnoreCase(s)) return Boolean.TRUE;
            if ("false".equalsIgnoreCase(s)) return Boolean.FALSE;
        }
        return null;
    }

    private static Integer parseInt(Object value) {
        if (value instanceof Number n) {
            if (n instanceof Double || n instanceof Float) {
                double d = n.doubleValue();
                if (Double.isNaN(d) || d != Math.rint(d)) return null;
            }
            return n.intValue();
        }
        if (value == null) return null;
        try {
            return Integer.parseInt(String.valueOf(value).trim());
        } catch (NumberFormatException ex) {
            return null;
        }
    }

    private static int clamp(int v, int min, int max) {
        return Math.max(min, Math.min(max, v));
    }

    private record OrdinaryCached(boolean present, boolean usable, int version, Map<String, Object> payload) {
        static OrdinaryCached absent() {
            return new OrdinaryCached(false, false, 0, Map.of());
        }

        static OrdinaryCached corrupt(int version) {
            return new OrdinaryCached(true, false, version, Map.of());
        }

        static OrdinaryCached ok(int version, Map<String, Object> payload) {
            return new OrdinaryCached(true, true, version, payload);
        }
    }
}
