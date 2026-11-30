"""Pre-reasoning discovery eligibility.

This pool is the candidate space before relationship-semantic judgment.
It reuses receipt and snapshot validation. It does not read frozen semantic
labels, does not require RECOMMEND, and does not call the frozen replay.
"""

from __future__ import annotations

from collections import Counter

from relationship_b04 import (
    DICTIONARY_VERSION,
    EXTERNAL_MODEL_CALLS,
    POLICY_VERSION,
    SCHEMA_VERSION,
)
from relationship_b04.eligibility import HARD_BLOCK, PURPOSE_BLOCK, receipt_reasons
from relationship_b04.knowledge import confirmed_boundaries, confirmed_habits, verify_discovery_knowledge
from relationship_b04.snapshot import recommendation_blocking_problems

DISCOVERY_POOL_VERSION = "b04-c01-dev-0.1"
C02_POOL_VERSION = "b04-c02-dev-0.2"
C021_POOL_VERSION = "b04-c02.1"
ACCEPTED_POOL_VERSIONS = frozenset({DISCOVERY_POOL_VERSION, C02_POOL_VERSION, C021_POOL_VERSION})
EVIDENCE_VERIFIED_POOLS = frozenset({C02_POOL_VERSION, C021_POOL_VERSION})
LEGAL_PURPOSES = frozenset({"ROMANTIC_MATCH", "FRIENDSHIP_MATCH"})
ACCOUNT_CONSENT = frozenset({
    "ACTIVE",
    "REVOKED",
    "WITHDRAWN",
    "SYNTHETIC_RESEARCH",
    "DETERMINISTIC_QUESTIONNAIRE",
})
PROBLEM_REASONS = {
    "RECEIPT_REVOKED": "CONSENT_REVOKED",
    "CRITICAL_UNKNOWNS": "CRITICAL_UNKNOWN",
    "PENDING_RESTRICTIONS": "SNAPSHOT_PENDING_RESTRICTION",
    "AI_CANDIDATE_NOT_RECOMMENDABLE": "UNVERIFIED_MODEL_OUTPUT",
    "NO_AUTHORIZED_CLAIMS": "SNAPSHOT_NOT_USABLE_FOR_RECOMMENDATION",
    "RECEIPT_STATUS_NOT_RECOMMENDABLE": "SNAPSHOT_RECEIPT_STATUS_INVALID",
    "SNAPSHOT_ABSENT": "SNAPSHOT_MISSING",
}
PURPOSE_FOR_GOAL = {
    "ROMANTIC": frozenset({"ROMANTIC_MATCH"}),
    "FRIENDSHIP": frozenset({"FRIENDSHIP_MATCH"}),
    "BOTH": frozenset({"ROMANTIC_MATCH", "FRIENDSHIP_MATCH"}),
}


def _direction_expected(owner_input: dict, as_of: str) -> dict:
    snapshot = owner_input.get("snapshot") if isinstance(owner_input.get("snapshot"), dict) else {}
    return {
        "ownerId": owner_input.get("ownerId"),
        "candidateId": owner_input.get("candidateId"),
        "purpose": owner_input.get("purpose"),
        "pairId": owner_input.get("pairId"),
        "policyVersion": POLICY_VERSION,
        "schemaVersion": SCHEMA_VERSION,
        "dictionaryVersion": DICTIONARY_VERSION,
        "snapshotRevision": snapshot.get("snapshotRevision"),
        "snapshotDigest": snapshot.get("sourceDigest"),
        "asOf": as_of,
    }


def _account_reasons(account: dict | None, other_id: object, *, expected_owner: object = None) -> list[str]:
    if not isinstance(account, dict):
        return ["ACCOUNT_INVALID"]
    reasons = []
    if account.get("adult") is not True:
        reasons.append("UNDERAGE")
    if account.get("status") == "BANNED":
        reasons.append("BANNED")
    elif account.get("status") != "ACTIVE":
        reasons.append("ACCOUNT_INVALID")
    if expected_owner is not None and account.get("ownerId") != expected_owner:
        reasons.append("ACCOUNT_OWNER_MISMATCH")
    if account.get("consent") in {"REVOKED", "WITHDRAWN"}:
        reasons.append("CONSENT_REVOKED")
    elif account.get("consent") not in ACCOUNT_CONSENT:
        reasons.append("ACCOUNT_CONSENT_UNKNOWN")
    blocklist = account.get("blocklist")
    if not isinstance(blocklist, list):
        reasons.append("ACCOUNT_INVALID")
    elif other_id in blocklist:
        reasons.append("BLOCKED")
    return reasons


