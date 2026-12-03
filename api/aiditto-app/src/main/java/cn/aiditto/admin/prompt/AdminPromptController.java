package cn.aiditto.admin.prompt;

import cn.aiditto.admin.auth.AdminPrincipal;
import cn.aiditto.admin.rbac.AdminAccess;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/v5/admin")
public class AdminPromptController {
    private final AdminPromptService prompts;

    public AdminPromptController(AdminPromptService prompts) {
        this.prompts = prompts;
    }

    public record DraftRequest(String version, String bodyText, String taskType, String schemaId) {}

    public record PublishRequest(String expectedCurrent, String draftVersion, String changeReason) {}

    public record RollbackRequest(String sourceVersion, String expectedCurrent, String changeReason) {}

    @GetMapping("/prompts")
    List<Map<String, Object>> list() {
        AdminAccess.require("model.prompts.read");
        return prompts.list();
    }

    @GetMapping("/prompts/{promptKey}/versions")
    List<Map<String, Object>> versions(@PathVariable String promptKey) {
        AdminAccess.require("model.prompts.read");
        return prompts.versions(promptKey);
    }

    @GetMapping("/prompts/{promptKey}/versions/{version}")
    Map<String, Object> version(@PathVariable String promptKey, @PathVariable String version) {
        AdminAccess.require("model.prompts.read");
        return prompts.getVersion(promptKey, version);
    }

    @PostMapping("/prompts/{promptKey}/drafts")
    Map<String, Object> draft(@PathVariable String promptKey, @RequestBody DraftRequest body,
                              @RequestHeader(value = "Idempotency-Key", required = false) String idem) {
        AdminPrincipal actor = AdminAccess.require("model.prompts.write");
        return prompts.createDraft(actor, promptKey, body.version(), body.bodyText(), body.taskType(),
                body.schemaId(), idem);
    }

    @PostMapping("/prompts/{promptKey}/versions/{version}/validate")
    Map<String, Object> validate(@PathVariable String promptKey, @PathVariable String version) {
        AdminPrincipal actor = AdminAccess.require("model.prompts.write");
        return prompts.validate(actor, promptKey, version);
    }

    @PostMapping("/prompts/{promptKey}/versions/{version}/approve")
    Map<String, Object> approve(@PathVariable String promptKey, @PathVariable String version,
                                @RequestHeader(value = "Idempotency-Key", required = false) String idem) {
        AdminPrincipal actor = AdminAccess.require("model.prompts.write");
        return prompts.approve(actor, promptKey, version, idem);
    }

    @PostMapping("/prompts/{promptKey}/publish")
    Map<String, Object> publish(@PathVariable String promptKey, @RequestBody PublishRequest body,
                                @RequestHeader(value = "Idempotency-Key", required = false) String idem) {
        AdminPrincipal actor = AdminAccess.require("model.prompts.write");
        return prompts.publish(actor, promptKey, body.expectedCurrent(), body.draftVersion(),
                body.changeReason(), idem);
    }

    @PostMapping("/prompts/{promptKey}/rollback")
    Map<String, Object> rollback(@PathVariable String promptKey, @RequestBody RollbackRequest body,
                                 @RequestHeader(value = "Idempotency-Key", required = false) String idem) {
        AdminPrincipal actor = AdminAccess.require("model.prompts.write");
        return prompts.rollback(actor, promptKey, body.sourceVersion(), body.expectedCurrent(),
                body.changeReason(), idem);
    }

    @GetMapping("/output-schemas")
    List<Map<String, Object>> schemas() {
        AdminAccess.require("model.schemas.read");
        return prompts.listSchemas();
    }

    @GetMapping("/output-schemas/{schemaId}")
    List<Map<String, Object>> schema(@PathVariable String schemaId) {
        AdminAccess.require("model.schemas.read");
        return prompts.schema(schemaId);
    }
}
