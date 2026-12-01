package cn.aiditto.domain.knowledge;

/** Whether the person accepted a claim. Models cannot set USER_CONFIRMED. */
public enum ConfirmationState {
    UNCONFIRMED,
    USER_CONFIRMED,
    USER_REJECTED
}
