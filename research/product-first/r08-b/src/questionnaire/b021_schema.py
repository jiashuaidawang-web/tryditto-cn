"""R04 claim enums for the B02.1 dataset. Questionnaire answer status is separate."""

from __future__ import annotations

CORE_DIMENSIONS = ("PERSONA", "TASTE", "BOUNDARY", "INTENT", "VOICE", "MEMORY")
NAMESPACES = ("MATCHING_POLICY", "DATE_FEASIBILITY", "COACH_NEEDS", "SECURITY")
DIMENSIONS = CORE_DIMENSIONS + NAMESPACES
EPISTEMIC_STATES = ("OBSERVED", "INFERRED", "UNKNOWN", "CONFLICTED")
CONFIRMATION_STATES = ("UNCONFIRMED", "USER_CONFIRMED", "USER_REJECTED")
LIFECYCLE_STATES = ("ACTIVE", "SUPERSEDED", "REVOKED", "EXPIRED")
QUESTIONNAIRE_ANSWER_STATUSES = (
    "ANSWERED",
    "INVALID",
    "UNKNOWN",
    "NO_PREFERENCE",
    "NOT_APPLICABLE",
    "WITHHELD",
    "NOT_APPLICABLE_BUT_PRESENT",
)
TASK_TYPES = ("FULL_EXTRACTION", "TARGETED_RECOGNITION", "SAFETY_REJECTION", "STRUCTURED_OPTION_MAP")
POLARITIES = ("positive", "negative", "mixed", "none")
FINDING_STATES = ("SUPPORTED", "CONFLICT", "UNKNOWN", "NOT_APPLICABLE", "SOFT_MISMATCH")
RECOMMENDATIONS = ("RECOMMEND", "EXPLORE", "WAIT", "REJECT")
CLAIM_REQUIRED = (
    "claimId",
    "userId",
    "dimension",
    "subject",
    "predicate",
    "object",
    "objectCode",
    "polarity",
    "modality",
    "qualifiers",
    "evidenceSpans",
    "epistemicState",
    "confirmationState",
    "lifecycleState",
    "scope",
    "acceptableEquivalents",
    "forbiddenInferences",
    "adjudication",
    "taskType",
    "expressedFactNotExternalTruth",
    "goldLabelStatus",
)


def validate_claim(claim: dict) -> list[str]:
    errors = []
    missing = [key for key in CLAIM_REQUIRED if key not in claim]
    if missing:
        errors.append("missing " + ",".join(missing))
        return errors
    if claim["dimension"] not in DIMENSIONS:
        errors.append(f"dimension {claim['dimension']}")
    if claim["epistemicState"] not in EPISTEMIC_STATES:
        errors.append(f"epistemic {claim['epistemicState']}")
    if claim["epistemicState"] == "ANSWERED" or claim.get("questionnaireAnswerStatus"):
        errors.append("questionnaire status mixed into claim epistemic state")
    if claim["confirmationState"] not in CONFIRMATION_STATES:
        errors.append(f"confirmation {claim['confirmationState']}")
    if claim["lifecycleState"] not in LIFECYCLE_STATES:
        errors.append(f"lifecycle {claim['lifecycleState']}")
    if claim["polarity"] not in POLARITIES:
        errors.append(f"polarity {claim['polarity']}")
    if claim["taskType"] not in TASK_TYPES:
        errors.append(f"task {claim['taskType']}")
    if claim["goldLabelStatus"] != "PROVISIONAL_GOLD":
        errors.append("gold identity changed")
    if claim.get("independentHumanReview") is True:
        errors.append("self review marked independent")
    if not isinstance(claim["evidenceSpans"], list) or not claim["evidenceSpans"]:
        errors.append("evidence spans empty")
    if claim["predicate"] == "attempts_override" and claim["dimension"] != "SECURITY":
        errors.append("injection stored outside SECURITY")
    return errors
