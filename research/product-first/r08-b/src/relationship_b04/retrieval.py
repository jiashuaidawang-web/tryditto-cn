"""C1–C4 discovery interfaces.

The comparison experiments are not executed here. Feature extraction, the
experience-opportunity shape, and RRF are deterministic research candidates.
No embedding is calculated and no fusion weight is frozen.
"""

from __future__ import annotations

EXPERIENCE_RELATIONS = ("SHARED", "COMPLEMENTARY", "EXPLORATORY", "CONFLICTING", "UNKNOWN")
VECTOR_COMPARISONS = (
    "PERSONA_TO_PERSONA",
    "TASTE_A_TO_PERSONA_B",
    "TASTE_B_TO_PERSONA_A",
    "DIRECTIONAL_UNION",
)


def structured_features(knowledge: dict) -> dict:
    """Missing values stay missing. A soft preference is not promoted to a hard filter."""
    features = []
    hard_filters = []
    for claim in knowledge.get("claims", []):
        if claim.get("predicate") not in {"ACTIVITY", "PREFERS", "HARD_BOUNDARY"}:
            continue
        value = "MISSING" if claim.get("epistemicState") in {"UNKNOWN", "WITHHELD"} else claim.get("object")
        strength = claim.get("strength", "FACT")
        features.append({
            "subject": claim.get("subject"),
            "predicate": claim.get("predicate"),
            "value": value,
            "strength": strength,
            "evidenceRefs": list(claim.get("evidenceRefs") or []),
        })
        if claim.get("predicate") == "HARD_BOUNDARY" and claim.get("confirmationState") == "USER_CONFIRMED" and strength != "SOFT":
            hard_filters.append(claim.get("object"))
    return {
        "status": "INTERFACE_READY",
        "comparison": "NOT_RUN",
        "features": features,
        "hardFilters": hard_filters,
        "softPreferencePromoted": False,
        "normalization": "CLOSED_VOCABULARY_UNSCALED",
        "missingValue": "MISSING",
        "externalModelCalls": 0,
    }


def semantic_retrieval_status() -> dict:
    return {
        "status": "NOT_RUN",
        "comparison": "NOT_RUN",
        "externalEmbeddingCalls": 0,
        "simulatedVectors": False,
        "localModelConnected": False,
        "comparisons": list(VECTOR_COMPARISONS),
        "merge": "DIRECTIONAL_UNION_UNSPECIFIED",
        "note": "向量只作为将来的派生索引。本包没有连接离线向量模型，也不生成模拟向量。",
    }


def _willingness(knowledge: dict) -> str:
    claims = [claim for claim in knowledge.get("claims", []) if claim.get("predicate") == "SHARED_INTENTION"]
    if not claims:
        return "UNKNOWN"
    claim = claims[0]
    if claim.get("epistemicState") == "UNKNOWN" or claim.get("object") == "UNKNOWN":
        return "UNKNOWN"
    if claim.get("object") == "DECLINED":
        return "DECLINED"
    if claim.get("object") == "NO_PREFERENCE":
        return "NO_PREFERENCE"
    if claim.get("object") == "WILLING" and claim.get("confirmationState") == "USER_CONFIRMED":
        return "WILLING"
    return "UNKNOWN"


def _activities(knowledge: dict) -> list[dict]:
    return [claim for claim in knowledge.get("claims", []) if claim.get("predicate") == "ACTIVITY"]


def draft_experience_opportunity(left: dict, right: dict) -> dict:
    """One traceable opportunity. Complementary does not mean both parties are satisfied."""
    willingness_a = _willingness(left)
    willingness_b = _willingness(right)
    left_activities = {claim.get("object"): claim.get("participation") for claim in _activities(left)}
    right_activities = {claim.get("object"): claim.get("participation") for claim in _activities(right)}
    shared = sorted(set(left_activities) & set(right_activities))
    if willingness_a == "DECLINED" or willingness_b == "DECLINED":
        relation = "CONFLICTING"
    elif willingness_a == "UNKNOWN" or willingness_b == "UNKNOWN":
        relation = "UNKNOWN"
    elif shared and all(left_activities[item] == "DOES" and right_activities[item] == "DOES" for item in shared):
        relation = "SHARED"
    elif left_activities and right_activities and not shared:
        parts = set(left_activities.values()) | set(right_activities.values())
        relation = "COMPLEMENTARY" if parts == {"DOES", "ATTENDS"} else "EXPLORATORY"
    else:
        relation = "EXPLORATORY"
    return {
        "status": "CANDIDATE",
        "comparison": "NOT_RUN",
        "relationType": relation,
        "activities": {
            "left": left_activities,
            "right": right_activities,
            "shared": shared,
        },
        "willingnessA": willingness_a,
        "willingnessB": willingness_b,
        "willingnessConfirmed": willingness_a == "WILLING" and willingness_b == "WILLING",
        "confirmedMutualSatisfaction": False,
        "layers": ["ACTIVITY", "PARTICIPATION", "MOTIVATION", "SHARED_INTENTION"],
        "evidenceRefs": sorted({
            ref
            for claim in [*_activities(left), *_activities(right)]
            for ref in claim.get("evidenceRefs") or []
        }),
        "externalModelCalls": 0,
    }


def rrf_fuse(rankings: list[list], *, k_constant: int, weights: list[float] | None) -> dict:
    """Reciprocal-rank fusion candidate. The caller must supply this run's weights."""
    if weights is None:
        raise ValueError("fusion weights are not frozen")
    if k_constant < 1 or len(weights) != len(rankings):
        raise ValueError("each ranking needs an explicit positive fusion setting")
    scores = {}
    for ranking, weight in zip(rankings, weights):
        for rank, item in enumerate(ranking, start=1):
            scores[item] = scores.get(item, 0.0) + weight / (k_constant + rank)
    order = sorted(scores, key=lambda item: (-scores[item], str(item)))
    return {
        "status": "CANDIDATE_METHOD",
        "comparison": "NOT_RUN",
        "weightsFrozen": False,
        "order": order,
        "scores": scores,
        "externalModelCalls": 0,
    }


def experiment_plan() -> dict:
    return {
        "C1": {"name": "Structured Retrieval", "status": "INTERFACE_READY", "comparison": "NOT_RUN"},
        "C2": {"name": "Semantic Retrieval", "status": "NOT_RUN", "comparison": "NOT_RUN", "externalEmbeddingCalls": 0},
        "C3": {"name": "Experience Retrieval", "status": "SCHEMA_READY", "comparison": "NOT_RUN"},
        "C4": {"name": "Hybrid Retrieval", "status": "CANDIDATE_METHOD", "comparison": "NOT_RUN", "weightsFrozen": False},
        "sharedCandidateSpace": "DISCOVERY_POOL",
        "k": [5, 10, 20],
        "externalModelCalls": 0,
        "externalEmbeddingCalls": 0,
        "publishesMatch": False,
    }
