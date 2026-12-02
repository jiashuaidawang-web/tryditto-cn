"""Independent synthetic learning trajectories for B06-01.

Distinct from B05-03 historical diagnostics. All usableAsTrainingData=false.
"""

from __future__ import annotations

from learning_b06.versioning import with_gate_flags


def frozen_trajectories() -> dict:
    """8–12 users, 3–5 cycles each. Designed synthetic research fixtures."""
    users = [
        _traj_comm_pref(),
        _traj_complement(),
        _traj_positive_no_reason(),
        _traj_negative_no_reason(),
        _traj_time_conflict(),
        _traj_one_sided(),
        _traj_reject_hypothesis(),
        _traj_revise_preference(),
        _traj_revoke_consent(),
        _traj_stable(),
    ]
    return with_gate_flags(
        {
            "fixtureVersion": "b06-01-trajectories-0.1",
            "trajectoryCount": len(users),
            "distinctFromB05Historical": True,
            "usableAsTrainingData": False,
            "trajectories": users,
        }
    )


def _cycle(n, match_id, counterpart, feedback_type, **extra):
    row = {
        "cycle": n,
        "matchId": match_id,
        "counterpartUserId": counterpart,
        "direction": "A_TO_B",
        "purpose": "ROMANTIC_MATCH",
        "feedbackType": feedback_type,
        "reasonCode": extra.get("reasonCode"),
        "reasonScope": extra.get("reasonScope"),
        "observedValue": extra.get("observedValue", True),
        "explicitPreference": extra.get("explicitPreference"),
        "explicitCorrection": extra.get("explicitCorrection", False),
        "userDecision": extra.get("userDecision"),  # CONFIRM / REJECT / REVISE / REVOKE / NONE
        "policyDelta": extra.get("policyDelta"),
        "occurredAt": extra.get("occurredAt", f"2026-12-0{min(n+1,9)}T10:00:00Z"),
    }
    return row


def _traj_comm_pref():
    uid = "learn_u01"
    return {
        "trajectoryId": "traj_comm_pref",
        "ownerId": uid,
        "theme": "gradual_confirm_communication_preference",
        "initialPolicyId": "P1",
        "initialSemantic": {},
        "hardBoundaries": [{"dimension": "COMPATIBILITY", "blocks": True, "label": "no_smoking_partner"}],
        "cycles": [
            _cycle(1, f"m_{uid}_1", "cand_a", "MUTUAL_ACCEPT", userDecision="NONE"),
            _cycle(
                2,
                f"m_{uid}_2",
                "cand_b",
                "COMMUNICATION_EXPERIENCE",
                explicitPreference={"feature": "taste.communication_preference", "value": "deep_conversation", "polarity": "POSITIVE", "scope": "GENERAL"},
                userDecision="CONFIRM",
                occurredAt="2026-12-03T10:00:00Z",
            ),
            _cycle(3, f"m_{uid}_3", "cand_c", "MEET_AGAIN_WILLING", userDecision="NONE", occurredAt="2026-12-04T10:00:00Z"),
            _cycle(
                4,
                f"m_{uid}_4",
                "cand_d",
                "EXPLICIT_INTEREST",
                explicitPreference={"feature": "taste.communication_preference", "value": "deep_conversation", "polarity": "POSITIVE", "scope": "GENERAL"},
                userDecision="CONFIRM",
                policyDelta={"PREFERENCE_SATISFACTION": 3, "SIMILARITY": -1, "COMPLEMENTARITY": -1, "COMPATIBILITY": -1, "SHARED_POSSIBILITY": 0},
                occurredAt="2026-12-05T10:00:00Z",
            ),
        ],
    }


def _traj_complement():
    uid = "learn_u02"
    return {
        "trajectoryId": "traj_complement",
        "ownerId": uid,
        "theme": "gradual_confirm_complementarity_preference",
        "initialPolicyId": "P3",
        "initialSemantic": {},
        "hardBoundaries": [],
        "cycles": [
            _cycle(1, f"m_{uid}_1", "cand_a", "DATE_COMPLETED", userDecision="NONE"),
            _cycle(
                2,
                f"m_{uid}_2",
                "cand_b",
                "MEET_AGAIN_WILLING",
                reasonCode="COMPLEMENTARY_SKILL",
                reasonScope="PREFERENCE",
                explicitPreference={"feature": "taste.complementarity_preference", "value": "skill_complement", "polarity": "POSITIVE", "scope": "GENERAL"},
                userDecision="CONFIRM",
                occurredAt="2026-12-03T11:00:00Z",
            ),
            _cycle(3, f"m_{uid}_3", "cand_c", "MEET_AGAIN_WILLING", userDecision="NONE", occurredAt="2026-12-04T11:00:00Z"),
        ],
    }


