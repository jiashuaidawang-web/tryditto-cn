"""E0 deterministic relationship reasoning.

Rules read confirmed claims only. A retrieval rank is not an argument.
One direction's support is not copied onto the other direction.
No dimension is averaged into a compatibility score.
"""

from __future__ import annotations

from relationship_b04.retrieval import experience_opportunities

DIMENSIONS = (
    "SIMILARITY",
    "COMPLEMENTARITY",
    "PREFERENCE_SATISFACTION",
    "COMPATIBILITY",
    "SHARED_POSSIBILITY",
)
STATUSES = ("SUPPORTED", "CONFLICT", "UNKNOWN", "NOT_APPLICABLE")
COMPARISON_NOTE = "Similarity overlap does not establish the directional relationship. This reduction is not a compatibility score."


def _confirmed(claim: dict) -> bool:
    return claim.get("confirmationState") == "USER_CONFIRMED" and claim.get("epistemicState") == "OBSERVED"


def _refs(claim: dict) -> list[str]:
    return [ref for ref in claim.get("evidenceRefs") or [] if isinstance(ref, str)]


def _hypothesis(
    dimension: str,
    direction: str,
    status: str,
    scope: str,
    subject_refs: list[str],
    counterpart_refs: list[str],
    rationale: str,
    missing: list[str],
    contradiction: list[str],
) -> dict:
    if status not in STATUSES:
        raise ValueError("unknown relationship status")
    return {
        "hypothesisId": f"{dimension}:{direction}:{scope}",
        "relationDimension": dimension,
        "direction": direction,
        "subjectEvidenceRefs": list(subject_refs),
        "counterpartEvidenceRefs": list(counterpart_refs),
        "status": status,
        "scope": scope,
        "rationale": rationale,
        "missingEvidence": list(missing),
        "contradictionEvidence": list(contradiction),
        "publishesMatch": False,
    }


def comparison_status(hypotheses: list[dict]) -> str:
    statuses = {item["status"] for item in hypotheses}
    if "CONFLICT" in statuses:
        return "CONFLICT"
    if "SUPPORTED" in statuses:
        return "SUPPORTED"
    if "UNKNOWN" in statuses:
        return "UNKNOWN"
    return "NOT_APPLICABLE"


def relationship_comparison(hypotheses: list[dict]) -> str:
    """Activity overlap remains visible as SIMILARITY and does not by itself support the relationship."""
    return comparison_status([item for item in hypotheses if item["relationDimension"] != "SIMILARITY"])


def _activities(claims: list[dict]) -> list[dict]:
    return [
        claim for claim in claims
        if claim.get("predicate") == "ACTIVITY" and claim.get("subject") == "SELF" and _confirmed(claim)
    ]


def _preferences(claims: list[dict]) -> tuple[list[dict], list[dict], bool]:
    applicable = []
    missing = []
    no_preference = False
    for claim in claims:
        if claim.get("predicate") != "PREFERS" or claim.get("subject") != "PARTNER":
            continue
        if not _confirmed(claim) or claim.get("epistemicState") in {"UNKNOWN", "WITHHELD"}:
            missing.append(claim)
            continue
        if claim.get("object") == "NO_PREFERENCE":
            no_preference = True
            continue
        applicable.append(claim)
    return applicable, missing, no_preference


def _self_facts(claims: list[dict]) -> dict[str, dict]:
    found = {}
    for claim in claims:
        if claim.get("subject") != "SELF" or not _confirmed(claim):
            continue
        if claim.get("predicate") not in {"ACTIVITY", "HABIT"}:
            continue
        if isinstance(claim.get("object"), str):
            found.setdefault(claim["object"], claim)
    return found


def _declines(claims: list[dict]) -> dict[str, dict]:
    found = {}
    for claim in claims:
        if claim.get("predicate") != "ACTIVITY_INTENTION" or not _confirmed(claim):
            continue
        if claim.get("stance") == "DECLINED" and isinstance(claim.get("object"), str):
            found[claim["object"]] = claim
    return found


def _boundaries(claims: list[dict]) -> dict[str, dict]:
    found = {}
    for claim in claims:
        if claim.get("predicate") != "HARD_BOUNDARY" or claim.get("polarity") != "MUST_NOT" or not _confirmed(claim):
            continue
        if isinstance(claim.get("object"), str):
            found[claim["object"]] = claim
    return found


def _habits(claims: list[dict]) -> dict[str, dict]:
    found = {}
    for claim in claims:
        if (
            claim.get("predicate") == "HABIT"
            and claim.get("subject") == "SELF"
            and claim.get("polarity") == "IS"
            and _confirmed(claim)
            and isinstance(claim.get("object"), str)
        ):
            found[claim["object"]] = claim
    return found


