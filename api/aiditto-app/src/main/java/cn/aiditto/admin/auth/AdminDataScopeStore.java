package cn.aiditto.admin.auth;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;

import java.util.List;
import java.util.Set;

/** Persistence for admin data scope. Default when no row exists is {@link DataScopeType#NONE}. */
@Component
public class AdminDataScopeStore {
    private final JdbcTemplate jdbc;

    public AdminDataScopeStore(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    public record Scope(DataScopeType type, Set<Long> subjectUserIds) {
        public Scope {
            if (type == null) type = DataScopeType.NONE;
            subjectUserIds = subjectUserIds == null ? Set.of() : Set.copyOf(subjectUserIds);
        }
    }

    public Scope load(long adminId) {
        List<String> types = jdbc.queryForList(
                "SELECT scope_type FROM v5_admin_data_scope WHERE admin_id = ?", String.class, adminId);
        if (types.isEmpty()) return new Scope(DataScopeType.NONE, Set.of());
        DataScopeType type = DataScopeType.valueOf(types.get(0));
        if (type != DataScopeType.SUBJECT_SET) return new Scope(type, Set.of());
        List<Long> ids = jdbc.queryForList("""
                SELECT subject_user_id FROM v5_admin_data_scope_subject
                 WHERE admin_id = ? ORDER BY subject_user_id
                """, Long.class, adminId);
        return new Scope(type, Set.copyOf(ids));
    }

    public void assign(long adminId, DataScopeType type) {
        jdbc.update("""
                INSERT INTO v5_admin_data_scope (admin_id, scope_type) VALUES (?, ?)
                ON CONFLICT (admin_id) DO UPDATE SET scope_type = EXCLUDED.scope_type
                """, adminId, type.name());
        if (type != DataScopeType.SUBJECT_SET) {
            jdbc.update("DELETE FROM v5_admin_data_scope_subject WHERE admin_id = ?", adminId);
        }
    }

    public void replaceSubjects(long adminId, List<Long> subjectUserIds) {
        jdbc.update("""
                INSERT INTO v5_admin_data_scope (admin_id, scope_type) VALUES (?, 'SUBJECT_SET')
                ON CONFLICT (admin_id) DO UPDATE SET scope_type = 'SUBJECT_SET'
                """, adminId);
        jdbc.update("DELETE FROM v5_admin_data_scope_subject WHERE admin_id = ?", adminId);
        for (Long subjectUserId : subjectUserIds) {
            jdbc.update("""
                    INSERT INTO v5_admin_data_scope_subject (admin_id, subject_user_id) VALUES (?, ?)
                    """, adminId, subjectUserId);
        }
    }
}
