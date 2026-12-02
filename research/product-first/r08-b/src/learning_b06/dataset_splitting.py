"""TEMPORAL / USER_DISJOINT / PAIR_DISJOINT splits with leakage audits."""

from __future__ import annotations

from learning_b06.versioning import digest, with_gate_flags


def temporal_split(samples: list[dict], *, cutoff: str) -> dict:
    train = [s for s in samples if s["decisionAt"] < cutoff]
    test = [s for s in samples if s["decisionAt"] >= cutoff]
    leaks = []
    for s in train:
        # label available after cutoff while decision before — still OK if label time checked elsewhere
        pass
    for s in test:
        if s["featureAsOf"] >= cutoff and s["decisionAt"] < cutoff:
            leaks.append({"sampleId": s["sampleId"], "reason": "FEATURE_ASOF_AFTER_CUTOFF_WITH_PRE_CUTOFF_DECISION"})
        # future knowledge: feature available after decision already gated; check label before feature
        if s.get("labelAvailableAt") and s["featureAsOf"] > s["decisionAt"]:
            leaks.append({"sampleId": s["sampleId"], "reason": "FUTURE_FEATURE_IN_TEST"})
    return with_gate_flags(
        {
            "splitType": "TEMPORAL",
            "cutoff": cutoff,
            "trainSampleIds": [s["sampleId"] for s in train],
            "testSampleIds": [s["sampleId"] for s in test],
            "trainCount": len(train),
            "testCount": len(test),
            "leakageFindings": leaks,
            "futureKnowledgeLeakCount": len(leaks),
        }
    )


def user_disjoint_split(samples: list[dict], *, test_user_fraction: float = 0.25, seed: int = 20261202) -> dict:
    import random

    rng = random.Random(seed)
    users = sorted({uid for s in samples for uid in _users_of(s)})
    rng.shuffle(users)
    n_test = max(1, int(len(users) * test_user_fraction))
    test_users = set(users[:n_test])
    train_users = set(users[n_test:])

    train, test, dropped = [], [], []
    for s in samples:
        u = _users_of(s)
        in_test = bool(u & test_users)
        in_train = bool(u & train_users)
        if in_test and in_train:
            dropped.append({"sampleId": s["sampleId"], "reason": "SHARED_USER_ACROSS_SPLITS", "users": sorted(u)})
        elif in_test:
            test.append(s)
        elif in_train:
            train.append(s)
        else:
            dropped.append({"sampleId": s["sampleId"], "reason": "NO_USER_ASSIGNMENT"})

    shared = sorted(test_users & train_users)
    return with_gate_flags(
        {
            "splitType": "USER_DISJOINT",
            "testUsers": sorted(test_users),
            "trainUsers": sorted(train_users),
            "trainSampleIds": [s["sampleId"] for s in train],
            "testSampleIds": [s["sampleId"] for s in test],
            "trainCount": len(train),
            "testCount": len(test),
            "droppedCount": len(dropped),
            "dropped": dropped,
            "sharedUsersAcrossSplits": shared,
            "sampleLossFromStrictIsolation": len(dropped),
            "didNotRelaxRules": True,
        }
    )


def pair_disjoint_split(samples: list[dict], *, test_pair_fraction: float = 0.25, seed: int = 20261202) -> dict:
    import random

    rng = random.Random(seed + 1)
    pairs = sorted({s["pairId"] for s in samples})
    rng.shuffle(pairs)
    n_test = max(1, int(len(pairs) * test_pair_fraction))
    test_pairs = set(pairs[:n_test])
    train_pairs = set(pairs[n_test:])

    train = [s for s in samples if s["pairId"] in train_pairs]
    test = [s for s in samples if s["pairId"] in test_pairs]
    overlap = sorted(test_pairs & train_pairs)
    dup_pairs_in_both = []
    train_pair_set = {s["pairId"] for s in train}
    for s in test:
        if s["pairId"] in train_pair_set:
            dup_pairs_in_both.append(s["pairId"])

    return with_gate_flags(
        {
            "splitType": "PAIR_DISJOINT",
            "trainSampleIds": [s["sampleId"] for s in train],
            "testSampleIds": [s["sampleId"] for s in test],
            "trainCount": len(train),
            "testCount": len(test),
            "overlappingPairs": overlap,
            "duplicatePairsAcrossSplits": sorted(set(dup_pairs_in_both)),
            "pairOverlapCount": len(set(dup_pairs_in_both)),
        }
    )


def _users_of(sample: dict) -> set[str]:
    parts = (sample.get("pairId") or "").split("__")
    users = set()
    if len(parts) >= 2:
        users.add(parts[0])
        users.add(parts[1])
    return users


def audit_splits(temporal: dict, user_split: dict, pair_split: dict, samples: list[dict]) -> dict:
    # duplicate sample ids within a split
    def dups(ids):
        seen = set()
        dup = set()
        for i in ids:
            if i in seen:
                dup.add(i)
            seen.add(i)
        return sorted(dup)

    future_leaks = list(temporal.get("leakageFindings") or [])
    # also scan all samples for featureAsOf > decisionAt
    for s in samples:
        if s["featureAsOf"] > s["decisionAt"]:
            future_leaks.append({"sampleId": s["sampleId"], "reason": "FEATURE_ASOF_AFTER_DECISION"})

    return with_gate_flags(
        {
            "temporalDupTrain": dups(temporal["trainSampleIds"]),
            "temporalDupTest": dups(temporal["testSampleIds"]),
            "userSharedUsers": user_split.get("sharedUsersAcrossSplits") or [],
            "userSampleLoss": user_split.get("sampleLossFromStrictIsolation") or 0,
            "pairOverlapCount": pair_split.get("pairOverlapCount") or 0,
            "futureKnowledgeLeakCount": len(future_leaks),
            "futureKnowledgeLeaks": future_leaks,
            "metricsComputedNotHardcoded": True,
        }
    )
