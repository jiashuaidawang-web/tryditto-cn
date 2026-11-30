"""Verified discovery knowledge.

A claim id is not the claim. The snapshot binds a digest of the fields that
retrieval and eligibility actually read. SHA-256 here only detects a change.
It is not an authorization signature and it does not mint real consent.
"""

from __future__ import annotations

import hashlib
import json

CONTENT_FIELDS = (
    "claimId",
    "ownerId",
    "subject",
    "dimension",
    "predicate",
    "object",
    "polarity",
    "epistemicState",
    "confirmationState",
    "critical",
    "strength",
    "participation",
    "motivation",
    "stance",
    "allowedPurposes",
    "provenance",
    "evidenceRefs",
    "scope",
)
PUBLIC_PREDICATES = frozenset({
    "GOAL",
    "ACTIVITY",
    "SHARED_INTENTION",
    "ACTIVITY_INTENTION",
    "PREFERS",
    "HABIT",
    "WITHHELD_FACT",
    "UNKNOWN_FACT",
})


def _digest(payload) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def claim_content_digest(claim: dict) -> str:
    return _digest({field: claim.get(field) for field in CONTENT_FIELDS})


EVIDENCE_CONTENT_FIELDS = (
    "evidenceId",
    "ownerId",
    "role",
    "sourceType",
    "ref",
)


def evidence_digest(refs: list) -> str:
    """Digest of an evidence id list. This does not bind the evidence body."""
    return _digest(list(refs))


def evidence_body(record: dict) -> dict:
    return {field: record.get(field) for field in EVIDENCE_CONTENT_FIELDS}


def evidence_content_digest(records: list[dict]) -> str:
    """Digest of evidence bodies. SHA-256 detects a change. It is not an authorization signature."""
    return _digest([evidence_body(record) for record in records])


def claim_evidence_binding(claim: dict, evidence_by_id: dict) -> str | None:
    """Bind a claim to the evidence bodies it actually cites."""
    refs = claim.get("evidenceRefs")
    if not isinstance(refs, list):
        return None
    records = []
    for ref_id in refs:
        found = evidence_by_id.get(ref_id)
        if not isinstance(found, dict):
            return None
        records.append(found)
    return _digest({
        "claimId": claim.get("claimId"),
        "evidenceRefs": list(refs),
        "evidence": [evidence_body(record) for record in records],
    })


def confirmed_boundaries(claims: list[dict]) -> set[str]:
    """Controlled predicate view. Callers must not forward these objects to a model."""
    return {
        claim.get("object")
        for claim in claims
        if claim.get("predicate") == "HARD_BOUNDARY"
        and claim.get("polarity") == "MUST_NOT"
        and claim.get("confirmationState") == "USER_CONFIRMED"
        and claim.get("epistemicState") == "OBSERVED"
        and isinstance(claim.get("object"), str)
    }


def confirmed_habits(claims: list[dict]) -> set[str]:
    return {
        claim.get("object")
        for claim in claims
        if claim.get("predicate") == "HABIT"
        and claim.get("polarity") == "IS"
        and claim.get("confirmationState") == "USER_CONFIRMED"
        and claim.get("epistemicState") == "OBSERVED"
        and isinstance(claim.get("object"), str)
    }