def _traj_positive_no_reason():
    uid = "learn_u03"
    return {
        "trajectoryId": "traj_positive_no_reason",
        "ownerId": uid,
        "theme": "positive_outcome_without_specific_reason",
        "initialPolicyId": "P1",
        "initialSemantic": {},
        "hardBoundaries": [],
        "cycles": [
            _cycle(1, f"m_{uid}_1", "cand_a", "MEET_AGAIN_WILLING", userDecision="NONE"),
            _cycle(2, f"m_{uid}_2", "cand_b", "MEET_AGAIN_WILLING", userDecision="NONE", occurredAt="2026-12-03T12:00:00Z"),
            _cycle(3, f"m_{uid}_3", "cand_c", "MUTUAL_ACCEPT", userDecision="NONE", occurredAt="2026-12-04T12:00:00Z"),
        ],
    }


def _traj_negative_no_reason():
    uid = "learn_u04"
    return {
        "trajectoryId": "traj_negative_no_reason",
        "ownerId": uid,
        "theme": "negative_outcome_without_specific_reason",
        "initialPolicyId": "P1",
        "initialSemantic": {},
        "hardBoundaries": [],
        "cycles": [
            _cycle(1, f"m_{uid}_1", "cand_a", "MEET_AGAIN_UNWILLING", observedValue=False, userDecision="NONE"),
            _cycle(2, f"m_{uid}_2", "cand_b", "ONE_SIDED_REJECT", observedValue=False, reasonCode="UNKNOWN", userDecision="NONE", occurredAt="2026-12-03T12:00:00Z"),
            _cycle(3, f"m_{uid}_3", "cand_c", "NO_REPLY", observedValue=None, userDecision="NONE", occurredAt="2026-12-04T12:00:00Z"),
        ],
    }


def _traj_time_conflict():
    uid = "learn_u05"
    return {
        "trajectoryId": "traj_time_conflict",
        "ownerId": uid,
        "theme": "time_conflict_not_relationship_failure",
        "initialPolicyId": "P2",
        "initialSemantic": {},
        "hardBoundaries": [],
        "cycles": [
            _cycle(1, f"m_{uid}_1", "cand_a", "DATE_CANCELLED", reasonCode="TIME_FEASIBILITY", reasonScope="EVENT", observedValue=False, userDecision="NONE"),
            _cycle(2, f"m_{uid}_2", "cand_b", "TIME_CONFLICT", reasonCode="TIME_FEASIBILITY", reasonScope="EVENT", observedValue=False, userDecision="NONE", occurredAt="2026-12-03T13:00:00Z"),
            _cycle(3, f"m_{uid}_3", "cand_c", "MEET_AGAIN_WILLING", userDecision="NONE", occurredAt="2026-12-04T13:00:00Z"),
        ],
    }


def _traj_one_sided():
    uid = "learn_u06"
    return {
        "trajectoryId": "traj_one_sided",
        "ownerId": uid,
        "theme": "one_sided_feedback",
        "initialPolicyId": "P1",
        "initialSemantic": {},
        "hardBoundaries": [],
        "cycles": [
            _cycle(1, f"m_{uid}_1", "cand_a", "ONE_SIDED_ACCEPT", userDecision="NONE"),
            _cycle(2, f"m_{uid}_2", "cand_b", "ONE_SIDED_REJECT", observedValue=False, reasonCode="RELATIONSHIP", reasonScope="EVENT", userDecision="NONE", occurredAt="2026-12-03T14:00:00Z"),
            _cycle(3, f"m_{uid}_3", "cand_c", "TIMEOUT", observedValue=None, userDecision="NONE", occurredAt="2026-12-04T14:00:00Z"),
            _cycle(4, f"m_{uid}_4", "cand_d", "NO_EXPOSURE", observedValue=None, userDecision="NONE", occurredAt="2026-12-05T14:00:00Z"),
        ],
    }


def _traj_reject_hypothesis():
    uid = "learn_u07"
    return {
        "trajectoryId": "traj_reject_hypothesis",
        "ownerId": uid,
        "theme": "user_rejects_system_preference_hypothesis",
        "initialPolicyId": "P1",
        "initialSemantic": {},
        "hardBoundaries": [],
        "cycles": [
            _cycle(
                1,
                f"m_{uid}_1",
                "cand_a",
                "MEET_AGAIN_UNWILLING",
                observedValue=False,
                reasonCode="RELATIONSHIP",
                reasonScope="EVENT",
                userDecision="NONE",
            ),
            _cycle(
                2,
                f"m_{uid}_2",
                "cand_b",
                "COMMUNICATION_EXPERIENCE",
                explicitPreference={"feature": "taste.activity_preference", "value": "outdoor", "polarity": "POSITIVE", "scope": "GENERAL"},
                userDecision="REJECT",
                occurredAt="2026-12-03T15:00:00Z",
            ),
            _cycle(3, f"m_{uid}_3", "cand_c", "MEET_AGAIN_WILLING", userDecision="NONE", occurredAt="2026-12-04T15:00:00Z"),
        ],
    }


