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
    """LEGACY_UNSAFE_HEURISTIC.

    Deprecated historical draft. DOES plus ATTENDS can become COMPLEMENTARY
    without an activity-relation dictionary. C1, C3, and C4-PARTIAL must call
    experience_opportunities instead. This function remains only so the C01
    historical reproduction and the recorded counterexample still run.
    Do not connect a new research or product entry to it.
    """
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
        "status": "LEGACY_UNSAFE_HEURISTIC",
        "deprecated": True,
        "researchUse": "HISTORICAL_REPRODUCTION_ONLY",
        "c1c3c4MayCall": False,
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


def _require_public(view: dict) -> list[dict]:
    if (
        not isinstance(view, dict)
        or view.get("ok") is not True
        or view.get("kind") != "VERIFIED_DISCOVERY_KNOWLEDGE"
        or view.get("exposesHardBoundaryText") is not False
        or not isinstance(view.get("claims"), list)
    ):
        raise ValueError("retrieval requires a verified discovery knowledge view")
    return view["claims"]


def _confirmed(claim: dict) -> bool:
    return claim.get("confirmationState") == "USER_CONFIRMED" and claim.get("epistemicState") == "OBSERVED"


def _status_value(status: str, value: float | None = None, **extra) -> dict:
    payload = {"status": status, "value": value, "publishesMatch": False, "externalModelCalls": 0}
    payload.update(extra)
    return payload


def persona_similarity(left_view: dict, right_view: dict) -> dict:
    """Jaccard over confirmed self activities. A missing side is unresolved, not zero."""
    left = {
        claim.get("object")
        for claim in _require_public(left_view)
        if claim.get("predicate") == "ACTIVITY" and claim.get("subject") == "SELF" and _confirmed(claim)
    }
    right = {
        claim.get("object")
        for claim in _require_public(right_view)
        if claim.get("predicate") == "ACTIVITY" and claim.get("subject") == "SELF" and _confirmed(claim)
    }
    if not left or not right:
        return _status_value("UNRESOLVED", reason="confirmed self activity is missing", basis="JACCARD_CONFIRMED_ACTIVITIES")
    union = left | right
    overlap = sorted(left & right)
    return _status_value(
        "OK",
        len(overlap) / len(union),
        basis="JACCARD_CONFIRMED_ACTIVITIES",
        supports=overlap,
        conflicts=[],
        unknowns=[],
        softPreferencePromoted=False,
    )


def preference_satisfaction(taste_view: dict, persona_view: dict) -> dict:
    """One direction: this person's partner taste against the other person's confirmed persona.

    No Preference adds nothing. Unknown and withheld preferences are not zeroes.
    """
    tastes = []
    no_preference = False
    unknown = []
    for claim in _require_public(taste_view):
        if claim.get("predicate") != "PREFERS" or claim.get("subject") != "PARTNER":
            continue
        if claim.get("epistemicState") in {"UNKNOWN", "WITHHELD"} or claim.get("confirmationState") != "USER_CONFIRMED":
            unknown.append(claim.get("object"))
            continue
        if claim.get("object") == "NO_PREFERENCE":
            no_preference = True
            continue
        tastes.append(claim)
    persona = {
        claim.get("object")
        for claim in _require_public(persona_view)
        if claim.get("subject") == "SELF"
        and claim.get("predicate") in {"ACTIVITY", "HABIT"}
        and _confirmed(claim)
    }
    if not tastes:
        return _status_value(
            "NOT_APPLICABLE" if no_preference or not unknown else "UNRESOLVED",
            reason="no applicable confirmed preference",
            noPreference=no_preference,
            unknowns=unknown,
            basis="DIRECTIONAL_PREFERENCE",
        )
    matched = sorted(claim.get("object") for claim in tastes if claim.get("object") in persona)
    missed = sorted(claim.get("object") for claim in tastes if claim.get("object") not in persona)
    return _status_value(
        "OK",
        len(matched) / len(tastes),
        basis="DIRECTIONAL_PREFERENCE",
        supports=matched,
        conflicts=missed,
        unknowns=unknown,
        noPreference=no_preference,
        softPreferencePromoted=False,
    )


