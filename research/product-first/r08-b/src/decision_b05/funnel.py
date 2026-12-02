"""L0–L5 synthetic matching funnel for B05-02."""

from __future__ import annotations

import random
from collections import defaultdict

from decision_b05.constants import POLICY_WEIGHTS
from decision_b05.population import pair_utility_from_features, synthetic_pair_features
from decision_b05.versioning import digest


FUNNEL_CONFIGS = {
    "Funnel-Base": {"L2": 100, "L3": 30, "L4": 10},
    "Funnel-Compact": {"L2": 60, "L3": 20, "L4": 5},
    "Funnel-Wide": {"L2": 150, "L3": 50, "L4": 20},
}


def _stable_salt(left: str, right: str) -> float:
    # Deterministic, cheap, process-seed independent.
    value = 2166136261
    for ch in f"{left}:{right}":
        value ^= ord(ch)
        value = (value * 16777619) & 0xFFFFFFFF
    return (value & 0xFFFF) / 65535.0


def _score_l2(owner: dict, cand: dict) -> float:
    score = 0.0
    if owner["city"] == cand["city"]:
        score += 3
    if owner["interest"] == cand["interest"]:
        score += 5
    if owner["ageBand"] == cand["ageBand"]:
        score += 2
    return score + _stable_salt(owner["userId"], cand["userId"])


