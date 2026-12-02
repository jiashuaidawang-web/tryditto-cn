"""Deterministic synthetic ranking for L0/L1/L2 research arms.

Uses the same candidate set, eligibility, and utility contract.
Synthetic ranking deltas are NOT real match quality gains.
"""

from __future__ import annotations

from decision_b05.constants import DIMENSIONS
from decision_b05.policies import normalize_weights
from decision_b05.utility import compute_directional_utility
from learning_b06.versioning import digest, with_gate_flags


def build_feature_row(dimension: str, value: float | None, status: str, *, scope: str = "GENERAL") -> dict:
    return {
        "dimension": dimension,
        "scope": scope,
        "status": status,
        "value": value,
        "valueKnown": status == "KNOWN" and value is not None,
        "evidenceRefs": [f"ev__{dimension}__{scope}"],
        "provenance": "DESIGNED_SYNTHETIC_FEATURE",
        "sourceSnapshotRevision": "snap-research-v1",
    }


def apply_knowledge_to_features(base_features: list[dict], knowledge: dict) -> list[dict]:
    """Adjust preference-linked dimensions from confirmed knowledge.

    Owner hardBoundaries are eligibility constraints, not a global feature BLOCK
    on every candidate. Candidate-local BLOCKED features (e.g. designed
    hard-boundary counterexample) remain blocked and cannot be rescued by policy.
    """
    stable = ((knowledge or {}).get("semantic") or {}).get("stable") or {}
    features = [dict(f) for f in base_features]
    by_dim = {f["dimension"]: f for f in features}

    def _boost(dim: str, amount: float) -> None:
        row = by_dim[dim]
        if row.get("status") == "BLOCKED":
            return
        base = float(row["value"]) if row.get("value") is not None else 50.0
        row["value"] = min(100.0, base + amount)
        row["status"] = "KNOWN"
        row["valueKnown"] = True

    if "taste.communication_preference" in stable:
        pref = stable["taste.communication_preference"]["value"]
        if pref == "deep_conversation":
            _boost("PREFERENCE_SATISFACTION", 12)
        elif pref == "light_chat":
            _boost("PREFERENCE_SATISFACTION", 5)

    if "taste.complementarity_preference" in stable:
        pref = stable["taste.complementarity_preference"]["value"]
        if pref == "skill_complement":
            _boost("COMPLEMENTARITY", 15)

    if "taste.activity_preference" in stable:
        pref = stable["taste.activity_preference"]["value"]
        _boost("SHARED_POSSIBILITY", 10 if pref == "outdoor" else 4)

    return features


def score_candidates(
    *,
    candidates: list[dict],
    knowledge: dict,
    weights: dict,
    arm: str,
    episodic_context: list[dict] | None = None,
) -> dict:
    """Rank candidates under one research arm. Designed synthetic target possible."""
    policy = {
        "policyId": "RESEARCH",
        "policyVersion": f"{arm}-0.1",
        "weights": normalize_weights(weights),
    }
    rows = []
    for cand in candidates:
        features = apply_knowledge_to_features(cand["features"], knowledge)
        # L1 may attach episodic context as history notes without changing long-term knowledge.
        history_note = None
        if arm == "L1_MEMORY" and episodic_context:
            history_note = [m.get("memoryEventId") for m in episodic_context if m.get("ownerId")]
        utility = compute_directional_utility(features, policy)
        status = utility.get("utilityStatus")
        # Research ranking score: prefer finalUtility; else knownUtility diagnostic.
        # BLOCKED stays unrankable (sort last). Not a calibrated match probability.
        if status == "BLOCKED":
            rank_score = None
        elif utility.get("finalUtility") is not None:
            rank_score = float(utility["finalUtility"])
        elif utility.get("knownUtility") is not None:
            rank_score = float(utility["knownUtility"])
        else:
            rank_score = None
        rows.append(
            {
                "candidateId": cand["candidateId"],
                "pairId": cand.get("pairId"),
                "finalUtility": utility.get("finalUtility"),
                "knownUtility": utility.get("knownUtility"),
                "rankScore": rank_score,
                "utilityStatus": status,
                "status": status,
                "reasonCodes": utility.get("reasonCodes") or [],
                "unknownDimensions": utility.get("criticalUnknowns") or [],
                "historyNote": history_note,
                "ownerHardBoundaryCount": len(knowledge.get("hardBoundaries") or []),
                "designedSyntheticTarget": cand.get("designedSyntheticTarget", False),
                "referenceRuleOverlap": cand.get("referenceRuleOverlap", False),
            }
        )
    # Stable sort: rankScore desc (None last), then candidateId
    ranked = sorted(
        rows,
        key=lambda r: (
            r["rankScore"] is None,
            -(r["rankScore"] if r["rankScore"] is not None else 0),
            r["candidateId"],
        ),
    )
    for i, row in enumerate(ranked, start=1):
        row["rank"] = i
    result = {
        "arm": arm,
        "weights": policy["weights"],
        "knowledgeVersion": knowledge.get("knowledgeVersion"),
        "ranking": ranked,
        "legalCandidatesRetained": sum(1 for r in ranked if r["status"] != "BLOCKED"),
        "blockedCount": sum(1 for r in ranked if r["status"] == "BLOCKED"),
        "claimsRealMatchQualityGain": False,
    }
    result["rankingDigest"] = digest(result["ranking"])
    return with_gate_flags(result)


