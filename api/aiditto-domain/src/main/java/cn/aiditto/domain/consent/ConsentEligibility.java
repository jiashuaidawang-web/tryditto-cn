package cn.aiditto.domain.consent;

/**
 * M1 basic eligibility contract. Matching Consent ≠ Account Eligibility ≠ Matching Eligibility.
 * Full bidirectional hard boundaries remain M4; this does not replace WeekRunner gates.
 */
public record ConsentEligibility(
        boolean accountAllowsGrant,
        boolean accountAllowsRevoke,
        boolean accountAllowsConsumption,
        boolean matchingConsentPresent,
        boolean matchingAgeEligible,
        boolean matchingBasicEligible,
        String accountStatus,
        String detail) {

    public static ConsentEligibility inactive(String status, String detail) {
        return new ConsentEligibility(
                false, true, false, false, false, false, status, detail);
    }
}
