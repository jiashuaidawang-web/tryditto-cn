"""Evidence rules for one direction. Labels are not copied from onboarding scripts."""

from __future__ import annotations

ROMANTIC = {"Serious relationship", "Life partner", "Casual dates"}
FRIEND = {"New friends"}
ADJACENT = {frozenset({"Serious relationship", "Life partner"})}


def _goals(claims: list[dict]) -> set[str]:
    return {claim["object"] for claim in claims if claim["objectCode"] == "intent.goal" and claim["epistemicState"] == "OBSERVED"}


def _has(claims: list[dict], code: str, epistemic: str | None = None) -> bool:
    return any(claim["objectCode"] == code and (epistemic is None or claim["epistemicState"] == epistemic) for claim in claims)


def _ids(claims: list[dict], code: str) -> list[str]:
    return [claim["claimId"] for claim in claims if claim["objectCode"] == code]


def _finding(requirement: str, refs: list[str], evidence: list[str], state: str, rationale: str) -> dict:
    return {
        "requirementRef": requirement,
        "ownerRequirementRefs": refs,
        "candidateEvidenceRefs": evidence,
        "state": state,
        "rationale": rationale,
    }


def direction_assessment(owner: dict, candidate: dict, purpose: str = "ROMANTIC_MATCH") -> dict:
    """Compare owner requirements with candidate evidence. Same hobby is not a result."""
    own = owner["claims"]
    other = candidate["claims"]
    findings = []
    goals = _goals(own)
    other_goals = _goals(other)
    romantic = goals & ROMANTIC
    friend_only = bool(goals & FRIEND) and not romantic and not _has(own, "intent.undecided")
    other_romantic = other_goals & ROMANTIC
    other_friend_only = bool(other_goals & FRIEND) and not other_romantic and not _has(other, "intent.undecided")
    if _has(own, "intent.conflicted", "CONFLICTED"):
        findings.append(_finding("intent.coherence", _ids(own, "intent.conflicted"), [], "UNKNOWN", "主人自己的目标陈述互相冲突，先要确认哪一句算数。"))
    elif _has(own, "intent.undecided"):
        findings.append(_finding("intent.goal", _ids(own, "intent.undecided"), _ids(other, "intent.goal"), "UNKNOWN", "主人还没选定朋友或恋爱。"))
    elif purpose == "ROMANTIC_MATCH" and friend_only:
        findings.append(_finding("intent.purpose", _ids(own, "intent.goal"), _ids(other, "intent.goal"), "CONFLICT", "主人只表达了交朋友，这段关系不能当成恋爱推荐。"))
    elif purpose == "ROMANTIC_MATCH" and romantic:
        if _has(other, "intent.undecided") and not other_romantic:
            findings.append(_finding("intent.goal", _ids(own, "intent.goal"), _ids(other, "intent.undecided"), "UNKNOWN", "对方还没选定关系目标。"))
        elif other_friend_only:
            findings.append(_finding("intent.goal", _ids(own, "intent.goal"), _ids(other, "intent.goal"), "CONFLICT", "对方只表达了交朋友。"))
        elif other_romantic:
            same = bool(romantic & other_romantic)
            adjacent = False
            if len(romantic) == 1 and len(other_romantic) == 1:
                adjacent = frozenset({next(iter(romantic)), next(iter(other_romantic))}) in ADJACENT
            if same or adjacent:
                findings.append(_finding("intent.goal", _ids(own, "intent.goal"), _ids(other, "intent.goal"), "SUPPORTED", "双方都表达了可进入恋爱用途的目标。这不是吸引力或成功预测。"))
            else:
                findings.append(_finding("intent.goal", _ids(own, "intent.goal"), _ids(other, "intent.goal"), "SOFT_MISMATCH", "双方都有恋爱目标，但具体目标并不相同。这是软差异，不是硬边界。"))
        else:
            findings.append(_finding("intent.goal", _ids(own, "intent.goal"), [], "UNKNOWN", "对方没有可引用的关系目标。"))
    if _has(own, "boundary.reject_indoor_smoking"):
        if _has(other, "persona.smokes"):
            findings.append(_finding("boundary.indoor_smoking", _ids(own, "boundary.reject_indoor_smoking"), _ids(other, "persona.smokes"), "CONFLICT", "主人拒绝室内抽烟，对方表达自己抽烟。"))
        elif _has(other, "persona.does_not_smoke"):
            findings.append(_finding("boundary.indoor_smoking", _ids(own, "boundary.reject_indoor_smoking"), _ids(other, "persona.does_not_smoke"), "SUPPORTED", "对方表达自己不抽烟。"))
        else:
            findings.append(_finding("boundary.indoor_smoking", _ids(own, "boundary.reject_indoor_smoking"), [], "UNKNOWN", "对方没有说明抽烟。未知不能当成通过。"))
    own_policy = [claim for claim in own if claim["objectCode"] == "policy.matching"]
    other_policy = [claim for claim in other if claim["objectCode"] == "policy.matching"]
    if own_policy and other_policy and own_policy[0]["object"] != other_policy[0]["object"]:
        findings.append(_finding("policy.matching", [own_policy[0]["claimId"]], [other_policy[0]["claimId"]], "SOFT_MISMATCH", "双方匹配节奏不同。这是策略差异，不是人品结论。"))
    if _has(own, "persona.solitude") and romantic:
        findings.append(_finding("persona.solitude", _ids(own, "persona.solitude"), [], "NOT_APPLICABLE", "需要独处和想认真谈可以同时成立，这里不记成逻辑矛盾。"))
    opportunities = []
    if _has(own, "activity.cooking_on_date") and _has(other, "activity.cooking_on_date"):
        opportunities.append({
            "activity": "cooking",
            "relationType": "SHARED",
            "status": "candidate",
            "supportRefs": _ids(own, "activity.cooking_on_date") + _ids(other, "activity.cooking_on_date"),
            "note": "双方都明确愿意把做饭放进约会。这只是体验候选。",
        })
    elif _has(own, "activity.cooking_on_date") and _has(other, "activity.music_on_date"):
        opportunities.append({
            "activity": "food_and_music",
            "relationType": "COMPLEMENTARY",
            "status": "hypothesis",
            "supportRefs": _ids(own, "activity.cooking_on_date") + _ids(other, "activity.music_on_date"),
            "note": "一个愿意做饭约会，一个愿意小型演出约会。互补只是假设。",
        })
    elif _has(own, "activity.cooking_on_date") and _has(other, "hobby.cooking") and not _has(other, "activity.cooking_on_date"):
        opportunities.append({
            "activity": "cooking",
            "relationType": "UNKNOWN",
            "status": "needs_willingness",
            "supportRefs": _ids(own, "activity.cooking_on_date") + _ids(other, "hobby.cooking"),
            "note": "对方有烹饪参与，但没有明确愿不愿意一起做。不能自动加分。",
        })
    hard_conflict = [item for item in findings if item["state"] == "CONFLICT"]
    hard_unknown = [item for item in findings if item["state"] == "UNKNOWN" and item["requirementRef"] in {"intent.goal", "intent.purpose", "intent.coherence", "boundary.indoor_smoking"}]
    supported = [item for item in findings if item["state"] == "SUPPORTED"]
    if hard_conflict:
        recommendation = "REJECT"
    elif hard_unknown:
        recommendation = "WAIT"
    elif supported:
        recommendation = "EXPLORE" if any(item["state"] == "SOFT_MISMATCH" for item in findings) or opportunities and opportunities[0]["status"] != "candidate" else "RECOMMEND"
    else:
        recommendation = "WAIT"
    if recommendation == "RECOMMEND" and any(item["status"] == "hypothesis" for item in opportunities):
        recommendation = "EXPLORE"
    questions = []
    if any(item["state"] == "UNKNOWN" and item["requirementRef"] == "boundary.indoor_smoking" for item in findings):
        questions.append("对方是否在室内抽烟？")
    if any(item["state"] == "UNKNOWN" and item["requirementRef"] == "intent.goal" for item in findings):
        questions.append("对方现在要朋友、恋爱，还是还没定？")
    if any(item["requirementRef"] == "intent.coherence" for item in findings):
        questions.append("哪一句关系目标算当前说法？")
    return {
        "ownerId": owner["id"],
        "candidateId": candidate["id"],
        "purpose": purpose,
        "ownerRequirementRefs": sorted({ref for item in findings for ref in item["ownerRequirementRefs"]}),
        "candidateEvidenceRefs": sorted({ref for item in findings for ref in item["candidateEvidenceRefs"]}),
        "supportedFindings": [item for item in findings if item["state"] == "SUPPORTED"],
        "conflicts": [item for item in findings if item["state"] == "CONFLICT"],
        "unknowns": [item for item in findings if item["state"] == "UNKNOWN"],
        "softMismatches": [item for item in findings if item["state"] == "SOFT_MISMATCH"],
        "experienceOpportunities": opportunities,
        "clarificationQuestions": questions,
        "provisionalRecommendation": recommendation,
        "notAttraction": True,
        "notRelationshipSuccess": True,
        "hobbyOverlapIgnored": True,
    }
