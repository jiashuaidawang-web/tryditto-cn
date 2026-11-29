"""Match-purpose contract. Eligibility is not relationship quality and is not publication."""

from __future__ import annotations

PURPOSES = ("ROMANTIC_MATCH", "FRIENDSHIP_MATCH", "RELATIONSHIP_EXPLORATION")


def judge_purpose(intent: dict, purpose: str, matrix: dict) -> dict:
    if purpose not in PURPOSES:
        return {"purposeFit": "FAIL_CLOSED", "purposeReasons": ["UNKNOWN_PURPOSE"], "applicableGoals": []}
    if purpose == "RELATIONSHIP_EXPLORATION":
        reasons = ["EXPLORATION_DOES_NOT_INVITE"]
        if intent.get("reason"):
            reasons.append(intent["reason"])
        return {"purposeFit": "EXPLORATION_ONLY", "purposeReasons": reasons, "applicableGoals": []}
    status = intent.get("status")
    if status in {"UNKNOWN", "UNCERTAIN"}:
        return {
            "purposeFit": "NEED_CLARIFICATION",
            "purposeReasons": [intent.get("reason") or "INTENT_UNCERTAIN"],
            "applicableGoals": [],
        }
    if status == "HYPOTHESIS_ADJACENT":
        return {
            "purposeFit": "NEED_CLARIFICATION",
            "purposeReasons": ["INTENT_HYPOTHESIS_UNCONFIRMED"],
            "applicableGoals": [],
        }
    if status == "HYPOTHESIS_INCOMPATIBLE":
        return {
            "purposeFit": "BLOCKED",
            "purposeReasons": ["INTENT_HYPOTHESIS_INCOMPATIBLE"],
            "applicableGoals": [],
        }
    shared = set(intent.get("sharedConcreteGoals") or [])
    if purpose == "ROMANTIC_MATCH":
        applicable = sorted(shared & set(matrix["romantic"]))
        if applicable:
            return {"purposeFit": "PROCEED_TO_EVALUATION", "purposeReasons": [], "applicableGoals": applicable}
        if shared & set(matrix["friendship"]):
            return {"purposeFit": "BLOCKED", "purposeReasons": ["FRIENDSHIP_ONLY_NOT_ROMANTIC"], "applicableGoals": []}
        return {"purposeFit": "BLOCKED", "purposeReasons": ["NO_SHARED_ROMANTIC_GOAL"], "applicableGoals": []}
    applicable = sorted(shared & set(matrix["friendship"]))
    if applicable:
        return {"purposeFit": "PROCEED_TO_EVALUATION", "purposeReasons": [], "applicableGoals": applicable}
    if shared & set(matrix["romantic"]):
        return {"purposeFit": "BLOCKED", "purposeReasons": ["ROMANTIC_ONLY_NOT_FRIENDSHIP"], "applicableGoals": []}
    return {"purposeFit": "BLOCKED", "purposeReasons": ["NO_SHARED_FRIENDSHIP_GOAL"], "applicableGoals": []}
