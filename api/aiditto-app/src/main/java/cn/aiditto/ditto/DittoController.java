package cn.aiditto.ditto;

import cn.aiditto.auth.AuthUser;
import cn.aiditto.domain.common.DomainException;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;

/** Message Ditto session API. The caller identity is the authenticated user, never a body field. */
@RestController
public class DittoController {
    private final DittoConversationFlow flow;

    public DittoController(DittoConversationFlow flow) {
        this.flow = flow;
    }

    @PostMapping("/api/v5/me/ditto/sessions")
    ResponseEntity<Map<String, Object>> open(
            @AuthenticationPrincipal AuthUser user,
            @RequestHeader(value = "Idempotency-Key", required = false) String idempotencyKey,
            @RequestBody Map<String, Object> body) {
        Object purpose = body == null ? null : body.get("purpose");
        Map<String, Object> created = flow.open(user.userId(), purpose == null ? "" : String.valueOf(purpose), idempotencyKey);
        return ResponseEntity.status(HttpStatus.CREATED).body(created);
    }

    @GetMapping("/api/v5/me/ditto/sessions")
    Map<String, Object> latest(@AuthenticationPrincipal AuthUser user,
                               @RequestParam(required = false) String purpose) {
        if (purpose != null && !purpose.isBlank() && !"ONBOARDING_EXTEND".equals(purpose)) {
            throw DomainException.invalid("purpose", "首期只开放 ONBOARDING_EXTEND");
        }
        return flow.latest(user.userId());
    }

    @GetMapping("/api/v5/me/ditto/sessions/{sessionId}")
    Map<String, Object> get(@AuthenticationPrincipal AuthUser user, @PathVariable String sessionId) {
        return flow.get(user.userId(), sessionId);
    }

    @PostMapping("/api/v5/me/ditto/sessions/{sessionId}/messages")
    Map<String, Object> message(
            @AuthenticationPrincipal AuthUser user,
            @PathVariable String sessionId,
            @RequestHeader(value = "Idempotency-Key", required = false) String idempotencyKey,
            @RequestBody Map<String, Object> body) {
        String text = body == null || body.get("text") == null ? null : String.valueOf(body.get("text"));
        String clientMessageId = body == null || body.get("clientMessageId") == null
                ? null : String.valueOf(body.get("clientMessageId"));
        return flow.postMessage(user.userId(), sessionId, text, clientMessageId, idempotencyKey);
    }

    @PostMapping("/api/v5/me/ditto/sessions/{sessionId}/stop")
    Map<String, Object> stop(
            @AuthenticationPrincipal AuthUser user,
            @PathVariable String sessionId,
            @RequestHeader(value = "Idempotency-Key", required = false) String idempotencyKey) {
        return flow.stop(user.userId(), sessionId, idempotencyKey);
    }
}
