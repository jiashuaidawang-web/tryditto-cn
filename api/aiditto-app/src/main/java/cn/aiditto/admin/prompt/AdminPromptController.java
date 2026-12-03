package cn.aiditto.admin.prompt;

import cn.aiditto.admin.rbac.AdminAccess;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/v5/admin")
public class AdminPromptController {
    private final JdbcTemplate jdbc;

    public AdminPromptController(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    @GetMapping("/prompts")
    List<Map<String, Object>> list() {
        AdminAccess.require("model.prompts.read");
        return jdbc.queryForList("""
                SELECT prompt_key, version, task_type, schema_id, body_digest, status, updated_at
                  FROM v5_admin_prompt_version ORDER BY prompt_key, version
                """);
    }

    @GetMapping("/prompts/{promptKey}/versions")
    List<Map<String, Object>> versions(@PathVariable String promptKey) {
        AdminAccess.require("model.prompts.read");
        return jdbc.queryForList("""
                SELECT prompt_key, version, task_type, schema_id, body_digest, status, updated_at
                  FROM v5_admin_prompt_version WHERE prompt_key = ? ORDER BY version
                """, promptKey);
    }

    @GetMapping("/output-schemas")
    List<Map<String, Object>> schemas() {
        AdminAccess.require("model.schemas.read");
        return jdbc.queryForList("""
                SELECT schema_id, version, digest, summary, task_binding, semantic_accuracy, created_at
                  FROM v5_admin_output_schema ORDER BY schema_id, version
                """);
    }

    @GetMapping("/output-schemas/{schemaId}")
    List<Map<String, Object>> schema(@PathVariable String schemaId) {
        AdminAccess.require("model.schemas.read");
        return jdbc.queryForList("""
                SELECT schema_id, version, digest, summary, task_binding, semantic_accuracy, created_at
                  FROM v5_admin_output_schema WHERE schema_id = ? ORDER BY version
                """, schemaId);
    }
}