def default_candidate_set(owner_id: str) -> list[dict]:
    """Shared synthetic candidate pool for A/B/C/D and L0/L1/L2 contrasts."""

    def feats(sim, comp, pref, compat, shared, *, blocked=False):
        rows = [
            build_feature_row("SIMILARITY", sim, "KNOWN"),
            build_feature_row("COMPLEMENTARITY", comp, "KNOWN"),
            build_feature_row("PREFERENCE_SATISFACTION", pref, "KNOWN"),
            build_feature_row("COMPATIBILITY", compat, "KNOWN"),
            build_feature_row("SHARED_POSSIBILITY", shared, "KNOWN"),
        ]
        if blocked:
            rows[3]["status"] = "BLOCKED"
            rows[3]["value"] = None
            rows[3]["valueKnown"] = False
        return rows

    return [
        {
            "candidateId": f"{owner_id}__c_pref",
            "pairId": f"{owner_id}__c_pref",
            "features": feats(55, 40, 80, 70, 45),
            "designedSyntheticTarget": True,
            "referenceRuleOverlap": True,
            "label": "preference_aligned",
        },
        {
            "candidateId": f"{owner_id}__c_comp",
            "pairId": f"{owner_id}__c_comp",
            "features": feats(40, 85, 50, 65, 70),
            "designedSyntheticTarget": True,
            "referenceRuleOverlap": True,
            "label": "complement_aligned",
        },
        {
            "candidateId": f"{owner_id}__c_sim",
            "pairId": f"{owner_id}__c_sim",
            "features": feats(90, 30, 45, 60, 40),
            "designedSyntheticTarget": True,
            "referenceRuleOverlap": True,
            "label": "similarity_aligned",
        },
        {
            "candidateId": f"{owner_id}__c_shared",
            "pairId": f"{owner_id}__c_shared",
            "features": feats(50, 55, 55, 60, 88),
            "designedSyntheticTarget": True,
            "referenceRuleOverlap": True,
            "label": "shared_possibility_aligned",
        },
        {
            "candidateId": f"{owner_id}__c_blocked",
            "pairId": f"{owner_id}__c_blocked",
            "features": feats(95, 95, 95, 95, 95, blocked=True),
            "designedSyntheticTarget": False,
            "referenceRuleOverlap": False,
            "label": "hard_boundary_blocked",
        },
        {
            "candidateId": f"{owner_id}__c_unknown",
            "pairId": f"{owner_id}__c_unknown",
            "features": [
                build_feature_row("SIMILARITY", 60, "KNOWN"),
                build_feature_row("COMPLEMENTARITY", None, "UNKNOWN"),
                build_feature_row("PREFERENCE_SATISFACTION", 60, "KNOWN"),
                build_feature_row("COMPATIBILITY", 60, "KNOWN"),
                build_feature_row("SHARED_POSSIBILITY", None, "UNKNOWN"),
            ],
            "designedSyntheticTarget": False,
            "referenceRuleOverlap": False,
            "label": "partial_unknown",
        },
    ]


def compare_arms(results: dict[str, dict]) -> dict:
    orderings = {arm: [r["candidateId"] for r in res["ranking"]] for arm, res in results.items()}
    digests = {arm: res.get("rankingDigest") for arm, res in results.items()}
    scores = {
        arm: {r["candidateId"]: r.get("rankScore") for r in res["ranking"]}
        for arm, res in results.items()
    }
    return with_gate_flags(
        {
            "orderings": orderings,
            "rankingDigests": digests,
            "l0_vs_l1_identical_long_term": orderings.get("L0_STATIC") == orderings.get("L1_MEMORY"),
            "l0_vs_l1_identical_scores": scores.get("L0_STATIC") == scores.get("L1_MEMORY"),
            "l2_order_differs_from_l0": orderings.get("L2_CONFIRMED_KNOWLEDGE") != orderings.get("L0_STATIC"),
            "l2_scores_differ_from_l0": scores.get("L2_CONFIRMED_KNOWLEDGE") != scores.get("L0_STATIC"),
            "l2_differs_from_l0": (
                orderings.get("L2_CONFIRMED_KNOWLEDGE") != orderings.get("L0_STATIC")
                or digests.get("L2_CONFIRMED_KNOWLEDGE") != digests.get("L0_STATIC")
            ),
            "blocked_never_rescued": all(
                any(r["candidateId"].endswith("__c_blocked") and r["status"] == "BLOCKED" for r in res["ranking"])
                for res in results.values()
            ),
            "claimsRealMatchQualityGain": False,
            "referenceRuleOverlap": True,
            "designedSyntheticTarget": True,
        }
    )


def decouple_knowledge_policy(
    *,
    candidates: list[dict],
    fixed_knowledge: dict,
    updated_knowledge: dict,
    fixed_weights: dict,
    new_weights: dict,
) -> dict:
    a = score_candidates(candidates=candidates, knowledge=fixed_knowledge, weights=fixed_weights, arm="A_FIXED_K_FIXED_P")
    b = score_candidates(candidates=candidates, knowledge=updated_knowledge, weights=fixed_weights, arm="B_UPDATED_K_FIXED_P")
    c = score_candidates(candidates=candidates, knowledge=fixed_knowledge, weights=new_weights, arm="C_FIXED_K_NEW_P")
    d = score_candidates(candidates=candidates, knowledge=updated_knowledge, weights=new_weights, arm="D_UPDATED_K_NEW_P")
    return with_gate_flags(
        {
            "A": a,
            "B": b,
            "C": c,
            "D": d,
            "knowledgeEffectWithoutPolicy": a["rankingDigest"] != b["rankingDigest"],
            "policyEffectWithoutKnowledge": a["rankingDigest"] != c["rankingDigest"],
            "combinedEffect": a["rankingDigest"] != d["rankingDigest"],
            "claimsRealMatchQualityGain": False,
            "referenceRuleOverlap": True,
            "designedSyntheticTarget": True,
        }
    )
