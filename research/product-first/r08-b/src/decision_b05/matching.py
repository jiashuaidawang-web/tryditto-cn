"""Global matching algorithms G0–G3, exhaustive oracle, and constraint verifier."""

from __future__ import annotations

import itertools
import sys
from copy import deepcopy
from pathlib import Path

# Research-local NetworkX (not production MatchingSolver/Blossom).
_CACHE = Path(__file__).resolve().parents[2] / ".cache" / "pydeps"
if str(_CACHE) not in sys.path:
    sys.path.insert(0, str(_CACHE))

import networkx as nx  # noqa: E402


def empty_reason_for_user(user_id: str, *, graph_edges: list[dict], selected: set[tuple[str, str]], users_meta: dict) -> str:
    meta = users_meta.get(user_id) or {}
    if meta.get("withdrawn"):
        return "WITHDRAWN"
    if meta.get("noConsent"):
        return "NO_CONSENT"
    if meta.get("alreadyInvited"):
        return "ALREADY_INVITED"
    incident = [e for e in graph_edges if user_id in (e["ownerId"], e["candidateId"])]
    if not incident:
        return "NO_ELIGIBLE_CANDIDATE"
    if any(e.get("utilityUnknown") for e in incident):
        return "INSUFFICIENT_EVIDENCE"
    if all(e.get("belowThreshold") for e in incident):
        return "BELOW_UTILITY_THRESHOLD"
    # Had eligible edges but lost allocation.
    if any((min(e["ownerId"], e["candidateId"]), max(e["ownerId"], e["candidateId"])) in selected for e in incident):
        return "CAPACITY_CONFLICT"
    # Neighbors taken or global choice left this user unmatched.
    neighbors_selected = False
    for e in incident:
        a, b = e["ownerId"], e["candidateId"]
        if any(u in selected_flat(selected) and u != user_id for u in (a, b)):
            # if either endpoint selected with someone
            pass
        if a in selected_flat(selected) or b in selected_flat(selected):
            neighbors_selected = True
    if neighbors_selected:
        return "GLOBAL_ALLOCATION"
    return "GLOBAL_ALLOCATION"


def selected_flat(selected: set[tuple[str, str]]) -> set[str]:
    out = set()
    for a, b in selected:
        out.add(a)
        out.add(b)
    return out


def _canon_edge(owner: str, candidate: str) -> tuple[str, str]:
    return (owner, candidate) if owner < candidate else (candidate, owner)


def _edge_map(edges: list[dict]) -> dict[tuple[str, str], dict]:
    out = {}
    for edge in edges:
        key = _canon_edge(edge["ownerId"], edge["candidateId"])
        out[key] = edge
    return out


def _usable(edges: list[dict], weight_key: str) -> list[dict]:
    out = []
    for edge in edges:
        value = edge.get(weight_key)
        if value is None or edge.get("utilityUnknown") or edge.get("hardBoundary") or edge.get("withdrawn") or edge.get("authorizationRevoked"):
            continue
        if edge.get("belowThreshold"):
            continue
        out.append(edge)
    return out


def sequential_greedy(edges: list[dict], user_order: list[str], *, weight_key: str = "pairUtility") -> dict:
    """G0: for each user in frozen order, pick highest-weight available legal edge."""
    edges = _usable(edges, weight_key)
    remaining = set(user_order)
    by_user = {u: [] for u in user_order}
    for edge in edges:
        by_user.setdefault(edge["ownerId"], []).append(edge)
        by_user.setdefault(edge["candidateId"], []).append(edge)
    selected = []
    used = set()
    for user in user_order:
        if user not in remaining:
            continue
        candidates = [
            e
            for e in by_user.get(user, [])
            if e["ownerId"] not in used and e["candidateId"] not in used
        ]
        if not candidates:
            continue
        best = max(candidates, key=lambda e: (float(e[weight_key]), e["pairId"]))
        selected.append(best)
        used.add(best["ownerId"])
        used.add(best["candidateId"])
        remaining.discard(best["ownerId"])
        remaining.discard(best["candidateId"])
    return _result("G0_SEQUENTIAL_GREEDY", selected, edges, weight_key)


def global_edge_greedy(edges: list[dict], *, weight_key: str = "pairUtility") -> dict:
    """G1: sort all edges by weight, pick non-conflicting."""
    edges = _usable(edges, weight_key)
    ordered = sorted(edges, key=lambda e: (-float(e[weight_key]), e["pairId"]))
    selected = []
    used = set()
    for edge in ordered:
        if edge["ownerId"] in used or edge["candidateId"] in used:
            continue
        selected.append(edge)
        used.add(edge["ownerId"])
        used.add(edge["candidateId"])
    return _result("G1_GLOBAL_EDGE_GREEDY", selected, edges, weight_key)


