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
from relationship_b04.snapshot import recommendation_blocking_problems, time_window_problems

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
    "SNAPSHOT_MISSING",
    "RECEIPT_PROVENANCE_UNKNOWN",
    "RECEIPT_PROVENANCE_CONSENT_CONFLICT",
    "RECEIPT_SNAPSHOT_REVISION_MISMATCH",
    "RECEIPT_SNAPSHOT_DIGEST_MISMATCH",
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
    """A synthetic research receipt. It is not a real user's authorization.

    receiptId is the first 16 hex characters of a SHA-256 digest of the frozen
    direction. It correlates a receipt to that direction. It is not an
    authorization signature.
    """
    return {
        "receiptId": "research-" + direction_source_digest(direction)[:16],
        "pairId": direction.get("pairId"),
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


ALLOWED_RECEIPT_PROVENANCE = {
    "REVIEWED_SYNTHETIC": "SYNTHETIC_RESEARCH",
    "DETERMINISTIC_QUESTIONNAIRE": "DETERMINISTIC_QUESTIONNAIRE",
}
RECOGNIZED_CONSENT = {"SYNTHETIC_RESEARCH", "DETERMINISTIC_QUESTIONNAIRE", "REVOKED", "WITHDRAWN", "NOT_SATISFIED"}
RECOGNIZED_STATUS = {"RESEARCH_VALID", "REVOKED", "WITHDRAWN", "EXPIRED", "NOT_SATISFIED"}
FROZEN_REPLAY = "FROZEN_REPLAY"
RELATIONSHIP_RESEARCH = "RELATIONSHIP_RESEARCH"
LEGAL_PURPOSES = frozenset({"ROMANTIC_MATCH", "FRIENDSHIP_MATCH"})
REAL_AUTHORIZATION_CONSENT = {"REAL_USER", "PRODUCTION", "USER_CONFIRMED", "ACTIVE"}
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
    provenance = receipt.get("provenance")
    revoked = status in {"REVOKED", "WITHDRAWN"} or consent in {"REVOKED", "WITHDRAWN"}
    if revoked:
        reasons.add("CONSENT_REVOKED")
    if (
        receipt.get("realUserAuthorization") is True
        or provenance in {"REAL_USER", "PRODUCTION"}
        or consent in REAL_AUTHORIZATION_CONSENT
    ):
        reasons.add("SYNTHETIC_CANNOT_MINT_REAL_AUTHORIZATION")
    elif receipt.get("realUserAuthorization") is not False:
        reasons.add("RECEIPT_INVALID")
    if receipt.get("publishesMatch") is not False or receipt.get("realPublicationCapability") is True:
        reasons.add("RECEIPT_INVALID")
    if (
        receipt.get("pairId") != expected.get("pairId")
        or receipt.get("ownerId") != expected.get("ownerId")
        or receipt.get("candidateId") != expected.get("candidateId")
        or receipt.get("purpose") != expected.get("purpose")
    ):
        reasons.add("RECEIPT_INVALID")
    for key in ("policyVersion", "schemaVersion", "dictionaryVersion"):
        if receipt.get(key) != expected.get(key):
            reasons.add("RECEIPT_VERSION_MISMATCH")
    if "snapshotRevision" in expected or receipt.get("snapshotRevision") is not None:
        if receipt.get("snapshotRevision") != expected.get("snapshotRevision"):
            reasons.add("RECEIPT_SNAPSHOT_REVISION_MISMATCH")
    if "snapshotDigest" in expected or receipt.get("boundSnapshotDigest") is not None:
        if receipt.get("boundSnapshotDigest") != expected.get("snapshotDigest"):
            reasons.add("RECEIPT_SNAPSHOT_DIGEST_MISMATCH")
    for problem in time_window_problems(receipt.get("asOf"), receipt.get("expiresAt"), expected.get("asOf", AS_OF)):
        if problem == "EXPIRED":
            reasons.add("RECEIPT_EXPIRED")
        elif problem == "NOT_YET_EFFECTIVE":
            reasons.add("RECEIPT_NOT_YET_EFFECTIVE")
        else:
            reasons.add("RECEIPT_TIME_INVALID")
    if revoked:
        return sorted(reasons)
    if consent not in RECOGNIZED_CONSENT:
        reasons.add("RECEIPT_CONSENT_UNKNOWN")
    if provenance == "AI_CANDIDATE":
        reasons.add("UNVERIFIED_MODEL_OUTPUT")
    elif provenance not in ALLOWED_RECEIPT_PROVENANCE:
        if "SYNTHETIC_CANNOT_MINT_REAL_AUTHORIZATION" not in reasons:
            reasons.add("RECEIPT_PROVENANCE_UNKNOWN")
    elif consent in RECOGNIZED_CONSENT and consent != ALLOWED_RECEIPT_PROVENANCE[provenance]:
        reasons.add("RECEIPT_PROVENANCE_CONSENT_CONFLICT")
    if status == "NOT_SATISFIED" or consent == "NOT_SATISFIED":
        reasons.add("AUTHORIZATION_NOT_SATISFIED")
    if status == "EXPIRED":
        reasons.add("RECEIPT_EXPIRED")
    if status not in RECOGNIZED_STATUS:
        reasons.add("RECEIPT_INVALID")
    aligned = (
        provenance in ALLOWED_RECEIPT_PROVENANCE
        and status == "RESEARCH_VALID"
        and consent == ALLOWED_RECEIPT_PROVENANCE[provenance]
    )
    specific = {
        "CONSENT_REVOKED",
        "AUTHORIZATION_NOT_SATISFIED",
        "RECEIPT_CONSENT_UNKNOWN",
        "RECEIPT_EXPIRED",
        "RECEIPT_NOT_YET_EFFECTIVE",
        "RECEIPT_TIME_INVALID",
        "RECEIPT_PROVENANCE_UNKNOWN",
        "RECEIPT_PROVENANCE_CONSENT_CONFLICT",
        "RECEIPT_SNAPSHOT_REVISION_MISMATCH",
        "RECEIPT_SNAPSHOT_DIGEST_MISMATCH",
        "UNVERIFIED_MODEL_OUTPUT",
        "SYNTHETIC_CANNOT_MINT_REAL_AUTHORIZATION",
    }
    if not aligned and not reasons & specific:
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


def _snapshot_reasons(snapshot: dict | None, direction: dict, as_of: str, *, require_snapshot: bool) -> list[str]:
    """Revalidate the snapshot at this projection time. Stored flags do not count.

    Frozen replay treats a missing snapshot as "not supplied" and does not invent
    one. Strict research consumption cannot use that omission as a pass.
    """
    if snapshot is None:
        return ["SNAPSHOT_MISSING"] if require_snapshot else []
    if not isinstance(snapshot, dict):
        return ["SNAPSHOT_MISMATCH"]
    reasons = set()
    problems = set(recommendation_blocking_problems(snapshot, now=as_of))
    receipt = snapshot.get("eligibilityReceipt") if isinstance(snapshot.get("eligibilityReceipt"), dict) else {}
    if "SNAPSHOT_ABSENT" in problems:
        reasons.add("SNAPSHOT_MISSING")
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
    if "RECEIPT_STATUS_NOT_RECOMMENDABLE" in problems:
        reasons.add("SNAPSHOT_RECEIPT_STATUS_INVALID")
    if problems & SNAPSHOT_VERSION_PROBLEMS:
        reasons.add("SNAPSHOT_VERSION_MISMATCH")
    if "RECEIPT_ownerId" in problems or snapshot.get("ownerId") != direction.get("ownerId"):
        reasons.add("SNAPSHOT_OWNER_MISMATCH")
    if "RECEIPT_purpose" in problems or snapshot.get("purpose") != direction.get("purpose"):
        reasons.add("SNAPSHOT_PURPOSE_MISMATCH")
    if (
        "AI_CANDIDATE_NOT_RECOMMENDABLE" in problems
        or "AI_CANDIDATE_AUTHORIZED" in problems
        or snapshot.get("provenance") == "AI_CANDIDATE"
    ):
        reasons.add("UNVERIFIED_MODEL_OUTPUT")
    if "CRITICAL_UNKNOWNS" in problems:
        reasons.add("CRITICAL_UNKNOWN")
    if "PENDING_RESTRICTIONS" in problems:
        reasons.add("SNAPSHOT_PENDING_RESTRICTION")
    if "NO_AUTHORIZED_CLAIMS" in problems:
        reasons.add("SNAPSHOT_NOT_USABLE_FOR_RECOMMENDATION")
    if snapshot.get("publishesMatch") is True or snapshot.get("realPublicationCapability") is True or "PUBLICATION" in problems:
        reasons.add("SNAPSHOT_MISMATCH")
    if "REAL_AUTHORIZATION" in problems or "RECEIPT_REAL_AUTHORIZATION" in problems:
        reasons.add("SYNTHETIC_CANNOT_MINT_REAL_AUTHORIZATION")
    if problems & {"CROSS_USER_OR_PROVENANCE", "CROSS_USER_EVIDENCE", "AUTHORIZED_CLAIMS", "PROVENANCE"}:
        reasons.add("SNAPSHOT_MISMATCH")
    if any(problem.startswith("MISSING_") for problem in problems):
        reasons.add("SNAPSHOT_MISMATCH")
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
        "AI_CANDIDATE_NOT_RECOMMENDABLE",
        "PUBLICATION",
        "PROVENANCE",
        "REAL_AUTHORIZATION",
        "RECEIPT_REAL_AUTHORIZATION",
        "AUTHORIZED_CLAIMS",
        "CROSS_USER_OR_PROVENANCE",
        "CROSS_USER_EVIDENCE",
        "RECEIPT_STATUS_NOT_RECOMMENDABLE",
        "CRITICAL_UNKNOWNS",
        "PENDING_RESTRICTIONS",
        "NO_AUTHORIZED_CLAIMS",
        "SNAPSHOT_ABSENT",
    } | SNAPSHOT_VERSION_PROBLEMS
    consumed.update(problem for problem in problems if problem.startswith("RECEIPT_") or problem.startswith("CONSENT_CONTEXT_") or problem.startswith("MISSING_"))
    if problems - consumed or snapshot.get("provenance") not in {"REVIEWED_SYNTHETIC", "DETERMINISTIC_QUESTIONNAIRE", "AI_CANDIDATE"}:
        reasons.add("SNAPSHOT_MISMATCH")
    return sorted(reasons)


