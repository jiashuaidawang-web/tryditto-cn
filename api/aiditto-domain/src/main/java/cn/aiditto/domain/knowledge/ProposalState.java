package cn.aiditto.domain.knowledge;

/** Lifecycle of a persisted knowledge proposal. Body is immutable once written. */
public enum ProposalState {
    PENDING,
    CONFIRMED,
    REJECTED,
    EXPIRED,
    SUPERSEDED,
    STALE
}
