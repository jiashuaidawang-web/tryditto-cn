"""Separate a preserved semantic label from the effective recommendation.

The frozen B02 V2 label stays where it is. This module only reads it and writes
a new deterministic projection. It does not create an independent human gold label.
"""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict

from relationship_b04 import (
    AS_OF,
    DICTIONARY_VERSION,
    EXPIRES_AT,
    EXTERNAL_MODEL_CALLS,
    POLICY_VERSION,
    PROJECTION_VERSION,
    SCHEMA_VERSION,
)

HARD_BLOCK = frozenset({
    "UNDERAGE",
    "CONSENT_REVOKED",
    "BLOCKED",
    "BANNED",
    "TARGET",
    "BOUNDARY",
    "HARD_BOUNDARY",
    "INVALID_PROFILE",
    "AGE_RANGE",
    "HEIGHT_RANGE",
    "SELF_PAIR",
    "DUPLICATE_ID",
    "BIDIRECTIONAL_OBJECT_INCOMPATIBLE",
    "SYNTHETIC_CANNOT_MINT_REAL_AUTHORIZATION",
})
PURPOSE_BLOCK = frozenset({
    "INTENT_HYPOTHESIS_INCOMPATIBLE",
    "PURPOSE_INCOMPATIBLE",
    "FRIENDSHIP_ONLY_NOT_ROMANTIC",
    "NO_SHARED_ROMANTIC_GOAL",
    "ROMANTIC_ONLY_NOT_FRIENDSHIP",
    "NO_SHARED_FRIENDSHIP_GOAL",
})
CLARIFY = frozenset({
    "BOUNDARY_UNKNOWN",
    "INTENT_UNCERTAIN",
    "INTENT_UNKNOWN",
    "INTENT_HYPOTHESIS_UNCONFIRMED",
    "RELATIONSHIP_INTENT_UNCONFIRMED",
    "AGE_PREFERENCE_UNKNOWN",
    "HEIGHT_PREFERENCE_UNKNOWN",
    "TARGET_UNKNOWN",
    "CRITICAL_UNKNOWN",
    "CRITICAL_WITHHELD",
    "AUTHORIZATION_NOT_SATISFIED",
    "RECEIPT_EXPIRED",
    "RECEIPT_INVALID",
    "RECEIPT_VERSION_MISMATCH",
    "SNAPSHOT_MISMATCH",
    "SNAPSHOT_OWNER_MISMATCH",
    "SNAPSHOT_PURPOSE_MISMATCH",
    "UNVERIFIED_MODEL_OUTPUT",
    "SNAPSHOT_NOT_USABLE_FOR_RECOMMENDATION",
})
PURPOSE_CLARIFY = frozenset({
    "INTENT_UNCERTAIN",
    "INTENT_UNKNOWN",
    "INTENT_HYPOTHESIS_UNCONFIRMED",
    "RELATIONSHIP_INTENT_UNCONFIRMED",
})
ALIASES = {
    "BLOCKLIST": "BLOCKED",
    "BAN": "BANNED",
    "CONSENT": "CONSENT_REVOKED",
    "CONSENT_WITHDRAWN": "CONSENT_REVOKED",
    "MINOR": "UNDERAGE",
}


def _digest(payload: dict) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def normalize_reasons(reasons) -> list[str]:
    found = set()
    for reason in reasons or []:
        if not isinstance(reason, str) or not reason:
            continue
        found.add(ALIASES.get(reason, reason))
    return sorted(found)


def direction_source_digest(direction: dict) -> str:
    payload = {
        "pairId": direction.get("pairId"),
        "ownerId": direction.get("ownerId"),
        "candidateId": direction.get("candidateId"),
        "purpose": direction.get("purpose"),
        "provisionalRecommendation": direction.get("provisionalRecommendation"),
        "eligibilityStatus": direction.get("eligibilityStatus"),
        "profileEligibility": direction.get("profileEligibility"),
        "structuredGateReasons": normalize_reasons(direction.get("structuredGateReasons")),
    }
    return _digest(payload)