def project_direction(
    direction: dict,
    *,
    receipt: dict | None = None,
    withholdings: list[dict] | None = None,
    snapshot: dict | None = None,
    as_of: str = AS_OF,
    mode: str = FROZEN_REPLAY,
) -> dict:
    """Project one direction. The other direction is intentionally unread.

    The default mode is the historical frozen replay. New relationship research
    must call project_relationship_research, which passes RELATIONSHIP_RESEARCH
    and cannot omit the snapshot check.
    """
    if mode not in {FROZEN_REPLAY, RELATIONSHIP_RESEARCH}:
        raise ValueError("consumption mode must be FROZEN_REPLAY or RELATIONSHIP_RESEARCH")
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
        "pairId": direction.get("pairId"),
        "asOf": as_of,
    }
    if isinstance(snapshot, dict) and isinstance(receipt, dict):
        if receipt.get("snapshotRevision") is not None:
            expected["snapshotRevision"] = snapshot.get("snapshotRevision")
        if receipt.get("boundSnapshotDigest") is not None:
            expected["snapshotDigest"] = snapshot.get("sourceDigest")
    active.update(receipt_reasons(receipt, expected))
    active.update(_snapshot_reasons(snapshot, direction, as_of, require_snapshot=mode == RELATIONSHIP_RESEARCH))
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
        "consumptionMode": mode,
        "notModelInference": True,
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