def structured_hybrid(similarity: dict, forward: dict, backward: dict, *, config: dict) -> dict:
    """Research average of the components that have a real number. Weights are not production-frozen."""
    weights = config.get("weights") or {}
    parts = []
    for name, item in (("persona", similarity), ("preferenceForward", forward), ("preferenceBackward", backward)):
        weight = weights.get(name)
        if item.get("status") == "OK" and isinstance(item.get("value"), (int, float)) and isinstance(weight, (int, float)):
            parts.append((name, float(weight), float(item["value"]), item))
    if any(not isinstance(weights.get(name), (int, float)) or weights.get(name) < 0 for name in ("persona", "preferenceForward", "preferenceBackward")):
        raise ValueError("hybrid weights must be explicit and non-negative")
    if not parts:
        return _status_value("UNRESOLVED", reason="no numeric component", basis="RESEARCH_HYBRID", weightsFrozen=False)
    total = sum(weight for _, weight, _, _ in parts)
    if total <= 0:
        return _status_value("UNRESOLVED", reason="zero weight", basis="RESEARCH_HYBRID", weightsFrozen=False)
    value = sum(weight * score for _, weight, score, _ in parts) / total
    return _status_value(
        "OK",
        value,
        basis="RESEARCH_HYBRID",
        components=[name for name, _, _, _ in parts],
        supports=sorted({item for _, _, _, source in parts for item in source.get("supports") or []}),
        conflicts=sorted({item for _, _, _, source in parts for item in source.get("conflicts") or []}),
        unknowns=sorted({str(item) for _, _, _, source in parts for item in source.get("unknowns") or []}),
        weightsFrozen=False,
        configId=config.get("id"),
    )


def _rank(rows: list[dict]) -> dict:
    scored = [row for row in rows if row.get("status") == "OK"]
    unscored = [row for row in rows if row.get("status") != "OK"]
    scored.sort(key=lambda row: (-float(row["value"]), str(row["candidateId"])))
    return {
        "ranked": [row["candidateId"] for row in scored],
        "unscored": [row["candidateId"] for row in unscored],
        "rows": scored + unscored,
        "publishesMatch": False,
        "recommendationEmitted": False,
    }


def rank_persona(owner_view: dict, candidates: list[tuple[str, dict]]) -> dict:
    rows = []
    for candidate_id, view in candidates:
        item = persona_similarity(owner_view, view)
        item["candidateId"] = candidate_id
        rows.append(item)
    return _rank(rows)


def rank_preference(owner_view: dict, candidates: list[tuple[str, dict]]) -> dict:
    """Independent directional rankings are stored by the caller. This ranks A taste to B persona."""
    rows = []
    for candidate_id, view in candidates:
        item = preference_satisfaction(owner_view, view)
        item["candidateId"] = candidate_id
        rows.append(item)
    return _rank(rows)


def rank_hybrid(owner_view: dict, candidates: list[tuple[str, dict]], *, config: dict) -> dict:
    rows = []
    for candidate_id, view in candidates:
        similarity = persona_similarity(owner_view, view)
        forward = preference_satisfaction(owner_view, view)
        backward = preference_satisfaction(view, owner_view)
        item = structured_hybrid(similarity, forward, backward, config=config)
        item["candidateId"] = candidate_id
        item["forward"] = forward
        item["backward"] = backward
        rows.append(item)
    return _rank(rows)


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
        "legacyExperienceHeuristic": {
            "name": "draft_experience_opportunity",
            "status": "LEGACY_UNSAFE_HEURISTIC",
            "researchUse": "HISTORICAL_REPRODUCTION_ONLY",
            "c1c3c4MayCall": False,
        },
    }


def _specific_stance(claims: list[dict], activity: str) -> str:
    matches = [
        claim for claim in claims
        if claim.get("predicate") == "ACTIVITY_INTENTION" and claim.get("object") == activity
    ]
    if not matches:
        return "UNSPECIFIED"
    claim = matches[0]
    if claim.get("epistemicState") == "UNKNOWN" or claim.get("confirmationState") != "USER_CONFIRMED":
        return "UNCONFIRMED"
    stance = claim.get("stance")
    if stance in {"WILLING", "DECLINED"}:
        return stance
    return "UNCONFIRMED"


