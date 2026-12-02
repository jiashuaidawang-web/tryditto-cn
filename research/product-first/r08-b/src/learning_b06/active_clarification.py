"""Deterministic clarification questions. No LLM calls."""

from __future__ import annotations

from learning_b06.versioning import digest, with_gate_flags


TEMPLATES = {
    "CRITICAL_UNKNOWN": "关于「{feature}」，你是否愿意补充一个明确偏好，以便改善后续匹配？",
    "FEEDBACK_REASON_UNKNOWN": "你提到不愿再次见面，但原因仍不明确。这更接近关系感受、时间安排，还是其他原因？",
    "HYPOTHESIS_CONFIRM": "我们理解到你可能偏好「{feature}」=「{value}」。这是否符合你的真实想法？",
    "KNOWLEDGE_CONFLICT": "你此前确认过「{feature}」=「{old}」，现在的表达是「{new}」。应以哪一个作为当前有效声明？",
    "RANKING_GAP": "当前候选排序缺少「{feature}」信息。你是否愿意做一个简短确认？",
}


def build_question(
    *,
    question_id: str,
    owner_id: str,
    target_knowledge: str,
    source_refs: list[str],
    question_purpose: str,
    estimated_decision_impact: str,
    sensitivity_level: str,
    priority: int,
    question_text: str,
    status: str,
    asked_at: str | None,
) -> dict:
    body = {
        "questionId": question_id,
        "ownerId": owner_id,
        "targetKnowledge": target_knowledge,
        "sourceRefs": list(source_refs),
        "questionPurpose": question_purpose,
        "estimatedDecisionImpact": estimated_decision_impact,
        "sensitivityLevel": sensitivity_level,
        "priority": priority,
        "questionText": question_text,
        "status": status,
        "askedAt": asked_at,
        "answeredAt": None,
        "declined": False,
        "templateBased": True,
        "llmCalled": False,
        "claimsCalibratedInfoGain": False,
    }
    row = with_gate_flags(body)
    row["contentDigest"] = digest({k: row[k] for k in row if k != "contentDigest"})
    return row


def priority_score(
    *,
    has_critical_unknown: bool,
    blocks_legal_candidate: bool,
    affects_explicit_preference: bool,
    has_knowledge_conflict: bool,
    already_asked: bool,
    declined: bool,
) -> tuple[int, list[str]]:
    """Higher is more urgent. Not an information-gain probability."""
    if declined or already_asked:
        return 0, ["SUPPRESSED_REPEAT_OR_DECLINED"]
    score = 0
    reasons = []
    if has_critical_unknown:
        score += 40
        reasons.append("CRITICAL_UNKNOWN")
    if blocks_legal_candidate:
        score += 30
        reasons.append("BLOCKS_LEGAL_CANDIDATE")
    if has_knowledge_conflict:
        score += 20
        reasons.append("KNOWLEDGE_CONFLICT")
    if affects_explicit_preference:
        score += 10
        reasons.append("AFFECTS_EXPLICIT_PREFERENCE")
    return score, reasons