def _structural_pool_reason(group: list[dict], metas: list[dict], metadata_required: bool, *, strict_research: bool = False) -> str | None:
    if any(not _valid_subject(item.get("ownerId")) or not _valid_subject(item.get("candidateId")) for item in group):
        return "PAIR_SUBJECT_INVALID"
    if any(item.get("ownerId") == item.get("candidateId") for item in group):
        return "PAIR_SELF"
    if len(group) < 2:
        return "PAIR_MISSING_REVERSE"
    if len(group) > 2:
        return "PAIR_DUPLICATE_DIRECTION"
    left, right = group
    if strict_research and (not _valid_subject(left.get("pairId")) or not _valid_subject(right.get("pairId"))):
        return "PAIR_ID_INVALID"
    if (left.get("ownerId"), left.get("candidateId")) == (right.get("ownerId"), right.get("candidateId")):
        return "PAIR_DUPLICATE_DIRECTION"
    if (left.get("ownerId"), left.get("candidateId")) != (right.get("candidateId"), right.get("ownerId")):
        return "PAIR_NOT_RECIPROCAL"
    if left.get("pairId") != right.get("pairId"):
        return "PAIR_NOT_RECIPROCAL"
    if strict_research and (left.get("purpose") not in LEGAL_PURPOSES or right.get("purpose") not in LEGAL_PURPOSES):
        return "PAIR_PURPOSE_INVALID"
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


