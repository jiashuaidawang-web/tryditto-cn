"""Deterministic synthetic populations for B05-02 scale studies."""

from __future__ import annotations

import hashlib
import math
import random
from dataclasses import dataclass

from decision_b05.constants import DIMENSIONS, POLICY_IDS
from decision_b05.versioning import digest


GENERATOR_VERSION = "b05-02-population-0.1"


@dataclass(frozen=True)
class ScaleSeed:
    n: int
    seed: int


SCALE_SEEDS = {
    100: ScaleSeed(100, 20261202),
    1000: ScaleSeed(1000, 20261202),
    10000: ScaleSeed(10000, 20261202),
}
STABILITY_SEED_EXTRA = {100: 20261203}  # pre-declared optional stability seed for N=100 only


def _rng(seed: int) -> random.Random:
    return random.Random(seed)


def generate_population(n: int, seed: int) -> dict:
    rng = _rng(seed)
    users = []
    for i in range(n):
        user_id = f"p{n:05d}_{i:05d}"
        purpose = "ROMANTIC_MATCH" if rng.random() < 0.85 else "FRIENDSHIP_MATCH"
        policy = POLICY_IDS[i % len(POLICY_IDS)]
        eligible = rng.random() > 0.08
        withdrawn = (not eligible) and rng.random() < 0.25
        hard_boundary = (not eligible) and not withdrawn and rng.random() < 0.4
        wait = float(rng.randint(0, 6))
        capacity = 1
        # Structured affinity tags for L2 recall.
        city = rng.choice(["C1", "C2", "C3", "C4"])
        age_band = rng.choice(["20s", "30s", "40s"])
        interest = rng.choice(["music", "outdoors", "food", "art", "tech", "sports"])
        users.append(
            {
                "userId": user_id,
                "purpose": purpose,
                "policyId": policy,
                "eligible": eligible and not withdrawn and not hard_boundary,
                "withdrawn": withdrawn,
                "hardBoundary": hard_boundary,
                "noConsent": withdrawn,
                "alreadyInvited": False,
                "waitCycles": wait,
                "capacity": capacity,
                "city": city,
                "ageBand": age_band,
                "interest": interest,
                "snapshotRevision": f"snap-{user_id}-v1",
                "snapshotAsOf": "2026-12-01T00:00:00Z",
                "synthetic": True,
            }
        )
    feature_dist = {"generator": "deterministic-uniform-ish", "note": "NOT a market distribution"}
    manifest = {
        "generatorVersion": GENERATOR_VERSION,
        "n": n,
        "seed": seed,
        "users": users,
        "featureDistribution": feature_dist,
        "policyDistribution": {p: sum(1 for u in users if u["policyId"] == p) for p in POLICY_IDS},
        "purposeDistribution": {
            "ROMANTIC_MATCH": sum(1 for u in users if u["purpose"] == "ROMANTIC_MATCH"),
            "FRIENDSHIP_MATCH": sum(1 for u in users if u["purpose"] == "FRIENDSHIP_MATCH"),
        },
        "eligibilityDistribution": {
            "eligible": sum(1 for u in users if u["eligible"]),
            "withdrawn": sum(1 for u in users if u["withdrawn"]),
            "hardBoundary": sum(1 for u in users if u["hardBoundary"]),
        },
        "unknownDistribution": {"plannedPartialUnknownRate": 0.05},
        "capacityDistribution": {"1": n},
        "waitTimeDistribution": {
            "mean": sum(u["waitCycles"] for u in users) / n,
            "max": max(u["waitCycles"] for u in users),
        },
        "synthetic": True,
        "usableAsTrainingData": False,
        "publishesMatch": False,
        "finalRecommendation": False,
    }
    manifest["populationDigest"] = digest({k: manifest[k] for k in manifest if k not in {"users", "populationDigest"}} | {"userIds": [u["userId"] for u in users]})
    return manifest


def synthetic_pair_features(owner: dict, candidate: dict, rng: random.Random) -> tuple[dict, dict]:
    """Cheap deterministic feature vectors labeled L4_SYNTHETIC_REASONING_REPLAY."""
    base = 35.0
    # Correlated with early ranking signals (city/interest) → document optimistic bias risk.
    if owner["city"] == candidate["city"]:
        base += 15
    if owner["interest"] == candidate["interest"]:
        base += 18
    if owner["ageBand"] == candidate["ageBand"]:
        base += 8
    noise_a = rng.uniform(-8, 8)
    noise_b = rng.uniform(-8, 8)
    def pack(center: float) -> dict:
        values = {}
        for dim in DIMENSIONS:
            if rng.random() < 0.03:
                values[dim] = {"status": "UNKNOWN", "value": None, "critical": dim in {"COMPATIBILITY", "PREFERENCE_SATISFACTION"}}
            else:
                val = max(0.0, min(100.0, center + rng.uniform(-10, 10)))
                values[dim] = {"status": "KNOWN", "value": val, "scope": "PAIR_GENERAL", "provenance": "DESIGNED_SYNTHETIC_FEATURE"}
        return values
    return pack(base + noise_a), pack(base + noise_b)


def pair_utility_from_features(feat_a: dict, feat_b: dict, policy_a_weights: dict, policy_b_weights: dict) -> tuple[float | None, float | None, float | None]:
    def dir_util(feat: dict, weights: dict) -> float | None:
        known = []
        for dim, weight in weights.items():
            item = feat[dim]
            if item["status"] == "NOT_APPLICABLE":
                continue
            if item["status"] != "KNOWN" or item["value"] is None:
                return None
            known.append((weight, float(item["value"])))
        if not known:
            return None
        return sum(w * v for w, v in known) / sum(w for w, _ in known)

    u = dir_util(feat_a, policy_a_weights)
    v = dir_util(feat_b, policy_b_weights)
    if u is None or v is None:
        return u, v, None
    if u == 0 or v == 0:
        return u, v, 0.0
    return u, v, 2 * u * v / (u + v)
