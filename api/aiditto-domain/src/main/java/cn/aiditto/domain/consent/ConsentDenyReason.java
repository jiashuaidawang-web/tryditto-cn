package cn.aiditto.domain.consent;

/** Fail-closed reasons for purpose-consent gates and verification. */
public enum ConsentDenyReason {
    MISSING,
    UNKNOWN,
    REVOKED,
    EXPIRED,
    PURPOSE_MISMATCH,
    ACCOUNT_INACTIVE,
    ACCOUNT_INELIGIBLE,
    RECEIPT_DIGEST_MISMATCH,
    POLICY_MISMATCH,
    POLICY_NOT_ALLOWED,
    SCOPE_NOT_ALLOWED,
    EMPTY_SCOPE,
    UNKNOWN_SCOPE,
    MATCH_USE_LEGACY,
    MATCH_HISTORY_LIMITED,
    MISSING_RECEIPT,
    RECEIPT_BINDING_MISMATCH,
    STALE_RECEIPT,
    NOT_YET_EFFECTIVE,
    HISTORICAL_UNVERIFIED,
    DEV_POLICY_FORBIDDEN,
    AS_OF_FORBIDDEN,
    SUBJECT_MISMATCH,
    /** Legacy status/receipt helpers must never be treated as CURRENT consumption allow. */
    NOT_CONSUMPTION_GATE
}