def research_receipt(direction: dict, *, as_of: str = AS_OF, expires_at: str = EXPIRES_AT) -> dict:
    """A synthetic research receipt. It is not a real user's authorization."""
    return {
        "receiptId": "research-" + direction_source_digest(direction)[:16],
        "ownerId": direction.get("ownerId"),
        "candidateId": direction.get("candidateId"),
        "purpose": direction.get("purpose"),
        "policyVersion": POLICY_VERSION,
        "status": "RESEARCH_VALID",
        "consentState": "SYNTHETIC_RESEARCH",
        "realUserAuthorization": False,
        "provenance": "REVIEWED_SYNTHETIC",
        "schemaVersion": SCHEMA_VERSION,
        "dictionaryVersion": DICTIONARY_VERSION,
        "asOf": as_of,
        "expiresAt": expires_at,
    }


def _expired(receipt: dict, as_of: str) -> bool:
    expires_at = receipt.get("expiresAt")
    if not isinstance(expires_at, str) or not isinstance(as_of, str):
        return True
    return expires_at <= as_of


def receipt_reasons(receipt: dict | None, expected: dict) -> list[str]:
    if not isinstance(receipt, dict):
        return ["RECEIPT_INVALID"]
    reasons = set()
    if receipt.get("realUserAuthorization") is True or receipt.get("provenance") in {"REAL_USER", "PRODUCTION"}:
        reasons.add("SYNTHETIC_CANNOT_MINT_REAL_AUTHORIZATION")
    if receipt.get("ownerId") != expected.get("ownerId") or receipt.get("purpose") != expected.get("purpose"):
        reasons.add("RECEIPT_INVALID")
    if receipt.get("candidateId") not in {None, expected.get("candidateId")}:
        reasons.add("RECEIPT_INVALID")
    if receipt.get("status") in {"REVOKED", "WITHDRAWN"} or receipt.get("consentState") in {"REVOKED", "WITHDRAWN"}:
        reasons.add("CONSENT_REVOKED")
    if receipt.get("consentState") == "NOT_SATISFIED" or receipt.get("status") == "NOT_SATISFIED":
        reasons.add("AUTHORIZATION_NOT_SATISFIED")
    if receipt.get("status") == "EXPIRED" or _expired(receipt, expected.get("asOf", AS_OF)):
        reasons.add("RECEIPT_EXPIRED")
    for key in ("policyVersion", "schemaVersion", "dictionaryVersion"):
        if receipt.get(key) != expected.get(key):
            reasons.add("RECEIPT_VERSION_MISMATCH")
    if receipt.get("status") not in {"RESEARCH_VALID", "REVOKED", "WITHDRAWN", "EXPIRED", "NOT_SATISFIED"}:
        reasons.add("RECEIPT_INVALID")
    return sorted(reasons)


def _eligibility_decision(profile: str, reasons: set[str]) -> str:
    if profile == "INELIGIBLE" or reasons & HARD_BLOCK:
        return "INELIGIBLE"
    if reasons & CLARIFY or profile == "NEED_CLARIFICATION":
        return "NEED_CLARIFICATION"
    if profile == "NOT_RECOMMENDED_UNDER_HYPOTHESIS" or reasons & PURPOSE_BLOCK:
        return "NOT_RECOMMENDED_UNDER_HYPOTHESIS"
    if profile == "ELIGIBLE" and not reasons:
        return "ELIGIBLE"
    return "NEED_CLARIFICATION"


def _purpose_eligibility(original_status: str, reasons: set[str]) -> str:
    if original_status == "NOT_ELIGIBLE_FOR_PURPOSE" or reasons & PURPOSE_BLOCK:
        return "INCOMPATIBLE"
    if reasons & PURPOSE_CLARIFY:
        return "NEED_CLARIFICATION"
    if original_status == "PURPOSE_ELIGIBLE":
        return "ELIGIBLE"
    return "NEED_CLARIFICATION"


