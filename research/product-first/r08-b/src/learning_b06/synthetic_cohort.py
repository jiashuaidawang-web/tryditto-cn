"""Frozen synthetic cohort for B06-02. DESIGNED_SYNTHETIC_DATA / REFERENCE_RULE_OVERLAP."""

from __future__ import annotations

import random
from datetime import datetime, timedelta, timezone

from learning_b06.b06_02_constants import DECISIONS_PER_PERIOD, N_PERIODS, N_USERS, SEED
from learning_b06.versioning import digest, with_gate_flags


def _ts(day_offset: int, hour: int = 12) -> str:
    base = datetime(2026, 9, 1, tzinfo=timezone.utc) + timedelta(days=day_offset, hours=hour)
    return base.strftime("%Y-%m-%dT%H:%M:%SZ")


def generate_cohort(seed: int = SEED) -> dict:
    rng = random.Random(seed)
    users = []
    for i in range(N_USERS):
        uid = f"g{i:04d}"
        users.append(
            {
                "userId": uid,
                "knowledgeVersion": 1,
                "policyId": rng.choice(["P1", "P2", "P3", "P4"]),
                "trainingConsentEligible": rng.random() > 0.08,  # ~8% no training consent
                "personaSeed": rng.randint(0, 10_000),
            }
        )

    periods = []
    decisions = []
    candidate_sets = []
    exposures = []
    raw_events = []

    for p in range(N_PERIODS):
        period_id = f"period_{p}"
        decision_day = 20 + p * 21
        periods.append({"periodId": period_id, "decisionDay": decision_day, "asOf": _ts(decision_day)})

        # knowledge drift for some users across periods
        for u in users:
            if rng.random() < 0.15:
                u["knowledgeVersion"] = int(u["knowledgeVersion"]) + 1

        for d in range(DECISIONS_PER_PERIOD):
            a, b = rng.sample(users, 2)
            pair_id = f"{a['userId']}__{b['userId']}__ROMANTIC_MATCH"
            run_id = f"run__{period_id}"
            md_id = f"md__{period_id}__{d:04d}__{a['userId']}__{b['userId']}"
            cs_id = f"cs__{period_id}__{d:04d}__{a['userId']}"
            decision_at = _ts(decision_day, hour=10 + (d % 8))

            # candidate set includes selected + decoys (unique per decision)
            decoys = [u for u in users if u["userId"] not in {a["userId"], b["userId"]}]
            decoy_pairs = [
                f"{a['userId']}__{u['userId']}__ROMANTIC_MATCH"
                for u in rng.sample(decoys, k=min(5, len(decoys)))
            ]
            members = [pair_id] + decoy_pairs
            candidate_sets.append(
                {
                    "candidateSetId": cs_id,
                    "runId": run_id,
                    "subjectUserId": a["userId"],
                    "memberPairIds": members,
                    "channelMix": {"C1": True, "C3": True},
                    "periodId": period_id,
                    "matchingDecisionId": md_id,
                }
            )

            selected = rng.random() < 0.35
            # outcomes only meaningful if selected
            exposed_a = selected and rng.random() < 0.9
            exposed_b = selected and rng.random() < 0.9
            roll = rng.random()
            if not selected:
                accept_a = accept_b = None
                date_outcome = None
                meet_a = meet_b = None
                outcome_bucket = "NOT_SELECTED"
            elif roll < 0.12:
                accept_a, accept_b = "ACCEPT", "ACCEPT"
                date_outcome = "COMPLETED"
                meet_a = rng.choice(["WILLING", "WILLING", "UNWILLING"])
                meet_b = rng.choice(["WILLING", "WILLING", "UNWILLING"])
                outcome_bucket = "MUTUAL_DATE"
            elif roll < 0.22:
                accept_a, accept_b = "ACCEPT", "ACCEPT"
                date_outcome = "CANCELLED_TIME"
                meet_a = meet_b = None
                outcome_bucket = "TIME_CANCEL"
            elif roll < 0.32:
                accept_a, accept_b = "ACCEPT", "REJECT"
                date_outcome = None
                meet_a = meet_b = None
                outcome_bucket = "ONE_SIDED_REJECT"
            elif roll < 0.40:
                accept_a, accept_b = "REJECT", "ACCEPT"
                date_outcome = None
                meet_a = meet_b = None
                outcome_bucket = "ONE_SIDED_REJECT"
            elif roll < 0.50:
                accept_a = "NO_REPLY" if exposed_a else None
                accept_b = "TIMEOUT" if exposed_b else None
                date_outcome = None
                meet_a = meet_b = None
                outcome_bucket = "NO_REPLY_OR_TIMEOUT"
            elif roll < 0.58:
                accept_a = accept_b = "ACCEPT"
                date_outcome = "NOT_OCCURRED"
                meet_a = meet_b = None
                outcome_bucket = "DATE_NOT_OCCURRED"
            else:
                accept_a = "ACCEPT" if exposed_a and rng.random() < 0.5 else ("NO_REPLY" if exposed_a else None)
                accept_b = "ACCEPT" if exposed_b and rng.random() < 0.5 else ("NO_REPLY" if exposed_b else None)
                date_outcome = "COMPLETED" if accept_a == "ACCEPT" and accept_b == "ACCEPT" and rng.random() < 0.4 else None
                meet_a = "WILLING" if date_outcome == "COMPLETED" and rng.random() < 0.5 else None
                meet_b = "WILLING" if date_outcome == "COMPLETED" and rng.random() < 0.5 else None
                outcome_bucket = "MIXED"

            # immature: last period some windows still open
            immature = p == N_PERIODS - 1 and rng.random() < 0.25

            # features known at decision — available_at <= decision_at
            def feat_for(subject, counterpart):
                statuses = {}
                values = {}
                for dim in (
                    "SIMILARITY",
                    "COMPLEMENTARITY",
                    "PREFERENCE_SATISFACTION",
                    "COMPATIBILITY",
                    "SHARED_POSSIBILITY",
                ):
                    if rng.random() < 0.12:
                        statuses[dim] = "UNKNOWN"
                        values[dim] = None
                    elif rng.random() < 0.05:
                        statuses[dim] = "NOT_APPLICABLE"
                        values[dim] = None
                    else:
                        statuses[dim] = "KNOWN"
                        # include known zeros deliberately
                        values[dim] = 0.0 if rng.random() < 0.03 else round(rng.uniform(20, 95), 2)
                return values, statuses

            values_ab, status_ab = feat_for(a["userId"], b["userId"])
            values_ba, status_ba = feat_for(b["userId"], a["userId"])
            feature_available_at = _ts(decision_day - 1, hour=8)

            decision = {
                "matchingDecisionId": md_id,
                "matchingRunId": run_id,
                "periodId": period_id,
                "pairId": pair_id,
                "ownerId": a["userId"],
                "candidateId": b["userId"],
                "subjectUserId": a["userId"],
                "counterpartUserId": b["userId"],
                "purpose": "ROMANTIC_MATCH",
                "selected": selected,
                "selectionReason": "OPTIMIZER_SELECTED" if selected else None,
                "nonSelectionReason": None if selected else "BELOW_THRESHOLD_OR_CAPACITY",
                "rankPosition": 1 if selected else rng.randint(2, 6),
                "candidateSetId": cs_id,
                "decisionAt": decision_at,
                "policyVersionA": f"{a['policyId']}-illustrative-0.1",
                "policyVersionB": f"{b['policyId']}-illustrative-0.1",
                "knowledgeVersionA": a["knowledgeVersion"],
                "knowledgeVersionB": b["knowledgeVersion"],
                "selectionProbability": 0.35 if selected and rng.random() < 0.3 else None,  # only some randomized
                "randomizedDesign": False,
                "outcomeBucket": outcome_bucket,
                "exposedA": exposed_a,
                "exposedB": exposed_b,
                "acceptA": accept_a,
                "acceptB": accept_b,
                "dateOutcome": date_outcome,
                "meetAgainA": meet_a,
                "meetAgainB": meet_b,
                "immatureForce": immature,
                "featureAvailableAt": feature_available_at,
                "featuresAB": {"values": values_ab, "statuses": status_ab},
                "featuresBA": {"values": values_ba, "statuses": status_ba},
                "trainingConsentEligibleA": a["trainingConsentEligible"],
                "trainingConsentEligibleB": b["trainingConsentEligible"],
                "designedSyntheticData": True,
                "referenceRuleOverlap": True,
            }
            decisions.append(decision)

            if exposed_a:
                exposures.append(
                    {
                        "exposureEventId": f"exp__{md_id}__{a['userId']}",
                        "matchingDecisionId": md_id,
                        "subjectUserId": a["userId"],
                        "exposedAt": _ts(decision_day, hour=14),
                        "surface": "INVITATION_CARD",
                    }
                )
            if exposed_b:
                exposures.append(
                    {
                        "exposureEventId": f"exp__{md_id}__{b['userId']}",
                        "matchingDecisionId": md_id,
                        "subjectUserId": b["userId"],
                        "exposedAt": _ts(decision_day, hour=14),
                        "surface": "INVITATION_CARD",
                    }
                )

            # raw committed events for registry
            event_payload = {
                "matchingDecisionId": md_id,
                "pairId": pair_id,
                "selected": selected,
                "decisionAt": decision_at,
                "ownerId": a["userId"],
                "candidateId": b["userId"],
                "outcomeBucket": outcome_bucket,
            }
            raw_events.append(
                {
                    "sourceEventId": f"src__{md_id}",
                    "kind": "MATCHING_DECISION_COMMITTED",
                    "payload": event_payload,
                    "committedStatus": "COMMITTED_EVENT",
                    "recordedAt": decision_at,
                }
            )

    cohort = {
        "cohortId": f"cohort-b06-02-seed{seed}",
        "seed": seed,
        "nUsers": len(users),
        "nPeriods": len(periods),
        "nDecisions": len(decisions),
        "nExposures": len(exposures),
        "nCandidateSets": len(candidate_sets),
        "nRawEvents": len(raw_events),
        "users": users,
        "periods": periods,
        "decisions": decisions,
        "candidateSets": candidate_sets,
        "exposures": exposures,
        "rawEvents": raw_events,
        "designedSyntheticData": True,
        "referenceRuleOverlap": True,
        "notRealMarketData": True,
    }
    out = with_gate_flags(cohort)
    out["cohortDigest"] = digest(
        {
            "seed": seed,
            "nUsers": len(users),
            "nDecisions": len(decisions),
            "decisionIds": [d["matchingDecisionId"] for d in decisions],
        }
    )
    return out