def propose_questions(
    *,
    owner_id: str,
    critical_unknowns: list[str],
    unclear_feedback_refs: list[str],
    hypotheses: list[dict],
    conflicts: list[dict],
    ranking_gaps: list[str],
    asked_features: set[str],
    declined_features: set[str],
    at: str,
) -> list[dict]:
    out = []
    n = 0
    for feature in critical_unknowns:
        pri, _ = priority_score(
            has_critical_unknown=True,
            blocks_legal_candidate=True,
            affects_explicit_preference=False,
            has_knowledge_conflict=False,
            already_asked=feature in asked_features,
            declined=feature in declined_features,
        )
        if pri <= 0:
            continue
        n += 1
        out.append(
            build_question(
                question_id=f"cq__{owner_id}__{n:03d}",
                owner_id=owner_id,
                target_knowledge=feature,
                source_refs=[],
                question_purpose="CRITICAL_UNKNOWN",
                estimated_decision_impact="HIGH",
                sensitivity_level="MEDIUM",
                priority=pri,
                question_text=TEMPLATES["CRITICAL_UNKNOWN"].format(feature=feature),
                status="PROPOSED",
                asked_at=at,
            )
        )
    for ref in unclear_feedback_refs:
        pri, _ = priority_score(
            has_critical_unknown=False,
            blocks_legal_candidate=False,
            affects_explicit_preference=True,
            has_knowledge_conflict=False,
            already_asked=False,
            declined=False,
        )
        n += 1
        out.append(
            build_question(
                question_id=f"cq__{owner_id}__{n:03d}",
                owner_id=owner_id,
                target_knowledge="feedback_reason",
                source_refs=[ref],
                question_purpose="FEEDBACK_REASON_UNKNOWN",
                estimated_decision_impact="MEDIUM",
                sensitivity_level="MEDIUM",
                priority=pri,
                question_text=TEMPLATES["FEEDBACK_REASON_UNKNOWN"],
                status="PROPOSED",
                asked_at=at,
            )
        )
    for hyp in hypotheses:
        if hyp.get("hypothesisStatus") not in {"PROPOSED", "NEEDS_CLARIFICATION"}:
            continue
        feature = hyp.get("targetFeature") or "preference"
        if feature in declined_features or feature in asked_features:
            continue
        value = (hyp.get("proposedPreference") or {}).get("value") or (
            hyp.get("proposedPreference") or {}
        ).get("kind")
        pri, _ = priority_score(
            has_critical_unknown=False,
            blocks_legal_candidate=False,
            affects_explicit_preference=True,
            has_knowledge_conflict=False,
            already_asked=False,
            declined=False,
        )
        n += 1
        out.append(
            build_question(
                question_id=f"cq__{owner_id}__{n:03d}",
                owner_id=owner_id,
                target_knowledge=feature,
                source_refs=[hyp.get("hypothesisId")],
                question_purpose="HYPOTHESIS_CONFIRM",
                estimated_decision_impact="MEDIUM",
                sensitivity_level="LOW",
                priority=pri,
                question_text=TEMPLATES["HYPOTHESIS_CONFIRM"].format(feature=feature, value=value),
                status="PROPOSED",
                asked_at=at,
            )
        )
    for conflict in conflicts:
        feature = conflict.get("feature")
        if not feature or feature in declined_features:
            continue
        pri, _ = priority_score(
            has_critical_unknown=False,
            blocks_legal_candidate=False,
            affects_explicit_preference=True,
            has_knowledge_conflict=True,
            already_asked=False,
            declined=False,
        )
        n += 1
        out.append(
            build_question(
                question_id=f"cq__{owner_id}__{n:03d}",
                owner_id=owner_id,
                target_knowledge=feature,
                source_refs=conflict.get("sourceRefs") or [],
                question_purpose="KNOWLEDGE_CONFLICT",
                estimated_decision_impact="HIGH",
                sensitivity_level="HIGH",
                priority=pri,
                question_text=TEMPLATES["KNOWLEDGE_CONFLICT"].format(
                    feature=feature, old=conflict.get("old"), new=conflict.get("new")
                ),
                status="PROPOSED",
                asked_at=at,
            )
        )
    for feature in ranking_gaps:
        if feature in asked_features or feature in declined_features:
            continue
        pri, _ = priority_score(
            has_critical_unknown=False,
            blocks_legal_candidate=True,
            affects_explicit_preference=False,
            has_knowledge_conflict=False,
            already_asked=False,
            declined=False,
        )
        n += 1
        out.append(
            build_question(
                question_id=f"cq__{owner_id}__{n:03d}",
                owner_id=owner_id,
                target_knowledge=feature,
                source_refs=[],
                question_purpose="RANKING_GAP",
                estimated_decision_impact="MEDIUM",
                sensitivity_level="LOW",
                priority=pri,
                question_text=TEMPLATES["RANKING_GAP"].format(feature=feature),
                status="PROPOSED",
                asked_at=at,
            )
        )
    out.sort(key=lambda q: (-q["priority"], q["questionId"]))
    return out


def record_decline(question: dict, *, at: str) -> dict:
    out = dict(question)
    out["declined"] = True
    out["status"] = "DECLINED"
    out["answeredAt"] = at
    out["contentDigest"] = digest({k: out[k] for k in out if k != "contentDigest"})
    return with_gate_flags(out)