def _public_view(claims: list[dict]) -> dict:
    return {
        "ok": True,
        "kind": "VERIFIED_DISCOVERY_KNOWLEDGE",
        "claims": claims,
        "exposesHardBoundaryText": False,
        "publishesMatch": False,
    }


def assess_direction(direction: str, owner_claims: list[dict], counterpart_claims: list[dict]) -> dict:
    """Judge one direction from that direction's own claims and the other person's self facts."""
    hypotheses = []
    hypotheses.extend(_similarity(direction, owner_claims, counterpart_claims))
    hypotheses.extend(_complementarity(direction, owner_claims, counterpart_claims))
    hypotheses.extend(_preference(direction, owner_claims, counterpart_claims))
    hypotheses.extend(_compatibility(direction, owner_claims, counterpart_claims))
    hypotheses.extend(_shared(direction, owner_claims, counterpart_claims))
    by_dimension = {name: [item for item in hypotheses if item["relationDimension"] == name] for name in DIMENSIONS}
    return {
        "direction": direction,
        "hypotheses": hypotheses,
        "dimensionStatus": {name: comparison_status(items) for name, items in by_dimension.items()},
        "comparisonStatus": relationship_comparison(hypotheses),
        "comparisonNote": COMPARISON_NOTE,
        "publishesMatch": False,
    }


def _similarity(direction: str, owner_claims: list[dict], counterpart_claims: list[dict]) -> list[dict]:
    left = _activities(owner_claims)
    right = _activities(counterpart_claims)
    if not left or not right:
        missing = []
        if not left:
            missing.append("OWNER_CONFIRMED_ACTIVITY")
        if not right:
            missing.append("COUNTERPART_CONFIRMED_ACTIVITY")
        return [_hypothesis("SIMILARITY", direction, "UNKNOWN", "confirmed-self-activity", [], [], "至少一侧没有已确认的本人活动。", missing, [])]
    overlap = sorted({claim["object"] for claim in left} & {claim["object"] for claim in right})
    if not overlap:
        return [_hypothesis("SIMILARITY", direction, "NOT_APPLICABLE", "confirmed-self-activity", [], [], "双方都有已确认活动，但没有相同活动。没有相同活动不是冲突。", [], [])]
    left_refs = [ref for claim in left if claim["object"] in overlap for ref in _refs(claim)]
    right_refs = [ref for claim in right if claim["object"] in overlap for ref in _refs(claim)]
    return [_hypothesis("SIMILARITY", direction, "SUPPORTED", "overlap:" + ",".join(overlap), left_refs, right_refs, "双方已确认参与同一活动。", [], [])]


def _complementarity(direction: str, owner_claims: list[dict], counterpart_claims: list[dict]) -> list[dict]:
    opportunities = experience_opportunities(_public_view(owner_claims), _public_view(counterpart_claims))
    matched = [item for item in opportunities if item.get("activityRelation") in {"COMPLEMENTARY_ROLE", "SHARED_CONTEXT"}]
    if not matched:
        return [_hypothesis("COMPLEMENTARITY", direction, "NOT_APPLICABLE", "activity-dictionary", [], [], "活动关系词典里没有角色互补或共享场景。", [], [])]
    found = []
    for item in matched:
        status = {"COMPLEMENTARY": "SUPPORTED", "CONFLICTING": "CONFLICT", "UNKNOWN": "UNKNOWN"}.get(item.get("relationType"), "NOT_APPLICABLE")
        if status == "NOT_APPLICABLE":
            continue
        found.append(_hypothesis(
            "COMPLEMENTARITY",
            direction,
            status,
            item["opportunityId"],
            list(item.get("evidenceRefsA") or []),
            list(item.get("evidenceRefsB") or []),
            "互补判断使用活动关系词典、参与角色和具体活动意愿。",
            list(item.get("materialUnknowns") or []),
            [item["opportunityId"]] if status == "CONFLICT" else [],
        ))
    return found or [_hypothesis("COMPLEMENTARITY", direction, "NOT_APPLICABLE", "activity-dictionary", [], [], "词典关系存在，但没有形成互补、冲突或未知判断。", [], [])]


