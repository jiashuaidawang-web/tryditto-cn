package cn.aiditto.domain.consent;

/** Which authorization contract a caller is invoking. */
public enum ConsentEvaluationMode {
    /** New real data consumption — server clock only; client asOf cannot rewind revoke. */
    CURRENT,
    /** Point-in-time evaluation from trusted receipt history — not a grant of new consumption. */
    HISTORICAL,
    /** Receipt integrity only — does not authorize current consumption by itself. */
    RECEIPT_INTEGRITY
}
