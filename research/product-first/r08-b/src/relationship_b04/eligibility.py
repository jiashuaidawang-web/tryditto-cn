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
from relationship_b04.snapshot import validate_research_snapshot, time_window_problems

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
    "RECEIPT_MISSING",
    "RECEIPT_CONSENT_UNKNOWN",
    "RECEIPT_NOT_YET_EFFECTIVE",
    "RECEIPT_TIME_INVALID",
    "RECEIPT_VERSION_MISMATCH",
    "SNAPSHOT_MISMATCH",
    "SNAPSHOT_OWNER_MISMATCH",
    "SNAPSHOT_PURPOSE_MISMATCH",
    "SNAPSHOT_EXPIRED",
    "SNAPSHOT_NOT_YET_EFFECTIVE",
    "SNAPSHOT_TIME_INVALID",
    "SNAPSHOT_DIGEST_MISMATCH",
    "SNAPSHOT_VERSION_MISMATCH",
    "SNAPSHOT_CONSENT_UNKNOWN",
    "SNAPSHOT_CONSENT_MISMATCH",
    "SNAPSHOT_RECEIPT_STATUS_INVALID",
    "SNAPSHOT_PENDING_RESTRICTION",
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
        "publishesMatch": False,
        "provenance": "REVIEWED_SYNTHETIC",
        "schemaVersion": SCHEMA_VERSION,
        "dictionaryVersion": DICTIONARY_VERSION,
        "asOf": as_of,
        "expiresAt": expires_at,
    }


PASS_RECEIPTS = {
    ("RESEARCH_VALID", "SYNTHETIC_RESEARCH"),
    ("RESEARCH_VALID", "DETERMINISTIC_QUESTIONNAIRE"),
}
PASS_EMBEDDED_STATUS = "RESEARCH_VALID"
RECOGNIZED_CONSENT = {"SYNTHETIC_RESEARCH", "DETERMINISTIC_QUESTIONNAIRE", "REVOKED", "WITHDRAWN", "NOT_SATISFIED"}
RECOGNIZED_STATUS = {"RESEARCH_VALID", "REVOKED", "WITHDRAWN", "EXPIRED", "NOT_SATISFIED"}
SNAPSHOT_VERSION_PROBLEMS = {
    "SCHEMA_VERSION",
    "DICTIONARY_VERSION",
    "POLICY_VERSION",
    "CONSENT_CONTEXT_schemaVersion",
    "CONSENT_CONTEXT_dictionaryVersion",
    "CONSENT_CONTEXT_policyVersion",
    "RECEIPT_schemaVersion",
    "RECEIPT_dictionaryVersion",
    "RECEIPT_policyVersion",
}


def receipt_reasons(receipt: dict | None, expected: dict) -> list[str]:
    if not isinstance(receipt, dict) or not receipt:
        return ["RECEIPT_MISSING"]
    reasons = set()
    status = receipt.get("status")
    consent = receipt.get("consentState")
    if status in {"REVOKED", "WITHDRAWN"} or consent in {"REVOKED", "WITHDRAWN"}:
        reasons.add("CONSENT_REVOKED")
    if receipt.get("realUserAuthorization") is True or receipt.get("provenance") in {"REAL_USER", "PRODUCTION"}:
        reasons.add("SYNTHETIC_CANNOT_MINT_REAL_AUTHORIZATION")
    elif receipt.get("realUserAuthorization") is not False:
        reasons.add("RECEIPT_INVALID")
    if receipt.get("publishesMatch") is not False or receipt.get("realPublicationCapability") is True:
        reasons.add("RECEIPT_INVALID")
    if receipt.get("ownerId") != expected.get("ownerId") or receipt.get("candidateId") != expected.get("candidateId") or receipt.get("purpose") != expected.get("purpose"):
        reasons.add("RECEIPT_INVALID")
    for key in ("policyVersion", "schemaVersion", "dictionaryVersion"):
        if receipt.get(key) != expected.get(key):
            reasons.add("RECEIPT_VERSION_MISMATCH")
    if consent not in RECOGNIZED_CONSENT:
        reasons.add("RECEIPT_CONSENT_UNKNOWN")
    if status == "NOT_SATISFIED" or consent == "NOT_SATISFIED":
        reasons.add("AUTHORIZATION_NOT_SATISFIED")
    if status == "EXPIRED":
        reasons.add("RECEIPT_EXPIRED")
    for problem in time_window_problems(receipt.get("asOf"), receipt.get("expiresAt"), expected.get("asOf", AS_OF)):
        if problem == "EXPIRED":
            reasons.add("RECEIPT_EXPIRED")
        elif problem == "NOT_YET_EFFECTIVE":
            reasons.add("RECEIPT_NOT_YET_EFFECTIVE")
        else:
            reasons.add("RECEIPT_TIME_INVALID")
    if status not in RECOGNIZED_STATUS:
        reasons.add("RECEIPT_INVALID")
    if (status, consent) not in PASS_RECEIPTS and not reasons & {"CONSENT_REVOKED", "AUTHORIZATION_NOT_SATISFIED", "RECEIPT_CONSENT_UNKNOWN", "RECEIPT_EXPIRED", "RECEIPT_NOT_YET_EFFECTIVE", "RECEIPT_TIME_INVALID"}:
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


