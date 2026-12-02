package cn.aiditto.domain.consent;

import java.time.Instant;
import java.util.List;

/**
 * Request for authoritative purpose-consent consumption checks (M2+ consumers).
 * {@code subjectUserId} must come from the trusted auth context — never from a peer's claim.
 * {@code asOf} is ignored for {@link ConsentEvaluationMode#CURRENT}; clients cannot pass a past
 * instant to bypass a later revoke.
 */
public record ConsentConsumptionRequest(
        long subjectUserId,
        ConsentPurpose purpose,
        List<String> requiredDataScopes,
        String expectedReceiptId,
        String expectedReceiptDigest,
        Integer expectedConsentVersion,
        String consumptionContext,
        ConsentEvaluationMode mode,
        Instant asOf) {

    public ConsentConsumptionRequest {
        if (purpose == null) throw new IllegalArgumentException("purpose");
        if (mode == null) throw new IllegalArgumentException("mode");
        requiredDataScopes = requiredDataScopes == null ? List.of() : List.copyOf(requiredDataScopes);
    }

    public static ConsentConsumptionRequest current(
            long subjectUserId,
            ConsentPurpose purpose,
            List<String> requiredDataScopes,
            String context) {
        return new ConsentConsumptionRequest(
                subjectUserId, purpose, requiredDataScopes, null, null, null, context,
                ConsentEvaluationMode.CURRENT, null);
    }
}
