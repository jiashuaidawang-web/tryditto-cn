"""Directional utility engine. Deterministic research formulas only."""

from __future__ import annotations

from decision_b05.constants import (
    DIMENSIONS,
    FORMULA_STATUS,
    UTILITY_UNIT,
    VALUE_MAX,
    VALUE_MIN,
)
from decision_b05.policies import normalize_weights


def compute_directional_utility(
    features: list[dict],
    policy: dict,
    *,
    critical_unknown_dimensions: set[str] | None = None,
) -> dict:
    """Compute U for one direction under one personal policy.

    UNKNOWN is never treated as 0 or as NOT_APPLICABLE.
    NOT_APPLICABLE is excluded only after status confirms inapplicability.
    """
    weights = normalize_weights(policy["weights"])
    by_dim = {item["dimension"]: item for item in features}
    reason_codes = []
    applicable = []
    known = []
    unknown = []
    blocked = False
    conflict_scopes = []

    for dimension in DIMENSIONS:
        feature = by_dim.get(dimension)
        if feature is None:
            reason_codes.append(f"MISSING_FEATURE:{dimension}")
            unknown.append(dimension)
            continue
        status = feature["status"]
        weight = weights[dimension]
        if status == "BLOCKED":
            blocked = True
            reason_codes.append(f"FEATURE_BLOCKED:{dimension}")
            continue
        if status == "CONFLICT":
            conflict_scopes.append({"dimension": dimension, "scope": feature.get("scope")})
            reason_codes.append(f"LOCAL_CONFLICT:{dimension}")
            # Local conflict keeps the dimension applicable but unknown numerically.
            applicable.append(dimension)
            unknown.append(dimension)
            continue
        if status == "NOT_APPLICABLE":
            continue
        applicable.append(dimension)
        if status == "KNOWN" and feature.get("valueKnown") and feature.get("value") is not None:
            known.append(dimension)
        elif status == "UNKNOWN":
            unknown.append(dimension)
        else:
            unknown.append(dimension)
            reason_codes.append(f"UNHANDLED_STATUS:{dimension}:{status}")

    applicable_weight = sum(weights[dim] for dim in applicable)
    known_weight = sum(weights[dim] for dim in known)
    unknown_weight = sum(weights[dim] for dim in unknown)
    coverage = (known_weight / applicable_weight) if applicable_weight > 0 else 0.0

    known_utility = None
    if known and known_weight > 0:
        known_utility = sum(weights[dim] * float(by_dim[dim]["value"]) for dim in known) / known_weight

    if blocked:
        return _result(
            status="BLOCKED",
            final_utility=None,
            known_utility=known_utility,
            coverage=coverage,
            applicable_weight=applicable_weight,
            known_weight=known_weight,
            unknown_weight=unknown_weight,
            lower=None,
            upper=None,
            critical_unknowns=sorted(unknown),
            clarification=["Resolve blocked features before utility"],
            reason_codes=reason_codes + ["BLOCKED"],
            conflict_scopes=conflict_scopes,
            policy=policy,
        )

    if applicable_weight <= 0:
        return _result(
            status="UNDEFINED",
            final_utility=None,
            known_utility=None,
            coverage=0.0,
            applicable_weight=0.0,
            known_weight=0.0,
            unknown_weight=0.0,
            lower=None,
            upper=None,
            critical_unknowns=[],
            clarification=[],
            reason_codes=reason_codes + ["NO_APPLICABLE_WEIGHT"],
            conflict_scopes=conflict_scopes,
            policy=policy,
        )

    # Theoretical bounds under research value range [0,100].
    lower = (
        sum(weights[dim] * float(by_dim[dim]["value"]) for dim in known) + sum(weights[dim] * VALUE_MIN for dim in unknown)
    ) / applicable_weight
    upper = (
        sum(weights[dim] * float(by_dim[dim]["value"]) for dim in known) + sum(weights[dim] * VALUE_MAX for dim in unknown)
    ) / applicable_weight

    critical_unknowns = sorted(set(unknown) & set(critical_unknown_dimensions or set()))
    # Prefer fixture-marked critical features.
    for dim in unknown:
        if by_dim.get(dim, {}).get("critical"):
            critical_unknowns.append(dim)
    critical_unknowns = sorted(set(critical_unknowns))

    if unknown:
        status = "NEEDS_CLARIFICATION" if critical_unknowns or coverage < 1.0 else "PARTIAL"
        # Partial/unknown: finalUtility stays null; knownUtility is diagnostic only.
        return _result(
            status=status if critical_unknowns else "PARTIAL_UNKNOWN",
            final_utility=None,
            known_utility=known_utility,
            coverage=coverage,
            applicable_weight=applicable_weight,
            known_weight=known_weight,
            unknown_weight=unknown_weight,
            lower=lower,
            upper=upper,
            critical_unknowns=critical_unknowns,
            clarification=[f"Clarify {dim}" for dim in (critical_unknowns or unknown)],
            reason_codes=reason_codes + (["CRITICAL_UNKNOWN"] if critical_unknowns else ["PARTIAL_UNKNOWN"]),
            conflict_scopes=conflict_scopes,
            policy=policy,
        )

    # Fully known applicable set.
    final_utility = sum(weights[dim] * float(by_dim[dim]["value"]) for dim in known) / known_weight
    return _result(
        status="KNOWN",
        final_utility=final_utility,
        known_utility=final_utility,
        coverage=1.0,
        applicable_weight=applicable_weight,
        known_weight=known_weight,
        unknown_weight=0.0,
        lower=final_utility,
        upper=final_utility,
        critical_unknowns=[],
        clarification=[],
        reason_codes=reason_codes,
        conflict_scopes=conflict_scopes,
        policy=policy,
    )


def _result(
    *,
    status,
    final_utility,
    known_utility,
    coverage,
    applicable_weight,
    known_weight,
    unknown_weight,
    lower,
    upper,
    critical_unknowns,
    clarification,
    reason_codes,
    conflict_scopes,
    policy,
) -> dict:
    return {
        "utilityStatus": status,
        "finalUtility": final_utility,
        "knownUtility": known_utility,
        "knownWeightCoverage": coverage,
        "applicableWeight": applicable_weight,
        "knownWeight": known_weight,
        "unknownWeight": unknown_weight,
        "utilityLowerBound": lower,
        "utilityUpperBound": upper,
        "criticalUnknowns": critical_unknowns,
        "clarificationRequirements": clarification,
        "localConflictScopes": conflict_scopes,
        "unit": UTILITY_UNIT,
        "formulaStatus": FORMULA_STATUS,
        "policyId": policy["policyId"],
        "policyVersion": policy["policyVersion"],
        "policyWeights": policy["weights"],
        "reasonCodes": reason_codes,
        "publishesMatch": False,
        "finalRecommendation": False,
    }