def _snapshot_reasons(snapshot: dict | None, direction: dict, as_of: str) -> list[str]:
    """Revalidate the snapshot at this projection time. Stored flags do not count."""
    if snapshot is None:
        return []
    reasons = set()
    problems = set(validate_research_snapshot(snapshot, now=as_of))
    receipt = snapshot.get("eligibilityReceipt") if isinstance(snapshot.get("eligibilityReceipt"), dict) else {}
    if "EXPIRED" in problems:
        reasons.add("SNAPSHOT_EXPIRED")
    if "NOT_YET_EFFECTIVE" in problems:
        reasons.add("SNAPSHOT_NOT_YET_EFFECTIVE")
    if "TIME_INVALID" in problems:
        reasons.add("SNAPSHOT_TIME_INVALID")
    if "DIGEST" in problems:
        reasons.add("SNAPSHOT_DIGEST_MISMATCH")
    if "RECEIPT_REVOKED" in problems:
        reasons.add("CONSENT_REVOKED")
    if "CONSENT_UNKNOWN" in problems or "RECEIPT_CONSENT_UNKNOWN" in problems:
        reasons.add("SNAPSHOT_CONSENT_UNKNOWN")
    if "CONSENT_MISMATCH" in problems:
        reasons.add("SNAPSHOT_CONSENT_MISMATCH")
    if receipt.get("provenance") != snapshot.get("provenance"):
        reasons.add("SNAPSHOT_MISMATCH")
    status = receipt.get("status")
    if status not in {PASS_EMBEDDED_STATUS, "REVOKED", "WITHDRAWN"}:
        reasons.add("SNAPSHOT_RECEIPT_STATUS_INVALID")
    if problems & SNAPSHOT_VERSION_PROBLEMS:
        reasons.add("SNAPSHOT_VERSION_MISMATCH")
    if "RECEIPT_ownerId" in problems or snapshot.get("ownerId") != direction.get("ownerId"):
        reasons.add("SNAPSHOT_OWNER_MISMATCH")
    if "RECEIPT_purpose" in problems or snapshot.get("purpose") != direction.get("purpose"):
        reasons.add("SNAPSHOT_PURPOSE_MISMATCH")
    if snapshot.get("provenance") == "AI_CANDIDATE" or "AI_CANDIDATE_AUTHORIZED" in problems:
        reasons.add("UNVERIFIED_MODEL_OUTPUT")
    if snapshot.get("criticalUnknowns"):
        reasons.add("CRITICAL_UNKNOWN")
    if snapshot.get("pendingRestrictions"):
        reasons.add("SNAPSHOT_PENDING_RESTRICTION")
    if snapshot.get("publishesMatch") is True or snapshot.get("realPublicationCapability") is True or "PUBLICATION" in problems:
        reasons.add("SNAPSHOT_MISMATCH")
    if "REAL_AUTHORIZATION" in problems or "RECEIPT_REAL_AUTHORIZATION" in problems:
        reasons.add("SYNTHETIC_CANNOT_MINT_REAL_AUTHORIZATION")
    if problems & {"CROSS_USER_OR_PROVENANCE", "CROSS_USER_EVIDENCE", "AUTHORIZED_CLAIMS", "PROVENANCE"}:
        reasons.add("SNAPSHOT_MISMATCH")
    if any(problem.startswith("MISSING_") for problem in problems):
        reasons.add("SNAPSHOT_MISMATCH")
    provenance = snapshot.get("provenance")
    authorized = snapshot.get("authorizedResearchClaims")
    if provenance in {"REVIEWED_SYNTHETIC", "DETERMINISTIC_QUESTIONNAIRE"} and not authorized:
        reasons.add("SNAPSHOT_NOT_USABLE_FOR_RECOMMENDATION")
    consumed = {
        "EXPIRED",
        "NOT_YET_EFFECTIVE",
        "TIME_INVALID",
        "DIGEST",
        "RECEIPT_REVOKED",
        "CONSENT_UNKNOWN",
        "RECEIPT_CONSENT_UNKNOWN",
        "CONSENT_MISMATCH",
        "AI_CANDIDATE_AUTHORIZED",
        "PUBLICATION",
        "PROVENANCE",
        "REAL_AUTHORIZATION",
        "RECEIPT_REAL_AUTHORIZATION",
        "AUTHORIZED_CLAIMS",
        "CROSS_USER_OR_PROVENANCE",
        "CROSS_USER_EVIDENCE",
    } | SNAPSHOT_VERSION_PROBLEMS
    consumed.update(problem for problem in problems if problem.startswith("RECEIPT_") or problem.startswith("CONSENT_CONTEXT_") or problem.startswith("MISSING_"))
    if problems - consumed or provenance not in {"REVIEWED_SYNTHETIC", "DETERMINISTIC_QUESTIONNAIRE", "AI_CANDIDATE"}:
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
    expected = {
        "ownerId": direction.get("ownerId"),
        "candidateId": direction.get("candidateId"),
        "purpose": direction.get("purpose"),
        "policyVersion": POLICY_VERSION,
        "schemaVersion": SCHEMA_VERSION,
        "dictionaryVersion": DICTIONARY_VERSION,
        "asOf": as_of,
    }
    active.update(receipt_reasons(receipt, expected))
    active.update(_snapshot_reasons(snapshot, direction, as_of))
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
        and left.get("purpose") == right.get("purpose")
        and left.get("ownerId") == right.get("candidateId")
        and left.get("candidateId") == right.get("ownerId")
        and left.get("ownerId") != left.get("candidateId")
    )