def blossom_max_weight(edges: list[dict], *, weight_key: str = "pairUtility", time_limit_sec: float | None = None) -> dict:
    """G2: NetworkX general-graph maximum weight matching. maxcardinality=False."""
    import time
    from concurrent.futures import ThreadPoolExecutor
    from concurrent.futures import TimeoutError as FuturesTimeout

    edges = _usable(edges, weight_key)
    started = time.perf_counter()
    graph = nx.Graph()
    for edge in edges:
        a, b = edge["ownerId"], edge["candidateId"]
        if a == b:
            continue
        w = float(edge[weight_key])
        key = _canon_edge(a, b)
        # If duplicate, keep max weight.
        if graph.has_edge(*key):
            if w > graph[key[0]][key[1]].get("weight", float("-inf")):
                graph[key[0]][key[1]]["weight"] = w
                graph[key[0]][key[1]]["pairId"] = edge["pairId"]
        else:
            graph.add_edge(key[0], key[1], weight=w, pairId=edge["pairId"])

    def _solve():
        return nx.max_weight_matching(graph, maxcardinality=False)

    matching = None
    timed_out = False
    if time_limit_sec is None:
        matching = _solve()
    else:
        # Thread timeout cannot kill native work, but prevents the caller from waiting forever
        # once the limit is exceeded; the worker may continue until process exit.
        with ThreadPoolExecutor(max_workers=1) as pool:
            fut = pool.submit(_solve)
            try:
                matching = fut.result(timeout=time_limit_sec)
            except FuturesTimeout:
                timed_out = True
                matching = set()
    elapsed = time.perf_counter() - started
    emap = _edge_map(edges)
    selected = []
    for a, b in matching or []:
        edge = emap.get(_canon_edge(a, b))
        if edge:
            selected.append(edge)
    extra = {
        "networkx": nx.__version__,
        "maxcardinality": False,
        "solverElapsedSec": elapsed,
        "graphNodes": graph.number_of_nodes(),
        "graphEdges": graph.number_of_edges(),
    }
    if timed_out or (time_limit_sec is not None and elapsed > time_limit_sec and not selected):
        extra["status"] = "RESOURCE_LIMIT"
        extra["fallback"] = "G1_GLOBAL_EDGE_GREEDY"
    return _result("G2_BLOSSOM_MAX_WEIGHT", selected, edges, weight_key, extra=extra)


def fairness_aware(edges: list[dict], *, weight_key: str = "optimizeWeight", time_limit_sec: float | None = None) -> dict:
    """G3: same matcher as G2 but on fairness-adjusted weights. Report separately."""
    result = blossom_max_weight(edges, weight_key=weight_key, time_limit_sec=time_limit_sec)
    result["algorithm"] = "G3_FAIRNESS_AWARE"
    result["objectiveNote"] = "Uses optimizeWeight = raw pairUtility + bounded wait bonus; not comparable as pure quality gain vs G2."
    return result


def fairness_aware_greedy_fallback(edges: list[dict], *, weight_key: str = "optimizeWeight") -> dict:
    """G3 fallback when blossom hits resource limit: edge-greedy on fairness weights."""
    result = global_edge_greedy(edges, weight_key=weight_key)
    result["algorithm"] = "G3_FAIRNESS_AWARE_GREEDY_FALLBACK"
    result["status"] = "RESOURCE_LIMIT"
    result["objectiveNote"] = "Fallback after blossom RESOURCE_LIMIT; still uses optimizeWeight, not raw pairUtility."
    return result


def exhaustive_oracle(edges: list[dict], users: list[str], *, weight_key: str = "pairUtility") -> dict:
    """Enumerate all matchings including empty. Feasible for small graphs only."""
    if len(users) > 12:
        return {"algorithm": "ORACLE", "status": "TOO_LARGE", "selected": [], "objective": None}
    edges = _usable(edges, weight_key)
    emap = _edge_map(edges)
    undirected = list(emap.values())
    best = []
    best_obj = float("-inf")
    # Consider all subsets of edges with no vertex reuse, including empty.
    for r in range(0, len(undirected) + 1):
        for combo in itertools.combinations(undirected, r):
            used = set()
            ok = True
            for edge in combo:
                if edge["ownerId"] in used or edge["candidateId"] in used:
                    ok = False
                    break
                used.add(edge["ownerId"])
                used.add(edge["candidateId"])
            if not ok:
                continue
            obj = sum(float(e[weight_key]) for e in combo)
            # Tie-break: more edges, then lexicographic pairIds
            key = (obj, len(combo), tuple(sorted(e["pairId"] for e in combo)))
            best_key = (best_obj, len(best), tuple(sorted(e["pairId"] for e in best)))
            if key > best_key:
                best_obj = obj
                best = list(combo)
    return _result("ORACLE_EXHAUSTIVE", best, edges, weight_key)


