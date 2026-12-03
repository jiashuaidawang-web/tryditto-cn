package cn.aiditto.admin.config;

import cn.aiditto.admin.auth.AdminPrincipal;
import cn.aiditto.admin.rbac.AdminAccess;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/v5/admin")
public class AdminConfigController {
    private final AdminConfigService configs;

    public AdminConfigController(AdminConfigService configs) {
        this.configs = configs;
    }

    public record DraftRequest(Map<String, Object> payload, String changeReason) {}

    public record PublishRequest(Integer expectedVersion, Integer draftVersion, String changeReason) {}

    public record RollbackRequest(String changeReason) {}

    @GetMapping("/configs")
    List<Map<String, Object>> list() {
        AdminAccess.require("config.read");
        return configs.listConfigs();
    }

    @GetMapping("/configs/{configKey}/effective")
    Map<String, Object> effective(@PathVariable String configKey) {
        AdminAccess.require("config.read");
        return configs.effective(configKey);
    }

    @PostMapping("/configs/{configKey}/drafts")
    Map<String, Object> draft(@PathVariable String configKey, @RequestBody DraftRequest body,
                              @RequestHeader(value = "Idempotency-Key", required = false) String idem) {
        AdminPrincipal actor = AdminAccess.require("config.write");
        return configs.createDraft(actor, configKey, body.payload(), body.changeReason(), idem);
    }

    @PostMapping("/configs/{configKey}/drafts/{draftId}/validate")
    Map<String, Object> validate(@PathVariable String configKey, @PathVariable String draftId) {
        AdminPrincipal actor = AdminAccess.require("config.write");
        return configs.validateDraft(actor, configKey, draftId);
    }

    @PostMapping("/configs/{configKey}/publish")
    Map<String, Object> publish(@PathVariable String configKey, @RequestBody PublishRequest body,
                                @RequestHeader(value = "Idempotency-Key", required = false) String idem) {
        AdminPrincipal actor = AdminAccess.require("config.releases.write");
        return configs.publish(actor, configKey, body.expectedVersion(), body.draftVersion(), body.changeReason(), idem);
    }

    @GetMapping("/releases")
    List<Map<String, Object>> releases(@RequestParam(required = false) String configKey) {
        AdminAccess.require("config.releases.read");
        return configs.listReleases(configKey);
    }

    @PostMapping("/releases/{releaseId}/rollback")
    Map<String, Object> rollback(@PathVariable String releaseId,
                                 @RequestBody(required = false) RollbackRequest body,
                                 @RequestHeader(value = "Idempotency-Key", required = false) String idem) {
        AdminPrincipal actor = AdminAccess.require("config.releases.write");
        return configs.rollback(actor, releaseId, body == null ? null : body.changeReason(), idem);
    }
}