def _effective(semantic: str, eligibility: str, purpose: str, reasons: set[str]) -> tuple[str, str]:
    if eligibility == "INELIGIBLE" or reasons & HARD_BLOCK:
        return "REJECT", "HARD_GATE_BLOCKS_EFFECTIVE_RECOMMENDATION"
    if purpose == "INCOMPATIBLE" or eligibility == "NOT_RECOMMENDED_UNDER_HYPOTHESIS" or reasons & PURPOSE_BLOCK:
        return "REJECT", "PURPOSE_INCOMPATIBLE_BLOCKS_EFFECTIVE_RECOMMENDATION"
    if semantic == "REJECT":
        return "REJECT", "SEMANTIC_REJECT_PRESERVED"
    if eligibility == "NEED_CLARIFICATION" or purpose == "NEED_CLARIFICATION" or reasons & CLARIFY or semantic == "WAIT":
        return "WAIT", "CLARIFICATION_BLOCKS_EFFECTIVE_RECOMMENDATION" if semantic != "WAIT" else "SEMANTIC_WAIT_PRESERVED"
    if semantic == "EXPLORE" and eligibility == "ELIGIBLE" and purpose == "ELIGIBLE" and not reasons:
        return "EXPLORE", "EXPLORE_NOT_PUBLISHABLE"
    if semantic == "RECOMMEND" and eligibility == "ELIGIBLE" and purpose == "ELIGIBLE" and not reasons:
        return "RECOMMEND", "GATES_PASS_RESEARCH_ONLY"
    return "WAIT", "FAIL_CLOSED"


def _withheld_reasons(withholdings: list[dict] | None) -> tuple[list[str], list[str]]:
    critical = set()
    ordinary = []
    for item in withholdings or []:
        code = item.get("code")
        if not isinstance(code, str):
            continue
        if item.get("critical") is True:
            critical.add("CRITICAL_WITHHELD")
        else:
            ordinary.append(code)
    return sorted(critical), sorted(set(ordinary))


def _snapshot_reasons(snapshot: dict | None, direction: dict) -> list[str]:
    if snapshot is None:
        return []
    reasons = set()
    if snapshot.get("ownerId") != direction.get("ownerId"):
        reasons.add("SNAPSHOT_OWNER_MISMATCH")
    if snapshot.get("purpose") != direction.get("purpose"):
        reasons.add("SNAPSHOT_PURPOSE_MISMATCH")
    if snapshot.get("provenance") == "AI_CANDIDATE":
        reasons.add("UNVERIFIED_MODEL_OUTPUT")
    if snapshot.get("criticalUnknowns"):
        reasons.add("CRITICAL_UNKNOWN")
    if snapshot.get("problems"):
        reasons.add("SNAPSHOT_MISMATCH")
    if snapshot.get("usableForRecommendation") is not True:
        reasons.add("SNAPSHOT_NOT_USABLE_FOR_RECOMMENDATION")
    if snapshot.get("publishesMatch") is True or snapshot.get("realPublicationCapability") is True:
        reasons.add("SNAPSHOT_MISMATCH")
    return sorted(reasons)


def project_direction(
    direction: dict,
    *,
    receipt: dict | None = None,
    withholdings: list[dict] | None = None,
    snapshot: dict | None = None,
    as_of: str = AS_OF,
) -> dict:
    """Project one direction. The other direction is intentionally unread."""
    semantic = direction.get("provisionalRecommendation")
    if semantic not in {"RECOMMEND", "EXPLORE", "WAIT", "REJECT"}:
        semantic = "WAIT"
    profile = direction.get("profileEligibility")
    if profile not in {"ELIGIBLE", "NEED_CLARIFICATION", "INELIGIBLE", "NOT_RECOMMENDED_UNDER_HYPOTHESIS"}:
        profile = "NEED_CLARIFICATION"
    original_purpose = direction.get("eligibilityStatus")
    original_reasons = normalize_reasons(direction.get("structuredGateReasons"))
    active = set(original_reasons)
    critical, ordinary = _withheld_reasons(withholdings)
    active.update(critical)
    supplied = receipt if receipt is not None else research_receipt(direction, as_of=as_of)
    expected = {
        "ownerId": direction.get("ownerId"),
        "candidateId": direction.get("candidateId"),
        "purpose": direction.get("purpose"),
        "policyVersion": POLICY_VERSION,
        "schemaVersion": SCHEMA_VERSION,
        "dictionaryVersion": DICTIONARY_VERSION,
        "asOf": as_of,
    }
    active.update(receipt_reasons(supplied, expected))
    active.update(_snapshot_reasons(snapshot, direction))
    eligibility = _eligibility_decision(profile, active)
    purpose = _purpose_eligibility(original_purpose if isinstance(original_purpose, str) else "", active)
    effective, correction = _effective(semantic, eligibility, purpose, active)
    return {
        "projectionVersion": PROJECTION_VERSION,
        "pairId": direction.get("pairId"),
        "ownerId": direction.get("ownerId"),
        "candidateId": direction.get("candidateId"),
        "purpose": direction.get("purpose"),
        "sourceDigest": direction_source_digest(direction),
        "semanticRelationshipAssessment": semantic,
        "originalSemanticRecommendation": direction.get("provisionalRecommendation"),
        "originalEligibilityStatus": original_purpose,
        "originalProfileEligibility": direction.get("profileEligibility"),
        "originalReasonCodes": original_reasons,
        "eligibilityDecision": eligibility,
        "purposeEligibility": purpose,
        "effectiveRecommendation": effective,
        "reasonCodes": sorted(active),
        "correctionReason": correction,
        "nonCriticalWithheld": ordinary,
        "mayEnterCandidatePool": False,
        "poolDecision": "DIRECTION_ONLY",
        "publishesMatch": False,
        "publishableCandidate": False,
        "realUserAuthorization": False,
        "labelKind": "DETERMINISTIC_ELIGIBILITY_PROJECTION",
        "replacesSemanticLabel": False,
        "notIndependentHumanRelationshipGold": True,
        "externalModelCalls": EXTERNAL_MODEL_CALLS,
    }


