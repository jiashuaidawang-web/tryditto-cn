package cn.aiditto.gateway;

/** Configured model routes. Task choice is not a production model freeze. */
public enum ModelTask {
    KNOWLEDGE_EXTRACT("knowledge.extract"),
    DITTO_CHAT("ditto.chat"),
    RELATIONSHIP_ASSESS("relationship.assess"),
    DATE_SUGGEST("date.suggest"),
    FEEDBACK_UNDERSTAND("feedback.understand"),
    EVIDENCE_REVIEW("evidence.review");

    private final String routeKey;

    ModelTask(String routeKey) {
        this.routeKey = routeKey;
    }

    public String routeKey() {
        return routeKey;
    }
}