def _align(directions: list[dict], values) -> list:
    if values is None:
        return [None] * len(directions)
    aligned = list(values)
    if len(aligned) < len(directions):
        aligned.extend([None] * (len(directions) - len(aligned)))
    return aligned[:len(directions)]


def _valid_subject(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _structural_pool_reason(group: list[dict], metas: list[dict], metadata_required: bool) -> str | None:
    if any(not _valid_subject(item.get("ownerId")) or not _valid_subject(item.get("candidateId")) for item in group):
        return "PAIR_SUBJECT_INVALID"
    if any(item.get("ownerId") == item.get("candidateId") for item in group):
        return "PAIR_SELF"
    if len(group) < 2:
        return "PAIR_MISSING_REVERSE"
    if len(group) > 2:
        return "PAIR_DUPLICATE_DIRECTION"
    left, right = group
    if (left.get("ownerId"), left.get("candidateId")) == (right.get("ownerId"), right.get("candidateId")):
        return "PAIR_DUPLICATE_DIRECTION"
    if (left.get("ownerId"), left.get("candidateId")) != (right.get("candidateId"), right.get("ownerId")):
        return "PAIR_NOT_RECIPROCAL"
    if left.get("pairId") != right.get("pairId"):
        return "PAIR_NOT_RECIPROCAL"
    if left.get("purpose") != right.get("purpose"):
        return "PAIR_PURPOSE_MISMATCH"
    if metadata_required:
        if len(metas) != 1:
            return "PAIR_METADATA_DUPLICATE" if metas else "PAIR_METADATA_MISMATCH"
        meta = metas[0]
        subjects = {left.get("ownerId"), left.get("candidateId")}
        if {meta.get("leftId"), meta.get("rightId")} != subjects or meta.get("purpose") != left.get("purpose"):
            return "PAIR_METADATA_MISMATCH"
        if meta.get("pairId") not in {None, left.get("pairId")}:
            return "PAIR_METADATA_MISMATCH"
    return None


def _apply_pool(group: list[dict], metas: list[dict], metadata_required: bool) -> None:
    structural = _structural_pool_reason(group, metas, metadata_required)
    if structural is not None:
        for item in group:
            item["mayEnterCandidatePool"] = False
            item["poolDecision"] = structural
            item["publishesMatch"] = False
            item["publishableCandidate"] = False
        return
    first, second = group
    enter = _bilateral(first, second)
    for item in group:
        other = second if item is first else first
        item["mayEnterCandidatePool"] = enter
        item["publishesMatch"] = False
        item["publishableCandidate"] = False
        if enter:
            item["poolDecision"] = "ENTER_RESEARCH_POOL"
        elif item["effectiveRecommendation"] == "RECOMMEND" and other["effectiveRecommendation"] != "RECOMMEND":
            item["poolDecision"] = "UNILATERAL_DOES_NOT_ENTER"
        else:
            item["poolDecision"] = "GATES_DO_NOT_ENTER"


def _pair_pool_decision(group: list[dict]) -> str:
    if not group:
        return "PAIR_MISSING_REVERSE"
    if len(group) == 2 and all(item["mayEnterCandidatePool"] for item in group):
        return "ENTER_RESEARCH_POOL"
    structural = [item["poolDecision"] for item in group if str(item["poolDecision"]).startswith("PAIR_")]
    if structural:
        return structural[0]
    if any(item["poolDecision"] == "UNILATERAL_DOES_NOT_ENTER" for item in group):
        return "UNILATERAL_DOES_NOT_ENTER"
    return "GATES_DO_NOT_ENTER"


def project_directions(directions: list[dict], *, receipts=None, pairs=None, snapshots=None, as_of: str = AS_OF) -> list[dict]:
    projected = [
        project_direction(direction, receipt=receipt, snapshot=snapshot, as_of=as_of)
        for direction, receipt, snapshot in zip(directions, _align(directions, receipts), _align(directions, snapshots))
    ]
    grouped = defaultdict(list)
    for item in projected:
        grouped[item["pairId"]].append(item)
    metadata_required = pairs is not None
    metas_by_id = defaultdict(list)
    if metadata_required:
        for pair in pairs:
            metas_by_id[pair.get("pairId")].append(pair)
    for pair_id, group in grouped.items():
        _apply_pool(group, metas_by_id.get(pair_id, []), metadata_required)
    return projected


def project_dataset(document: dict, *, receipts=None, snapshots=None, as_of: str = AS_OF) -> dict:
    directions = project_directions(
        document["directions"],
        receipts=receipts,
        pairs=document.get("pairs"),
        snapshots=snapshots,
        as_of=as_of,
    )
    by_pair = defaultdict(list)
    for item in directions:
        by_pair[item["pairId"]].append(item)
    metas_by_id = defaultdict(list)
    for pair in document["pairs"]:
        metas_by_id[pair["pairId"]].append(pair)
    pairs = []
    for pair in document["pairs"]:
        pair_id = pair["pairId"]
        if any(item["pairId"] == pair_id for item in pairs):
            continue
        group = by_pair[pair_id]
        metas = metas_by_id[pair_id]
        decision = _pair_pool_decision(group)
        if len(metas) == 1:
            chosen = metas[0]
            left_id = chosen.get("leftId")
            right_id = chosen.get("rightId")
            purpose = chosen.get("purpose")
            scenario = chosen.get("primaryScenario")
        else:
            anchor = group[0] if group else {}
            left_id = anchor.get("ownerId")
            right_id = anchor.get("candidateId")
            purpose = anchor.get("purpose") if all(item.get("purpose") == anchor.get("purpose") for item in group) else None
            scenario = None
        pairs.append({
            "pairId": pair_id,
            "leftId": left_id,
            "rightId": right_id,
            "purpose": purpose,
            "primaryScenario": scenario,
            "effectiveRecommendations": {
                f"{item['ownerId']}>{item['candidateId']}": item["effectiveRecommendation"] for item in group
            },
            "poolDecision": decision,
            "mayEnterCandidatePool": decision == "ENTER_RESEARCH_POOL",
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
