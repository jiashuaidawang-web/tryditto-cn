"""Evidence checks that do not treat an untested span as supported knowledge."""

from __future__ import annotations

STATUSES = (
    "SUPPORTED",
    "PARTIALLY_SUPPORTED",
    "CONTRADICTED",
    "UNSUPPORTED",
    "UNVERIFIED",
    "NEEDS_ADJUDICATION",
)
ACTIVATING = {"SUPPORTED"}


def _bits(claim: dict) -> str:
    qualifiers = claim.get("qualifiers") or []
    extra = " ".join(item if isinstance(item, str) else str(item) for item in qualifiers)
    return " ".join(str(claim.get(key) or "") for key in ("predicate", "object")) + " " + extra


def _span_text(claim: dict) -> str:
    return " ".join(span for span in claim.get("evidenceSpans") or [] if isinstance(span, str))


def _clause_has_governing_negation(text: str, phrase: str) -> bool:
    start = text.find(phrase)
    if start < 0:
        return False
    window = text[max(0, start - 4):start]
    return any(mark in window for mark in ("不", "没", "别", "非"))


def _asserts_requirement(text: str) -> bool:
    for phrase in ("要求对方", "必须", "门槛"):
        if phrase in text and not _clause_has_governing_negation(text, phrase):
            return True
    return False


def _denies_requirement(text: str) -> bool:
    return any(phrase in text for phrase in ("不要求对方", "没有要对方", "不是我筛人", "没有因此拒绝", "不是门槛"))


def validate_entailment(claim: dict, source: str) -> dict:
    """Return a status. UNVERIFIED is not activated knowledge."""
    spans = [span for span in claim.get("evidenceSpans") or [] if isinstance(span, str) and span]
    if not spans or any(span not in source for span in spans):
        return {"status": "UNSUPPORTED", "reason": "evidence span is absent from the source", "activates": False}
    span = _span_text(claim)
    rendered = _bits(claim)
    negation_held_apart = claim.get("polarity") == "negative" or any(
        item in {"没有", "不", "没", "并非"} for item in (claim.get("qualifiers") or []) if isinstance(item, str)
    )
    if _denies_requirement(span) and _asserts_requirement(rendered) and not _denies_requirement(rendered) and not negation_held_apart:
        return {"status": "CONTRADICTED", "reason": "the span denies a requirement the claim asserts", "activates": False}
    if "没有因此拒绝" in span and "以前抽过" in span:
        if "因此拒绝" in rendered and _clause_has_governing_negation(rendered, "因此拒绝"):
            return {"status": "PARTIALLY_SUPPORTED", "reason": "former smoking is explicitly not a rejection", "activates": False}
        if _asserts_requirement(rendered) or ("拒绝" in rendered and not _clause_has_governing_negation(rendered, "拒绝") and claim.get("polarity") == "negative"):
            return {"status": "CONTRADICTED", "reason": "the claim rejects the exception the span keeps", "activates": False}
        return {"status": "PARTIALLY_SUPPORTED", "reason": "the span states a non-rejection exception", "activates": False}
    if "是我的边界" in span or "个人边界" in rendered:
        if "抽烟" in rendered and claim.get("polarity") == "positive" and "不" not in rendered:
            return {"status": "NEEDS_ADJUDICATION", "reason": "positive boundary wording could be a smoking acceptance", "activates": False}
        if "规定" in span and "边界" in rendered:
            return {"status": "PARTIALLY_SUPPORTED", "reason": "the claim states who owns the boundary, not a smoking acceptance", "activates": False}
    if "不抽烟" in span and "在" in span:
        place_at = span.rfind("在", 0, span.find("不抽烟"))
        place = span[place_at + 1:span.find("不抽烟")].strip("，。 ") if place_at >= 0 else ""
        if place and place not in rendered and "不抽烟" not in rendered and "no smoking" not in rendered.lower():
            return {"status": "UNVERIFIED", "reason": "location-scoped negation is not restated", "activates": False}
        if place and place in rendered:
            return {"status": "PARTIALLY_SUPPORTED", "reason": "location is kept; full entailment is not automatic", "activates": False}
        return {"status": "NEEDS_ADJUDICATION", "reason": "the negation may have lost its place", "activates": False}
    compact_span = "".join(character for character in span if character not in "。，、 ")
    compact_object = "".join(character for character in str(claim.get("object") or "") if character not in "。，、 ")
    if compact_object and compact_object == compact_span and not _asserts_requirement(rendered):
        return {"status": "SUPPORTED", "reason": "the object restates the cited clause", "activates": True}
    if compact_object and compact_object in compact_span and len(compact_object) >= 2:
        return {"status": "PARTIALLY_SUPPORTED", "reason": "the object is only part of the cited clause", "activates": False}
    return {"status": "UNVERIFIED", "reason": "no tested entailment rule covers this claim", "activates": False}
