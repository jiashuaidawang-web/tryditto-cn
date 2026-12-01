"""Read-only resolver from candidate discovery to relationship reasoning.

A dataset version string is not a snapshot. A VERIFIED flag is not authorization.
Missing trusted context returns NOT_READY. This module does not create snapshots,
evidence, or consent.
"""

from __future__ import annotations

import hashlib
import json

from questionnaire.paths import R08B
from relationship_b04.discovery import assess_discovery_direction
from relationship_b04.knowledge import CONTENT_FIELDS, verify_discovery_knowledge
from relationship_b04.semantic_retrieval import EVALUATED_AT
from relationship_b04.snapshot import ACCEPTED_PROVENANCE, recommendation_blocking_problems, validate_research_snapshot

C021_CLOCK = EVALUATED_AT
F01_CLOCK = "2026-11-29T12:00:00"
FORBIDDEN_CONTEXT_KEYS = frozenset({
    "judgment",
    "legalPositive",
    "expectedResult",
    "goldLabelStatus",
    "adjudication",
    "independentHumanReview",
    "reviewStatus",
    "relationshipHypothesis",
    "referenceProvenance",
    "supportingEvidenceRefs",
    "conflictingEvidenceRefs",
    "requirementClaimRefs",
    "retrievalScore",
    "rank",
    "score",
})
CLAIM_ALLOW = set(CONTENT_FIELDS)


