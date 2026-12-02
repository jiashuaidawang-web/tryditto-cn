"""B05-03 Match Delivery input enrichment and objective semantics."""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone

from decision_b05.versioning import digest


OBJECTIVE_POLICY_G2_RAW = "G2_RAW_PAIR_UTILITY"
OBJECTIVE_POLICY_G3_FAIRNESS = "G3_OPTIMIZE_WEIGHT_WITH_BOUNDED_WAIT_BONUS"


def parse_pair_ids(pair_id: str) -> tuple[str, str, str]:
    parts = pair_id.split("__")
    if len(parts) < 3:
        raise ValueError(f"invalid pairId: {pair_id}")
    return parts[0], parts[1], parts[2]


def enrich_delivery_input(decision: dict, *, source_run: str, complete_receipt: dict | None = None) -> dict:
    """Build Match Delivery Input. selected=true alone is never sufficient."""
    owner_id, candidate_id, purpose = parse_pair_ids(decision["pairId"])
    raw = float(decision["rawPairUtility"])
    fairness = decision.get("fairnessBonus")
    optimize = decision.get("optimizeWeight")
    # B05-02 G2 selected on raw pairUtility; fairness weights are diagnostic unless G3 selected.
    algorithm = decision.get("algorithmVersion") or ""
    if "G3" in algorithm:
        actual_weight = float(optimize if optimize is not None else raw)
        objective_policy = OBJECTIVE_POLICY_G3_FAIRNESS
    else:
        actual_weight = raw
        objective_policy = OBJECTIVE_POLICY_G2_RAW

    receipt_refs = []
    if complete_receipt:
        receipt_refs = [complete_receipt["receiptId"]]
    elif decision.get("eligibilityReceipt"):
        receipt_refs = [decision["eligibilityReceipt"]]

    payload = {
        "matchingDecisionId": decision["matchingDecisionId"],
        "matchingRunId": decision["matchingRunId"],
        "candidateGraphDigest": decision.get("candidateGraphDigest"),
        "pairId": decision["pairId"],
        "ownerId": owner_id,
        "candidateId": candidate_id,
        "purpose": purpose,
        "decisionVersion": "b05-03-delivery-input-0.1",
        "snapshotRevisionOwner": decision.get("snapshotOwner"),
        "snapshotRevisionCandidate": decision.get("snapshotCandidate"),
        "featureSnapshotDigestOwner": decision.get("featureSnapshotDigestOwner")
        or f"fsd::{decision.get('snapshotOwner')}",
        "featureSnapshotDigestCandidate": decision.get("featureSnapshotDigestCandidate")
        or f"fsd::{decision.get('snapshotCandidate')}",
        "policyVersionA": decision.get("policyVersionA"),
        "policyVersionB": decision.get("policyVersionB"),
        "directionalUtilityA": decision.get("utilityA"),
        "directionalUtilityB": decision.get("utilityB"),
        "rawPairUtility": raw,
        "actualObjectiveWeight": actual_weight,
        "objectivePolicy": objective_policy,
        "diagnosticFairnessBonus": fairness,
        "diagnosticFairnessWeight": optimize,
        "fairnessUsedAsSelectionObjective": objective_policy == OBJECTIVE_POLICY_G3_FAIRNESS,
        "algorithmVersion": algorithm,
        "funnelConfigId": decision.get("funnelConfigId"),
        "eligibilityReceiptRefs": receipt_refs,
        "computedAt": decision.get("computedAt"),
        "decisionAsOf": decision.get("decisionAsOf"),
        "expiresAt": decision.get("expiresAt") or "2026-12-31T23:59:59Z",
        "decisionSourceDigest": digest(
            {
                "matchingDecisionId": decision["matchingDecisionId"],
                "pairId": decision["pairId"],
                "selected": decision.get("selected"),
                "rawPairUtility": raw,
                "algorithmVersion": algorithm,
            }
        ),
        "selected": bool(decision.get("selected")),
        "synthetic": True,
        "researchProvenance": {
            "sourceRun": source_run,
            "derivedCompleteReceipt": bool(complete_receipt),
            "historicalReceiptIdOnly": complete_receipt is None and bool(decision.get("eligibilityReceipt")),
            "note": "Historical B05-02 rows may lack verifiable receipt bodies; gate must fail-closed unless complete synthetic receipt attached.",
        },
        "modelHypothesis": None,
        "authorizedEvidenceRefs": (complete_receipt or {}).get("evidenceRefs", []),
        "publishesMatch": False,
        "finalRecommendation": False,
        "usableAsTrainingData": False,
    }
    if complete_receipt:
        payload["completeReceipt"] = deepcopy(complete_receipt)
    return payload


def build_complete_synthetic_receipt(
    *,
    owner_id: str,
    candidate_id: str,
    purpose: str,
    snapshot_owner: str,
    snapshot_candidate: str,
    valid_from: str = "2026-12-01T00:00:00Z",
    valid_to: str = "2026-12-31T23:59:59Z",
    revoked: bool = False,
    hard_boundary: bool = False,
    evidence_text: str = "shared_interest:hiking;preference:weekend_outdoors",
) -> dict:
    evidence_digest = digest({"evidence": evidence_text, "owner": owner_id, "candidate": candidate_id, "purpose": purpose})
    receipt_id = f"rcpt3__{owner_id}__{candidate_id}__{purpose}"
    return {
        "receiptId": receipt_id,
        "ownerId": owner_id,
        "candidateId": candidate_id,
        "purpose": purpose,
        "snapshotRevisionOwner": snapshot_owner,
        "snapshotRevisionCandidate": snapshot_candidate,
        "evidenceDigest": evidence_digest,
        "evidenceContentDigest": evidence_digest,
        "evidenceRefs": [{"ref": "synth-ev-1", "text": evidence_text, "authorized": True}],
        "evidenceText": evidence_text,
        "validFrom": valid_from,
        "validTo": valid_to,
        "hardBoundaryConflict": hard_boundary,
        "authorizationRevoked": revoked,
        "blockedOrSafetyHold": False,
        "purposeCompatible": True,
        "receiptBinding": f"{owner_id}__{candidate_id}__{purpose}::{snapshot_owner}::{snapshot_candidate}::{evidence_digest[:16]}",
        "researchSource": "B05-03-COMPLETE-SYNTHETIC-RECEIPT",
        "synthetic": True,
        "notHistoricalProductionAuth": True,
        "derivedFromHistoricalDecision": True,
    }


def utc_now_iso() -> str:
    return datetime(2026, 12, 2, 13, 0, 0, tzinfo=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
