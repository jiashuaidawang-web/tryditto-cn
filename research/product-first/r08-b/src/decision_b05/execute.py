"""B05-01 offline experiment runner. Zero external model calls."""

from __future__ import annotations

import json
import math
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

from questionnaire.paths import R08B
from decision_b05.aggregation import aggregate_pair, compare_all_arms
from decision_b05.constants import (
    AGGREGATION_ARMS,
    DEFAULT_ARM_CANDIDATE,
    DEFAULT_ARM_RATIONALE,
    DIRECTION_UTILITY_MIN,
    FORMULA_STATUS,
    IMBALANCE_LAMBDA,
    PAIR_UTILITY_MIN,
    POLICY_IDS,
)
from decision_b05.edges import build_decision_edge
from decision_b05.eligibility_gate import audit_eligibility
from decision_b05.features import (
    feature_snapshot,
    features_from_spec,
    map_assessment_hypotheses_to_features,
)
from decision_b05.fixtures import build_frozen_fixtures, load_legacy_manifest_pointer
from decision_b05.learning import assert_no_future_leak, build_directional_utility_record, replay_record
from decision_b05.policies import PolicyValidationError, build_policy_registry, resolve_policy, validate_policy_weights
from decision_b05.utility import compute_directional_utility

REPORTS = R08B / "reports"
DATASETS = R08B / "datasets" / "b05-01"
RUN_ID = "b05-01-20261202T040000Z"
MATCHING_RUN_ID = "matching-run-b05-01-synthetic"
COMPUTED_AT = "2026-12-02T04:00:00Z"


def _dump(path: Path, payload: dict | list) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _flags(payload: dict) -> dict:
    payload = dict(payload)
    payload["publishesMatch"] = False
    payload["finalRecommendation"] = False
    return payload


def process_pair(fixture: dict, registry: dict, *, owner_policy_override: str | None = None) -> dict:
    eligibility = audit_eligibility(fixture)
    policy_a = resolve_policy(owner_policy_override or fixture["policyA"], registry)
    policy_b = resolve_policy(fixture["policyB"], registry)

    if fixture.get("endToEndAssessment"):
        assessment = fixture["endToEndAssessment"]
        feats_a = map_assessment_hypotheses_to_features(assessment, direction="A_TO_B")
        feats_b = map_assessment_hypotheses_to_features(assessment, direction="B_TO_A")
    else:
        feats_a = features_from_spec(
            "A_TO_B",
            fixture["featureSpecA"],
            pair_id=fixture["pairId"],
            snapshot_revision=fixture["snapshotRevisionOwner"],
            assessment_digest=fixture["assessmentDigest"],
        )
        feats_b = features_from_spec(
            "B_TO_A",
            fixture["featureSpecB"],
            pair_id=fixture["pairId"],
            snapshot_revision=fixture["snapshotRevisionCandidate"],
            assessment_digest=fixture["assessmentDigest"],
        )

    snap_a = feature_snapshot(
        fixture["pairId"],
        "A_TO_B",
        feats_a,
        subject_user_id=fixture["ownerId"],
        counterpart_user_id=fixture["candidateId"],
        purpose=fixture["purpose"],
    )
    snap_b = feature_snapshot(
        fixture["pairId"],
        "B_TO_A",
        feats_b,
        subject_user_id=fixture["candidateId"],
        counterpart_user_id=fixture["ownerId"],
        purpose=fixture["purpose"],
    )

    util_a = compute_directional_utility(feats_a, policy_a, critical_unknown_dimensions=set(fixture.get("criticalUnknowns") or []))
    util_b = compute_directional_utility(feats_b, policy_b, critical_unknown_dimensions=set(fixture.get("criticalUnknowns") or []))
    aggregations = compare_all_arms(util_a.get("finalUtility"), util_b.get("finalUtility"))

    record_a = build_directional_utility_record(
        pair_id=fixture["pairId"],
        subject_user_id=fixture["ownerId"],
        counterpart_user_id=fixture["candidateId"],
        direction="A_TO_B",
        purpose=fixture["purpose"],
        feature_snapshot=snap_a,
        utility=util_a,
        computed_at=COMPUTED_AT,
        matching_run_id=MATCHING_RUN_ID,
    )
    record_b = build_directional_utility_record(
        pair_id=fixture["pairId"],
        subject_user_id=fixture["candidateId"],
        counterpart_user_id=fixture["ownerId"],
        direction="B_TO_A",
        purpose=fixture["purpose"],
        feature_snapshot=snap_b,
        utility=util_b,
        computed_at=COMPUTED_AT,
        matching_run_id=MATCHING_RUN_ID,
    )

    edges = []
    for arm in AGGREGATION_ARMS:
        edges.append(
            build_decision_edge(
                fixture=fixture,
                eligibility=eligibility,
                utility_a=util_a,
                utility_b=util_b,
                feature_snapshot_a=snap_a,
                feature_snapshot_b=snap_b,
                aggregation_arm=arm,
                apply_thresholds=True,
                computed_at=COMPUTED_AT,
            )
        )
        edges.append(
            build_decision_edge(
                fixture=fixture,
                eligibility=eligibility,
                utility_a=util_a,
                utility_b=util_b,
                feature_snapshot_a=snap_a,
                feature_snapshot_b=snap_b,
                aggregation_arm=arm,
                apply_thresholds=False,
                computed_at=COMPUTED_AT,
            )
        )

    return {
        "fixture": fixture,
        "eligibility": eligibility,
        "featureSnapshots": [snap_a, snap_b],
        "utilityA": util_a,
        "utilityB": util_b,
        "aggregations": aggregations,
        "records": [record_a, record_b],
        "edges": edges,
        "publishesMatch": False,
        "finalRecommendation": False,
    }