def _result(algorithm: str, selected: list[dict], edges: list[dict], weight_key: str, extra: dict | None = None) -> dict:
    objective = sum(float(e[weight_key]) for e in selected)
    raw = sum(float(e.get("pairUtility") or 0) for e in selected)
    payload = {
        "algorithm": algorithm,
        "selected": [
            {
                "pairId": e["pairId"],
                "ownerId": e["ownerId"],
                "candidateId": e["candidateId"],
                "purpose": e.get("purpose"),
                "pairUtility": e.get("pairUtility"),
                "optimizeWeight": e.get(weight_key),
                "edgeId": e.get("edgeId"),
            }
            for e in sorted(selected, key=lambda row: row["pairId"])
        ],
        "selectedCount": len(selected),
        "objective": objective,
        "rawPairUtilitySum": raw,
        "weightKey": weight_key,
        "edgeUniverseSize": len(edges),
        "publishesMatch": False,
        "finalRecommendation": False,
    }
    if extra:
        payload.update(extra)
    return payload


def verify_solution(
    result: dict,
    edges: list[dict],
    *,
    users_meta: dict | None = None,
    capacity: dict[str, int] | None = None,
    allow_below_threshold: bool = False,
) -> dict:
    users_meta = users_meta or {}
    capacity = capacity or {}
    emap = _edge_map(edges)
    reasons = []
    used_count: dict[str, int] = {}
    selected_keys = set()
    for item in result.get("selected") or []:
        key = _canon_edge(item["ownerId"], item["candidateId"])
        if item["ownerId"] == item["candidateId"]:
            reasons.append("SELF_LOOP")
        if key in selected_keys:
            reasons.append("DUPLICATE_EDGE")
        selected_keys.add(key)
        edge = emap.get(key)
        if edge is None:
            reasons.append(f"NOT_IN_GRAPH:{item.get('pairId')}")
            continue
        if edge.get("hardBoundary"):
            reasons.append("HARD_BOUNDARY_SELECTED")
        if edge.get("withdrawn") or edge.get("authorizationRevoked"):
            reasons.append("WITHDRAWN_SELECTED")
        if edge.get("expired"):
            reasons.append("EXPIRED_SELECTED")
        if edge.get("utilityUnknown"):
            reasons.append("UNKNOWN_UTILITY_SELECTED")
        if edge.get("belowThreshold") and not allow_below_threshold:
            reasons.append("BELOW_THRESHOLD_SELECTED")
        for user in (item["ownerId"], item["candidateId"]):
            used_count[user] = used_count.get(user, 0) + 1
            cap = capacity.get(user, 1)
            if used_count[user] > cap:
                reasons.append(f"CAPACITY_VIOLATION:{user}")
    # Recompute objective
    weight_key = result.get("weightKey") or "pairUtility"
    recomputed = 0.0
    for item in result.get("selected") or []:
        edge = emap.get(_canon_edge(item["ownerId"], item["candidateId"]))
        if edge:
            recomputed += float(edge.get(weight_key) or 0)
    if abs(recomputed - float(result.get("objective") or 0)) > 1e-6:
        reasons.append("OBJECTIVE_MISMATCH")

    unmatched = []
    all_users = sorted(set(capacity) | set(users_meta) | {e["ownerId"] for e in edges} | {e["candidateId"] for e in edges})
    selected_users = selected_flat({_canon_edge(s["ownerId"], s["candidateId"]) for s in result.get("selected") or []})
    for user in all_users:
        if user not in selected_users:
            unmatched.append(
                {
                    "userId": user,
                    "emptyReason": empty_reason_for_user(
                        user,
                        graph_edges=edges,
                        selected={_canon_edge(s["ownerId"], s["candidateId"]) for s in result.get("selected") or []},
                        users_meta=users_meta,
                    ),
                }
            )
    return {
        "ok": not reasons,
        "reasonCodes": sorted(set(reasons)),
        "recomputedObjective": recomputed,
        "unmatched": unmatched,
        "publishesMatch": False,
        "finalRecommendation": False,
    }


def apply_wait_bonus(edges: list[dict], wait_cycles: dict[str, float], *, per_cycle: float = 1.0, per_user_cap: float = 2.5, edge_cap: float = 5.0) -> list[dict]:
    """Bounded service priority on already quality-qualified edges only."""
    out = []
    for edge in edges:
        a_bonus = min(per_user_cap, per_cycle * float(wait_cycles.get(edge["ownerId"], 0)))
        b_bonus = min(per_user_cap, per_cycle * float(wait_cycles.get(edge["candidateId"], 0)))
        bonus = min(edge_cap, a_bonus + b_bonus)
        row = deepcopy(edge)
        row["waitBonus"] = bonus
        row["rawPairUtility"] = edge.get("pairUtility")
        row["optimizeWeight"] = float(edge.get("pairUtility") or 0) + bonus
        row["waitCyclesOwner"] = wait_cycles.get(edge["ownerId"], 0)
        row["waitCyclesCandidate"] = wait_cycles.get(edge["candidateId"], 0)
        out.append(row)
    return out