def _bilateral(left: dict, right: dict) -> bool:
    return (
        left["effectiveRecommendation"] == "RECOMMEND"
        and right["effectiveRecommendation"] == "RECOMMEND"
        and left["eligibilityDecision"] == "ELIGIBLE"
        and right["eligibilityDecision"] == "ELIGIBLE"
        and left["purposeEligibility"] == "ELIGIBLE"
        and right["purposeEligibility"] == "ELIGIBLE"
        and not left["reasonCodes"]
        and not right["reasonCodes"]
    )


def project_directions(directions: list[dict], **kwargs) -> list[dict]:
    projected = [project_direction(direction, **kwargs) for direction in directions]
    grouped = defaultdict(list)
    for item in projected:
        grouped[item["pairId"]].append(item)
    for group in grouped.values():
        if len(group) != 2:
            for item in group:
                item["mayEnterCandidatePool"] = False
                item["poolDecision"] = "PAIR_INCOMPLETE"
                item["publishesMatch"] = False
            continue
        first, second = group
        enter = _bilateral(first, second)
        for item, other in ((first, second), (second, first)):
            item["mayEnterCandidatePool"] = enter
            item["publishesMatch"] = False
            item["publishableCandidate"] = False
            if enter:
                item["poolDecision"] = "ENTER_RESEARCH_POOL"
            elif item["effectiveRecommendation"] == "RECOMMEND":
                item["poolDecision"] = "UNILATERAL_DOES_NOT_ENTER"
            else:
                item["poolDecision"] = "GATES_DO_NOT_ENTER"
    return projected


def project_dataset(document: dict, **kwargs) -> dict:
    directions = project_directions(document["directions"], **kwargs)
    by_pair = defaultdict(list)
    for item in directions:
        by_pair[item["pairId"]].append(item)
    pairs = []
    for pair in document["pairs"]:
        group = by_pair[pair["pairId"]]
        pairs.append({
            "pairId": pair["pairId"],
            "leftId": pair["leftId"],
            "rightId": pair["rightId"],
            "purpose": pair["purpose"],
            "primaryScenario": pair.get("primaryScenario"),
            "effectiveRecommendations": {
                f"{item['ownerId']}>{item['candidateId']}": item["effectiveRecommendation"] for item in group
            },
            "mayEnterCandidatePool": bool(group) and all(item["mayEnterCandidatePool"] for item in group),
            "publishesMatch": False,
        })
    return {
        "projectionVersion": PROJECTION_VERSION,
        "labelKind": "DETERMINISTIC_ELIGIBILITY_PROJECTION",
        "notIndependentHumanRelationshipGold": True,
        "replacesSemanticLabel": False,
        "externalModelCalls": EXTERNAL_MODEL_CALLS,
        "publishesMatch": False,
        "directions": directions,
        "pairs": pairs,
    }