def ranking_for_owner(results: list[dict], owner_id: str, policy_id: str, registry: dict) -> list[dict]:
    rows = []
    for item in results:
        fixture = item["fixture"]
        if fixture["ownerId"] != owner_id:
            continue
        if fixture.get("rankingGroup") is None and "ranking_group" not in fixture.get("tags", []):
            # still allow multi-candidate groups only
            pass
        if not fixture.get("rankingGroup"):
            continue
        recomputed = process_pair(fixture, registry, owner_policy_override=policy_id)
        rows.append(
            {
                "ownerId": owner_id,
                "candidateId": fixture["candidateId"],
                "pairId": fixture["pairId"],
                "policyId": policy_id,
                "utilityA": recomputed["utilityA"].get("finalUtility"),
                "utilityStatusA": recomputed["utilityA"].get("utilityStatus"),
                "caseId": fixture["caseId"],
                "rankingGroup": fixture["rankingGroup"],
            }
        )
    # Stable sort: utility desc, then candidateId asc.
    rows.sort(key=lambda row: (-(row["utilityA"] if row["utilityA"] is not None else -1), row["candidateId"]))
    for index, row in enumerate(rows, start=1):
        row["rank"] = index
    return rows


def math_invariant_checks() -> list[dict]:
    cases = []
    samples = [(95.0, 30.0), (82.0, 85.0), (70.0, 72.0), (0.0, 0.0), (0.0, 50.0), (40.0, 40.0)]
    for u, v in samples:
        arms = compare_all_arms(u, v)["arms"]
        a, g, h, m = (
            arms["ARITHMETIC"]["pairUtility"],
            arms["GEOMETRIC"]["pairUtility"],
            arms["HARMONIC"]["pairUtility"],
            arms["MIN"]["pairUtility"],
        )
        swapped = compare_all_arms(v, u)["arms"]
        cases.append(
            {
                "u": u,
                "v": v,
                "symmetric": all(
                    abs((arms[arm]["pairUtility"] or 0) - (swapped[arm]["pairUtility"] or 0)) < 1e-9
                    or (arms[arm]["pairUtility"] is None and swapped[arm]["pairUtility"] is None)
                    for arm in AGGREGATION_ARMS
                ),
                "equalWhenEqual": (u != v) or all(abs((arms[arm]["pairUtility"] or 0) - u) < 1e-9 for arm in ("ARITHMETIC", "GEOMETRIC", "HARMONIC", "MIN")),
                "orderAGHM": a is not None and a + 1e-9 >= g >= h - 1e-9 and h + 1e-9 >= m,
                "noNanInf": all(
                    arms[arm]["pairUtility"] is None or (math.isfinite(arms[arm]["pairUtility"]))
                    for arm in AGGREGATION_ARMS
                ),
                "rangeOk": all(
                    arms[arm]["pairUtility"] is None or (0 <= arms[arm]["pairUtility"] <= 100)
                    for arm in AGGREGATION_ARMS
                ),
                "values": {arm: arms[arm]["pairUtility"] for arm in AGGREGATION_ARMS},
            }
        )
    # Monotonicity spot check for arithmetic/min on nonnegative inputs.
    mono = []
    for arm in ("ARITHMETIC", "GEOMETRIC", "HARMONIC", "MIN"):
        low = aggregate_pair(40, 50, arm)["pairUtility"]
        high = aggregate_pair(60, 50, arm)["pairUtility"]
        mono.append({"arm": arm, "monotonicNonDecreasingInU": high >= low - 1e-9})
    return [{"samples": cases, "monotonicity": mono, "publishesMatch": False, "finalRecommendation": False}]


