"""Relationship-goal hypothesis. Not an original product rule."""

from __future__ import annotations


def load_matrix(document: dict) -> dict:
    adjacent = {frozenset(pair) for pair in document["adjacentPairs"]}
    return {
        "id": document["id"],
        "status": document["status"],
        "uncertain": document["uncertainGoal"],
        "romantic": set(document["romanticGoals"]),
        "friendship": set(document["friendshipGoals"]),
        "adjacent": adjacent,
    }


def _domain(goals: set[str], matrix: dict) -> str:
    romantic = bool(goals & matrix["romantic"])
    friendship = bool(goals & matrix["friendship"])
    if romantic and friendship:
        return "MIXED"
    if romantic:
        return "ROMANTIC"
    if friendship:
        return "FRIENDSHIP"
    return "NONE"


def assess_intent(goals_a: list[str], goals_b: list[str], matrix: dict) -> dict:
    uncertain = matrix["uncertain"]
    concrete_a = [goal for goal in goals_a if goal != uncertain]
    concrete_b = [goal for goal in goals_b if goal != uncertain]
    base = {
        "matrixId": matrix["id"],
        "matrixStatus": matrix["status"],
        "leftConcrete": sorted(set(concrete_a)),
        "rightConcrete": sorted(set(concrete_b)),
    }
    if not goals_a or not goals_b:
        return {**base, "status": "UNKNOWN", "domain": "UNCERTAIN", "sharedConcreteGoals": [], "reason": "INTENT_UNKNOWN"}
    if not concrete_a or not concrete_b:
        return {**base, "status": "UNCERTAIN", "domain": "UNCERTAIN", "sharedConcreteGoals": [], "reason": "INTENT_UNCERTAIN"}
    shared = sorted(set(concrete_a) & set(concrete_b))
    if shared:
        return {
            **base,
            "status": "ALIGNED",
            "domain": _domain(set(shared), matrix),
            "sharedConcreteGoals": shared,
            "reason": None,
        }
    adjacent_hits = []
    for left in sorted(set(concrete_a)):
        for right in sorted(set(concrete_b)):
            if frozenset((left, right)) in matrix["adjacent"]:
                adjacent_hits.append([left, right])
    if adjacent_hits:
        return {
            **base,
            "status": "HYPOTHESIS_ADJACENT",
            "domain": "ROMANTIC_HYPOTHESIS",
            "sharedConcreteGoals": [],
            "adjacentPairs": adjacent_hits,
            "reason": "INTENT_HYPOTHESIS_UNCONFIRMED",
        }
    return {
        **base,
        "status": "HYPOTHESIS_INCOMPATIBLE",
        "domain": "NONE",
        "sharedConcreteGoals": [],
        "reason": "INTENT_HYPOTHESIS_INCOMPATIBLE",
    }
