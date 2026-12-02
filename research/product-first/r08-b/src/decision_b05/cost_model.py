"""Hypothetical future L4 LLM task-volume model. Actual external calls this round: 0."""

from __future__ import annotations


# Historical Hy4 Flash E1 reference (development), not production pricing.
HY4_E1_REF = {
    "source": "b04-e1-e2-domestic hy4-flash E1 cohort contrast",
    "note": "Do not treat E3/E4 tokens as E1 cost. Config/scenario differ from production assumptions.",
    "approxInputTokensPerCall": 2200,
    "approxOutputTokensPerCall": 1800,
}


def estimate_l4_tasks(*, gross_directional: int, unique_pair_purpose: int, dedup_ratio: float, cache_hit_rate: float) -> dict:
    deduplicated = int(round(unique_pair_purpose * (1.0 - 0.0)))  # unique already undirected tasks
    # Assume each unique pair-purpose is one bidirectional E1-like task after dedupe of A→B/B→A.
    after_dedup = max(0, int(round(deduplicated * (1.0 - dedup_ratio * 0))))  # unique_pair_purpose is already pair-level
    estimated_requests = int(round(unique_pair_purpose * (1.0 - cache_hit_rate)))
    return {
        "grossDirectionalCandidates": gross_directional,
        "uniquePairPurposeTasks": unique_pair_purpose,
        "deduplicatedTasks": unique_pair_purpose,
        "assumedCacheHits": int(round(unique_pair_purpose * cache_hit_rate)),
        "estimatedLLMRequests": estimated_requests,
        "tokenAssumptions": HY4_E1_REF,
        "estimatedCost": "UNAVAILABLE",
        "actualExternalModelCallsThisRound": 0,
        "publishesMatch": False,
        "finalRecommendation": False,
    }


def cache_sweep(unique_pair_purpose: int, gross_directional: int) -> list[dict]:
    rows = []
    for rate in (0.0, 0.25, 0.50, 0.75):
        row = estimate_l4_tasks(
            gross_directional=gross_directional,
            unique_pair_purpose=unique_pair_purpose,
            dedup_ratio=0.0,
            cache_hit_rate=rate,
        )
        row["cacheHitRate"] = rate
        rows.append(row)
    return rows