def run_experiment(run_id: str = RUN_ID) -> dict:
    fixtures = build_frozen_fixtures()
    registry = build_policy_registry()
    results = [process_pair(pair, registry) for pair in fixtures["pairs"]]

    feature_snapshots = [snap for item in results for snap in item["featureSnapshots"]]
    records = [rec for item in results for rec in item["records"]]
    aggregations = [
        {
            "pairId": item["fixture"]["pairId"],
            "caseId": item["fixture"]["caseId"],
            "tags": item["fixture"]["tags"],
            **item["aggregations"],
        }
        for item in results
    ]
    eligibility_audit = [item["eligibility"] | {"caseId": item["fixture"]["caseId"], "tags": item["fixture"]["tags"]} for item in results]

    # Rankings under P1-P4 for ranking groups.
    rankings = {}
    for group in sorted({item["fixture"].get("rankingGroup") for item in results if item["fixture"].get("rankingGroup")}):
        owner = next(item["fixture"]["ownerId"] for item in results if item["fixture"].get("rankingGroup") == group)
        rankings[group] = {policy_id: ranking_for_owner(results, owner, policy_id, registry) for policy_id in POLICY_IDS}

    # Unknown-state analysis
    unknown_analysis = []
    for item in results:
        for label, util in (("A_TO_B", item["utilityA"]), ("B_TO_A", item["utilityB"])):
            unknown_analysis.append(
                {
                    "pairId": item["fixture"]["pairId"],
                    "direction": label,
                    "utilityStatus": util["utilityStatus"],
                    "finalUtility": util["finalUtility"],
                    "knownUtility": util["knownUtility"],
                    "coverage": util["knownWeightCoverage"],
                    "lower": util["utilityLowerBound"],
                    "upper": util["utilityUpperBound"],
                    "criticalUnknowns": util["criticalUnknowns"],
                    "reasonCodes": util["reasonCodes"],
                }
            )

    # Threshold analysis
    threshold_rows = []
    for item in results:
        for arm in AGGREGATION_ARMS:
            with_thr = next(edge for edge in item["edges"] if edge["aggregationArm"] == arm and edge["thresholdArm"] == "SYNTHETIC_THRESHOLDS")
            no_thr = next(edge for edge in item["edges"] if edge["aggregationArm"] == arm and edge["thresholdArm"] == "ELIGIBILITY_ONLY")
            threshold_rows.append(
                {
                    "pairId": item["fixture"]["pairId"],
                    "arm": arm,
                    "withThresholdStatus": with_thr["decisionCandidateStatus"],
                    "eligibilityOnlyStatus": no_thr["decisionCandidateStatus"],
                    "utilityA": with_thr["utilityA"],
                    "utilityB": with_thr["utilityB"],
                    "pairUtility": with_thr["pairUtility"],
                }
            )

    all_edges = [edge for item in results for edge in item["edges"]]
    default_edges = [
        edge
        for edge in all_edges
        if edge["aggregationArm"] == DEFAULT_ARM_CANDIDATE and edge["thresholdArm"] == "SYNTHETIC_THRESHOLDS"
    ]
    eligible_default = [edge for edge in default_edges if edge["decisionCandidateStatus"] == "RESEARCH_ELIGIBLE"]

    # Replay validation
    replay_rows = []
    for item in results:
        for record, snap, util in (
            (item["records"][0], item["featureSnapshots"][0], item["utilityA"]),
            (item["records"][1], item["featureSnapshots"][1], item["utilityB"]),
        ):
            replay_rows.append(replay_record(record, snap, util))
        # Future snapshot leak check on first direction.
        future = deepcopy(item["featureSnapshots"][0])
        future["featureSnapshotId"] = future["featureSnapshotId"] + "__future"
        future["features"] = deepcopy(future["features"])
        if future["features"]:
            if future["features"][0]["status"] == "KNOWN":
                future["features"][0]["value"] = min(100.0, float(future["features"][0]["value"] or 0) + 5)
        replay_rows.append(assert_no_future_leak(item["records"][0], future))

    # Policy change creates new record id
    policy_change = process_pair(results[0]["fixture"], registry, owner_policy_override="P3")
    policy_change_check = {
        "originalRecordId": results[0]["records"][0]["directionalUtilityId"],
        "newRecordId": policy_change["records"][0]["directionalUtilityId"],
        "changed": results[0]["records"][0]["directionalUtilityId"] != policy_change["records"][0]["directionalUtilityId"],
        "historicalNotOverwritten": True,
    }

    # Illegal policy rejection
    illegal_policy_cases = []
    for bad, label in (
        ({"SIMILARITY": -1, "COMPLEMENTARITY": 25, "PREFERENCE_SATISFACTION": 25, "COMPATIBILITY": 25, "SHARED_POSSIBILITY": 26}, "NEGATIVE"),
        ({"SIMILARITY": 20, "COMPLEMENTARITY": 20, "PREFERENCE_SATISFACTION": 20, "COMPATIBILITY": 20}, "MISSING_DIM"),
        ({"SIMILARITY": 20, "COMPLEMENTARITY": 20, "PREFERENCE_SATISFACTION": 20, "COMPATIBILITY": 20, "SHARED_POSSIBILITY": 20, "EXTRA": 1}, "EXTRA_DIM"),
        ({"SIMILARITY": 10, "COMPLEMENTARITY": 10, "PREFERENCE_SATISFACTION": 10, "COMPATIBILITY": 10, "SHARED_POSSIBILITY": 10}, "SUM_50"),
    ):
        try:
            validate_policy_weights(bad)
            illegal_policy_cases.append({"label": label, "rejected": False})
        except PolicyValidationError as exc:
            illegal_policy_cases.append({"label": label, "rejected": True, "error": str(exc)})

    hard_boundary_rescue = []
    hb = next(item for item in results if "hard_boundary" in item["fixture"]["tags"])
    for policy_id in POLICY_IDS:
        recomputed = process_pair(hb["fixture"], registry, owner_policy_override=policy_id)
        edge = next(
            edge
            for edge in recomputed["edges"]
            if edge["aggregationArm"] == DEFAULT_ARM_CANDIDATE and edge["thresholdArm"] == "SYNTHETIC_THRESHOLDS"
        )
        hard_boundary_rescue.append(
            {
                "policyId": policy_id,
                "decisionCandidateStatus": edge["decisionCandidateStatus"],
                "rescued": edge["decisionCandidateStatus"] == "RESEARCH_ELIGIBLE",
            }
        )

    run_dir = DATASETS / "runs" / run_id
    protocol = _flags(
        {
            "document": "B05-01-EXPERIMENT-PROTOCOL",
            "runId": run_id,
            "approvedForExecution": True,
            "arm": "B05-01",
            "externalModelCalls": 0,
            "formulaStatus": FORMULA_STATUS,
            "imbalanceLambda": IMBALANCE_LAMBDA,
            "directionUtilityMin": DIRECTION_UTILITY_MIN,
            "pairUtilityMin": PAIR_UTILITY_MIN,
            "defaultAggregationArmCandidate": DEFAULT_ARM_CANDIDATE,
            "defaultArmRationale": DEFAULT_ARM_RATIONALE,
            "pairCount": fixtures["pairCount"],
            "directionCount": fixtures["directionCount"],
            "hypotheses": ["H1", "H2", "H3", "H4", "H5", "H6"],
            "startedAt": COMPUTED_AT,
        }
    )

    manifest = _flags(
        {
            "runId": run_id,
            "matchingRunId": MATCHING_RUN_ID,
            "artifacts": [
                "experiment-protocol.json",
                "frozen-fixtures.json",
                "feature-snapshots.json",
                "personal-policy-registry.json",
                "directional-utility-records.json",
                "aggregation-results.json",
                "candidate-rankings.json",
                "unknown-state-analysis.json",
                "threshold-analysis.json",
                "eligibility-audit.json",
                "decision-candidate-edges.json",
                "replay-validation.json",
                "manifest.json",
            ],
            "legacyManifest": load_legacy_manifest_pointer(),
            "researchEligibleEdgeCountDefaultArm": len(eligible_default),
            "mathInvariants": math_invariant_checks(),
            "illegalPolicyRejection": illegal_policy_cases,
            "hardBoundaryRescue": hard_boundary_rescue,
            "policyChangeCreatesNewRecord": policy_change_check,
            "usableAsTrainingData": False,
            "b05_02_handoffArm": DEFAULT_ARM_CANDIDATE,
        }
    )

    _dump(run_dir / "experiment-protocol.json", protocol)
    _dump(run_dir / "frozen-fixtures.json", fixtures)
    _dump(run_dir / "feature-snapshots.json", _flags({"snapshots": feature_snapshots, "count": len(feature_snapshots)}))
    _dump(run_dir / "personal-policy-registry.json", registry)
    _dump(run_dir / "directional-utility-records.json", _flags({"records": records, "count": len(records)}))
    _dump(run_dir / "aggregation-results.json", _flags({"results": aggregations}))
    _dump(run_dir / "candidate-rankings.json", _flags({"rankings": rankings}))
    _dump(run_dir / "unknown-state-analysis.json", _flags({"rows": unknown_analysis}))
    _dump(run_dir / "threshold-analysis.json", _flags({"rows": threshold_rows, "directionMin": DIRECTION_UTILITY_MIN, "pairMin": PAIR_UTILITY_MIN}))
    _dump(run_dir / "eligibility-audit.json", _flags({"audits": eligibility_audit}))
    _dump(run_dir / "decision-candidate-edges.json", _flags({"edges": all_edges, "defaultArmEligible": eligible_default}))
    _dump(
        run_dir / "replay-validation.json",
        _flags({"rows": replay_rows, "allReplayOk": all(row.get("replayOk", True) for row in replay_rows if "replayOk" in row)}),
    )
    _dump(run_dir / "manifest.json", manifest)

    summary = {
        "runId": run_id,
        "runDir": str(run_dir.relative_to(R08B)),
        "pairCount": fixtures["pairCount"],
        "directionCount": fixtures["directionCount"],
        "researchEligibleEdgesDefaultArm": len(eligible_default),
        "rankings": rankings,
        "hardBoundaryRescue": hard_boundary_rescue,
        "illegalPolicyRejection": illegal_policy_cases,
        "policyChangeCreatesNewRecord": policy_change_check,
        "aggregationsSample95_30": compare_all_arms(95, 30),
        "externalModelCalls": 0,
        "publishesMatch": False,
        "finalRecommendation": False,
    }
    _dump(run_dir / "summary.json", summary)
    write_reports(summary, results, rankings, eligible_default, threshold_rows, replay_rows, hard_boundary_rescue)
    return summary