def _digest(payload: dict) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _jsonl(path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def _not_ready(dataset: str, pair_id: str | None, purpose: str | None, reasons: list[str], *, clock: str | None = None) -> dict:
    unique = []
    for reason in reasons:
        if reason not in unique:
            unique.append(reason)
    return {
        "status": "NOT_READY",
        "dataset": dataset,
        "pairId": pair_id,
        "purpose": purpose,
        "reasons": unique,
        "clock": clock,
        "publishesMatch": False,
        "forgedSnapshot": False,
        "forgedEvidence": False,
        "forgedAuthorization": False,
    }


def partition_claims(claims: list[dict]) -> dict:
    """Keep confirmed facts, preferences, boundaries, intent, hypotheses, and refusals apart."""
    groups = {
        "confirmedFacts": [],
        "expressedPreferences": [],
        "boundaries": [],
        "currentIntent": [],
        "unconfirmedHypotheses": [],
        "missingAndWithheld": [],
    }
    for claim in claims:
        public = {key: claim.get(key) for key in CLAIM_ALLOW}
        predicate = claim.get("predicate")
        epistemic = claim.get("epistemicState")
        confirmed = claim.get("confirmationState") == "USER_CONFIRMED" and epistemic == "OBSERVED"
        if epistemic in {"UNKNOWN", "WITHHELD"} or predicate in {"UNKNOWN_FACT", "WITHHELD_FACT"}:
            groups["missingAndWithheld"].append(public)
        elif not confirmed:
            groups["unconfirmedHypotheses"].append(public)
        elif predicate == "HARD_BOUNDARY":
            groups["boundaries"].append(public)
        elif predicate == "PREFERS":
            groups["expressedPreferences"].append(public)
        elif predicate in {"GOAL", "SHARED_INTENTION", "ACTIVITY_INTENTION"}:
            groups["currentIntent"].append(public)
        elif predicate in {"ACTIVITY", "HABIT"} and claim.get("subject") == "SELF":
            groups["confirmedFacts"].append(public)
        else:
            groups["unconfirmedHypotheses"].append(public)
    return groups


def _contains_forbidden(value) -> bool:
    if isinstance(value, dict):
        if FORBIDDEN_CONTEXT_KEYS & set(value):
            return True
        return any(_contains_forbidden(item) for item in value.values())
    if isinstance(value, list):
        return any(_contains_forbidden(item) for item in value)
    return False


def trust_problems(side: dict, clock: str) -> tuple[list[str], dict | None]:
    """Authorization comes from the snapshot binding, not from a caller flag."""
    if not isinstance(side, dict):
        return ["SIDE_MISSING"], None
    snapshot = side.get("snapshot")
    if not isinstance(snapshot, dict):
        return ["SNAPSHOT_MISSING"], None
    problems = list(validate_research_snapshot(snapshot, now=clock))
    if snapshot.get("provenance") not in ACCEPTED_PROVENANCE:
        problems.append("PROVENANCE_NOT_TRUSTED")
    if snapshot.get("ownerId") != side.get("ownerId") or snapshot.get("purpose") != side.get("purpose"):
        problems.append("SNAPSHOT_IDENTITY_MISMATCH")
    if snapshot.get("snapshotRevision") != side.get("snapshotRevision") or snapshot.get("sourceDigest") != side.get("sourceDigest"):
        problems.append("SNAPSHOT_BINDING_MISMATCH")
    receipt = side.get("eligibilityReceipt") if isinstance(side.get("eligibilityReceipt"), dict) else {}
    if receipt.get("status") in {"REVOKED", "WITHDRAWN"} or receipt.get("consentState") in {"REVOKED", "WITHDRAWN"}:
        problems.append("CONSENT_REVOKED")
    account = side.get("account") if isinstance(side.get("account"), dict) else {}
    if account.get("consent") in {"REVOKED", "WITHDRAWN"}:
        problems.append("CONSENT_REVOKED")
    if (
        receipt.get("ownerId") != side.get("ownerId")
        or receipt.get("candidateId") != side.get("candidateId")
        or receipt.get("purpose") != side.get("purpose")
        or receipt.get("snapshotRevision") != snapshot.get("snapshotRevision")
        or receipt.get("boundSnapshotDigest") != snapshot.get("sourceDigest")
    ):
        problems.append("RECEIPT_BINDING_MISMATCH")
    if receipt.get("realUserAuthorization") is not False or snapshot.get("realUserAuthorization") is not False:
        problems.append("REAL_AUTHORIZATION_REJECTED")
    verified = verify_discovery_knowledge(side)
    if not verified.get("ok"):
        problems.extend(verified.get("problems") or ["KNOWLEDGE_NOT_VERIFIED"])
        verified = None
    unique = []
    for problem in problems:
        if problem not in unique:
            unique.append(problem)
    return unique, verified


def _knowledge_payload(verified: dict, snapshot: dict, knowledge: dict | None) -> dict:
    claims = verified["eligibilityClaims"]
    evidence = knowledge.get("evidence") if isinstance(knowledge, dict) else []
    return {
        "ownerId": snapshot.get("ownerId"),
        "purpose": snapshot.get("purpose"),
        "snapshotRevision": snapshot.get("snapshotRevision"),
        "sourceDigest": snapshot.get("sourceDigest"),
        "asOf": snapshot.get("asOf"),
        "expiresAt": snapshot.get("expiresAt"),
        "provenance": snapshot.get("provenance"),
        "partitions": partition_claims(claims),
        "claims": [{key: claim.get(key) for key in CLAIM_ALLOW} for claim in claims],
        "authorizedClaimIds": [claim.get("claimId") for claim in snapshot.get("authorizedResearchClaims") or []],
        "sourceEvidence": [
            {"evidenceId": ref.get("evidenceId"), "ownerId": ref.get("ownerId"), "role": ref.get("role")}
            for ref in evidence
            if isinstance(ref, dict) and ref.get("ownerId") == snapshot.get("ownerId")
        ],
        "evidenceIds": sorted({
            ref
            for claim in claims
            for ref in (claim.get("evidenceRefs") or [])
            if isinstance(ref, str)
        }),
        "criticalUnknowns": list(snapshot.get("criticalUnknowns") or []),
        "pendingRestrictions": list(snapshot.get("pendingRestrictions") or []),
    }


def _context(dataset: str, pair_id: str, purpose: str, left: dict, right: dict, left_verified: dict, right_verified: dict, eligibility: dict, clock: str) -> dict:
    left_snapshot = left["snapshot"]
    right_snapshot = right["snapshot"]
    owner = _knowledge_payload(left_verified, left_snapshot, left.get("knowledgeView"))
    counterpart = _knowledge_payload(right_verified, right_snapshot, right.get("knowledgeView"))
    material = {
        "pairId": pair_id,
        "purpose": purpose,
        "ownerId": left.get("ownerId"),
        "candidateId": right.get("ownerId"),
        "snapshotVersions": {
            "owner": left_snapshot.get("snapshotRevision"),
            "counterpart": right_snapshot.get("snapshotRevision"),
        },
        "sourceDigests": {
            "owner": left_snapshot.get("sourceDigest"),
            "counterpart": right_snapshot.get("sourceDigest"),
        },
        "claimIds": {
            "owner": owner["authorizedClaimIds"],
            "counterpart": counterpart["authorizedClaimIds"],
        },
    }
    context = {
        "status": "READY",
        "pairId": pair_id,
        "directionId": {
            "A_TO_B": f"{left.get('ownerId')}>{right.get('ownerId')}>{purpose}",
            "B_TO_A": f"{right.get('ownerId')}>{left.get('ownerId')}>{purpose}",
        },
        "purpose": purpose,
        "ownerKnowledge": owner,
        "counterpartKnowledge": counterpart,
        "authorizedEvidenceRefs": sorted(set(owner["evidenceIds"]) | set(counterpart["evidenceIds"])),
        "effectiveBoundaries": {
            "owner": [claim.get("object") for claim in owner["partitions"]["boundaries"]],
            "counterpart": [claim.get("object") for claim in counterpart["partitions"]["boundaries"]],
        },
        "criticalUnknowns": owner["criticalUnknowns"] + counterpart["criticalUnknowns"],
        "confirmedIntent": {
            "owner": owner["partitions"]["currentIntent"],
            "counterpart": counterpart["partitions"]["currentIntent"],
        },
        "contextDigest": _digest(material),
        "snapshotVersions": material["snapshotVersions"],
        "eligibilityContext": eligibility,
        "researchProvenance": {
            "dataset": dataset,
            "clock": clock,
            "knowledgeProvenance": sorted({left_snapshot.get("provenance"), right_snapshot.get("provenance")}),
            "designedSynthetic": True,
            "realUserAuthorization": False,
            "b03ExtractionUsed": False,
            "oracleUsed": False,
            "verifiedFlagAccepted": False,
        },
        "publishesMatch": False,
    }
    if _contains_forbidden(context):
        return _not_ready(dataset, pair_id, purpose, ["FORBIDDEN_REFERENCE_FIELD"], clock=clock)
    return context


def resolve_sides(dataset: str, left: dict, right: dict, *, clock: str) -> dict:
    pair_id = left.get("pairId") if isinstance(left, dict) else None
    purpose = left.get("purpose") if isinstance(left, dict) else None
    if not isinstance(left, dict) or not isinstance(right, dict):
        return _not_ready(dataset, pair_id, purpose, ["SIDE_MISSING"], clock=clock)
    if left.get("ownerId") == right.get("ownerId"):
        return _not_ready(dataset, pair_id, purpose, ["SELF_PAIR"], clock=clock)
    left_problems, left_verified = trust_problems(left, clock)
    right_problems, right_verified = trust_problems(right, clock)
    problems = [f"OWNER:{item}" for item in left_problems] + [f"COUNTERPART:{item}" for item in right_problems]
    if problems or left_verified is None or right_verified is None:
        return _not_ready(dataset, pair_id, purpose, problems or ["KNOWLEDGE_NOT_VERIFIED"], clock=clock)
    forward = assess_discovery_direction(left, right, as_of=clock)
    backward = assess_discovery_direction(right, left, as_of=clock)
    eligibility = {
        "ownerDecision": forward.get("discoveryDecision"),
        "counterpartDecision": backward.get("discoveryDecision"),
        "ownerReasonCodes": forward.get("reasonCodes") or [],
        "counterpartReasonCodes": backward.get("reasonCodes") or [],
        "mayEnterDiscoveryPool": bool(forward.get("mayEnterDiscoveryPool") and backward.get("mayEnterDiscoveryPool")),
        "replacesRealtimeGate": False,
        "effectiveRecommendation": False,
    }
    return _context(dataset, pair_id, purpose, left, right, left_verified, right_verified, eligibility, clock)


class ResearchCatalog:
    def __init__(self) -> None:
        self._c021 = None
        self._f01 = None
        self._l4b = None

    def c021(self) -> dict:
        if self._c021 is None:
            from relationship_b04.build_c02 import materialize_inputs
            from relationship_b04.discovery import C021_POOL_VERSION

            stored = _load(R08B / "datasets/b04-c02.1/population.json")
            materialized = materialize_inputs(stored, pool_version=C021_POOL_VERSION)
            grouped: dict[str, list[dict]] = {}
            for item in materialized["inputs"].values():
                grouped.setdefault(item["pairId"], []).append(item)
            self._c021 = grouped
        return self._c021

    def f01(self) -> dict:
        if self._f01 is None:
            document = _load(R08B / "datasets/b04-f01/hp001-research-snapshots.json")
            claims = {
                claim["claimId"]: claim
                for claim in _load(R08B / "datasets/v2/holdout/references/claims.json")["claims"]
            }
            self._f01 = {"document": document, "claims": claims}
        return self._f01

    def l4b(self) -> dict:
        if self._l4b is None:
            root = R08B / "datasets/b04-c022/l4-b"
            reconciliation = _load(root / "runs/b04-c022-l4b-20261201T042733Z/eligibility-reconciliation.json")
            canonical = _jsonl(root / "dev-v0.2/canonical-knowledge.jsonl")
            safe = sum(1 for row in canonical for decision in row.get("decisions") or [] if decision.get("safeToConsume") is True)
            cases = _jsonl(root / "dev-v0.2/track-r-cases.jsonl")
            rankings = _load(root / "runs/b04-c022-l4b-20261201T042733Z/track-r-equal-information-rankings.json")["L1"]
            self._l4b = {
                "reconciliation": reconciliation,
                "safeCanonicalDecisions": safe,
                "cases": {row["caseId"]: row for row in cases},
                "rankings": {row["caseId"]: row for row in rankings},
            }
        return self._l4b


def resolve_c021_pair(pair_id: str, catalog: ResearchCatalog, *, clock: str = C021_CLOCK) -> dict:
    sides = catalog.c021().get(pair_id) or []
    if len(sides) != 2:
        return _not_ready("b04-c02.1", pair_id, sides[0].get("purpose") if sides else None, ["PAIR_DIRECTION_COUNT_" + str(len(sides))], clock=clock)
    left, right = sorted(sides, key=lambda item: str(item.get("ownerId")))
    if left.get("candidateId") != right.get("ownerId") or right.get("candidateId") != left.get("ownerId"):
        return _not_ready("b04-c02.1", pair_id, left.get("purpose"), ["PAIR_DIRECTION_MISMATCH"], clock=clock)
    return resolve_sides("b04-c02.1", left, right, clock=clock)


def resolve_f01(catalog: ResearchCatalog, *, clock: str = F01_CLOCK) -> dict:
    document = catalog.f01()["document"]
    snapshots = document.get("snapshots") or []
    if len(snapshots) != 2:
        return _not_ready("b04-f01", document.get("pairId"), None, ["F01_SNAPSHOT_COUNT_" + str(len(snapshots))], clock=clock)
    bound = []
    for snapshot in snapshots:
        problems = validate_research_snapshot(snapshot, now=clock)
        if snapshot.get("provenance") not in ACCEPTED_PROVENANCE:
            problems.append("PROVENANCE_NOT_TRUSTED")
        claims = []
        for record in snapshot.get("authorizedResearchClaims") or []:
            source = catalog.f01()["claims"].get(record.get("claimId"))
            if source is None or source.get("userId") != snapshot.get("ownerId"):
                problems.append("CLAIM_BODY_MISSING")
                continue
            claims.append({key: source.get(key) for key in CLAIM_ALLOW if key in source or key in CLAIM_ALLOW})
            claims[-1]["claimId"] = source.get("claimId")
            claims[-1]["ownerId"] = source.get("userId")
            claims[-1]["evidenceRefs"] = [record.get("claimId")]
        if problems:
            return _not_ready("b04-f01", document.get("pairId"), snapshot.get("purpose"), problems, clock=clock)
        bound.append((snapshot, claims))
    left_snapshot, left_claims = bound[0]
    right_snapshot, right_claims = bound[1]
    owner = {
        "ownerId": left_snapshot.get("ownerId"),
        "purpose": left_snapshot.get("purpose"),
        "snapshotRevision": left_snapshot.get("snapshotRevision"),
        "sourceDigest": left_snapshot.get("sourceDigest"),
        "asOf": left_snapshot.get("asOf"),
        "expiresAt": left_snapshot.get("expiresAt"),
        "provenance": left_snapshot.get("provenance"),
        "partitions": partition_claims(left_claims),
        "claims": left_claims,
        "authorizedClaimIds": [claim.get("claimId") for claim in left_claims],
        "evidenceIds": [claim.get("claimId") for claim in left_claims],
        "criticalUnknowns": list(left_snapshot.get("criticalUnknowns") or []),
        "pendingRestrictions": list(left_snapshot.get("pendingRestrictions") or []),
    }
    counterpart = {
        "ownerId": right_snapshot.get("ownerId"),
        "purpose": right_snapshot.get("purpose"),
        "snapshotRevision": right_snapshot.get("snapshotRevision"),
        "sourceDigest": right_snapshot.get("sourceDigest"),
        "asOf": right_snapshot.get("asOf"),
        "expiresAt": right_snapshot.get("expiresAt"),
        "provenance": right_snapshot.get("provenance"),
        "partitions": partition_claims(right_claims),
        "claims": right_claims,
        "authorizedClaimIds": [claim.get("claimId") for claim in right_claims],
        "evidenceIds": [claim.get("claimId") for claim in right_claims],
        "criticalUnknowns": list(right_snapshot.get("criticalUnknowns") or []),
        "pendingRestrictions": list(right_snapshot.get("pendingRestrictions") or []),
    }
    blocking = recommendation_blocking_problems(left_snapshot, now=clock) + recommendation_blocking_problems(right_snapshot, now=clock)
    context = {
        "status": "READY",
        "pairId": document.get("pairId"),
        "directionId": {
            "A_TO_B": f"{left_snapshot.get('ownerId')}>{right_snapshot.get('ownerId')}>{left_snapshot.get('purpose')}",
            "B_TO_A": f"{right_snapshot.get('ownerId')}>{left_snapshot.get('ownerId')}>{right_snapshot.get('purpose')}",
        },
        "purpose": left_snapshot.get("purpose"),
        "ownerKnowledge": owner,
        "counterpartKnowledge": counterpart,
        "authorizedEvidenceRefs": sorted(set(owner["evidenceIds"]) | set(counterpart["evidenceIds"])),
        "effectiveBoundaries": {"owner": [], "counterpart": []},
        "criticalUnknowns": owner["criticalUnknowns"] + counterpart["criticalUnknowns"],
        "confirmedIntent": {"owner": owner["partitions"]["currentIntent"], "counterpart": counterpart["partitions"]["currentIntent"]},
        "contextDigest": _digest({
            "pairId": document.get("pairId"),
            "revisions": [left_snapshot.get("snapshotRevision"), right_snapshot.get("snapshotRevision")],
            "digests": [left_snapshot.get("sourceDigest"), right_snapshot.get("sourceDigest")],
        }),
        "snapshotVersions": {
            "owner": left_snapshot.get("snapshotRevision"),
            "counterpart": right_snapshot.get("snapshotRevision"),
        },
        "eligibilityContext": {
            "ownerDecision": "NOT_RECOMMENDABLE",
            "counterpartDecision": "NOT_RECOMMENDABLE",
            "ownerReasonCodes": blocking,
            "counterpartReasonCodes": blocking,
            "mayEnterDiscoveryPool": False,
            "replacesRealtimeGate": False,
            "effectiveRecommendation": False,
            "receiptStatus": left_snapshot.get("eligibilityReceipt", {}).get("status"),
        },
        "researchProvenance": {
            "dataset": "b04-f01",
            "clock": clock,
            "source": "B04-F01 research snapshots bound to B02 V2 claim ids",
            "designedSynthetic": True,
            "realUserAuthorization": False,
            "b03ExtractionUsed": False,
            "oracleUsed": False,
            "relationshipGoldUsed": False,
            "verifiedFlagAccepted": False,
            "laterClock": C021_CLOCK,
            "laterClockStatus": "NOT_CHECKED_HERE",
        },
        "publishesMatch": False,
    }
    if _contains_forbidden(context):
        return _not_ready("b04-f01", document.get("pairId"), left_snapshot.get("purpose"), ["FORBIDDEN_REFERENCE_FIELD"], clock=clock)
    return context


def resolve_l4b_case(case_id: str, catalog: ResearchCatalog) -> list[dict]:
    bundle = catalog.l4b()
    case = bundle["cases"].get(case_id)
    ranking = bundle["rankings"].get(case_id)
    if case is None or ranking is None:
        return [_not_ready("b04-c022-l4b-dev-0.2", case_id, None, ["L4B_CASE_MISSING"])]
    reasons = [
        "NO_AUTHORIZED_RESEARCH_SNAPSHOT",
        "ONE_DIRECTION_SYNTHETIC_NOT_BILATERAL_AUTHORIZATION",
        "ORACLE_NOT_USED",
        "CANONICAL_NOT_CONSUMED",
        "B03_EXTRACTION_NOT_USED",
    ]
    if bundle["reconciliation"].get("bilateralRealAuthorization") is not False:
        reasons.append("BILATERAL_FLAG_UNEXPECTED")
    records = []
    for candidate_id in ranking.get("legalCandidateIds") or []:
        records.append({
            **_not_ready("b04-c022-l4b-dev-0.2", case_id, case.get("purpose"), reasons),
            "ownerId": case.get("subjectId"),
            "candidateId": candidate_id,
            "safeCanonicalDecisions": bundle["safeCanonicalDecisions"],
            "designedSyntheticOracle": "NOT_USED",
        })
    return records


def resolve_discovery_record(record: dict, catalog: ResearchCatalog) -> dict:
    """A discovery record names a dataset version. The resolver still has to find both snapshots."""
    dataset = record.get("dataset")
    if dataset == "b04-c02.1":
        pair_id = None
        from relationship_b04.discovery import discovery_pair_id

        pair_id = discovery_pair_id(record.get("ownerId"), record.get("candidateId"), record.get("purpose"))
        resolved = resolve_c021_pair(pair_id, catalog)
        resolved["discoverySnapshotRefWasDatasetVersion"] = record.get("authorizedSnapshotRefs") == ["b04-c02.1"]
        return resolved
    if dataset == "b04-c022-l4b-dev-0.2":
        return _not_ready(
            dataset,
            record.get("caseId"),
            record.get("purpose"),
            ["NO_AUTHORIZED_RESEARCH_SNAPSHOT", "ONE_DIRECTION_SYNTHETIC_NOT_BILATERAL_AUTHORIZATION"],
        )
    return _not_ready(str(dataset), None, record.get("purpose"), ["DATASET_NOT_SUPPORTED"])


def model_input(context: dict) -> dict:
    """Drop researcher selection notes. The remaining context is what a later model may see."""
    hidden = {"coverageSlot", "selectionRule", *FORBIDDEN_CONTEXT_KEYS}
    return {key: value for key, value in context.items() if key not in hidden}
