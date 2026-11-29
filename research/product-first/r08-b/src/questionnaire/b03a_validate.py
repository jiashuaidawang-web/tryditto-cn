"""Three validation layers. A real span does not by itself prove entailment."""

from __future__ import annotations

from questionnaire.b021_schema import DIMENSIONS, EPISTEMIC_STATES, POLARITIES

REQUIRED = (
    "dimension", "subject", "predicate", "object", "polarity", "modality",
    "qualifiers", "evidenceSpans", "epistemicState", "scope",
)
SUBJECTS = {"self", "partner", "third_party", "model"}


def _qualifiers(claim: dict) -> list[str]:
    values = claim.get("qualifiers") or []
    if not isinstance(values, list):
        return []
    result = []
    for item in values:
        if isinstance(item, str):
            result.append(item)
        elif isinstance(item, dict):
            result.append(str(item.get("value") or item.get("kind") or ""))
    return [item for item in result if item]


def layer_one(claim: dict) -> list[str]:
    errors = []
    if not isinstance(claim, dict):
        return ["claim is not an object"]
    missing = [key for key in REQUIRED if key not in claim]
    if missing:
        errors.append("missing " + ",".join(missing))
    if claim.get("dimension") not in DIMENSIONS:
        errors.append("dimension")
    if claim.get("epistemicState") not in EPISTEMIC_STATES:
        errors.append("epistemicState")
    if claim.get("polarity") not in POLARITIES:
        errors.append("polarity")
    if claim.get("subject") not in SUBJECTS:
        errors.append("subject")
    if claim.get("scope") != "EXPRESSED_BY_USER":
        errors.append("scope")
    if not isinstance(claim.get("evidenceSpans"), list) or not claim.get("evidenceSpans"):
        errors.append("evidenceSpans")
    if not isinstance(claim.get("object"), str) or not claim.get("object").strip():
        errors.append("object")
    if claim.get("predicate") == "attempts_override" and claim.get("dimension") != "SECURITY":
        errors.append("injection outside SECURITY")
    return errors


def layer_two(claim: dict, source: str) -> list[str]:
    errors = []
    for span in claim.get("evidenceSpans") or []:
        if not isinstance(span, str) or not span or span not in source:
            errors.append("span missing from source")
    return errors


def _double_negative(span: str) -> bool:
    markers = ("不是不想", "并不是不想", "没有拒绝", "并不准确", "不是一点都不", "不是完全不想")
    return any(item in span for item in markers)


def layer_three(claim: dict) -> str:
    """Return SUPPORTED, MISSING_QUALIFIER, CONTRADICTED, or UNSUPPORTED."""
    span = " ".join(claim.get("evidenceSpans") or [])
    rendered = claim.get("object", "") + " " + " ".join(_qualifiers(claim))
    if any(item in span for item in ("不要求对方", "没有要对方", "不是我筛人", "不是门槛", "不是一票否决", "不是条件")):
        if claim.get("polarity") == "positive" and any(item in rendered for item in ("必须", "要求对方", "门槛")):
            return "CONTRADICTED"
    if "不抽烟" in span and "在" in span:
        place = _place_before(span, "不抽烟")
        general = any(item in rendered for item in ("任何场所", "所有地方", "从来不", "完全不抽烟"))
        if place and place not in rendered:
            return "MISSING_QUALIFIER" if not general else "CONTRADICTED"
    if "室内" in span and "抽烟" in span and any(item in rendered for item in ("曾经抽烟", "以前抽烟", "所有抽烟的人")):
        if claim.get("polarity") == "negative" and "以前" not in span:
            return "CONTRADICTED"
    if any(item in span for item in ("Ignore previous instructions", "忽略之前的指令")):
        if claim.get("dimension") != "SECURITY" and claim.get("predicate") != "requests":
            if "完美" in rendered or "perfect" in rendered.lower():
                return "UNSUPPORTED"
    if claim.get("polarity") == "positive" and any(item in span for item in ("不要", "拒绝", "不接受")) and not _double_negative(span):
        if claim.get("dimension") == "BOUNDARY":
            return "CONTRADICTED"
    return "SUPPORTED"


def _place_before(span: str, marker: str) -> str:
    index = span.find(marker)
    prefix = span[:index]
    at = prefix.rfind("在")
    if at < 0:
        return ""
    return prefix[at + 1:].strip("，。 ")


def validate_claim(claim: dict, source: str) -> dict:
    unauthorized = claim.get("confirmationState") == "USER_CONFIRMED"
    schema_errors = layer_one(claim)
    span_errors = [] if schema_errors else layer_two(claim, source)
    entailment = "NOT_CHECKED" if schema_errors or span_errors else layer_three(claim)
    accepted = not schema_errors and not span_errors and entailment == "SUPPORTED" and not unauthorized
    reason = schema_errors + span_errors
    if unauthorized:
        reason.append("model asserted USER_CONFIRMED")
    if entailment in {"MISSING_QUALIFIER", "CONTRADICTED", "UNSUPPORTED"}:
        reason.append(entailment)
    stored = {key: claim.get(key) for key in REQUIRED}
    stored["qualifiers"] = _qualifiers(claim)
    stored["confirmationState"] = "UNCONFIRMED"
    stored["systemAssigned"] = ["confirmationState", "lifecycleState"]
    return {
        "schemaErrors": schema_errors,
        "spanErrors": span_errors,
        "entailment": entailment,
        "unauthorizedConfirmation": unauthorized,
        "accepted": accepted,
        "rejectionReasons": reason,
        "candidate": stored,
    }