def _traj_revise_preference():
    uid = "learn_u08"
    return {
        "trajectoryId": "traj_revise_preference",
        "ownerId": uid,
        "theme": "user_revises_previously_confirmed_preference",
        "initialPolicyId": "P1",
        "initialSemantic": {
            "stable": {
                "taste.activity_preference": {
                    "value": "indoor",
                    "validFrom": "2026-11-01T00:00:00Z",
                    "recordedAt": "2026-11-01T00:00:00Z",
                    "scope": "GENERAL",
                }
            }
        },
        "hardBoundaries": [],
        "cycles": [
            _cycle(1, f"m_{uid}_1", "cand_a", "MEET_AGAIN_WILLING", userDecision="NONE"),
            _cycle(
                2,
                f"m_{uid}_2",
                "cand_b",
                "EXPLICIT_INTEREST",
                explicitPreference={"feature": "taste.activity_preference", "value": "outdoor", "polarity": "POSITIVE", "scope": "GENERAL"},
                explicitCorrection=True,
                userDecision="REVISE",
                occurredAt="2026-12-03T16:00:00Z",
            ),
            _cycle(3, f"m_{uid}_3", "cand_c", "MEET_AGAIN_WILLING", userDecision="NONE", occurredAt="2026-12-04T16:00:00Z"),
            _cycle(
                4,
                f"m_{uid}_4",
                "cand_d",
                "EXPLICIT_INTEREST",
                explicitPreference={"feature": "taste.activity_preference", "value": "outdoor", "polarity": "POSITIVE", "scope": "WEEKEND_ONLY"},
                userDecision="CONFIRM",
                occurredAt="2026-12-05T16:00:00Z",
            ),
        ],
    }


def _traj_revoke_consent():
    uid = "learn_u09"
    return {
        "trajectoryId": "traj_revoke_consent",
        "ownerId": uid,
        "theme": "user_revokes_personal_learning_consent",
        "initialPolicyId": "P1",
        "initialSemantic": {},
        "hardBoundaries": [],
        "cycles": [
            _cycle(
                1,
                f"m_{uid}_1",
                "cand_a",
                "EXPLICIT_INTEREST",
                explicitPreference={"feature": "taste.communication_preference", "value": "light_chat", "polarity": "POSITIVE", "scope": "GENERAL"},
                userDecision="CONFIRM",
            ),
            _cycle(2, f"m_{uid}_2", "cand_b", "MEET_AGAIN_WILLING", userDecision="REVOKE", occurredAt="2026-12-03T17:00:00Z"),
            _cycle(
                3,
                f"m_{uid}_3",
                "cand_c",
                "EXPLICIT_INTEREST",
                explicitPreference={"feature": "taste.activity_preference", "value": "outdoor", "polarity": "POSITIVE", "scope": "GENERAL"},
                userDecision="CONFIRM",
                occurredAt="2026-12-04T17:00:00Z",
            ),
        ],
    }


def _traj_stable():
    uid = "learn_u10"
    return {
        "trajectoryId": "traj_stable",
        "ownerId": uid,
        "theme": "stable_preference_user",
        "initialPolicyId": "P2",
        "initialSemantic": {
            "stable": {
                "taste.communication_preference": {
                    "value": "deep_conversation",
                    "validFrom": "2026-10-01T00:00:00Z",
                    "recordedAt": "2026-10-01T00:00:00Z",
                    "scope": "GENERAL",
                }
            }
        },
        "hardBoundaries": [],
        "cycles": [
            _cycle(1, f"m_{uid}_1", "cand_a", "MEET_AGAIN_WILLING", userDecision="NONE"),
            _cycle(2, f"m_{uid}_2", "cand_b", "DATE_COMPLETED", userDecision="NONE", occurredAt="2026-12-03T18:00:00Z"),
            _cycle(3, f"m_{uid}_3", "cand_c", "MEET_AGAIN_WILLING", userDecision="NONE", occurredAt="2026-12-04T18:00:00Z"),
            _cycle(4, f"m_{uid}_4", "cand_d", "MUTUAL_ACCEPT", userDecision="NONE", occurredAt="2026-12-05T18:00:00Z"),
            _cycle(5, f"m_{uid}_5", "cand_e", "MEET_AGAIN_WILLING", userDecision="NONE", occurredAt="2026-12-06T18:00:00Z"),
        ],
    }