def _global_willingness(claims: list[dict]) -> str:
    matches = [claim for claim in claims if claim.get("predicate") == "SHARED_INTENTION"]
    if not matches:
        return "UNKNOWN"
    claim = matches[0]
    if claim.get("epistemicState") == "UNKNOWN" or claim.get("object") == "UNKNOWN":
        return "UNKNOWN"
    if claim.get("confirmationState") != "USER_CONFIRMED" and claim.get("object") != "NO_PREFERENCE":
        return "UNKNOWN"
    if claim.get("object") in {"WILLING", "DECLINED", "NO_PREFERENCE"}:
        return claim["object"]
    return "UNKNOWN"


def experience_opportunities(left_view: dict, right_view: dict) -> list[dict]:
    """Traceable experience candidates. DOES plus ATTENDS is not enough to be complementary.

    This is the C3 research entry. It must not call draft_experience_opportunity.
    """
    from relationship_b04.activity_relations import relation_between

    left_claims = _require_public(left_view)
    right_claims = _require_public(right_view)
    left_activities = [claim for claim in left_claims if claim.get("predicate") == "ACTIVITY" and _confirmed(claim)]
    right_activities = [claim for claim in right_claims if claim.get("predicate") == "ACTIVITY" and _confirmed(claim)]
    opportunities = []
    for left in left_activities:
        for right in right_activities:
            left_name = left.get("object")
            right_name = right.get("object")
            if not isinstance(left_name, str) or not isinstance(right_name, str):
                continue
            link = relation_between(left_name, right_name)
            left_stance = _specific_stance(left_claims, left_name)
            right_stance = _specific_stance(right_claims, right_name)
            global_left = _global_willingness(left_claims)
            global_right = _global_willingness(right_claims)
            unknowns = []
            if left_stance == "UNSPECIFIED" or right_stance == "UNSPECIFIED":
                unknowns.append("SPECIFIC_ACTIVITY_WILLINGNESS")
            if left_stance == "UNCONFIRMED" or right_stance == "UNCONFIRMED":
                unknowns.append("UNCONFIRMED_ACTIVITY_WILLINGNESS")
            willingness_a = left_stance if left_stance in {"WILLING", "DECLINED"} else "UNKNOWN"
            willingness_b = right_stance if right_stance in {"WILLING", "DECLINED"} else "UNKNOWN"
            motivations = {left.get("motivation"), right.get("motivation")}
            motivation_conflict = None not in motivations and len(motivations) > 1
            motivation_support = None not in motivations and len(motivations) == 1
            if left_stance == "DECLINED" or right_stance == "DECLINED" or global_left == "DECLINED" or global_right == "DECLINED":
                relation = "CONFLICTING"
            elif willingness_a != "WILLING" or willingness_b != "WILLING":
                relation = "UNKNOWN"
            elif link == "SAME_ACTIVITY" and motivation_conflict:
                relation = "CONFLICTING"
            elif link == "SAME_ACTIVITY" and left.get("participation") == "DOES" and right.get("participation") == "DOES":
                relation = "SHARED"
            elif link in {"COMPLEMENTARY_ROLE", "SHARED_CONTEXT"} and {left.get("participation"), right.get("participation")} == {"DOES", "ATTENDS"}:
                relation = "COMPLEMENTARY"
            else:
                relation = "EXPLORATORY"
            if link == "NO_KNOWN_RELATION" and relation == "COMPLEMENTARY":
                relation = "EXPLORATORY"
            opportunities.append({
                "opportunityId": f"{left_name}:{left.get('participation')}|{right_name}:{right.get('participation')}|{link}",
                "activityRefsA": [left.get("claimId")],
                "activityRefsB": [right.get("claimId")],
                "participationRelation": "SAME_ROLE" if left.get("participation") == right.get("participation") else "DIFFERENT_ROLE",
                "motivationSupport": motivation_support,
                "motivationConflict": motivation_conflict,
                "willingnessA": willingness_a,
                "willingnessB": willingness_b,
                "globalWillingnessA": global_left,
                "globalWillingnessB": global_right,
                "relationType": relation,
                "activityRelation": link,
                "evidenceRefsA": list(left.get("evidenceRefs") or []),
                "evidenceRefsB": list(right.get("evidenceRefs") or []),
                "applicableConditions": ["SPECIFIC_ACTIVITY_INTENTION" if left_stance != "UNSPECIFIED" and right_stance != "UNSPECIFIED" else "GLOBAL_SHARED_INTENTION_ONLY"],
                "materialUnknowns": unknowns,
                "candidateStatus": "CANDIDATE",
                "willingnessConfirmed": willingness_a == "WILLING" and willingness_b == "WILLING",
                "confirmedMutualSatisfaction": False,
                "publishesMatch": False,
            })
    return opportunities