def _knowledge_reasons(owner_input: dict, candidate_input: dict, purpose: str) -> list[str]:
    knowledge = owner_input.get("knowledgeView")
    other = candidate_input.get("knowledgeView") if isinstance(candidate_input, dict) else None
    if not isinstance(knowledge, dict) or not isinstance(knowledge.get("claims"), list):
        return ["KNOWLEDGE_INVALID"]
    if not isinstance(other, dict) or not isinstance(other.get("claims"), list):
        return ["KNOWLEDGE_INVALID"]
    reasons = []
    claims = knowledge["claims"]
    if any(not isinstance(claim, dict) for claim in claims):
        return ["KNOWLEDGE_INVALID"]
    goals = [claim for claim in claims if claim.get("predicate") == "GOAL" and claim.get("subject") == "SELF"]
    if len(goals) != 1 or goals[0].get("confirmationState") != "USER_CONFIRMED":
        reasons.append("PURPOSE_INCOMPATIBLE")
    else:
        allowed = PURPOSE_FOR_GOAL.get(goals[0].get("object"), frozenset())
        if purpose not in allowed:
            reasons.append("PURPOSE_INCOMPATIBLE")
    permitted = set(owner_input.get("permittedClaimRefs") or [])
    for claim in claims:
        if claim.get("claimId") not in permitted:
            continue
        if purpose not in set(claim.get("allowedPurposes") or []):
            reasons.append("PURPOSE_NOT_AUTHORIZED")
        if claim.get("ownerId") != owner_input.get("ownerId"):
            reasons.append("CROSS_USER_EVIDENCE")
        if claim.get("provenance") != owner_input.get("claimProvenance"):
            reasons.append("KNOWLEDGE_PROVENANCE_MISMATCH")
        if claim.get("epistemicState") == "UNKNOWN" and claim.get("critical") is True:
            reasons.append("CRITICAL_UNKNOWN")
    evidence = knowledge.get("evidence")
    if not isinstance(evidence, list):
        reasons.append("KNOWLEDGE_INVALID")
        evidence = []
    for ref in evidence:
        if not isinstance(ref, dict):
            reasons.append("KNOWLEDGE_INVALID")
            continue
        if ref.get("ownerId") != owner_input.get("ownerId") and ref.get("role") != "CANDIDATE_EVIDENCE":
            reasons.append("CROSS_USER_EVIDENCE")
        if ref.get("role") == "CANDIDATE_EVIDENCE" and ref.get("ownerId") != candidate_input.get("ownerId"):
            reasons.append("CROSS_USER_EVIDENCE")
    owner_blocks = {
        claim.get("object")
        for claim in claims
        if claim.get("predicate") == "HARD_BOUNDARY"
        and claim.get("polarity") == "MUST_NOT"
        and claim.get("confirmationState") == "USER_CONFIRMED"
        and claim.get("epistemicState") == "OBSERVED"
    }
    other_habits = {
        claim.get("object")
        for claim in other["claims"]
        if isinstance(claim, dict)
        and claim.get("predicate") == "HABIT"
        and claim.get("polarity") == "IS"
        and claim.get("confirmationState") == "USER_CONFIRMED"
        and claim.get("epistemicState") == "OBSERVED"
    }
    if owner_blocks & other_habits:
        reasons.append("BOUNDARY")
    return sorted(set(reasons))


def _snapshot_binding_reasons(owner_input: dict, snapshot: dict, purpose: str) -> list[str]:
    reasons = []
    if snapshot.get("ownerId") != owner_input.get("ownerId"):
        reasons.append("SNAPSHOT_OWNER_MISMATCH")
    if snapshot.get("purpose") != purpose:
        reasons.append("SNAPSHOT_PURPOSE_MISMATCH")
    if snapshot.get("snapshotRevision") != owner_input.get("snapshotRevision"):
        reasons.append("RECEIPT_SNAPSHOT_REVISION_MISMATCH")
    if snapshot.get("sourceDigest") != owner_input.get("sourceDigest"):
        reasons.append("SNAPSHOT_DIGEST_MISMATCH")
    if snapshot.get("publishesMatch") is not False or snapshot.get("realPublicationCapability") is not False:
        reasons.append("SNAPSHOT_MISMATCH")
    return reasons


