"""Deterministic date opportunities, feasibility, and match explanations. No LLM."""

from __future__ import annotations

from decision_b05.versioning import digest


SCENARIO_TYPES = ("SHARED_ACTIVITY", "COMPLEMENTARY_EXPERIENCE", "LOW_PRESSURE_MEET", "CLARIFY_FIRST")


def build_match_explanation(delivery_input: dict, receipt: dict) -> dict:
    """Template explanation from authorized evidence only."""
    evidence = receipt.get("evidenceText") or ""
    authorized = [e for e in (receipt.get("evidenceRefs") or []) if e.get("authorized")]
    shared = []
    if "hiking" in evidence:
        shared.append({"component": "SHARED_INTEREST", "label": "outdoor_hiking", "status": "AUTHORIZED_EVIDENCE"})
    if "weekend" in evidence:
        shared.append({"component": "PREFERENCE_SATISFACTION", "label": "weekend_availability_signal", "status": "AUTHORIZED_EVIDENCE"})
    unknowns = []
    if "budget" not in evidence:
        unknowns.append("budget_band")
    if "exact_schedule" not in evidence:
        unknowns.append("exact_mutual_schedule")
    return {
        "matchingDecisionId": delivery_input["matchingDecisionId"],
        "pairId": delivery_input["pairId"],
        "confirmedSharedInterests": [s for s in shared if s["component"] == "SHARED_INTEREST"],
        "confirmedPreferenceFits": [s for s in shared if s["component"] == "PREFERENCE_SATISFACTION"],
        "complementaryExperiences": [],
        "sharedPossibilities": [{"label": "outdoor_meetup_candidate", "hypothetical": True}],
        "currentUnknowns": unknowns,
        "conditionsToConfirm": ["mutual_willingness_to_meet", "time_window"],
        "prohibited": [
            "no_private_decline_reasons",
            "no_unauthorized_counterpart_knowledge",
            "no_utility_as_personality_rank",
            "no_hypothesis_as_fact",
        ],
        "utilityScoreShownToUsers": False,
        "authorizedEvidenceRefs": [e["ref"] for e in authorized],
        "synthetic": True,
        "generatedBy": "DETERMINISTIC_TEMPLATE",
        "publishesMatch": False,
        "finalRecommendation": False,
    }


def build_date_opportunity(delivery_input: dict, receipt: dict, match_id: str) -> dict:
    evidence = receipt.get("evidenceText") or ""
    scenario = "SHARED_ACTIVITY" if "hiking" in evidence else "LOW_PRESSURE_MEET"
    activity = "daytime_outdoor_walk" if "hiking" in evidence else "coffee_conversation"
    source = digest({"scenario": scenario, "activity": activity, "pair": delivery_input["pairId"]})
    return {
        "opportunityId": f"opp3__{match_id}__{scenario}",
        "matchingDecisionId": delivery_input["matchingDecisionId"],
        "matchId": match_id,
        "purpose": delivery_input["purpose"],
        "scenarioType": scenario,
        "activityConcept": activity,
        "subjectEvidenceRefs": [e["ref"] for e in receipt.get("evidenceRefs", []) if e.get("authorized")],
        "counterpartEvidenceRefs": [e["ref"] for e in receipt.get("evidenceRefs", []) if e.get("authorized")],
        "supportedComponents": ["authorized_shared_interest"] if "hiking" in evidence else [],
        "hypotheticalComponents": ["unverified_mutual_enjoyment"],
        "requiredConditions": ["both_confirm_time", "both_confirm_place_band"],
        "knownConstraints": [],
        "missingKnowledge": ["exact_venue", "business_hours", "price", "transit_distance"],
        "unconfirmedWillingness": True,
        "feasibilityStatus": "NEEDS_CONFIRMATION",
        "sourceDigest": source,
        "hypothetical": True,
        "realConsent": False,
        "notFormalDateArrangement": True,
        "noFabricatedVenueFacts": True,
        "synthetic": True,
        "usableAsTrainingData": False,
        "publishesMatch": False,
        "finalRecommendation": False,
    }


def assess_feasibility(
    *,
    opportunity: dict,
    owner_willing: bool,
    candidate_willing: bool,
    time_overlap: bool,
    hard_boundary: bool = False,
    distance_ok: bool | None = None,
    budget_ok: bool | None = None,
    place_verifiable: bool = False,
) -> dict:
    if hard_boundary:
        status = "INFEASIBLE"
        reasons = ["HARD_BOUNDARY"]
    elif not owner_willing or not candidate_willing:
        status = "INFEASIBLE"
        reasons = ["WILLINGNESS_MISSING"]
    elif not time_overlap:
        status = "INFEASIBLE"
        reasons = ["NO_TIME_INTERSECTION"]
    elif distance_ok is None or budget_ok is None or not place_verifiable:
        status = "UNRESOLVED" if place_verifiable is False and distance_ok is None else "NEEDS_CONFIRMATION"
        reasons = ["MISSING_VERIFIABLE_PLACE_OR_CONSTRAINTS"]
    else:
        status = "FEASIBLE_CANDIDATE"
        reasons = []
    return {
        "opportunityId": opportunity["opportunityId"],
        "feasibilityStatus": status,
        "reasonCodes": reasons,
        "meansCandidateOnly": status == "FEASIBLE_CANDIDATE",
        "equalsMutualAcceptanceOfPlan": False,
        "dimensions": {
            "activityWillingness": {"owner": owner_willing, "candidate": candidate_willing},
            "timeOverlap": time_overlap,
            "distanceOk": distance_ok,
            "budgetOk": budget_ok,
            "placeVerifiable": place_verifiable,
            "hardBoundary": hard_boundary,
        },
        "synthetic": True,
        "publishesMatch": False,
        "finalRecommendation": False,
    }


def default_date_plan(opportunity: dict, *, plan_note: str = "weekend_afternoon_window") -> dict:
    return {
        "activityConcept": opportunity["activityConcept"],
        "scenarioType": opportunity["scenarioType"],
        "proposedWindow": plan_note,
        "placeBand": "mutually_convenient_outdoor_area",
        "venueExact": None,
        "priceExact": None,
        "hypothetical": True,
        "requiresMutualConfirm": True,
    }
