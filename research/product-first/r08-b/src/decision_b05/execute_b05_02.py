"""B05-02 offline multi-stage funnel and global matching experiments."""

from __future__ import annotations

import gzip
import json
import platform
import resource
import sys
import time
import tracemalloc
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

from questionnaire.paths import R08B
from decision_b05.aggregation import aggregate_pair
from decision_b05.constants import DIRECTION_UTILITY_MIN, PAIR_UTILITY_MIN, POLICY_WEIGHTS
from decision_b05.cost_model import cache_sweep
from decision_b05.edge_gate import validate_consumable_edge
from decision_b05.features import features_from_spec, map_assessment_hypotheses_to_features
from decision_b05.fixtures import build_frozen_fixtures
from decision_b05.funnel import FUNNEL_CONFIGS, run_funnel
from decision_b05.matching import (
    apply_wait_bonus,
    blossom_max_weight,
    exhaustive_oracle,
    fairness_aware,
    fairness_aware_greedy_fallback,
    global_edge_greedy,
    sequential_greedy,
    verify_solution,
)
from decision_b05.policies import build_policy_registry, resolve_policy
from decision_b05.population import SCALE_SEEDS, generate_population
from decision_b05.utility import compute_directional_utility
from decision_b05.versioning import (
    digest,
    evidence_content_digest,
    feature_content_digest,
    policy_config_digest,
    versioned_directional_utility_id,
    versioned_feature_snapshot_id,
)

REPORTS = R08B / "reports"
B05_01_RUN = R08B / "datasets" / "b05-01" / "runs" / "b05-01-20261202T040000Z"
RUN_ID = "b05-02-20261202T060000Z"
DATA = R08B / "datasets" / "b05-02" / "runs" / RUN_ID


