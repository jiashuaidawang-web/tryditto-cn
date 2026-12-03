package cn.aiditto.admin.model;

import cn.aiditto.admin.auth.AdminPrincipal;
import cn.aiditto.admin.rbac.AdminAccess;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/v5/admin")
public class AdminModelController {
    private final AdminModelService models;

    public AdminModelController(AdminModelService models) {
        this.models = models;
    }

    @GetMapping("/models")
    List<Map<String, Object>> listModels() {
        AdminAccess.require("model.models.read");
        return models.listModels();
    }

    @PostMapping("/models")
    Map<String, Object> createModel(@RequestBody Map<String, Object> body,
                                    @RequestHeader(value = "Idempotency-Key", required = false) String idem) {
        AdminPrincipal actor = AdminAccess.require("model.models.write");
        return models.createModel(actor, body, idem);
    }

    @PatchMapping("/models/{modelId}")
    Map<String, Object> patchModel(@PathVariable String modelId, @RequestBody Map<String, Object> body,
                                   @RequestHeader(value = "Idempotency-Key", required = false) String idem) {
        AdminPrincipal actor = AdminAccess.require("model.models.write");
        return models.patchModel(actor, modelId, body, idem);
    }

    @PostMapping("/models/{modelId}/publish")
    Map<String, Object> publishModel(@PathVariable String modelId,
                                     @RequestBody(required = false) Map<String, Object> body,
                                     @RequestHeader(value = "Idempotency-Key", required = false) String idem) {
        AdminPrincipal actor = AdminAccess.require("model.models.write");
        return models.publishModel(actor, modelId, body == null ? Map.of() : body, idem);
    }

    @GetMapping("/model-routes")
    List<Map<String, Object>> listRoutes() {
        AdminAccess.require("model.routes.read");
        return models.listRoutes();
    }

    @PutMapping("/model-routes/{routeKey}")
    Map<String, Object> putRoute(@PathVariable String routeKey, @RequestBody Map<String, Object> body,
                                 @RequestHeader(value = "Idempotency-Key", required = false) String idem) {
        AdminPrincipal actor = AdminAccess.require("model.routes.write");
        return models.putRoute(actor, routeKey, body, idem);
    }

    @PostMapping("/model-routes/{routeKey}/rollback")
    Map<String, Object> rollbackRoute(@PathVariable String routeKey,
                                      @RequestBody(required = false) Map<String, Object> body,
                                      @RequestHeader(value = "Idempotency-Key", required = false) String idem) {
        AdminPrincipal actor = AdminAccess.require("model.routes.write");
        return models.rollbackRoute(actor, routeKey, body == null ? Map.of() : body, idem);
    }
}