def _apply_pool(group: list[dict], metas: list[dict], metadata_required: bool, *, strict_research: bool = False) -> None:
    structural = _structural_pool_reason(group, metas, metadata_required, strict_research=strict_research)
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


def project_directions(directions: list[dict], *, receipts=None, pairs=None, snapshots=None, as_of: str = AS_OF, mode: str = FROZEN_REPLAY) -> list[dict]:
    if mode not in {FROZEN_REPLAY, RELATIONSHIP_RESEARCH}:
        raise ValueError("consumption mode must be FROZEN_REPLAY or RELATIONSHIP_RESEARCH")
    projected = [
        project_direction(direction, receipt=receipt, snapshot=snapshot, as_of=as_of, mode=mode)
        for direction, receipt, snapshot in zip(directions, _align(directions, receipts), _align(directions, snapshots))
    ]
    grouped = defaultdict(list)
    for item in projected:
        grouped[item["pairId"]].append(item)
    strict = mode == RELATIONSHIP_RESEARCH
    metadata_required = pairs is not None or strict
    metas_by_id = defaultdict(list)
    if pairs is not None:
        for pair in pairs:
            metas_by_id[pair.get("pairId")].append(pair)
    for pair_id, group in grouped.items():
        _apply_pool(group, metas_by_id.get(pair_id, []), metadata_required, strict_research=strict)
    return projected


def project_dataset(document: dict, *, receipts=None, snapshots=None, as_of: str = AS_OF, mode: str = FROZEN_REPLAY) -> dict:
    directions = project_directions(
        document["directions"],
        receipts=receipts,
        pairs=document.get("pairs"),
        snapshots=snapshots,
        as_of=as_of,
        mode=mode,
    )
    by_pair = defaultdict(list)
    for item in directions:
        by_pair[item["pairId"]].append(item)
    pair_records = list(document.get("pairs") or [])
    metas_by_id = defaultdict(list)
    for pair in pair_records:
        metas_by_id[pair["pairId"]].append(pair)
    pairs = []
    for pair in pair_records:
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
        "consumptionMode": mode,
        "notModelInference": True,
        "historicalSemanticReplay": mode == FROZEN_REPLAY,
        "directions": directions,
        "pairs": pairs,
    }


def project_frozen_replay(document: dict, *, receipts, as_of: str = AS_OF) -> dict:
    """Replay preserved historical labels through the deterministic projection.

    This entry does not accept research snapshots. Calling it with no snapshot
    argument is the historical behavior, not a way to skip a research check.
    The output keeps the frozen semantic labels and is not model inference.
    New relationship research must call project_relationship_research.
    """
    return project_dataset(document, receipts=receipts, snapshots=None, as_of=as_of, mode=FROZEN_REPLAY)


def project_relationship_research(document: dict, *, receipts, snapshots, as_of: str = AS_OF) -> dict:
    """Strict consumption entry for later C0–C4 and E0–E4 research.

    The function has no replay switch. A missing receipt list, a missing
    snapshot list, None, or an empty snapshot still runs this mode and blocks
    effective RECOMMEND, EXPLORE, and research-pool entry. It does not call
    project_frozen_replay.
    """
    return project_dataset(
        document,
        receipts=receipts,
        snapshots=snapshots,
        as_of=as_of,
        mode=RELATIONSHIP_RESEARCH,
    )
