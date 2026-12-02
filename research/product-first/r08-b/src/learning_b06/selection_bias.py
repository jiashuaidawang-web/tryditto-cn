"""Selection/exposure bias analysis. No fabricated propensities."""

from __future__ import annotations

from learning_b06.versioning import with_gate_flags


def analyze_selection_bias(decisions: list[dict], exposures: list[dict], samples: list[dict]) -> dict:
    selected = [d for d in decisions if d.get("selected")]
    not_selected = [d for d in decisions if not d.get("selected")]
    exposed_ids = {e["matchingDecisionId"] for e in exposures}

    selected_not_exposed = sum(1 for d in selected if d["matchingDecisionId"] not in exposed_ids)
    # unselected must not be treated as negative labels for acceptance
    unselected_as_neg = sum(
        1
        for s in samples
        if s.get("labelStatus") == "NEGATIVE"
        and any(
            d["matchingDecisionId"] == s["matchingDecisionId"] and not d["selected"] for d in decisions
        )
    )

    with_propensity = [d for d in decisions if d.get("selectionProbability") is not None]
    without = [d for d in decisions if d.get("selectionProbability") is None]
    randomized = [d for d in decisions if d.get("randomizedDesign")]

    # IPS/SNIPS only when propensity known from synthetic randomization
    ips_applicable = len(randomized) > 0 and all(
        d.get("selectionProbability") not in (None, 0) for d in randomized
    )
    off_policy = "OFF_POLICY_EFFECT_UNRESOLVED"
    ips_demo = None
    if ips_applicable:
        # tiny synthetic demo on randomized subset only
        weights = []
        for d in randomized:
            p = float(d["selectionProbability"])
            y = 1.0 if d.get("acceptA") == "ACCEPT" else 0.0
            weights.append(y / p)
        ips_demo = {
            "n": len(weights),
            "ipsMean": sum(weights) / len(weights) if weights else None,
            "claimsCausalProductEffect": False,
        }
        off_policy = "SYNTHETIC_RANDOMIZED_SUBSET_ONLY"

    return with_gate_flags(
        {
            "observedOnlyEvaluation": True,
            "nSelected": len(selected),
            "nNotSelected": len(not_selected),
            "nExposures": len(exposures),
            "selectedNotExposed": selected_not_exposed,
            "selectedTrueDoesNotImplyExposed": True,
            "unselectedTreatedAsNegativeCount": unselected_as_neg,
            "unselectedAsNegativeForbidden": unselected_as_neg == 0,
            "propensityAvailableCount": len(with_propensity),
            "propensityMissingCount": len(without),
            "randomizedDesignCount": len(randomized),
            "fabricatedPropensity": False,
            "deterministicHistoryNotDisguisedAsRandom": all(not d.get("randomizedDesign") for d in decisions if d.get("selectionProbability") is None),
            "ipsApplicable": ips_applicable,
            "ipsDemo": ips_demo,
            "offPolicyEffect": off_policy,
            "claimsRealPolicyCausalEffect": False,
        }
    )


def evaluate_contract_metrics(preconstructed_scores: list[dict]) -> dict:
    """Validate evaluator math on preconstructed scores — not real model metrics."""
    # Binary classification metrics on toy scores
    import math

    y_true = [r["y"] for r in preconstructed_scores]
    y_score = [r["score"] for r in preconstructed_scores]
    if not y_true:
        return with_gate_flags({"ok": False, "reason": "EMPTY"})

    # ROC-AUC Mann-Whitney
    pos = [s for t, s in zip(y_true, y_score) if t == 1]
    neg = [s for t, s in zip(y_true, y_score) if t == 0]
    if not pos or not neg:
        auc = None
    else:
        correct = sum(1 for p in pos for n in neg if p > n) + 0.5 * sum(1 for p in pos for n in neg if p == n)
        auc = correct / (len(pos) * len(neg))

    # Brier
    brier = sum((s - t) ** 2 for t, s in zip(y_true, y_score)) / len(y_true)

    # Log loss clipped
    eps = 1e-7
    logloss = 0.0
    for t, s in zip(y_true, y_score):
        s = min(max(s, eps), 1 - eps)
        logloss += -(t * math.log(s) + (1 - t) * math.log(1 - s))
    logloss /= len(y_true)

    # Ranking NDCG@k toy
    ranked = sorted(preconstructed_scores, key=lambda r: -r["score"])
    k = min(5, len(ranked))
    dcg = sum((r["y"] / math.log2(i + 2)) for i, r in enumerate(ranked[:k]))
    ideal = sorted(preconstructed_scores, key=lambda r: -r["y"])
    idcg = sum((r["y"] / math.log2(i + 2)) for i, r in enumerate(ideal[:k])) or 1.0
    ndcg = dcg / idcg

    return with_gate_flags(
        {
            "preconstructedOnly": True,
            "n": len(preconstructed_scores),
            "rocAuc": auc,
            "brierScore": brier,
            "logLoss": logloss,
            "ndcgAt5": ndcg,
            "claimsRealModelPerformance": False,
            "formalModelTraining": 0,
        }
    )