def _preference(direction: str, owner_claims: list[dict], counterpart_claims: list[dict]) -> list[dict]:
    applicable, missing, no_preference = _preferences(owner_claims)
    facts = _self_facts(counterpart_claims)
    declines = _declines(counterpart_claims)
    boundaries = _boundaries(counterpart_claims)
    found = []
    for claim in missing:
        found.append(_hypothesis(
            "PREFERENCE_SATISFACTION",
            direction,
            "UNKNOWN",
            "missing:" + str(claim.get("object")),
            _refs(claim),
            [],
            "偏好未经确认，或本人标成未知、拒答。",
            [str(claim.get("object"))],
            [],
        ))
    if not applicable and not missing:
        return [_hypothesis(
            "PREFERENCE_SATISFACTION",
            direction,
            "NOT_APPLICABLE",
            "no-preference" if no_preference else "no-stated-preference",
            [],
            [],
            "这一侧没有已确认的对方偏好。" if not no_preference else "这一侧明确没有特定偏好。",
            [],
            [],
        )]
    for claim in applicable:
        obj = claim["object"]
        if obj in boundaries:
            found.append(_hypothesis("PREFERENCE_SATISFACTION", direction, "CONFLICT", obj, _refs(claim), _refs(boundaries[obj]), "对方已确认的硬边界直接反对这个偏好对象。", [], [obj]))
        elif obj in declines:
            found.append(_hypothesis("PREFERENCE_SATISFACTION", direction, "CONFLICT", obj, _refs(claim), _refs(declines[obj]), "对方已确认拒绝这个具体活动。", [], [obj]))
        elif obj in facts:
            found.append(_hypothesis("PREFERENCE_SATISFACTION", direction, "SUPPORTED", obj, _refs(claim), _refs(facts[obj]), "对方已确认的本人事实覆盖这个偏好对象。", [], []))
        else:
            found.append(_hypothesis("PREFERENCE_SATISFACTION", direction, "UNKNOWN", obj, _refs(claim), [], "对方没有关于该对象的已确认事实。缺少事实不是已知冲突。", [obj], []))
    return found


def _compatibility(direction: str, owner_claims: list[dict], counterpart_claims: list[dict]) -> list[dict]:
    boundaries = _boundaries(owner_claims)
    habits = _habits(counterpart_claims)
    if not boundaries:
        return [_hypothesis("COMPATIBILITY", direction, "NOT_APPLICABLE", "hard-boundary", [], [], "这一侧没有已确认的硬边界。", [], [])]
    hits = sorted(set(boundaries) & set(habits))
    if hits:
        return [
            _hypothesis(
                "COMPATIBILITY",
                direction,
                "CONFLICT",
                obj,
                _refs(boundaries[obj]),
                _refs(habits[obj]),
                "已确认硬边界与对方已确认习惯相交。这沿用资格规则里的边界对习惯。",
                [],
                [obj],
            )
            for obj in hits
        ]
    return [_hypothesis(
        "COMPATIBILITY",
        direction,
        "UNKNOWN",
        "hard-boundary-not-cleared",
        [ref for claim in boundaries.values() for ref in _refs(claim)],
        [],
        "硬边界存在，但对方没有相应的已确认习惯。没有撞上不等于边界已经清除。",
        sorted(boundaries),
        [],
    )]