def assess_discovery_direction(owner_input: dict, candidate_input: dict | None, *, as_of: str) -> dict:
    """Judge one pre-reasoning direction at an explicit experiment time.

    Semantic recommendation labels and mayEnterCandidatePool are ignored.
    Exceptions are not caught: a failure must not become an eligible result.
    """
    if not isinstance(as_of, str) or not as_of.strip():
        raise ValueError("discovery eligibility requires an explicit experiment time")
    reasons = set()
    blocking = []
    purpose = owner_input.get("purpose") if isinstance(owner_input, dict) else None
    if not isinstance(owner_input, dict) or not isinstance(candidate_input, dict):
        reasons.add("KNOWLEDGE_INVALID")
    else:
        if purpose not in LEGAL_PURPOSES:
            reasons.add("PURPOSE_INCOMPATIBLE")
        if owner_input.get("ownerId") == owner_input.get("candidateId"):
            reasons.add("SELF_PAIR")
        if owner_input.get("candidatePoolVersion") not in ACCEPTED_POOL_VERSIONS:
            reasons.add("DISCOVERY_VERSION_MISMATCH")
        if owner_input.get("receiptConflict") is True or candidate_input.get("receiptConflict") is True:
            reasons.add("RECEIPT_CONFLICT")
        reasons.update(_account_reasons(
            owner_input.get("account"),
            candidate_input.get("ownerId"),
            expected_owner=owner_input.get("ownerId"),
        ))
        reasons.update(_account_reasons(
            candidate_input.get("account"),
            owner_input.get("ownerId"),
            expected_owner=candidate_input.get("ownerId"),
        ))
        snapshot = owner_input.get("snapshot")
        other_snapshot = candidate_input.get("snapshot")
        if not isinstance(snapshot, dict) or not snapshot:
            reasons.add("SNAPSHOT_MISSING")
            blocking.append("SNAPSHOT_ABSENT")
        else:
            found = recommendation_blocking_problems(snapshot, now=as_of)
            blocking.extend(found)
            reasons.update(PROBLEM_REASONS.get(problem, problem) for problem in found)
            reasons.update(_snapshot_binding_reasons(owner_input, snapshot, purpose))
            for key in ("schemaVersion", "dictionaryVersion", "policyVersion"):
                if owner_input.get(key) != snapshot.get(key):
                    reasons.add("INPUT_SNAPSHOT_VERSION_MISMATCH")
            receipt = owner_input.get("eligibilityReceipt")
            if isinstance(receipt, dict) and receipt.get("provenance") != snapshot.get("provenance"):
                reasons.add("RECEIPT_SNAPSHOT_PROVENANCE_CONFLICT")
            if owner_input.get("candidatePoolVersion") in EVIDENCE_VERIFIED_POOLS:
                verified = verify_discovery_knowledge(owner_input)
                if not verified["ok"]:
                    reasons.update(verified["problems"])
                other_verified = verify_discovery_knowledge(candidate_input)
                if not other_verified["ok"]:
                    reasons.update(other_verified["problems"])
                if verified["ok"] and other_verified["ok"]:
                    if confirmed_boundaries(verified["eligibilityClaims"]) & confirmed_habits(other_verified["eligibilityClaims"]):
                        reasons.add("BOUNDARY")
        if not isinstance(other_snapshot, dict) or not other_snapshot:
            reasons.add("SNAPSHOT_MISSING")
        else:
            other_problems = recommendation_blocking_problems(other_snapshot, now=as_of)
            blocking.extend(other_problems)
            reasons.update(PROBLEM_REASONS.get(problem, problem) for problem in other_problems)
            if other_snapshot.get("ownerId") != candidate_input.get("ownerId"):
                reasons.add("SNAPSHOT_OWNER_MISMATCH")
            if other_snapshot.get("purpose") != purpose:
                reasons.add("SNAPSHOT_PURPOSE_MISMATCH")
        reasons.update(receipt_reasons(owner_input.get("eligibilityReceipt"), _direction_expected(owner_input, as_of)))
        reasons.update(receipt_reasons(
            candidate_input.get("eligibilityReceipt"),
            _direction_expected(candidate_input, as_of),
        ))
        if purpose in LEGAL_PURPOSES:
            reasons.update(_knowledge_reasons(owner_input, candidate_input, purpose))
    hard = reasons & (HARD_BLOCK | PURPOSE_BLOCK | {"SELF_PAIR", "PURPOSE_INCOMPATIBLE"})
    if hard:
        decision = "DISCOVERY_REJECT"
    elif reasons:
        decision = "DISCOVERY_WAIT"
    else:
        decision = "DISCOVERY_ELIGIBLE"
    return {
        "poolKind": "DISCOVERY_POOL",
        "ownerId": owner_input.get("ownerId") if isinstance(owner_input, dict) else None,
        "candidateId": owner_input.get("candidateId") if isinstance(owner_input, dict) else None,
        "pairId": owner_input.get("pairId") if isinstance(owner_input, dict) else None,
        "purpose": purpose,
        "asOf": as_of,
        "discoveryDecision": decision,
        "mayEnterDiscoveryPool": decision == "DISCOVERY_ELIGIBLE",
        "mayEnterCandidatePool": False,
        "decisionPool": "NOT_EVALUATED",
        "reasonCodes": sorted(reasons),
        "blockingProblems": sorted(set(blocking)),
        "publishesMatch": False,
        "realUserAuthorization": False,
        "notModelInference": True,
        "externalModelCalls": EXTERNAL_MODEL_CALLS,
        "semanticLabelUsed": False,
    }