def run_funnel(population: dict, config_id: str, *, mode: str = "UNION", seed: int | None = None) -> dict:
    """Build sparse candidate graph. No LLM. L4 uses synthetic features."""
    cfg = FUNNEL_CONFIGS[config_id]
    users = population["users"]
    by_id = {u["userId"]: u for u in users}
    active = [u for u in users]  # L0
    eligible = [u for u in active if u["eligible"]]  # L1
    rng = random.Random((seed or population["seed"]) ^ int(digest(config_id)[:8], 16))

    # Index for structured recall
    buckets = defaultdict(list)
    for u in eligible:
        buckets[(u["purpose"], u["city"])].append(u)
        buckets[(u["purpose"], u["interest"])].append(u)

    directional = []  # A→B candidates after L3
    stage_metrics = {
        "L0_users": len(active),
        "L1_eligibleUsers": len(eligible),
        "L2_directionalCandidates": 0,
        "L3_directionalCandidates": 0,
        "L4_pairPurposeTasks": 0,
        "rejectedEligibility": len(active) - len(eligible),
        "noCandidateUsers": 0,
    }

    l2_by_owner = {}
    # Cap neighbors scanned/scored per owner. Critical for N=10000 city-sized buckets.
    max_score_pool = max(cfg["L2"] * 4, 200)
    for owner in eligible:
        seen = set()
        raw = []
        for key in ((owner["purpose"], owner["city"]), (owner["purpose"], owner["interest"])):
            bucket = buckets.get(key, [])
            if not bucket:
                continue
            # Deterministic stride sample — do not scan/sort entire large buckets.
            if len(bucket) > max_score_pool:
                step = max(1, len(bucket) // max_score_pool)
                start = int(_stable_salt(owner["userId"], str(key)) * step) % step
                sampled = bucket[start::step][:max_score_pool]
            else:
                sampled = bucket
            for cand in sampled:
                if cand["userId"] == owner["userId"] or cand["userId"] in seen:
                    continue
                if cand["purpose"] != owner["purpose"]:
                    continue
                seen.add(cand["userId"])
                raw.append(cand)
                if len(raw) >= max_score_pool:
                    break
            if len(raw) >= max_score_pool:
                break
        pool = [(_score_l2(owner, cand), cand["userId"]) for cand in raw]
        pool.sort(key=lambda row: (-row[0], row[1]))
        top = pool[: cfg["L2"]]
        l2_by_owner[owner["userId"]] = [uid for _, uid in top]
    stage_metrics["L2_directionalCandidates"] = sum(len(v) for v in l2_by_owner.values())
    stage_metrics["L2_scorePoolCap"] = max_score_pool

    # L3: keep top by same structured score (only L2-visible features)
    l3_by_owner = {}
    for owner_id, cands in l2_by_owner.items():
        owner = by_id[owner_id]
        ranked = sorted(cands, key=lambda cid: (-_score_l2(owner, by_id[cid]), cid))[: cfg["L3"]]
        l3_by_owner[owner_id] = ranked
        for cid in ranked:
            directional.append({"ownerId": owner_id, "candidateId": cid, "purpose": owner["purpose"], "direction": "A_TO_B"})
    stage_metrics["L3_directionalCandidates"] = len(directional)
    stage_metrics["noCandidateUsers"] = sum(1 for u in eligible if not l3_by_owner.get(u["userId"]))

    # Build undirected pair-purpose set
    pair_map = {}
    for row in directional:
        a, b = row["ownerId"], row["candidateId"]
        key = tuple(sorted((a, b))) + (row["purpose"],)
        pair_map.setdefault(key, {"dirs": set(), "purpose": row["purpose"]})
        pair_map[key]["dirs"].add((a, b))

    if mode == "MUTUAL":
        pair_map = {k: v for k, v in pair_map.items() if len(v["dirs"]) == 2}

    # Optional backfill opposite direction within L4 budget for UNION
    # L4: keep top pairs per user by L3 score, then compute synthetic utilities
    per_user_pairs = defaultdict(list)
    for key, meta in pair_map.items():
        a, b, purpose = key
        score = (_score_l2(by_id[a], by_id[b]) + _score_l2(by_id[b], by_id[a])) / 2
        per_user_pairs[a].append((score, key))
        per_user_pairs[b].append((score, key))

    selected_keys = set()
    for user_id, rows in per_user_pairs.items():
        rows.sort(key=lambda row: (-row[0], row[1]))
        for _, key in rows[: cfg["L4"]]:
            selected_keys.add(key)

    edges = []
    unknown_edges = 0
    below = 0
    for key in sorted(selected_keys):
        a, b, purpose = key
        owner, cand = by_id[a], by_id[b]
        local_rng = random.Random((population["seed"] * 1000003 + int(_stable_salt(a, b + purpose) * 10_000_000)) & 0xFFFFFFFF)
        feat_a, feat_b = synthetic_pair_features(owner, cand, local_rng)
        # Multi-scope conflict injection rare → isolate
        multi_scope = False
        if local_rng.random() < 0.01:
            multi_scope = True
        wa = POLICY_WEIGHTS[owner["policyId"]]
        wb = POLICY_WEIGHTS[cand["policyId"]]
        u, v, pair_u = pair_utility_from_features(feat_a, feat_b, wa, wb)
        utility_unknown = u is None or v is None or pair_u is None or multi_scope
        below_threshold = (not utility_unknown) and (u < 40 or v < 40 or pair_u < 60)
        if utility_unknown:
            unknown_edges += 1
        if below_threshold:
            below += 1
        # Lightweight content binding for scale; still explicit and recomputable from seed+pair.
        evidence_bind = f"evc:{population['seed']}:{a}:{b}:{purpose}:{u}:{v}:{pair_u}:{multi_scope}"
        receipt = {
            "receiptId": f"rcpt2__{a}__{b}__{purpose}",
            "ownerId": a,
            "candidateId": b,
            "purpose": purpose,
            "snapshotRevisionOwner": owner["snapshotRevision"],
            "snapshotRevisionCandidate": cand["snapshotRevision"],
            "evidenceDigest": evidence_bind,
            "evidenceContentDigest": evidence_bind,
            "validFrom": "2026-12-01T00:00:00Z",
            "validTo": "2026-12-31T23:59:59Z",
            "hardBoundaryConflict": False,
            "authorizationRevoked": False,
            "purposeCompatible": True,
            "receiptBinding": f"{a}__{b}__{purpose}::{owner['snapshotRevision']}::{cand['snapshotRevision']}",
            "researchSource": "B05-02-SYNTHETIC",
            "synthetic": True,
        }
        pair_id = f"{a}__{b}__{purpose}"
        edge = {
            "edgeId": f"edge2__{pair_id}__HARMONIC",
            "pairId": pair_id,
            "ownerId": a,
            "candidateId": b,
            "purpose": purpose,
            "utilityA": u,
            "utilityB": v,
            "pairUtility": pair_u,
            "aggregationArm": "HARMONIC",
            "policyVersionA": f"{owner['policyId']}-illustrative-0.1",
            "policyVersionB": f"{cand['policyId']}-illustrative-0.1",
            "featureSnapshotIdA": f"fs2__{pair_id}__A",
            "featureSnapshotIdB": f"fs2__{pair_id}__B",
            "eligibilityReceiptRefs": [receipt["receiptId"]],
            "receipt": receipt,
            "decisionCandidateStatus": "RESEARCH_ELIGIBLE"
            if (not utility_unknown and not below_threshold)
            else ("NEEDS_CLARIFICATION" if utility_unknown else "BELOW_UTILITY_THRESHOLD"),
            "utilityUnknown": utility_unknown,
            "belowThreshold": below_threshold,
            "hardBoundary": False,
            "withdrawn": False,
            "expired": False,
            "multiScopeConflict": multi_scope,
            "l4Marker": "L4_SYNTHETIC_REASONING_REPLAY",
            "featureCorrelationNote": "L4 features correlated with L2/L3 structured scores; optimistic bias possible",
            "synthetic": True,
            "usableAsTrainingData": False,
            "publishesMatch": False,
            "finalRecommendation": False,
            "waitCyclesOwner": owner["waitCycles"],
            "waitCyclesCandidate": cand["waitCycles"],
        }
        edges.append(edge)

    stage_metrics["L4_pairPurposeTasks"] = len(selected_keys)
    stage_metrics["uniquePairPurpose"] = len(pair_map)
    stage_metrics["selectedPairPurpose"] = len(selected_keys)
    stage_metrics["unknownOrConflictEdges"] = unknown_edges
    stage_metrics["belowThresholdEdges"] = below
    stage_metrics["legalEdges"] = sum(1 for e in edges if e["decisionCandidateStatus"] == "RESEARCH_ELIGIBLE")
    stage_metrics["duplicateDirectionalRelations"] = sum(1 for meta in pair_map.values() if len(meta["dirs"]) == 2)
    stage_metrics["configL2"] = cfg["L2"]
    stage_metrics["configL3"] = cfg["L3"]
    stage_metrics["configL4"] = cfg["L4"]

    legal_edges = [e for e in edges if e["decisionCandidateStatus"] == "RESEARCH_ELIGIBLE"]
    return {
        "configId": config_id,
        "mode": mode,
        "stageMetrics": stage_metrics,
        "edges": edges,
        "legalEdges": legal_edges,
        "directionalL3": directional,
        "funnelConfig": cfg,
        "synthetic": True,
        "publishesMatch": False,
        "finalRecommendation": False,
    }