def _shared(direction: str, owner_claims: list[dict], counterpart_claims: list[dict]) -> list[dict]:
    if not _activities(owner_claims) or not _activities(counterpart_claims):
        return [_hypothesis("SHARED_POSSIBILITY", direction, "NOT_APPLICABLE", "no-confirmed-activity", [], [], "没有两侧都已确认的活动，不能生成共同机会。", [], [])]
    blocked = set(_boundaries(owner_claims)) | set(_boundaries(counterpart_claims))
    boundary_status = _compatibility(direction, owner_claims, counterpart_claims)[0]["status"]
    if boundary_status == "CONFLICT":
        return [_hypothesis("SHARED_POSSIBILITY", direction, "CONFLICT", "blocked-by-hard-boundary", [], [], "已知硬边界冲突未清除，不生成共同机会。", [], sorted(blocked))]
    opportunities = experience_opportunities(_public_view(owner_claims), _public_view(counterpart_claims))
    found = []
    positives = []
    for item in opportunities:
        objects = set()
        for ref in (item.get("opportunityId") or "").split("|"):
            objects.add(ref.split(":", 1)[0])
        if blocked & objects:
            continue
        relation = item.get("relationType")
        if relation == "CONFLICTING":
            found.append(_hypothesis("SHARED_POSSIBILITY", direction, "CONFLICT", item["opportunityId"], list(item.get("evidenceRefsA") or []), list(item.get("evidenceRefsB") or []), "具体活动意愿或动机形成明确冲突。", [], [item["opportunityId"]]))
        elif relation in {"SHARED", "COMPLEMENTARY"} and item.get("willingnessConfirmed") is True and not item.get("materialUnknowns") and boundary_status != "UNKNOWN":
            positives.append(item)
        elif relation in {"SHARED", "COMPLEMENTARY"} and boundary_status == "UNKNOWN":
            found.append(_hypothesis("SHARED_POSSIBILITY", direction, "UNKNOWN", item["opportunityId"], list(item.get("evidenceRefsA") or []), list(item.get("evidenceRefsB") or []), "硬边界尚未被对方的已确认习惯清除，不把活动写成共同机会。", sorted(blocked), []))
        elif relation == "UNKNOWN":
            found.append(_hypothesis("SHARED_POSSIBILITY", direction, "UNKNOWN", item["opportunityId"], list(item.get("evidenceRefsA") or []), list(item.get("evidenceRefsB") or []), "活动存在，但具体意愿没有两侧都确认。", list(item.get("materialUnknowns") or []), []))
    for item in positives:
        found.append(_hypothesis("SHARED_POSSIBILITY", direction, "SUPPORTED", item["opportunityId"], list(item.get("evidenceRefsA") or []), list(item.get("evidenceRefsB") or []), "双方对这个具体活动都有已确认意愿，且没有已知限制冲突。", [], []))
    if found:
        return found
    return [_hypothesis("SHARED_POSSIBILITY", direction, "NOT_APPLICABLE", "no-concrete-opportunity", [], [], "没有可确认的具体共同机会。探索性相邻不升级为同意。", [], [])]


def assess_pair(pair_id: str, purpose: str, owner_id: str, candidate_id: str, owner_claims: list[dict], counterpart_claims: list[dict], context_digest: str) -> dict:
    forward = assess_direction("A_TO_B", owner_claims, counterpart_claims)
    backward = assess_direction("B_TO_A", counterpart_claims, owner_claims)
    forward["directionId"] = f"{owner_id}>{candidate_id}>{purpose}"
    backward["directionId"] = f"{candidate_id}>{owner_id}>{purpose}"
    groups = {name: [] for name in DIMENSIONS}
    for direction in (forward, backward):
        for item in direction["hypotheses"]:
            groups[item["relationDimension"]].append(item)
    cited = sorted({
        ref
        for direction in (forward, backward)
        for item in direction["hypotheses"]
        for ref in [*item["subjectEvidenceRefs"], *item["counterpartEvidenceRefs"], *item["contradictionEvidence"]]
        if isinstance(ref, str)
    })
    questions = sorted({
        code
        for direction in (forward, backward)
        for item in direction["hypotheses"]
        if item["status"] == "UNKNOWN"
        for code in item["missingEvidence"]
    })
    return {
        "pairId": pair_id,
        "purpose": purpose,
        "ownerId": owner_id,
        "candidateId": candidate_id,
        "directionAssessments": [forward, backward],
        "similarityEvidence": groups["SIMILARITY"],
        "complementarityEvidence": groups["COMPLEMENTARITY"],
        "preferenceSatisfaction": groups["PREFERENCE_SATISFACTION"],
        "compatibilityEvidence": groups["COMPATIBILITY"],
        "sharedPossibilities": [item for item in groups["SHARED_POSSIBILITY"] if item["status"] == "SUPPORTED"],
        "criticalConflicts": [item for item in forward["hypotheses"] + backward["hypotheses"] if item["status"] == "CONFLICT"],
        "missingKnowledge": [item for item in forward["hypotheses"] + backward["hypotheses"] if item["status"] == "UNKNOWN"],
        "clarificationQuestions": questions,
        "evidenceRefs": cited,
        "contextDigest": context_digest,
        "reasoningStrategy": "E0_DETERMINISTIC_RULES",
        "modelMetadata": {"provider": None, "model": None, "calls": 0, "configuration": "NOT_SELECTED"},
        "researchStatus": "DEVELOPMENT_DIAGNOSTIC",
        "semanticRelationshipAssessment": {
            "dimensions": list(DIMENSIONS),
            "directionStatus": {"A_TO_B": forward["dimensionStatus"], "B_TO_A": backward["dimensionStatus"]},
            "comparisonStatus": {"A_TO_B": forward["comparisonStatus"], "B_TO_A": backward["comparisonStatus"]},
            "notACompatibilityScore": True,
        },
        "retrievalRankUsedAsEvidence": False,
        "finalRecommendation": False,
        "effectiveRecommendation": False,
        "publishesMatch": False,
    }