def _pair_structure_reasons(left: dict, right: dict) -> list[str]:
    """Two valid direction receipts are not automatically one relationship."""
    if not isinstance(left, dict) or not isinstance(right, dict):
        return ["KNOWLEDGE_INVALID"]
    reasons = []
    if not left.get("ownerId") or not left.get("candidateId") or not right.get("ownerId") or not right.get("candidateId"):
        reasons.append("PAIR_SUBJECT_MISSING")
    elif left.get("ownerId") != right.get("candidateId") or left.get("candidateId") != right.get("ownerId"):
        reasons.append("PAIR_NOT_RECIPROCAL")
    if left.get("ownerId") and left.get("ownerId") == left.get("candidateId"):
        reasons.append("SELF_PAIR")
    if left.get("pairId") != right.get("pairId") or left.get("purpose") != right.get("purpose"):
        reasons.append("PAIR_IDENTITY_MISMATCH")
    elif left.get("ownerId") and left.get("candidateId") and left.get("purpose"):
        expected = discovery_pair_id(str(left["ownerId"]), str(left["candidateId"]), str(left["purpose"]))
        if left.get("pairId") != expected:
            reasons.append("PAIR_IDENTITY_MISMATCH")
    return reasons


def assess_discovery_pair(left: dict, right: dict, *, as_of: str) -> dict:
    forward = assess_discovery_direction(left, right, as_of=as_of)
    backward = assess_discovery_direction(right, left, as_of=as_of)
    structure = _pair_structure_reasons(left, right)
    reasons = sorted(set(forward["reasonCodes"]) | set(backward["reasonCodes"]) | set(structure))
    if any(item["discoveryDecision"] == "DISCOVERY_REJECT" for item in (forward, backward)) or "SELF_PAIR" in structure:
        decision = "DISCOVERY_REJECT"
    elif structure or not (forward["mayEnterDiscoveryPool"] and backward["mayEnterDiscoveryPool"]):
        decision = "DISCOVERY_WAIT"
    else:
        decision = "DISCOVERY_ELIGIBLE"
    return {
        "poolKind": "DISCOVERY_POOL",
        "pairId": left.get("pairId") if isinstance(left, dict) else None,
        "purpose": left.get("purpose") if isinstance(left, dict) else None,
        "asOf": as_of,
        "discoveryDecision": decision,
        "mayEnterDiscoveryPool": decision == "DISCOVERY_ELIGIBLE",
        "mayEnterCandidatePool": False,
        "decisionPool": "NOT_EVALUATED",
        "reasonCodes": reasons,
        "directions": [forward, backward],
        "publishesMatch": False,
        "externalModelCalls": EXTERNAL_MODEL_CALLS,
        "notModelInference": True,
    }


def discovery_pair_id(left_id: str, right_id: str, purpose: str) -> str:
    first, second = sorted((left_id, right_id))
    return f"{first}__{second}__{purpose}"