def verify_discovery_knowledge(owner_input: dict) -> dict:
    """Return the claims whose content matches the snapshot, or the problems."""
    problems = []
    if not isinstance(owner_input, dict):
        return _failed(["KNOWLEDGE_INVALID"])
    knowledge = owner_input.get("knowledgeView")
    snapshot = owner_input.get("snapshot")
    if not isinstance(knowledge, dict) or not isinstance(knowledge.get("claims"), list):
        return _failed(["KNOWLEDGE_INVALID"])
    if not isinstance(snapshot, dict):
        return _failed(["KNOWLEDGE_CONTENT_UNBOUND"])
    claims = knowledge["claims"]
    if any(not isinstance(claim, dict) for claim in claims):
        return _failed(["KNOWLEDGE_INVALID"])
    permitted = owner_input.get("permittedClaimRefs")
    if not isinstance(permitted, list) or any(not isinstance(item, str) or not item for item in permitted):
        problems.append("PERMITTED_CLAIMS_INVALID")
        permitted = []
    if len(permitted) != len(set(permitted)):
        problems.append("DUPLICATE_CLAIM_ID")
    evidence = knowledge.get("evidence")
    if not isinstance(evidence, list):
        problems.append("KNOWLEDGE_INVALID")
        evidence = []
    evidence_by_id = {}
    for ref in evidence:
        if not isinstance(ref, dict) or not isinstance(ref.get("evidenceId"), str):
            problems.append("EVIDENCE_INVALID")
            continue
        if ref["evidenceId"] in evidence_by_id:
            problems.append("DUPLICATE_EVIDENCE_ID")
        evidence_by_id[ref["evidenceId"]] = ref
        if ref.get("ownerId") != owner_input.get("ownerId"):
            problems.append("CROSS_USER_EVIDENCE")
    bound_list = snapshot.get("authorizedResearchClaims")
    if not isinstance(bound_list, list):
        return _failed(problems + ["KNOWLEDGE_CONTENT_UNBOUND"])
    bound = {}
    for record in bound_list:
        if not isinstance(record, dict) or not isinstance(record.get("claimId"), str):
            problems.append("KNOWLEDGE_CONTENT_UNBOUND")
            continue
        if record["claimId"] in bound:
            problems.append("DUPLICATE_CLAIM_ID")
        bound[record["claimId"]] = record
        if "contentDigest" not in record or "evidenceDigest" not in record:
            problems.append("KNOWLEDGE_CONTENT_UNBOUND")
        elif "evidenceContentDigest" not in record:
            problems.append("LEGACY_UNBOUND")
    if set(permitted) != set(bound):
        problems.append("PERMITTED_CLAIMS_DO_NOT_MATCH_SNAPSHOT")
    by_id = {}
    for claim in claims:
        claim_id = claim.get("claimId")
        if not isinstance(claim_id, str):
            problems.append("KNOWLEDGE_INVALID")
            continue
        if claim_id in by_id:
            problems.append("DUPLICATE_CLAIM_ID")
        by_id[claim_id] = claim
    verified = []
    purpose = owner_input.get("purpose")
    for claim_id in permitted:
        claim = by_id.get(claim_id)
        record = bound.get(claim_id)
        if claim is None or record is None:
            problems.append("MISSING_BOUND_CLAIM")
            continue
        if claim.get("ownerId") != owner_input.get("ownerId") or record.get("ownerId") != owner_input.get("ownerId"):
            problems.append("CROSS_USER_EVIDENCE")
        if claim.get("provenance") != owner_input.get("claimProvenance") or claim.get("provenance") != record.get("provenance"):
            problems.append("KNOWLEDGE_PROVENANCE_MISMATCH")
        if claim.get("predicate") != record.get("objectCode"):
            problems.append("KNOWLEDGE_CONTENT_MISMATCH")
        if "contentDigest" in record and claim_content_digest(claim) != record.get("contentDigest"):
            problems.append("KNOWLEDGE_CONTENT_MISMATCH")
        refs = claim.get("evidenceRefs")
        if not isinstance(refs, list) or "evidenceDigest" in record and evidence_digest(refs if isinstance(refs, list) else []) != record.get("evidenceDigest"):
            problems.append("EVIDENCE_MISMATCH")
        if isinstance(refs, list):
            for ref_id in refs:
                found = evidence_by_id.get(ref_id)
                if found is None or found.get("ownerId") != claim.get("ownerId"):
                    problems.append("EVIDENCE_MISMATCH")
        if "evidenceContentDigest" in record:
            binding = claim_evidence_binding(claim, evidence_by_id)
            if binding != record.get("evidenceContentDigest"):
                problems.append("EVIDENCE_CONTENT_MISMATCH")
        if purpose not in set(claim.get("allowedPurposes") or []):
            problems.append("PURPOSE_NOT_AUTHORIZED")
        verified.append(claim)
    unique = []
    seen = set()
    for problem in problems:
        if problem not in seen:
            seen.add(problem)
            unique.append(problem)
    if unique:
        return _failed(unique)
    return {
        "ok": True,
        "problems": [],
        "kind": "VERIFIED_DISCOVERY_KNOWLEDGE",
        "ownerId": owner_input.get("ownerId"),
        "purpose": purpose,
        "eligibilityClaims": verified,
        "retrievalClaims": [claim for claim in verified if claim.get("predicate") in PUBLIC_PREDICATES],
        "exposesHardBoundaryText": False,
        "boundaryPredicates": sorted(confirmed_boundaries(verified)),
        "publishesMatch": False,
    }


def public_retrieval_view(verified: dict) -> dict:
    if not verified.get("ok"):
        raise ValueError("retrieval requires verified discovery knowledge")
    return {
        "ok": True,
        "kind": "VERIFIED_DISCOVERY_KNOWLEDGE",
        "ownerId": verified.get("ownerId"),
        "purpose": verified.get("purpose"),
        "claims": verified["retrievalClaims"],
        "exposesHardBoundaryText": False,
        "publishesMatch": False,
    }


def conflicting_receipt_keys(receipts: list) -> list[tuple]:
    """Any second receipt for the same direction is a conflict, even if the bytes match."""
    seen = set()
    bad = set()
    for receipt in receipts:
        if not isinstance(receipt, dict):
            continue
        key = (receipt.get("ownerId"), receipt.get("candidateId"), receipt.get("purpose"))
        if key in seen:
            bad.add(key)
        seen.add(key)
    return sorted(bad)


def _failed(problems: list[str]) -> dict:
    unique = []
    for problem in problems:
        if problem not in unique:
            unique.append(problem)
    return {
        "ok": False,
        "problems": unique,
        "kind": "VERIFIED_DISCOVERY_KNOWLEDGE",
        "eligibilityClaims": [],
        "retrievalClaims": [],
        "exposesHardBoundaryText": False,
        "publishesMatch": False,
    }
