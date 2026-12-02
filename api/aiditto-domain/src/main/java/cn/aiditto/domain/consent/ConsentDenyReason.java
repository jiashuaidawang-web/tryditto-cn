package cn.aiditto.domain.consent;

/** Fail-closed reasons for purpose-consent consumption gates. */
public enum ConsentDenyReason {
    MISSING,
    UNKNOWN,
    REVOKED,
    EXPIRED,
    PURPOSE_MISMATCH,
    ACCOUNT_INACTIVE,
    RECEIPT_DIGEST_MISMATCH,
    POLICY_MISMATCH,
    SCOPE_NOT_ALLOWED,
    MATCH_USE_LEGACY
}