def rank_experience(owner_view: dict, candidates: list[tuple[str, dict]]) -> dict:
    rows = []
    for candidate_id, view in candidates:
        opportunities = experience_opportunities(owner_view, view)
        shared = sum(item["relationType"] == "SHARED" for item in opportunities)
        complementary = sum(item["relationType"] == "COMPLEMENTARY" for item in opportunities)
        exploratory = sum(item["relationType"] == "EXPLORATORY" for item in opportunities)
        if shared == 0 and complementary == 0 and exploratory == 0:
            rows.append({
                "candidateId": candidate_id,
                "status": "UNRESOLVED",
                "value": None,
                "opportunities": opportunities,
                "basis": "EXPERIENCE_OPPORTUNITY",
                "publishesMatch": False,
            })
            continue
        rows.append({
            "candidateId": candidate_id,
            "status": "OK",
            "value": shared * 4 + complementary * 2 + exploratory,
            "shared": shared,
            "complementary": complementary,
            "exploratory": exploratory,
            "opportunities": opportunities,
            "supports": [item["opportunityId"] for item in opportunities if item["relationType"] in {"SHARED", "COMPLEMENTARY"}],
            "conflicts": [item["opportunityId"] for item in opportunities if item["relationType"] == "CONFLICTING"],
            "unknowns": [item["opportunityId"] for item in opportunities if item["relationType"] == "UNKNOWN"],
            "basis": "EXPERIENCE_OPPORTUNITY",
            "willingnessUpgraded": any(item["willingnessConfirmed"] and item["materialUnknowns"] for item in opportunities),
            "publishesMatch": False,
            "externalModelCalls": 0,
        })
    return _rank(rows)


def fuse_partial_c1_c3(c1_ranked: list, c3_ranked: list, *, eligible: set, k_constant: int = 60, weights: list[float] | None = None) -> dict:
    """Equal-weight RRF of C1-C and C3. C2 is absent and is not invented."""
    if weights is None:
        weights = [1.0, 1.0]
    if len(weights) != 2 or any(not isinstance(weight, (int, float)) or weight < 0 for weight in weights):
        raise ValueError("partial fusion requires two explicit non-negative weights")
    if k_constant < 1:
        raise ValueError("k_constant must be positive")
    lanes = {"C1-C": c1_ranked, "C3": c3_ranked}
    scores = {}
    trace = {}
    for lane, weight in zip(("C1-C", "C3"), weights):
        seen = []
        for item in lanes[lane]:
            if item in seen or item not in eligible:
                continue
            seen.append(item)
        for rank, item in enumerate(seen, start=1):
            term = weight / (k_constant + rank)
            scores[item] = scores.get(item, 0.0) + term
            trace.setdefault(item, []).append({"lane": lane, "rank": rank, "weight": weight, "term": term})
    order = sorted(scores, key=lambda item: (-scores[item], str(item)))
    return {
        "status": "C4-PARTIAL-C1-C3",
        "comparison": "RUN",
        "c2Available": False,
        "completeC4": False,
        "weightsFrozen": False,
        "weights": list(weights),
        "kConstant": k_constant,
        "order": order,
        "scores": scores,
        "trace": trace,
        "eligibilityViolation": 0,
        "externalModelCalls": 0,
        "externalEmbeddingCalls": 0,
        "simulatedVectors": False,
        "publishesMatch": False,
    }