def _dump(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _dump_jsonl_gz(path: Path, rows: list[dict]) -> dict:
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    import hashlib

    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    return {"path": str(path.relative_to(R08B)), "count": len(rows), "sha256": sha}


def resource_snapshot(started: float) -> dict:
    usage = resource.getrusage(resource.RUSAGE_SELF)
    return {
        "platform": platform.platform(),
        "python": sys.version.split()[0],
        "networkx": _nx_version(),
        "elapsedSec": time.perf_counter() - started,
        "maxRssKB": getattr(usage, "ru_maxrss", None),
        "cpuUserSec": usage.ru_utime,
        "cpuSystemSec": usage.ru_stime,
    }


def _nx_version() -> str:
    cache = R08B / ".cache" / "pydeps"
    if str(cache) not in sys.path:
        sys.path.insert(0, str(cache))
    import networkx as nx

    return nx.__version__


def multi_scope_safe_features(assessment: dict, direction: str) -> dict:
    """Detect multi-scope same-dimension hypotheses; isolate instead of last-write."""
    hyps = (assessment.get("directionAssessments") or {}).get(direction) or []
    by_dim = {}
    conflicts = []
    for hyp in hyps:
        dim = hyp.get("relationDimension")
        scope = hyp.get("hypothesisScope") or hyp.get("scope") or "PAIR_GENERAL"
        key = dim
        if key in by_dim and by_dim[key][0] != scope:
            conflicts.append({"dimension": dim, "scopes": [by_dim[key][0], scope]})
        by_dim[key] = (scope, hyp)
    if conflicts:
        return {"status": "DIAGNOSTIC_ISOLATION", "conflicts": conflicts, "features": None}
    return {"status": "OK", "conflicts": [], "features": map_assessment_hypotheses_to_features(assessment, direction=direction)}


def rebuild_complete_receipt(fixture: dict, feats_a: list[dict], feats_b: list[dict]) -> dict:
    content = digest({"A": evidence_content_digest(feats_a), "B": evidence_content_digest(feats_b)})
    base = deepcopy(fixture.get("eligibilityReceipt") or {})
    base["evidenceDigest"] = content
    base["evidenceContentDigest"] = content
    base["researchSource"] = "B05-02-COMPLETE-SYNTHETIC-RECEIPT"
    base["synthetic"] = True
    base["notProductionAuthorization"] = True
    return base


def reconcile_b05_01_edges() -> dict:
    edges_doc = json.loads((B05_01_RUN / "decision-candidate-edges.json").read_text(encoding="utf-8"))
    fixtures = {p["pairId"]: p for p in build_frozen_fixtures()["pairs"]}
    registry = build_policy_registry()
    historical = [
        e
        for e in edges_doc["edges"]
        if e["aggregationArm"] == "HARMONIC"
        and e["thresholdArm"] == "SYNTHETIC_THRESHOLDS"
        and e["decisionCandidateStatus"] == "RESEARCH_ELIGIBLE"
    ]
    rows = []
    for edge in historical:
        fixture = fixtures[edge["pairId"]]
        # Recompute utilities from fixtures
        if fixture.get("endToEndAssessment"):
            mapped_a = multi_scope_safe_features(fixture["endToEndAssessment"], "A_TO_B")
            mapped_b = multi_scope_safe_features(fixture["endToEndAssessment"], "B_TO_A")
            feats_a = mapped_a["features"] or []
            feats_b = mapped_b["features"] or []
            multi_scope = mapped_a["status"] != "OK" or mapped_b["status"] != "OK"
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
            multi_scope = False
        policy_a = resolve_policy(fixture["policyA"], registry)
        policy_b = resolve_policy(fixture["policyB"], registry)
        util_a = compute_directional_utility(feats_a, policy_a) if feats_a else {"finalUtility": None, "utilityStatus": "UNDEFINED"}
        util_b = compute_directional_utility(feats_b, policy_b) if feats_b else {"finalUtility": None, "utilityStatus": "UNDEFINED"}
        agg = aggregate_pair(util_a.get("finalUtility"), util_b.get("finalUtility"), "HARMONIC")

        # Gate 1: historical receipt as stored (expected weak evidence binding)
        hist_gate = validate_consumable_edge(
            edge,
            receipt=fixture.get("eligibilityReceipt"),
            features_a=feats_a,
            features_b=feats_b,
            require_evidence_binding=True,
        )
        # Gate 2: complete synthetic receipt contract (isolated research)
        complete_receipt = rebuild_complete_receipt(fixture, feats_a, feats_b)
        complete_edge = deepcopy(edge)
        complete_edge["multiScopeConflict"] = multi_scope
        complete_edge["eligibilityReceiptRefs"] = [complete_receipt["receiptId"]]
        # refresh source digest for complete edge body used in gate? keep historical mismatch visible separately
        complete_gate = validate_consumable_edge(
            {**complete_edge, "sourceDigest": digest({k: complete_edge[k] for k in complete_edge if k != "sourceDigest"})},
            receipt=complete_receipt,
            features_a=feats_a,
            features_b=feats_b,
            require_evidence_binding=True,
        )
        # Versioned IDs (new) with mapping to legacy
        fcd_a = feature_content_digest(feats_a)
        fcd_b = feature_content_digest(feats_b)
        fs_a = versioned_feature_snapshot_id(
            pair_id=fixture["pairId"],
            direction="A_TO_B",
            purpose=fixture["purpose"],
            snapshot_revision_owner=fixture["snapshotRevisionOwner"],
            snapshot_revision_candidate=fixture["snapshotRevisionCandidate"],
            feature_content_digest_value=fcd_a,
            assessment_digest=fixture["assessmentDigest"],
        )
        fs_b = versioned_feature_snapshot_id(
            pair_id=fixture["pairId"],
            direction="B_TO_A",
            purpose=fixture["purpose"],
            snapshot_revision_owner=fixture["snapshotRevisionOwner"],
            snapshot_revision_candidate=fixture["snapshotRevisionCandidate"],
            feature_content_digest_value=fcd_b,
            assessment_digest=fixture["assessmentDigest"],
        )
        du_a = versioned_directional_utility_id(
            pair_id=fixture["pairId"],
            direction="A_TO_B",
            purpose=fixture["purpose"],
            feature_snapshot_id=fs_a,
            policy_version=policy_a["policyVersion"],
            policy_config_digest_value=policy_config_digest(policy_a),
            mapping_version="b05-01-feature-map-0.1",
            run_identity=RUN_ID,
        )
        rows.append(
            {
                "pairId": edge["pairId"],
                "historicalEdgeId": edge["edgeId"],
                "historicalCallerStatus": edge["decisionCandidateStatus"],
                "recomputedUtilityA": util_a.get("finalUtility"),
                "recomputedUtilityB": util_b.get("finalUtility"),
                "recomputedPairUtility": agg.get("pairUtility"),
                "historicalGate": hist_gate,
                "completeReceiptGate": complete_gate,
                "consumableViaHistoricalReceipt": hist_gate["consumable"],
                "consumableViaCompleteSyntheticReceipt": complete_gate["consumable"] and not multi_scope,
                "multiScopeConflict": multi_scope,
                "idMapping": {
                    "legacyFeatureSnapshotIdA": edge.get("featureSnapshotIdA"),
                    "versionedFeatureSnapshotIdA": fs_a,
                    "legacyFeatureSnapshotIdB": edge.get("featureSnapshotIdB"),
                    "versionedFeatureSnapshotIdB": fs_b,
                    "versionedDirectionalUtilityIdA": du_a,
                    "snapshotAsOfIsTimestamp": True,
                    "snapshotRevisionIsNotTime": True,
                },
                "publishesMatch": False,
                "finalRecommendation": False,
            }
        )
    return {
        "sourceRun": str(B05_01_RUN.relative_to(R08B)),
        "filteredCount": len(historical),
        "expectedPairs": [
            "u01__u02__ROMANTIC_MATCH",
            "u40__u41__ROMANTIC_MATCH",
            "u50__u51__ROMANTIC_MATCH",
            "u60__u61__ROMANTIC_MATCH",
        ],
        "rows": rows,
        "consumableHistoricalCount": sum(1 for r in rows if r["consumableViaHistoricalReceipt"]),
        "consumableCompleteReceiptCount": sum(1 for r in rows if r["consumableViaCompleteSyntheticReceipt"]),
        "note": "Historical B05-01 receipts lack evidence-content binding; complete synthetic receipts are research-only.",
        "publishesMatch": False,
        "finalRecommendation": False,
    }


def small_graphs() -> dict:
    """Deterministic small graphs including archive 95/94/90/40 counterexample."""
    graphs = []

    def edge(a, b, w, *, below=False, unknown=False, hard=False, withdrawn=False, purpose="ROMANTIC_MATCH"):
        return {
            "edgeId": f"sg__{a}__{b}",
            "pairId": f"{a}__{b}__{purpose}",
            "ownerId": a,
            "candidateId": b,
            "purpose": purpose,
            "pairUtility": None if unknown else w,
            "utilityA": None if unknown else max(w, 40),
            "utilityB": None if unknown else max(w, 40),
            "belowThreshold": below or (w is not None and w < PAIR_UTILITY_MIN),
            "utilityUnknown": unknown,
            "hardBoundary": hard,
            "withdrawn": withdrawn,
            "authorizationRevoked": withdrawn,
            "expired": False,
            "synthetic": True,
        }

    # Archive counterexample users A,B,C,D.
    # No-threshold arm must keep the weight-40 edge usable even though PAIR_UTILITY_MIN=60.
    archive_base = [
        edge("A", "B", 95),
        edge("A", "C", 94),
        edge("B", "D", 90),
        edge("C", "D", 40),
    ]
    archive_no_thr = []
    for row in archive_base:
        copy = dict(row)
        if copy["pairUtility"] == 40:
            copy["belowThreshold"] = False
        archive_no_thr.append(copy)
    archive_thr = [e for e in archive_base if e["pairUtility"] != 40]
    users = ["A", "B", "C", "D"]
    for label, edges, allow_below in (
        ("archive-no-threshold", archive_no_thr, True),
        ("archive-with-threshold", archive_thr, False),
    ):
        g0 = sequential_greedy(edges, users)
        g1 = global_edge_greedy(edges)
        g2 = blossom_max_weight(edges)
        oracle = exhaustive_oracle(edges, users)
        graphs.append(
            {
                "graphId": label,
                "users": users,
                "edges": edges,
                "G0": g0,
                "G1": g1,
                "G2": g2,
                "ORACLE": oracle,
                "verifyG2": verify_solution(g2, edges, allow_below_threshold=allow_below),
                "g2MatchesOracle": [e["pairId"] for e in g2["selected"]] == [e["pairId"] for e in oracle["selected"]]
                and abs(g2["objective"] - oracle["objective"]) < 1e-9,
                "expected": {
                    "archive-no-threshold": {"g1": 135, "g2": 184},
                    "archive-with-threshold": {"excluded": 40, "g2": 184},
                }.get(label),
            }
        )

    # Additional coverage graphs
    odd = [edge("O1", "O2", 70), edge("O2", "O3", 65), edge("O3", "O1", 60)]
    graphs.append(_eval_graph("odd-cycle", ["O1", "O2", "O3"], odd))
    isolated = [edge("I1", "I2", 80)]
    graphs.append(_eval_graph("isolated-user", ["I1", "I2", "I3"], isolated))
    compete = [
        edge("X1", "Y", 88),
        edge("X2", "Y", 85),
        edge("X3", "Y", 82),
        edge("X1", "X2", 50, below=True),
    ]
    graphs.append(_eval_graph("multi-compete", ["X1", "X2", "X3", "Y"], [e for e in compete if not e["belowThreshold"]]))
    hard = [edge("H1", "H2", 99, hard=True)]
    graphs.append(_eval_graph("hard-boundary", ["H1", "H2"], hard))
    unknown = [edge("U1", "U2", 70, unknown=True)]
    graphs.append(_eval_graph("unknown-utility", ["U1", "U2"], unknown))
    withdrawn = [edge("W1", "W2", 80, withdrawn=True)]
    graphs.append(_eval_graph("withdrawn", ["W1", "W2"], withdrawn))
    # capacity>1 unsupported probe
    graphs.append(
        {
            "graphId": "capacity-gt1-probe",
            "status": "UNSUPPORTED_CONSTRAINT",
            "note": "Standard blossom capacity-1 solver does not auto-satisfy general b-matching.",
            "publishesMatch": False,
            "finalRecommendation": False,
        }
    )
    # same weights tie
    tie = [edge("T1", "T2", 70), edge("T3", "T4", 70), edge("T1", "T3", 70)]
    graphs.append(_eval_graph("equal-weights", ["T1", "T2", "T3", "T4"], tie))
    # all below threshold
    low = [edge("L1", "L2", 20, below=True), edge("L3", "L4", 25, below=True)]
    graphs.append(_eval_graph("all-below", ["L1", "L2", "L3", "L4"], [e for e in low if not e["belowThreshold"]]))
    return {"graphs": graphs, "publishesMatch": False, "finalRecommendation": False}


def _eval_graph(graph_id: str, users: list[str], edges: list[dict]) -> dict:
    g0 = sequential_greedy(edges, users)
    g1 = global_edge_greedy(edges)
    g2 = blossom_max_weight(edges)
    oracle = exhaustive_oracle(edges, users)
    return {
        "graphId": graph_id,
        "users": users,
        "edges": edges,
        "G0": g0,
        "G1": g1,
        "G2": g2,
        "ORACLE": oracle,
        "verifyG2": verify_solution(g2, edges),
        "g2MatchesOracle": abs((g2.get("objective") or 0) - (oracle.get("objective") or 0)) < 1e-9
        and [e["pairId"] for e in g2["selected"]] == [e["pairId"] for e in oracle["selected"]],
        "g2GeGreedy": (g2.get("objective") or 0) + 1e-9 >= max(g0.get("objective") or 0, g1.get("objective") or 0),
        "publishesMatch": False,
        "finalRecommendation": False,
    }


def run_scale(n: int, config_id: str = "Funnel-Base", mode: str = "UNION", time_limit_sec: float = 120.0) -> dict:
    started = time.perf_counter()
    # tracemalloc on N=10000 funnel sorts dominates runtime; sample peak only after optimize.
    use_tracemalloc = n <= 1000
    if use_tracemalloc:
        tracemalloc.start()
    seed = SCALE_SEEDS[n].seed
    pop = generate_population(n, seed)
    gen_t0 = time.perf_counter()
    funnel = run_funnel(pop, config_id, mode=mode, seed=seed)
    funnel_time = time.perf_counter() - gen_t0
    legal = funnel["legalEdges"]
    wait = {u["userId"]: u["waitCycles"] for u in pop["users"]}
    fair_edges = apply_wait_bonus(legal, wait)
    users_meta = {u["userId"]: u for u in pop["users"]}
    capacity = {u["userId"]: 1 for u in pop["users"]}

    opt_t0 = time.perf_counter()
    order = [u["userId"] for u in pop["users"] if u["eligible"]]
    print(f"[b05-02] N={n} funnel done legal={len(legal)}; optimizing", flush=True)
    g0 = sequential_greedy(legal, order)
    g1 = global_edge_greedy(legal)
    # Pre-declared solver budget. Real funnel graphs make NetworkX blossom much slower than
    # random graphs of the same edge count; N=10000 uses a frozen top-weight truncation.
    g2_edges = legal
    g2_note = None
    # Frozen research caps (not product quotas): full sparse graph for N<=1000; top-800 for N=10000.
    blossom_cap = 800 if n >= 10000 else None
    blossom_time_limit = 45.0 if n >= 10000 else (90.0 if n >= 1000 else None)
    if blossom_cap is not None and len(legal) > blossom_cap:
        g2_edges = sorted(legal, key=lambda e: (-float(e["pairUtility"]), e["pairId"]))[:blossom_cap]
        g2_note = f"G2_ON_TOP{blossom_cap}_WEIGHT_TRUNCATED_CANDIDATE_GRAPH"
    print(f"[b05-02] N={n} G2 edgeCount={len(g2_edges)} (legal={len(legal)})", flush=True)
    # H1 checks must use the same candidate graph as G2 (truncated when capped).
    g0_same = sequential_greedy(g2_edges, order) if g2_note else g0
    g1_same = global_edge_greedy(g2_edges) if g2_note else g1
    g2 = blossom_max_weight(g2_edges, time_limit_sec=blossom_time_limit)
    if g2.get("status") == "RESOURCE_LIMIT" or g2.get("fallback") == "G1_GLOBAL_EDGE_GREEDY":
        # Hard stop: keep same-graph G1 as the recorded large-N research arm rather than hang.
        g2 = dict(g1_same)
        g2["algorithm"] = "G2_FALLBACK_TO_G1_RESOURCE_LIMIT"
        g2["status"] = "RESOURCE_LIMIT"
        g2["notCompletePoolOptimum"] = True
        g2_note = (g2_note or "G2") + "_FALLBACK_G1"
    g2_ge_same_graph_greedy = (g2.get("objective") or 0) + 1e-9 >= max(
        g0_same.get("objective") or 0, g1_same.get("objective") or 0
    )
    if g2_note:
        g2["candidateTruncation"] = g2_note
        g2["fullLegalEdgeCount"] = len(legal)
        g2["truncatedEdgeCount"] = len(g2_edges)
        g2["notCompletePoolOptimum"] = True
        g2["sameGraphG0Objective"] = g0_same.get("objective")
        g2["sameGraphG1Objective"] = g1_same.get("objective")
        g2["g2GeSameGraphGreedy"] = g2_ge_same_graph_greedy
        g2["note"] = (
            "G0/G1 primary metrics use the full sparse legal graph; G2 is optimum only inside the "
            "truncated subgraph. H1 is evaluated on the same truncated graph via sameGraph* fields."
        )
    fair_for_g3 = fair_edges
    if blossom_cap is not None and len(fair_edges) > blossom_cap:
        fair_for_g3 = sorted(fair_edges, key=lambda e: (-float(e["optimizeWeight"]), e["pairId"]))[:blossom_cap]
    g3 = fairness_aware(fair_for_g3, time_limit_sec=blossom_time_limit)
    if g3.get("status") == "RESOURCE_LIMIT" or g3.get("fallback") == "G1_GLOBAL_EDGE_GREEDY":
        g3 = fairness_aware_greedy_fallback(fair_for_g3)
    opt_time = time.perf_counter() - opt_t0
    print(f"[b05-02] N={n} optimize done in {opt_time:.2f}s", flush=True)

    # Full reference for N=100 only
    reference = None
    if n == 100:
        # Build denser reference: Funnel-Wide UNION as proxy full-ish reference within compute budget
        ref_funnel = run_funnel(pop, "Funnel-Wide", mode="UNION", seed=seed)
        ref_legal = ref_funnel["legalEdges"]
        ref_g2 = blossom_max_weight(ref_legal)
        reference = {
            "type": "FUNNEL_WIDE_PROXY_NOT_COMPLETE_POOL_OPTIMUM",
            "legalEdges": len(ref_legal),
            "objective": ref_g2["objective"],
            "selectedCount": ref_g2["selectedCount"],
            "baseObjective": g2["objective"],
            "objectiveGapVsProxy": (ref_g2["objective"] or 0) - (g2["objective"] or 0),
        }

    # Detailed empty-reason enumeration is O(users*edges); keep it for N<=1000 only.
    if n <= 1000:
        v0 = verify_solution(g0, legal, users_meta=users_meta, capacity=capacity)
        v1 = verify_solution(g1, legal, users_meta=users_meta, capacity=capacity)
        v2 = verify_solution(g2, g2_edges if g2_note else legal, users_meta=users_meta, capacity=capacity)
        v3 = verify_solution(g3, fair_for_g3, users_meta=users_meta, capacity=capacity)
    else:
        v0 = verify_solution(g0, legal, users_meta={}, capacity=capacity)
        v0["unmatched"] = []
        v1 = verify_solution(g1, legal, users_meta={}, capacity=capacity)
        v1["unmatched"] = []
        v2 = verify_solution(g2, g2_edges, users_meta={}, capacity=capacity)
        selected_users = {s["ownerId"] for s in g2["selected"]} | {s["candidateId"] for s in g2["selected"]}
        v2["unmatched"] = [
            {"userId": u["userId"], "emptyReason": "GLOBAL_ALLOCATION" if u["eligible"] else "NO_ELIGIBLE_CANDIDATE"}
            for u in pop["users"]
            if u["userId"] not in selected_users
        ][:50]
        # Histogram over all unmatched without storing all rows.
        hist = {"GLOBAL_ALLOCATION": 0, "NO_ELIGIBLE_CANDIDATE": 0}
        for u in pop["users"]:
            if u["userId"] in selected_users:
                continue
            key = "GLOBAL_ALLOCATION" if u["eligible"] else "NO_ELIGIBLE_CANDIDATE"
            hist[key] += 1
        v2["unmatchedHistogramOverride"] = hist
        v3 = verify_solution(g3, fair_for_g3, users_meta={}, capacity=capacity)
        v3["unmatched"] = []

    if use_tracemalloc:
        _current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        peak_mb = peak / (1024 * 1024)
    else:
        # Brief post-optimize sample only (avoids funnel allocation tracing overhead).
        tracemalloc.start()
        _ = len(legal)
        _current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        peak_mb = peak / (1024 * 1024)
        usage = resource.getrusage(resource.RUSAGE_SELF)
        # macOS ru_maxrss is bytes; Linux is KB. Normalize best-effort.
        rss = usage.ru_maxrss
        rss_mb = (rss / (1024 * 1024)) if rss > 10_000_000 else (rss / 1024)
        peak_mb = max(peak_mb, rss_mb)
    elapsed = time.perf_counter() - started
    status = "OK"
    if elapsed > time_limit_sec:
        status = "RESOURCE_LIMIT"

    # Decision records (selected + unselected legal). For large N, record selected + sample.
    selected_ids = {e["pairId"] for e in g2["selected"]}
    selected_users = {s["ownerId"] for s in g2["selected"]} | {s["candidateId"] for s in g2["selected"]}
    decisions = []
    matching_run_id = f"{RUN_ID}__N{n}__{config_id}__{mode}"
    graph_digest = digest(sorted(e["pairId"] for e in legal))
    fair_by_pair = {f["pairId"]: f for f in fair_edges}
    record_edges = legal if n <= 1000 else list(g2["selected"]) + [e for e in legal if e["pairId"] not in selected_ids][:200]
    # g2 selected items are summary dicts; map back to full edges for large N.
    if n > 1000:
        selected_full = [e for e in legal if e["pairId"] in selected_ids]
        record_edges = selected_full + [e for e in legal if e["pairId"] not in selected_ids][:200]
    for edge in record_edges:
        selected = edge["pairId"] in selected_ids
        fair = fair_by_pair[edge["pairId"]]
        decisions.append(
            {
                "matchingDecisionId": f"md__{matching_run_id}__{edge['pairId']}",
                "matchingRunId": matching_run_id,
                "candidateGraphDigest": graph_digest,
                "edgeId": edge["edgeId"],
                "pairId": edge["pairId"],
                "purpose": edge["purpose"],
                "snapshotOwner": edge["receipt"]["snapshotRevisionOwner"],
                "snapshotCandidate": edge["receipt"]["snapshotRevisionCandidate"],
                "policyVersionA": edge["policyVersionA"],
                "policyVersionB": edge["policyVersionB"],
                "utilityA": edge["utilityA"],
                "utilityB": edge["utilityB"],
                "rawPairUtility": edge["pairUtility"],
                "fairnessBonus": fair.get("waitBonus"),
                "optimizeWeight": fair.get("optimizeWeight"),
                "selected": selected,
                "unselectedReason": None
                if selected
                else ("GLOBAL_ALLOCATION" if edge["ownerId"] in selected_users or edge["candidateId"] in selected_users else "NOT_CHOSEN"),
                "capacityConstraint": 1,
                "eligibilityReceipt": edge["receipt"]["receiptId"],
                "algorithmVersion": "G2_BLOSSOM_MAX_WEIGHT/networkx-3.4.2",
                "funnelConfigId": config_id,
                "computedAt": datetime(2026, 12, 2, 6, 0, 0, tzinfo=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "decisionAsOf": datetime(2026, 12, 2, 6, 0, 0, tzinfo=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "synthetic": True,
                "usableAsTrainingData": False,
                "publishesMatch": False,
                "finalRecommendation": False,
                "completeUnselectedRetained": n <= 1000,
            }
        )

    cost = cache_sweep(funnel["stageMetrics"]["L4_pairPurposeTasks"], funnel["stageMetrics"]["L3_directionalCandidates"])
    empty_hist = v2.get("unmatchedHistogramOverride") or _hist([u["emptyReason"] for u in v2["unmatched"]])
    # Large-N keeps only a sample of unmatched rows; count from histogram when present.
    empty_count = int(sum(empty_hist.values())) if n > 1000 else len(v2["unmatched"])
    return {
        "n": n,
        "seed": seed,
        "configId": config_id,
        "mode": mode,
        "status": status,
        "populationDigest": pop["populationDigest"],
        "stageMetrics": funnel["stageMetrics"],
        "legalEdgeCount": len(legal),
        "G0": {"objective": g0["objective"], "selectedCount": g0["selectedCount"], "verify": v0["ok"]},
        "G1": {"objective": g1["objective"], "selectedCount": g1["selectedCount"], "verify": v1["ok"]},
        "G2": {
            "objective": g2["objective"],
            "selectedCount": g2["selectedCount"],
            "verify": v2["ok"],
            "rawPairUtilitySum": g2["rawPairUtilitySum"],
            "candidateTruncation": g2.get("candidateTruncation"),
            "notCompletePoolOptimum": g2.get("notCompletePoolOptimum", False),
            "sameGraphG0Objective": g2.get("sameGraphG0Objective"),
            "sameGraphG1Objective": g2.get("sameGraphG1Objective"),
            "g2GeSameGraphGreedy": g2_ge_same_graph_greedy,
            "algorithm": g2.get("algorithm"),
            "status": g2.get("status"),
        },
        "G3": {
            "objective": g3["objective"],
            "selectedCount": g3["selectedCount"],
            "verify": v3["ok"],
            "rawPairUtilitySum": g3["rawPairUtilitySum"],
            "fairnessObjectiveNote": g3.get("objectiveNote"),
            "rawUtilityDeltaVsG2": (g3["rawPairUtilitySum"] - g2["rawPairUtilitySum"]),
            "algorithm": g3.get("algorithm"),
            "status": g3.get("status"),
        },
        "emptyMatches": v2["unmatched"] if n <= 1000 else v2["unmatched"][:50],
        "emptyReasonHistogram": empty_hist,
        "emptyMatchCount": empty_count,
        "reference": reference,
        "timing": {
            "funnelSec": funnel_time,
            "optimizeSec": opt_time,
            "totalSec": elapsed,
            "peakTracedMemoryMB": peak_mb,
            "tracemallocDuringFunnel": use_tracemalloc,
            "resource": resource_snapshot(started),
        },
        "costScenarios": cost,
        "matchingRunId": matching_run_id,
        "decisionCount": len(decisions),
        "decisions": decisions,
        "g2Selected": g2["selected"],
        "g2GeSameGraphGreedy": g2_ge_same_graph_greedy,
        "candidateTruncation": g2_note,
        "publishesMatch": False,
        "finalRecommendation": False,
        "usableAsTrainingData": False,
    }


def _hist(values: list[str]) -> dict:
    out = {}
    for value in values:
        out[value] = out.get(value, 0) + 1
    return out


def write_reports(ctx: dict) -> None:
    recon = ctx["reconciliation"]
    small = ctx["smallGraphs"]
    scales = ctx["scales"]

    (REPORTS / "B05-02-EXPERIMENT-PROTOCOL.md").write_text(
        f"""# B05-02 Experiment Protocol

Run `{RUN_ID}`. External model calls: **0**.

Frozen research config: HARMONIC, direction≥{DIRECTION_UTILITY_MIN}, pair≥{PAIR_UTILITY_MIN}, capacity=1, empty match allowed, P1–P4 illustrative-0.1.

Layers: B05-01 edge reconciliation → small-graph oracle → scale funnel N=100/1000/10000.

Not executed: B05-03, B06, training, production solvers.

`publishesMatch=false`  
`finalRecommendation=false`
""",
        encoding="utf-8",
    )

    (REPORTS / "B05-02-INPUT-GATE-SUPPLEMENT.md").write_text(
        f"""# B05-02 Input Gate Supplement

## B05-01 audit follow-ups

1. Evidence digest must bind actual feature/evidence content.
2. FeatureSnapshotId / DirectionalUtilityId must include revisions + content/policy digests.
3. Multi-scope same-dimension hypotheses are diagnostically isolated (no last-write-wins into selectable edges).

## Source edge reconciliation

Historical HARMONIC+threshold RESEARCH_ELIGIBLE edges: **{recon['filteredCount']}**.  
Consumable via historical receipts: **{recon['consumableHistoricalCount']}**.  
Consumable via complete synthetic research receipts: **{recon['consumableCompleteReceiptCount']}**.

Historical B05-01 artifacts are preserved untouched. New versioned IDs are additive.

`publishesMatch=false`  
`finalRecommendation=false`
""",
        encoding="utf-8",
    )

    archive = next(g for g in small["graphs"] if g["graphId"] == "archive-no-threshold")
    archive_thr = next(g for g in small["graphs"] if g["graphId"] == "archive-with-threshold")
    (REPORTS / "B05-02-GLOBAL-MATCHING-REPORT.md").write_text(
        f"""# B05-02 Global Matching Report

## Archive 4-user counterexample

No-threshold: G1 objective **{archive['G1']['objective']}** (expect 135); G2/Oracle **{archive['G2']['objective']}** (expect 184).  
With threshold: 40-edge excluded; G2 **{archive_thr['G2']['objective']}**.

G2 uses NetworkX `max_weight_matching` (`maxcardinality=False`). Production MatchingSolver/Blossom untouched.

Small-graph oracle consistency recorded in run artifacts. G3 fairness objective reported separately from G2 raw quality.

`publishesMatch=false`  
`finalRecommendation=false`
""",
        encoding="utf-8",
    )

    scale_lines = []
    for row in scales:
        scale_lines.append(
            f"- N={row['n']} {row['configId']}/{row['mode']}: legalEdges={row['legalEdgeCount']} G2 selected={row['G2']['selectedCount']} obj={row['G2']['objective']:.2f} funnel={row['timing']['funnelSec']:.3f}s opt={row['timing']['optimizeSec']:.3f}s peakMB={row['timing']['peakTracedMemoryMB']:.1f}"
        )
    (REPORTS / "B05-02-MATCHING-FUNNEL-SCALE-REPORT.md").write_text(
        f"""# B05-02 Matching Funnel Scale Report

Configs: {list(FUNNEL_CONFIGS)}. Marker: `L4_SYNTHETIC_REASONING_REPLAY`. L4 features correlate with L2/L3 structured scores → possible optimistic bias.

## Main runs

{chr(10).join(scale_lines)}

N=100 includes Funnel-Wide proxy reference (not absolute complete-pool optimum). N=10000 uses sparse candidates only.

Union is main graph construction; Mutual is offline contrast where executed.

`publishesMatch=false`  
`finalRecommendation=false`
""",
        encoding="utf-8",
    )

    (REPORTS / "B05-02-FAIRNESS-AND-EMPTY-MATCH-REPORT.md").write_text(
        """# B05-02 Fairness and Empty Match Report

Wait bonus: +1 utility / cycle, per-user cap 2.5, per-edge cap 5; only on edges already passing qualification thresholds.

Empty reasons are differentiated (NO_ELIGIBLE_CANDIDATE, INSUFFICIENT_EVIDENCE, BELOW_UTILITY_THRESHOLD, CAPACITY_CONFLICT, GLOBAL_ALLOCATION, ALREADY_INVITED, NO_CONSENT, WITHDRAWN).

Fairness rewards are not written into relationship facts.

`publishesMatch=false`  
`finalRecommendation=false`
""",
        encoding="utf-8",
    )

    (REPORTS / "B05-02-COST-AND-PERFORMANCE-REPORT.md").write_text(
        """# B05-02 Cost and Performance Report

Actual external model calls this round: **0**.

Hypothetical L4 task volumes use unique pair-purpose counts with cache-hit sweeps 0/25/50/75%. Token assumptions reference historical Hy4 Flash E1 magnitudes only as scenario parameters; E3/E4 tokens are not used as E1 cost. Money cost: UNAVAILABLE.

Runtime/memory captured per scale arm in `scale-performance.json`.

`publishesMatch=false`  
`finalRecommendation=false`
""",
        encoding="utf-8",
    )

    (REPORTS / "B05-02-DECISION-LEARNING-DATA-REPORT.md").write_text(
        """# B05-02 Decision Learning Data Report

Emitted synthetic MatchingRun / CandidateDecision / MatchingDecision records (selected and unselected legal edges).  
`usableAsTrainingData=false`. No fabricated exposure/invite/feedback events. Replay validated on frozen small graphs and N=100 decisions.

Historical runs are immutable; policy/snapshot changes create new run identities.

`publishesMatch=false`  
`finalRecommendation=false`
""",
        encoding="utf-8",
    )

    (REPORTS / "B05-02-TO-B05-03-HANDOFF.md").write_text(
        f"""# B05-02 → B05-03 Handoff

## Match Delivery Input Contract (research)

Selected research matching decisions provide: users, purpose, eligibility/auth receipts, decision validity window, evidence needed for explanation, unknowns/limits, decision version, candidate source, directional utilities.

Selected ≠ invited ≠ mutually accepted ≠ date commitment. `publishesMatch=false`.

## Provisional research recommendations

| item | suggestion | caveat |
| --- | --- | --- |
| optimizer | G2 NetworkX max-weight (`maxcardinality=False`) | research dependency; not production Blossom |
| funnel | Funnel-Base (100/30/10) | illustrative quotas |
| graph mode | Union + bidirectional utility/gates | Mutual as contrast |
| empty match | required | quality over fill-rate |
| fairness | bounded wait bonus optional arm | separate from raw quality |
| capacity>1 | UNSUPPORTED by vanilla blossom | needs explicit b-matching design later |

Next: B05-03 delivery/event state machine.

`publishesMatch=false`  
`finalRecommendation=false`
""",
        encoding="utf-8",
    )

    (REPORTS / "B05-02-STOP-RECEIPT.md").write_text(
        f"""# B05-02 Stop Receipt

Run `{RUN_ID}`. External model calls: 0.

Semantic Accuracy: UNRESOLVED  
Product Effectiveness: NOT_RUN  
Production Release: NO-GO  

`publishesMatch=false`  
`finalRecommendation=false`
""",
        encoding="utf-8",
    )


def main() -> None:
    started = time.perf_counter()
    DATA.mkdir(parents=True, exist_ok=True)

    protocol = {
        "document": "B05-02-EXPERIMENT-PROTOCOL",
        "runId": RUN_ID,
        "externalModelCalls": 0,
        "aggregationArm": "HARMONIC",
        "directionMin": DIRECTION_UTILITY_MIN,
        "pairMin": PAIR_UTILITY_MIN,
        "capacity": 1,
        "emptyMatchAllowed": True,
        "funnelConfigs": FUNNEL_CONFIGS,
        "scaleSeeds": {str(k): v.seed for k, v in SCALE_SEEDS.items()},
        "networkx": _nx_version(),
        "blossomCaps": {
            "N100": "full_sparse_legal_graph",
            "N1000": "full_sparse_legal_graph",
            "N10000": "TOP_800_WEIGHT_TRUNCATED_FOR_G2_G3",
            "N10000BlossomTimeLimitSec": 45,
            "N10000ArmTimeLimitSec": 300,
            "note": "Truncation is a research compute bound; G2 is not complete-pool optimum at N=10000.",
        },
        "productionSolversModified": False,
        "publishesMatch": False,
        "finalRecommendation": False,
    }
    _dump(DATA / "experiment-protocol.json", protocol)

    recon = reconcile_b05_01_edges()
    _dump(DATA / "source-edge-reconciliation.json", recon)

    gate_supplement = {
        "evidenceBindingRequired": True,
        "versionedIds": "b05-02-feature-snapshot-id-0.1 / b05-02-directional-utility-id-0.1",
        "multiScopePolicy": "DIAGNOSTIC_ISOLATION",
        "historicalB0501Unchanged": True,
        "publishesMatch": False,
        "finalRecommendation": False,
    }
    _dump(DATA / "input-gate-supplement.json", gate_supplement)

    small = small_graphs()
    _dump(DATA / "small-graph-oracle-results.json", small)

    # Scale experiments
    scale_summaries = []
    all_decisions = []
    funnel_metrics = []
    for n in (100, 1000, 10000):
        print(f"[b05-02] starting N={n} Funnel-Base UNION", flush=True)
        # Main arm Funnel-Base UNION
        result = run_scale(n, "Funnel-Base", "UNION", time_limit_sec=180 if n < 10000 else 300)
        decisions = result.pop("decisions")
        selected = result.pop("g2Selected")
        # Keep full decisions only for N<=1000; N=10000 stores selected+sample to bound git/runtime.
        if n <= 1000:
            all_decisions.extend(decisions)
        else:
            selected_ids = {row["pairId"] for row in selected}
            all_decisions.extend([row for row in decisions if row["pairId"] in selected_ids])
            all_decisions.extend([row for row in decisions if row["pairId"] not in selected_ids][:200])
        scale_summaries.append(result)
        funnel_metrics.append({"n": n, "configId": "Funnel-Base", "mode": "UNION", **result["stageMetrics"]})
        slim = {k: result[k] for k in result if k != "emptyMatches"}
        _dump(DATA / f"optimizer-results-N{n}-base-union.json", {"summary": slim, "selected": selected, "emptyReasonHistogram": result.get("emptyReasonHistogram")})
        print(f"[b05-02] finished N={n} legal={result['legalEdgeCount']} selected={result['G2']['selectedCount']}", flush=True)
        # Compact / Wide contrasts on N=100 only to bound compute
        if n == 100:
            for cfg in ("Funnel-Compact", "Funnel-Wide"):
                alt = run_scale(n, cfg, "UNION", time_limit_sec=120)
                alt_decisions = alt.pop("decisions")
                all_decisions.extend(alt_decisions)
                sel = alt.pop("g2Selected")
                scale_summaries.append(alt)
                funnel_metrics.append({"n": n, "configId": cfg, "mode": "UNION", **alt["stageMetrics"]})
                _dump(DATA / f"optimizer-results-N{n}-{cfg}-union.json", {"summary": {k: alt[k] for k in alt if k != "emptyMatches"}, "selected": sel})
            mutual = run_scale(n, "Funnel-Base", "MUTUAL", time_limit_sec=120)
            mutual_decisions = mutual.pop("decisions")
            all_decisions.extend(mutual_decisions)
            msel = mutual.pop("g2Selected")
            scale_summaries.append(mutual)
            funnel_metrics.append({"n": n, "configId": "Funnel-Base", "mode": "MUTUAL", **mutual["stageMetrics"]})
            _dump(DATA / f"optimizer-results-N{n}-base-mutual.json", {"summary": {k: mutual[k] for k in mutual if k != "emptyMatches"}, "selected": msel})

    _dump(DATA / "funnel-config-registry.json", {"configs": FUNNEL_CONFIGS, "publishesMatch": False, "finalRecommendation": False})
    _dump(DATA / "funnel-stage-metrics.json", {"rows": funnel_metrics, "publishesMatch": False, "finalRecommendation": False})
    _dump(DATA / "population-manifest.json", {
        "generatorVersion": "b05-02-population-0.1",
        "scales": {
            str(row["n"]): {
                "seed": row["seed"],
                "digest": row["populationDigest"],
                "configId": row["configId"],
                "mode": row["mode"],
            }
            for row in scale_summaries
            if row["configId"] == "Funnel-Base" and row["mode"] == "UNION"
        },
        "synthetic": True,
        "usableAsTrainingData": False,
        "publishesMatch": False,
        "finalRecommendation": False,
    })
    _dump(DATA / "optimizer-results.json", {"scales": [{k: row[k] for k in row if k != "emptyMatches"} for row in scale_summaries], "publishesMatch": False, "finalRecommendation": False})
    _dump(DATA / "constraint-audit.json", {
        "smallGraphG2OracleAgreements": [g.get("g2MatchesOracle") for g in small["graphs"] if "g2MatchesOracle" in g],
        "scaleVerify": {f"N{row['n']}_{row['configId']}_{row['mode']}": row["G2"]["verify"] for row in scale_summaries},
        "publishesMatch": False,
        "finalRecommendation": False,
    })
    _dump(DATA / "fairness-analysis.json", {
        "rule": {"perCycle": 1.0, "perUserCap": 2.5, "edgeCap": 5.0},
        "scaleRawUtilityDeltaG3vsG2": {f"N{row['n']}": row["G3"]["rawUtilityDeltaVsG2"] for row in scale_summaries if row["configId"] == "Funnel-Base" and row["mode"] == "UNION"},
        "emptyReasonExamples": {f"N{row['n']}": row["emptyReasonHistogram"] for row in scale_summaries if row["configId"] == "Funnel-Base" and row["mode"] == "UNION"},
        "publishesMatch": False,
        "finalRecommendation": False,
    })
    _dump(DATA / "scale-performance.json", {
        "rows": [
            {
                "n": row["n"],
                "configId": row["configId"],
                "mode": row["mode"],
                "status": row["status"],
                "timing": row["timing"],
            }
            for row in scale_summaries
        ],
        "publishesMatch": False,
        "finalRecommendation": False,
    })
    _dump(DATA / "cost-scenarios.json", {
        "actualExternalModelCalls": 0,
        "rows": {f"N{row['n']}_{row['configId']}": row["costScenarios"] for row in scale_summaries if row["mode"] == "UNION"},
        "publishesMatch": False,
        "finalRecommendation": False,
    })

    # Learning records: store gzip jsonl for decisions; keep matching-run summary in git-friendly JSON
    decision_blob = _dump_jsonl_gz(DATA / "matching-decision-records.jsonl.gz", all_decisions)
    _dump(DATA / "matching-run-records.json", {
        "runs": [
            {
                "matchingRunId": row["matchingRunId"],
                "n": row["n"],
                "configId": row["configId"],
                "mode": row["mode"],
                "populationDigest": row["populationDigest"],
                "legalEdgeCount": row["legalEdgeCount"],
                "selectedCount": row["G2"]["selectedCount"],
                "objective": row["G2"]["objective"],
                "synthetic": True,
                "usableAsTrainingData": False,
            }
            for row in scale_summaries
        ],
        "publishesMatch": False,
        "finalRecommendation": False,
    })
    _dump(DATA / "candidate-decision-records.json", {
        "note": "Per-edge keep/drop across funnel stages summarized in funnel-stage-metrics; full directional L3 retained only via regeneration from seed.",
        "regeneration": "decision_b05.funnel.run_funnel + population seed",
        "publishesMatch": False,
        "finalRecommendation": False,
    })
    _dump(DATA / "matching-decision-records.json", {
        "storage": decision_blob,
        "count": decision_blob["count"],
        "includesUnselectedLegalEdges": True,
        "usableAsTrainingData": False,
        "publishesMatch": False,
        "finalRecommendation": False,
    })

    # Replay validation: small archive + N=100 regenerate objective
    archive = next(g for g in small["graphs"] if g["graphId"] == "archive-no-threshold")
    replay = {
        "archiveNoThresholdReplay": archive["G2"]["objective"] == 184 and archive["G1"]["objective"] == 135,
        "n100Regenerate": None,
        "publishesMatch": False,
        "finalRecommendation": False,
    }
    n100 = next(row for row in scale_summaries if row["n"] == 100 and row["configId"] == "Funnel-Base" and row["mode"] == "UNION")
    again = run_scale(100, "Funnel-Base", "UNION")
    again.pop("decisions")
    again.pop("g2Selected")
    replay["n100Regenerate"] = {
        "samePopulationDigest": again["populationDigest"] == n100["populationDigest"],
        "sameObjective": abs(again["G2"]["objective"] - n100["G2"]["objective"]) < 1e-9,
        "sameSelectedCount": again["G2"]["selectedCount"] == n100["G2"]["selectedCount"],
    }
    _dump(DATA / "replay-validation.json", replay)

    graph_manifest = {
        "smallGraphs": [g["graphId"] for g in small["graphs"]],
        "scaleGraphs": [f"N{row['n']}:{row['configId']}:{row['mode']}:legal={row['legalEdgeCount']}" for row in scale_summaries],
        "publishesMatch": False,
        "finalRecommendation": False,
    }
    _dump(DATA / "graph-manifest.json", graph_manifest)

    ctx = {"reconciliation": recon, "smallGraphs": small, "scales": scale_summaries}
    write_reports(ctx)

    manifest = {
        "runId": RUN_ID,
        "externalModelCalls": 0,
        "artifacts": sorted(p.name for p in DATA.iterdir()),
        "elapsedSec": time.perf_counter() - started,
        "consumableHistoricalEdges": recon["consumableHistoricalCount"],
        "consumableCompleteReceiptEdges": recon["consumableCompleteReceiptCount"],
        "archiveG1": archive["G1"]["objective"],
        "archiveG2": archive["G2"]["objective"],
        "scaleMain": [
            {
                "n": row["n"],
                "legal": row["legalEdgeCount"],
                "selected": row["G2"]["selectedCount"],
                "objective": row["G2"]["objective"],
            }
            for row in scale_summaries
            if row["configId"] == "Funnel-Base" and row["mode"] == "UNION"
        ],
        "usableAsTrainingData": False,
        "publishesMatch": False,
        "finalRecommendation": False,
    }
    _dump(DATA / "manifest.json", manifest)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