def enumerate_discovery(population: dict, *, as_of: str) -> dict:
    """Exhaustive eligibility reference for one small synthetic pool.

    The result is not a recommendation set and does not read semantic references.
    """
    if not isinstance(as_of, str) or not as_of.strip():
        raise ValueError("discovery enumeration requires an explicit experiment time")
    users = population["users"]
    ids = [user["id"] for user in users]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate user ids are not an eligible discovery population")
    by_id = {user["id"]: user for user in users}
    inputs = population["inputs"]
    pairs = []
    symmetric = True
    for purpose in ("ROMANTIC_MATCH", "FRIENDSHIP_MATCH"):
        for index, left_id in enumerate(ids):
            for right_id in ids[index + 1:]:
                pair_id = discovery_pair_id(left_id, right_id, purpose)
                left_purposes = PURPOSE_FOR_GOAL.get(by_id[left_id].get("goal"), frozenset())
                right_purposes = PURPOSE_FOR_GOAL.get(by_id[right_id].get("goal"), frozenset())
                left = inputs.get(f"{left_id}>{right_id}>{purpose}")
                right = inputs.get(f"{right_id}>{left_id}>{purpose}")
                if purpose not in left_purposes or purpose not in right_purposes:
                    decision = "DISCOVERY_REJECT"
                    reasons = ["PURPOSE_INCOMPATIBLE"]
                    forward_reasons = reasons
                    backward_reasons = reasons
                elif left is None or right is None:
                    decision = "DISCOVERY_WAIT"
                    reasons = ["SNAPSHOT_MISSING", "RECEIPT_MISSING"]
                    forward_reasons = reasons
                    backward_reasons = reasons
                elif (
                    left.get("ownerId") != left_id
                    or left.get("candidateId") != right_id
                    or left.get("purpose") != purpose
                    or right.get("ownerId") != right_id
                    or right.get("candidateId") != left_id
                    or right.get("purpose") != purpose
                ):
                    decision = "DISCOVERY_WAIT"
                    reasons = ["INPUT_KEY_MISMATCH"]
                    forward_reasons = reasons
                    backward_reasons = reasons
                else:
                    judged = assess_discovery_pair(left, right, as_of=as_of)
                    swapped = assess_discovery_pair(right, left, as_of=as_of)
                    forward_reasons = judged["directions"][0]["reasonCodes"]
                    backward_reasons = judged["directions"][1]["reasonCodes"]
                    if judged["directions"][0]["reasonCodes"] != swapped["directions"][1]["reasonCodes"]:
                        symmetric = False
                    if judged["directions"][1]["reasonCodes"] != swapped["directions"][0]["reasonCodes"]:
                        symmetric = False
                    decision = judged["discoveryDecision"]
                    reasons = judged["reasonCodes"]
                pairs.append({
                    "pairId": pair_id,
                    "purpose": purpose,
                    "leftId": left_id,
                    "rightId": right_id,
                    "discoveryDecision": decision,
                    "mayEnterDiscoveryPool": decision == "DISCOVERY_ELIGIBLE",
                    "mayEnterCandidatePool": False,
                    "reasonCodes": reasons,
                    "publishesMatch": False,
                })
                pairs[-1]["directionReasons"] = {
                    f"{left_id}>{right_id}": forward_reasons,
                    f"{right_id}>{left_id}": backward_reasons,
                }
    theoretical_by_purpose = len(ids) * (len(ids) - 1) // 2
    histogram = Counter()
    per_user = Counter()
    decisions = Counter(pair["discoveryDecision"] for pair in pairs)
    for pair in pairs:
        if pair["mayEnterDiscoveryPool"]:
            per_user[pair["leftId"]] += 1
            per_user[pair["rightId"]] += 1
        else:
            histogram.update(pair["reasonCodes"])
    covered = decisions["DISCOVERY_ELIGIBLE"] + decisions["DISCOVERY_REJECT"] + decisions["DISCOVERY_WAIT"]
    versions = {item.get("candidatePoolVersion") for item in inputs.values() if isinstance(item, dict)}
    pool_version = next(iter(versions)) if len(versions) == 1 else DISCOVERY_POOL_VERSION
    return {
        "candidatePoolVersion": pool_version,
        "poolKind": "DISCOVERY_POOL",
        "asOf": as_of,
        "userCount": len(ids),
        "theoreticalPairsPerPurpose": theoretical_by_purpose,
        "theoreticalPairs": theoretical_by_purpose * 2,
        "eligiblePairs": decisions["DISCOVERY_ELIGIBLE"],
        "rejectPairs": decisions["DISCOVERY_REJECT"],
        "waitPairs": decisions["DISCOVERY_WAIT"],
        "reasonHistogram": dict(sorted(histogram.items())),
        "eligibleCandidatesByUser": {user_id: per_user[user_id] for user_id in ids},
        "symmetric": symmetric,
        "coverageComplete": covered == theoretical_by_purpose * 2 and covered == len(pairs),
        "eligiblePairIds": sorted(pair["pairId"] for pair in pairs if pair["mayEnterDiscoveryPool"]),
        "pairs": pairs,
        "publishesMatch": False,
        "externalModelCalls": EXTERNAL_MODEL_CALLS,
        "externalEmbeddingCalls": 0,
        "notRecommendationSet": True,
        "notModelInference": True,
    }
