package cn.aiditto.consent;

import cn.aiditto.auth.AuthUser;
import cn.aiditto.domain.common.DomainException;
import cn.aiditto.domain.common.ErrorCode;
import cn.aiditto.domain.consent.ConsentPurpose;
import cn.aiditto.domain.consent.ConsentStatus;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RestController;

import java.util.LinkedHashMap;
import java.util.Locale;
import java.util.Map;

/** V5 purpose-consent API. MATCH writes stay on {@link MatchingConsentController}. */
@RestController
public class PurposeConsentController {
    private final PurposeConsentService consents;

    public PurposeConsentController(PurposeConsentService consents) {
        this.consents = consents;
    }

    @GetMapping("/api/v5/me/consents")
    Map<String, Object> list(@AuthenticationPrincipal AuthUser user) {
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("items", consents.listViews(user.userId()));
        body.put("nextCursor", null);
        return body;
    }

    @GetMapping("/api/v5/me/consents/{purpose}")
    Map<String, Object> get(@AuthenticationPrincipal AuthUser user, @PathVariable String purpose) {
        return consents.getView(user.userId(), parsePurpose(purpose));
    }

    @GetMapping("/api/v5/me/consent-policies/{purpose}")
    Map<String, Object> policy(@AuthenticationPrincipal AuthUser user, @PathVariable String purpose) {
        // Auth required so policies are not a public scrape surface; subject is still session user.
        if (user == null) throw new DomainException(ErrorCode.UNAUTHENTICATED);
        return consents.policyView(parsePurpose(purpose));
    }

    @PutMapping("/api/v5/me/consents/{purpose}")
    Map<String, Object> put(@AuthenticationPrincipal AuthUser user,
                            @PathVariable String purpose,
                            @RequestHeader(value = "Idempotency-Key", required = false) String idempotencyKey,
                            @RequestBody Map<String, Object> body) {
        ConsentPurpose parsed = parsePurpose(purpose);
        if (parsed == ConsentPurpose.MATCH) {
            throw new DomainException(ErrorCode.MATCH_CONSENT_USE_LEGACY,
                    "MATCH 请使用 POST/DELETE /api/me/matching-consent，禁止双写");
        }
        String statusRaw = string(body.get("status"));
        if (statusRaw == null) throw DomainException.invalid("status", "status 必填");
        ConsentStatus status;
        try {
            status = ConsentStatus.valueOf(statusRaw.trim().toUpperCase(Locale.ROOT));
        } catch (IllegalArgumentException e) {
            throw DomainException.invalid("status", "status 必须是 GRANTED 或 REVOKED");
        }
        String policyVersion = string(body.get("policyVersion"));
        String statementDigest = string(body.get("statementDigest"));
        if (status == ConsentStatus.GRANTED) {
            if (policyVersion == null || policyVersion.isBlank()) {
                throw DomainException.invalid("policyVersion", "授予时政策版本必填");
            }
            if (statementDigest == null || !statementDigest.matches("(?i)^[0-9a-f]{64}$")) {
                throw DomainException.invalid("statementDigest", "授予时声明摘要必须是 64 位十六进制");
            }
        }
        return consents.put(user.userId(), parsed, status, policyVersion, statementDigest, idempotencyKey);
    }

    private static ConsentPurpose parsePurpose(String raw) {
        try {
            return ConsentPurpose.parse(raw);
        } catch (RuntimeException e) {
            throw DomainException.invalid("purpose", "不支持的用途");
        }
    }

    private static String string(Object value) {
        return value == null ? null : String.valueOf(value);
    }
}