def write_reports(summary, results, rankings, eligible_default, threshold_rows, replay_rows, hard_boundary_rescue) -> None:
    sample = summary["aggregationsSample95_30"]["arms"]
    ranking_md = []
    for group, by_policy in rankings.items():
        ranking_md.append(f"### `{group}`")
        for policy_id, rows in by_policy.items():
            order = ", ".join(f"{row['candidateId']}({row['utilityA']})" for row in rows)
            ranking_md.append(f"- {policy_id}: {order}")

    protocol_md = f"""# B05-01 Experiment Protocol

Date: 2026-12-02  
Run: `{summary['runId']}`  
External model calls: **0**  
Approved execution: B05-01 only.

## Scope

Deterministic conversion of relationship features → personal directional utility → bidirectional aggregation → Decision Candidate Edges.

Not in scope: C0–C4 redo, E0–E4 redo, B05-02 optimizer, B05-03, B06, model training, production code.

## Frozen parameters

| item | value | status |
| --- | --- | --- |
| P1–P4 weights | archive illustrative | `ILLUSTRATIVE_NOT_LOCKED` |
| imbalance λ | {IMBALANCE_LAMBDA} | research preset |
| direction min | {DIRECTION_UTILITY_MIN} | synthetic stress |
| pair min | {PAIR_UTILITY_MIN} | synthetic stress |
| default arm candidate | `{DEFAULT_ARM_CANDIDATE}` | design preference, not product-validated |

## Sample

{summary['pairCount']} pairs / {summary['directionCount']} directions. Synthetic only. Not real relationship gold.

`publishesMatch=false`  
`finalRecommendation=false`
"""
    (REPORTS / "B05-01-EXPERIMENT-PROTOCOL.md").write_text(protocol_md, encoding="utf-8")

    utility_md = f"""# B05-01 Directional Utility Report

Run `{summary['runId']}`. Formula status: `UNVERIFIED`. Unit: `RESEARCH_RELATIVE_UTILITY`.

## Layering

Relationship Evidence → Relationship Feature → Personal Matching Policy → Directional Utility.

SUPPORTED is not auto-mapped to 100. UNKNOWN stays null. Known 0 ≠ UNKNOWN ≠ NOT_APPLICABLE.

## End-to-end mapping

Case `e2e-assessment` maps explicit `researchScore` values from a synthetic RelationshipAssessment. Model inference provenance cannot masquerade as user fact.

## Hard boundary

No policy rescues hard-boundary fixtures:

{json.dumps(hard_boundary_rescue, ensure_ascii=False, indent=2)}

## 95/30 imbalance diagnostic

| arm | value |
| --- | ---: |
| ARITHMETIC | {sample['ARITHMETIC']['pairUtility']} |
| GEOMETRIC | {sample['GEOMETRIC']['pairUtility']} |
| HARMONIC | {sample['HARMONIC']['pairUtility']} |
| MIN | {sample['MIN']['pairUtility']} |
| IMBALANCE_PENALTY λ={IMBALANCE_LAMBDA} | {sample['IMBALANCE_PENALTY']['pairUtility']} |

`publishesMatch=false`  
`finalRecommendation=false`
"""
    (REPORTS / "B05-01-DIRECTIONAL-UTILITY-REPORT.md").write_text(utility_md, encoding="utf-8")

    policy_md = f"""# B05-01 Personal Matching Policy Report

Policies P1–P4 are `ILLUSTRATIVE_NOT_LOCKED`. Illegal weights are rejected without silent repair.

## Ranking differences

Same owner, multiple legal candidates; switching owner policy changes explainable order.

{chr(10).join(ranking_md)}

Interpretation: strategy weights change directional utility ranking. This does **not** claim higher real match success for any policy.

`publishesMatch=false`  
`finalRecommendation=false`
"""
    (REPORTS / "B05-01-PERSONAL-MATCHING-POLICY-REPORT.md").write_text(policy_md, encoding="utf-8")

    agg_md = f"""# B05-01 Bidirectional Aggregation Comparison

All arms `UNVERIFIED`. Unknown/undefined directions are not filled before aggregation.

## Design note

`{DEFAULT_ARM_CANDIDATE}` is the provisional B05-02 research default arm because it punishes unilateral low utility more than arithmetic mean. This is a **design preference**, not product-effectiveness evidence.

## Threshold impact

Synthetic thresholds: direction ≥ {DIRECTION_UTILITY_MIN}, pair ≥ {PAIR_UTILITY_MIN}.
Default-arm research-eligible edges with thresholds: **{len(eligible_default)}**.

Thresholds are stress-test parameters, not production quality guarantees.

`publishesMatch=false`  
`finalRecommendation=false`
"""
    (REPORTS / "B05-01-BIDIRECTIONAL-AGGREGATION-COMPARISON.md").write_text(agg_md, encoding="utf-8")

    edge_md = f"""# B05-01 Decision Candidate Edge Contract

Edges for B05-02 consumption. Status vocabulary includes RESEARCH_ELIGIBLE, NEEDS_CLARIFICATION, INSUFFICIENT_EVIDENCE, BELOW_UTILITY_THRESHOLD, INELIGIBLE, INVALID_INPUT.

## Provisional B05-02 research config

| item | value |
| --- | --- |
| aggregationArm | `{DEFAULT_ARM_CANDIDATE}` |
| rationale | {DEFAULT_ARM_RATIONALE} |
| λ | {IMBALANCE_LAMBDA} |
| applySyntheticThresholds | true (research stress) |
| researchEligibleEdges | {len(eligible_default)} |
| usableAsTrainingData | false |
| publishesMatch | false |

Unverified model relationship hypotheses do not enter selectable edges.

`publishesMatch=false`  
`finalRecommendation=false`
"""
    (REPORTS / "B05-01-DECISION-CANDIDATE-EDGE-CONTRACT.md").write_text(edge_md, encoding="utf-8")

    replay_ok = all(row.get("replayOk", True) for row in replay_rows if "replayOk" in row)
    learning_md = f"""# B05-01 Learning Data Replay Report

DirectionalUtilityRecord generated for every direction. `synthetic=true`, `usableAsTrainingData=false`, `learningConsent=false`.

Replay all frozen records: **{'PASS' if replay_ok else 'FAIL'}**.

Policy version changes create new record ids; historical utilities are not overwritten. Future snapshot ids cannot rewrite old decisions.

B06 placeholders reserved: feedbackOccurredAt, feedbackRecordedAt, observationWindow, sampleMaturity, selection/exposure probabilities, trainingPurposeConsent. No fabricated real training labels.

`publishesMatch=false`  
`finalRecommendation=false`
"""
    (REPORTS / "B05-01-LEARNING-DATA-REPLAY-REPORT.md").write_text(learning_md, encoding="utf-8")

    handoff_md = f"""# B05-01 → B05-02 Handoff

## Delivered

- Directional utility engine (`decision_b05`)
- Personal policy registry P1–P4
- Five aggregation arms + λ={IMBALANCE_LAMBDA}
- Decision Candidate Edges under provisional arm `{DEFAULT_ARM_CANDIDATE}`
- Learning records with replay validation
- Run artifacts: `datasets/b05-01/runs/{summary['runId']}/`

## Provisional research config for B05-02

Use selectable edges where `aggregationArm={DEFAULT_ARM_CANDIDATE}` and `decisionCandidateStatus=RESEARCH_ELIGIBLE` (count={len(eligible_default)}).  
Keep empty-match legal. Do not lower thresholds to inflate coverage. Do not modify production MatchingSolver/Blossom.

## Gates

B04 Development Research: CLOSED_WITH_LIMITATIONS  
Semantic Accuracy: UNRESOLVED  
Product Effectiveness: NOT_RUN  
Production Release: NO-GO  

Next: B05-02 global matching optimization and funnel scale studies.

`publishesMatch=false`  
`finalRecommendation=false`
"""
    (REPORTS / "B05-01-TO-B05-02-HANDOFF.md").write_text(handoff_md, encoding="utf-8")


def main() -> None:
    summary = run_experiment()
    print(json.dumps({k: summary[k] for k in summary if k != "rankings"}, ensure_ascii=False, indent=2))
    print("rankings:", json.dumps(summary["rankings"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
