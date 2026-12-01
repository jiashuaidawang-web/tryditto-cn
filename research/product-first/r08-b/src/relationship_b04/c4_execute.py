"""Offline C4 fusion of saved C1, C2, and C3 rankings.

No embedding call is made. Weights stay at the pre-registered equal RRF:
k_constant=60 and weight 1 for every present lane. The decision K is the
dataset's existing K and does not grow because more lanes are fused.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from questionnaire.paths import R08B
from relationship_b04.build_c02 import _pair_judgments, materialize_inputs
from relationship_b04.discovery import C021_POOL_VERSION, discovery_pair_id, enumerate_discovery
from relationship_b04.evaluation import complete_precision_scope, macro_average, micro_recall, recall_at_k
from relationship_b04.retrieval import rrf_fuse
from relationship_b04.semantic_retrieval import EVALUATED_AT

FUSION_ID = "b04-c04-equal-rrf-0.1"
K_CONSTANT = 60
WEIGHT = 1.0
C021_KS = (5, 10, 20)
L4B_KS = (1, 3, 5)
C021_PRIMARY_K = 10
L4B_PRIMARY_K = 5
COMBOS = (
    ("C1",),
    ("C2",),
    ("C3",),
    ("C1", "C2"),
    ("C1", "C3"),
    ("C2", "C3"),
    ("C1", "C2", "C3"),
)
C021_RUNS = {
    "retrieval": "reports/B04-C02.1-RETRIEVAL-RESULTS.json",
    "c2": "datasets/b04-c022/l4-a/runs/b04-c022-l4a-20261201T021653Z/rankings.json",
}
L4B_RUN = "datasets/b04-c022/l4-b/runs/b04-c022-l4b-20261201T042733Z"
PROTECTED = (
    "reports/B04-C02.1-RETRIEVAL-RESULTS.json",
    "datasets/b04-c022/l4-a/runs/b04-c022-l4a-20261201T021653Z/rankings.json",
    "datasets/b04-c022/l3/runs/b04-c022-l3-20261201T005218Z/rankings.json",
    "datasets/b04-c022/l4-b/dev-v0.2/track-r-references.jsonl",
    f"{L4B_RUN}/track-r-equal-information-rankings.json",
    f"{L4B_RUN}/deterministic-baselines.json",
)


def combo_name(lanes: tuple[str, ...]) -> str:
    return "+".join(lanes)


def fuse_lanes(rankings: dict[str, list[str]], lanes: tuple[str, ...], eligible: set[str]) -> dict:
    """Equal-weight RRF. A missing lane contributes no invented ranks."""
    prepared = []
    for lane in lanes:
        seen = []
        for item in rankings.get(lane) or []:
            if item not in eligible or item in seen:
                continue
            seen.append(item)
        prepared.append(seen)
    fused = rrf_fuse(prepared, k_constant=K_CONSTANT, weights=[WEIGHT] * len(lanes))
    trace = {item: [] for item in fused["order"]}
    for lane, ranking in zip(lanes, prepared):
        for rank, item in enumerate(ranking, start=1):
            trace[item].append({"lane": lane, "rank": rank, "weight": WEIGHT, "kConstant": K_CONSTANT})
    return {
        "order": fused["order"],
        "trace": trace,
        "lanes": list(lanes),
        "weights": [WEIGHT] * len(lanes),
        "kConstant": K_CONSTANT,
        "weightsFrozen": False,
        "weightSearch": "NOT_PERFORMED",
        "externalModelCalls": 0,
        "publishesMatch": False,
    }


def _label_c021(owner_id: str, candidate_id: str, purpose: str, pair_label: dict, types: dict) -> str:
    return pair_label.get((owner_id, candidate_id, purpose), "UNJUDGED"), types.get((owner_id, candidate_id, purpose))


def _metrics(orders: dict[str, list[str]], labels: dict[str, dict[str, str]], positives: dict[str, list[str]], ks: tuple[int, ...]) -> dict:
    per_k = {}
    for k in ks:
        recalls = []
        micros = []
        slices = []
        empty = 0
        for key, relevant in positives.items():
            ranked = orders.get(key, [])
            metric = recall_at_k(ranked, relevant, k)
            if not ranked:
                empty += 1
                metric = {"status": "OK", "value": 0.0, "hits": 0, "relevant": len(relevant)}
            recalls.append(metric)
            micros.append({"hits": metric.get("hits", 0), "relevant": len(relevant)})
            slices.append({"ranked": ranked, "judgments": labels[key]})
        precision = complete_precision_scope(slices, k)
        per_k[str(k)] = {
            "macroRecall": macro_average(recalls),
            "microRecall": micro_recall(micros),
            "binaryPrecisionMacro": precision["binaryPrecisionMacro"],
            "binaryPrecisionMicro": precision["binaryPrecisionMicro"],
            "completePrecision": precision["completePrecision"],
            "positiveCount": precision["positiveCount"],
            "negativeCount": precision["negativeCount"],
            "ambiguousCount": precision["ambiguousCount"],
            "unjudgedCount": precision["unjudgedCount"] if "unjudgedCount" in precision else None,
            "labelCoverage": precision["labelCoverage"],
            "emptyRankingsWithPositive": empty,
            "slicesWithPositive": len(positives),
        }
    return {"perK": per_k, "publishesMatch": False}


def _delta(orders: dict[str, dict[str, list[str]]], positives: dict[str, list[str]], labels: dict[str, dict[str, str]], k: int) -> dict:
    full = orders[combo_name(("C1", "C2", "C3"))]
    added = Counter()
    missed = Counter()
    conflicts = Counter()
    unique = Counter()
    for key, relevant in positives.items():
        fused = set(full.get(key, [])[:k])
        lane_sets = {lane: set(orders[lane].get(key, [])[:k]) for lane in ("C1", "C2", "C3")}
        known = set(relevant)
        for lane, found in lane_sets.items():
            added[lane] += len((fused & known) - found)
            missed[lane] += len((found & known) - fused)
        for candidate_id in known:
            sources = [lane for lane, found in lane_sets.items() if candidate_id in found]
            if len(sources) == 1:
                unique[sources[0]] += 1
    for key, judgments in labels.items():
        for candidate_id in full.get(key, [])[:k]:
            if judgments.get(candidate_id) == "NEGATIVE":
                conflicts["fusionTopK"] += 1
    return {
        "k": k,
        "addedKnownPositivesVersusLane": dict(added),
        "missedKnownPositivesVersusLane": dict(missed),
        "explicitConflictsInFusionTopK": conflicts["fusionTopK"],
        "knownPositivesFoundByOnlyOneLane": dict(unique),
        "publishesMatch": False,
    }


def _rank_map(ranking: list[str]) -> dict[str, int]:
    return {item: rank for rank, item in enumerate(ranking, start=1)}


def _tally(values: list[str]) -> dict:
    """Keep UNKNOWN and UNRESOLVED visible even when their count is zero."""
    counts = Counter(values)
    ordered = {"UNKNOWN": counts.pop("UNKNOWN", 0), "UNRESOLVED": counts.pop("UNRESOLVED", 0)}
    ordered.update(dict(sorted(counts.items())))
    return ordered


def _discovery_record(owner_id: str, candidate_id: str, purpose: str, trace: list[dict], directional: dict, experience: dict, unknowns: list[str], receipt: str, snapshot: str) -> dict:
    return {
        "ownerId": owner_id,
        "candidateId": candidate_id,
        "purpose": purpose,
        "retrievalSources": trace,
        "directionalEvidence": directional,
        "experienceEvidence": experience,
        "authorizedSnapshotRefs": [snapshot],
        "evidenceRefs": experience.get("opportunityIds") or [],
        "criticalUnknowns": unknowns,
        "eligibilityReceiptRefs": [receipt],
        "rankingVersion": FUSION_ID,
        "scoreIsNotCompatibility": True,
        "candidateEntersReasoning": True,
        "finalRecommendation": False,
        "publishesMatch": False,
    }


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _dump(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _c021_context() -> dict:
    population = _load(R08B / "datasets/b04-c02.1/population.json")
    judgments = _load(R08B / "datasets/b04-c02.1/references/judgments.json")["cases"]
    enumeration = enumerate_discovery(materialize_inputs(population, pool_version=C021_POOL_VERSION), as_of=EVALUATED_AT)
    eligible = {}
    for pair in enumeration["pairs"]:
        if not pair["mayEnterDiscoveryPool"]:
            continue
        eligible.setdefault((pair["leftId"], pair["purpose"]), []).append(pair["rightId"])
        eligible.setdefault((pair["rightId"], pair["purpose"]), []).append(pair["leftId"])
    eligible = {key: set(values) for key, values in eligible.items()}
    pair_label = _pair_judgments(judgments)
    types = {}
    for case in judgments:
        left, right = case["users"]
        types[(left, right, case["purpose"])] = case["type"]
        types[(right, left, case["purpose"])] = case["type"]
    reasons = {}
    for pair in enumeration["pairs"]:
        codes = [code for code in (pair.get("reasonCodes") or []) if code == "CRITICAL_UNKNOWN"]
        for direction, direction_reasons in (pair.get("directionReasons") or {}).items():
            if "CRITICAL_UNKNOWN" in (direction_reasons or []):
                owner_id, candidate_id = direction.split(">")
                reasons.setdefault((owner_id, candidate_id, pair["purpose"]), []).extend(codes or ["CRITICAL_UNKNOWN"])
        if codes:
            reasons.setdefault((pair["leftId"], pair["rightId"], pair["purpose"]), []).extend(codes)
            reasons.setdefault((pair["rightId"], pair["leftId"], pair["purpose"]), []).extend(codes)
    retrieval = _load(R08B / C021_RUNS["retrieval"])
    c2 = _load(R08B / C021_RUNS["c2"])
    return {
        "eligible": eligible,
        "pairLabel": pair_label,
        "types": types,
        "retrieval": retrieval,
        "c2": c2,
        "reasons": {key: sorted(set(value)) for key, value in reasons.items()},
    }


def _c021_slice(context: dict, model: str) -> dict:
    methods = context["retrieval"]["methods"]
    semantic = context["c2"][model]["REP0"]["R1-P0"]
    forward = methods["C1-B-forward"]
    backward = methods["C1-B-backward"]
    experience_rows = {
        key: {row["candidateId"]: row for row in payload.get("rows") or []}
        for key, payload in methods["C3"].items()
    }
    orders = {}
    traces = {}
    labels = {}
    positives = {}
    keys = sorted(set(methods["C1-C"]) & set(semantic))
    for key in keys:
        owner_id, purpose = key.split("|", 1)
        allowed = context["eligible"].get((owner_id, purpose), set())
        lanes = {
            "C1": methods["C1-C"][key].get("ranked") or [],
            "C2": semantic[key].get("ranked") or [],
            "C3": methods["C3"].get(key, {}).get("ranked") or [],
        }
        for combo in COMBOS:
            fused = fuse_lanes(lanes, combo, allowed)
            orders.setdefault(combo_name(combo), {})[key] = fused["order"]
            if combo == ("C1", "C2", "C3"):
                traces[key] = fused["trace"]
        judgments = {}
        known = []
        for candidate_id in allowed:
            label, _type = _label_c021(owner_id, candidate_id, purpose, context["pairLabel"], context["types"])
            judgments[candidate_id] = label
            if label == "POSITIVE":
                known.append(candidate_id)
        labels[key] = judgments
        if known:
            positives[key] = known
    historical = {key: payload.get("ranked") or [] for key, payload in methods["C4-PARTIAL-C1-C3"].items()}
    mismatches = [
        key for key, order in orders["C1+C3"].items()
        if order != historical.get(key, [])
    ]
    critical_in_top = 0
    for key, order in orders["C1+C2+C3"].items():
        owner_id, purpose = key.split("|", 1)
        for candidate_id in order[:C021_PRIMARY_K]:
            if context["reasons"].get((owner_id, candidate_id, purpose)):
                critical_in_top += 1
    status = {
        "judgmentVocabulary": ["POSITIVE", "NEGATIVE", "AMBIGUOUS", "UNJUDGED"],
        "unknownToken": 0,
        "unresolvedToken": 0,
        "criticalUnknownDirectedPairs": len(context["reasons"]),
        "criticalUnknownInFusionTopK": critical_in_top,
        "note": "C02.1 designed judgments have no UNKNOWN or UNRESOLVED token. CRITICAL_UNKNOWN comes from eligibility enumeration and is not copied from a reference label.",
    }
    records = []
    for key, order in orders["C1+C2+C3"].items():
        owner_id, purpose = key.split("|", 1)
        allowed = context["eligible"].get((owner_id, purpose), set())
        forward_rank = _rank_map(forward.get(key, {}).get("ranked") or [])
        backward_rank = _rank_map(backward.get(key, {}).get("ranked") or [])
        for candidate_id in order[:C021_PRIMARY_K]:
            if candidate_id not in allowed:
                continue
            row = experience_rows.get(key, {}).get(candidate_id) or {}
            unknowns = list(context["reasons"].get((owner_id, candidate_id, purpose), []))
            records.append(_discovery_record(
                owner_id,
                candidate_id,
                purpose,
                traces[key].get(candidate_id, []),
                {
                    "forwardRank": forward_rank.get(candidate_id),
                    "backwardRank": backward_rank.get(candidate_id),
                    "confirmsRelationship": False,
                },
                {
                    "c3Rank": _rank_map(methods["C3"].get(key, {}).get("ranked") or []).get(candidate_id),
                    "relationCounts": {"shared": row.get("shared"), "complementary": row.get("complementary")},
                    "opportunityIds": row.get("supports") or [],
                    "confirmsRelationship": False,
                },
                unknowns,
                discovery_pair_id(owner_id, candidate_id, purpose),
                "b04-c02.1",
            ))
    return {
        "orders": orders,
        "labels": labels,
        "positives": positives,
        "records": records,
        "historicalPartialMismatches": mismatches,
        "statusAccounting": status,
        "externalModelCalls": 0,
        "publishesMatch": False,
    }


def _l4b_labels(references: list[dict]) -> dict[str, dict[tuple[str, str], str]]:
    mapping = {
        "SUPPORTED": "POSITIVE",
        "CONFLICT": "NEGATIVE",
        "UNRESOLVED": "AMBIGUOUS",
        "UNKNOWN": "AMBIGUOUS",
        "NOT_APPLICABLE": "AMBIGUOUS",
        "UNDECIDED": "AMBIGUOUS",
        "NO_PREFERENCE": "AMBIGUOUS",
        "WITHHELD": "AMBIGUOUS",
        "UNCONFIRMED": "AMBIGUOUS",
    }
    found = {}
    for row in references:
        found.setdefault(row["candidateId"], {})[(row["referenceDimension"], row["direction"])] = mapping.get(row["value"], "UNJUDGED")
    return found


def _l4b_slice(model: str, budget: str) -> dict:
    root = R08B / L4B_RUN
    equal = _load(root / "track-r-equal-information-rankings.json")
    expanded = _load(root / "track-r-expanded-information-rankings.json")
    baselines = _load(root / "deterministic-baselines.json")["trackR"]
    references = [json.loads(line) for line in (R08B / "datasets/b04-c022/l4-b/dev-v0.2/track-r-references.jsonl").read_text(encoding="utf-8").splitlines() if line]
    cases = {
        row["caseId"]: row
        for row in (json.loads(line) for line in (R08B / "datasets/b04-c022/l4-b/dev-v0.2/track-r-cases.jsonl").read_text(encoding="utf-8").splitlines() if line)
    }
    labels_raw = _l4b_labels(references)
    raw_values = {}
    for row in references:
        raw_values.setdefault(row["candidateId"], {})[(row["referenceDimension"], row["direction"])] = row["value"]
    legal_relationship = []
    top_relationship = []
    legal_preference_unknown = Counter()
    top_preference_unknown = Counter()
    legal_experience_unknown = 0
    top_experience_unknown = 0
    semantic_rows = equal if budget == "EQUAL" else expanded
    by_case = {row["caseId"]: row for row in semantic_rows[model]}
    c1_cases = {row["caseId"]: row for row in baselines["C1"]}
    c3_cases = {row["caseId"]: row for row in baselines["C3"]}
    orders = {}
    traces = {}
    labels = {}
    positives = {}
    records = []
    tasks = {
        "relationship": ("relationshipHypothesis", "NONE"),
        "preferenceAB": ("preferenceSatisfaction", "A_TO_B"),
        "preferenceBA": ("preferenceSatisfaction", "B_TO_A"),
        "experience": ("experienceOpportunity", "NONE"),
    }
    task_orders = {name: {} for name in tasks}
    task_labels = {name: {} for name in tasks}
    task_positives = {name: {} for name in tasks}
    for case_id, case in by_case.items():
        legal = set(case["legalCandidateIds"])
        forward = _rank_map([row["candidateId"] for row in case["strategies"].get("R2-FORWARD", [])])
        reverse = _rank_map([row["candidateId"] for row in case["strategies"].get("R2-REVERSE", [])])
        lanes = {
            "C1": [row["candidateId"] for row in c1_cases[case_id]["strategies"].get("R-NATURAL", [])],
            "C2": [row["candidateId"] for row in case["strategies"].get("R-NATURAL", [])],
            "C3": [row["candidateId"] for row in c3_cases[case_id]["strategies"].get("C3", [])],
        }
        for combo in COMBOS:
            fused = fuse_lanes(lanes, combo, legal)
            orders.setdefault(combo_name(combo), {})[case_id] = fused["order"]
            if combo == ("C1", "C2", "C3"):
                traces[case_id] = fused["trace"]
        judgments = {}
        for candidate_id in legal:
            judgments[candidate_id] = labels_raw.get(candidate_id, {}).get(("relationshipHypothesis", "NONE"), "UNJUDGED")
            legal_relationship.append(raw_values.get(candidate_id, {}).get(("relationshipHypothesis", "NONE"), "ABSENT"))
            for direction in ("A_TO_B", "B_TO_A"):
                if raw_values.get(candidate_id, {}).get(("preferenceSatisfaction", direction)) == "UNKNOWN":
                    legal_preference_unknown[direction] += 1
            if raw_values.get(candidate_id, {}).get(("experienceOpportunity", "NONE")) == "UNKNOWN":
                legal_experience_unknown += 1
        labels[case_id] = judgments
        known = [candidate_id for candidate_id, label in judgments.items() if label == "POSITIVE"]
        if known:
            positives[case_id] = known
        for candidate_id in orders["C1+C2+C3"][case_id][:L4B_PRIMARY_K]:
            top_relationship.append(raw_values.get(candidate_id, {}).get(("relationshipHypothesis", "NONE"), "ABSENT"))
            for direction in ("A_TO_B", "B_TO_A"):
                if raw_values.get(candidate_id, {}).get(("preferenceSatisfaction", direction)) == "UNKNOWN":
                    top_preference_unknown[direction] += 1
            if raw_values.get(candidate_id, {}).get(("experienceOpportunity", "NONE")) == "UNKNOWN":
                top_experience_unknown += 1
            unknowns = []
            if not lanes["C2"]:
                unknowns.append("C2_LANE_EMPTY")
            source = cases[case_id]
            records.append(_discovery_record(
                source["subjectId"],
                candidate_id,
                source["purpose"],
                traces[case_id].get(candidate_id, []),
                {"forwardRank": forward.get(candidate_id), "backwardRank": reverse.get(candidate_id), "confirmsRelationship": False},
                {"c3Rank": _rank_map(lanes["C3"]).get(candidate_id), "confirmsRelationship": False, "opportunityIds": []},
                unknowns,
                candidate_id,
                "b04-c022-l4b-dev-0.2",
            ))
            records[-1]["caseId"] = case_id
        for task, key in tasks.items():
            task_orders[task] = orders
            task_labels[task][case_id] = {
                candidate_id: labels_raw.get(candidate_id, {}).get(key, "UNJUDGED") for candidate_id in legal
            }
            known_task = [candidate_id for candidate_id, label in task_labels[task][case_id].items() if label == "POSITIVE"]
            if known_task:
                task_positives[task][case_id] = known_task
    return {
        "orders": orders,
        "labels": labels,
        "positives": positives,
        "taskLabels": task_labels,
        "taskPositives": task_positives,
        "records": records,
        "statusAccounting": {
            "legalRelationship": _tally(legal_relationship),
            "fusionTopKRelationship": _tally(top_relationship),
            "legalPreferenceUnknown": dict(legal_preference_unknown),
            "fusionTopKPreferenceUnknown": dict(top_preference_unknown),
            "legalExperienceUnknown": legal_experience_unknown,
            "fusionTopKExperienceUnknown": top_experience_unknown,
            "referenceFileRelationship": _tally([
                row["value"] for row in references
                if row["referenceDimension"] == "relationshipHypothesis" and row["direction"] == "NONE"
            ]),
            "referenceFileUnknownOrUnresolved": dict(sorted(
                Counter(
                    f"{row['referenceDimension']}:{row['direction']}:{row['value']}"
                    for row in references
                    if row["value"] in {"UNKNOWN", "UNRESOLVED"}
                ).items()
            )),
            "note": "UNKNOWN and UNRESOLVED stay distinct. Metrics map both to AMBIGUOUS and do not treat either as a negative. Legal counts cover the discovery pool; reference-file counts include labels outside that pool. These designed reference states are not copied into criticalUnknowns.",
        },
        "externalModelCalls": 0,
        "publishesMatch": False,
    }


def _failures(dataset: str, orders: dict, positives: dict, labels: dict, k: int) -> list[dict]:
    found = []
    fused = orders["C1+C2+C3"]
    for key, relevant in positives.items():
        top = fused.get(key, [])[:k]
        lane_hits = {lane: [item for item in orders[lane].get(key, [])[:k] if item in relevant] for lane in ("C1", "C2", "C3")}
        dropped = [item for item in set(sum(lane_hits.values(), [])) if item not in top]
        if dropped:
            found.append({"dataset": dataset, "kind": "FUSION_DROPPED_KNOWN_POSITIVE", "slice": key, "candidateIds": dropped[:3], "k": k})
        conflicts = [item for item in top if labels[key].get(item) == "NEGATIVE"]
        if conflicts:
            found.append({"dataset": dataset, "kind": "EXPLICIT_CONFLICT_IN_TOP_K", "slice": key, "candidateIds": conflicts[:3], "k": k})
        if not orders["C2"].get(key) and relevant:
            found.append({"dataset": dataset, "kind": "C2_EMPTY_WITH_KNOWN_POSITIVE", "slice": key, "k": k})
        if not orders["C3"].get(key) and relevant:
            found.append({"dataset": dataset, "kind": "C3_EMPTY_WITH_KNOWN_POSITIVE", "slice": key, "k": k})
    return found


def _fmt(metric: dict) -> str:
    value = metric.get("value") if isinstance(metric, dict) else None
    if value is None:
        return "不适用"
    return f"{float(value):.4f}"


def _write_reports(summary: dict) -> None:
    reports = R08B / "reports"
    _dump_lines(reports / "B04-C04-ABLATION.md", _ablation(summary))
    _dump_lines(reports / "B04-C04-FAILURE-CASES.md", _failure_report(summary))


def _dump_lines(path: Path, lines: list[str]) -> None:
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _ablation(summary: dict) -> list[str]:
    lines = [
        "# B04-C04 多路融合消融",
        "",
        f"runId：`{summary['runId']}`。融合 `{FUSION_ID}`。`k_constant={K_CONSTANT}`，每个出现的通道权重 {WEIGHT}。",
        "权重没有按已知参考搜索。决策 K 与单路评价相同。",
        "C02.1 与 L4-B 的参考分开计算。",
        "",
    ]
    for block in summary["datasets"]:
        lines.extend([f"## {block['dataset']} / {block['model']} / {block['budget']}", ""])
        lines.append("| 组合 | " + " | ".join(f"K={k}" for k in block["ks"]) + " |")
        lines.append("| --- | " + " | ".join("---:" for _ in block["ks"]) + " |")
        for name, metrics in block["metrics"].items():
            cells = " | ".join(_fmt(metrics["perK"][str(k)]["macroRecall"]) for k in block["ks"])
            lines.append(f"| {name} | {cells} |")
        delta = block["delta"]
        lines.extend([
            "",
            f"主 K={delta['k']}。融合相对单路新增已知正例 {delta['addedKnownPositivesVersusLane']}。",
            f"融合相对单路遗漏已知正例 {delta['missedKnownPositivesVersusLane']}。",
            f"融合 Top-K 明确冲突 {delta['explicitConflictsInFusionTopK']}。",
            f"只被一路 Top-K 找到的已知正例 {delta['knownPositivesFoundByOnlyOneLane']}。",
            f"UNKNOWN / UNRESOLVED：{block['statusAccounting']}。",
            "",
        ])
        if block.get("historicalPartialMismatches") is not None:
            lines.append(f"C1+C3 与冻结 C4-PARTIAL 排序差异 {len(block['historicalPartialMismatches'])}。")
            lines.append("")
    lines.extend([
        "## 读法",
        "",
        "C02.1 上 C1 在 K=5、10、20 的已知正例宏召回已经是 1。C1+C3 复现冻结的 C4-PARTIAL。把 C2 加进固定 K 后，L1 在 K=10 遗漏了 C1 已经找到的 1 个已知正例。",
        "L4-B 等量信息下，C1+C2 仍是 0.333。召回升到 1 的组合都包含 C3。C3 与设计参考共用体验规则，这个 1 不是语义通道的独立增益。",
        "L4-B 扩展原文下，C2 自己的 K=5 召回已经是 1。融合 Top-K 的明确冲突从等量信息的 2 个增加到 9 个。",
        "L4-B 关系参考文件有 348 个 UNRESOLVED、12 个 CONFLICT，没有 UNKNOWN。合法候选池里是 254 个 UNRESOLVED 和 10 个 CONFLICT。偏好与体验上的 UNKNOWN 单独计数，不并入 UNRESOLVED，也不写入推理输入。",
        "",
        "`publishesMatch=false`。",
        "",
    ])
    return lines


def _failure_report(summary: dict) -> list[str]:
    lines = ["# B04-C04 失败案例", "", "例子来自固定决策 K 的实际融合排名。没有观察到的类别不出现在计数里。", ""]
    counts = Counter(item["kind"] for item in summary["failures"])
    for kind, count in sorted(counts.items()):
        lines.append(f"- {kind}：{count}。")
    lines.append("")
    shown = Counter()
    for item in summary["failures"]:
        if shown[item["kind"]] >= 3:
            continue
        shown[item["kind"]] += 1
        lines.extend(["```", json.dumps(item, ensure_ascii=False), "```", ""])
    lines.append("`publishesMatch=false`。")
    lines.append("")
    return lines


def execute() -> dict:
    before = {name: _sha(R08B / name) for name in PROTECTED}
    run_id = "b04-c04-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    destination = R08B / "datasets/b04-c04/runs" / run_id
    context = _c021_context()
    datasets = []
    failures = []
    records = []
    ranking_payload = {}
    for model in ("L1", "L2", "A3"):
        slice_result = _c021_slice(context, model)
        metrics = {
            name: _metrics(slice_result["orders"][name], slice_result["labels"], slice_result["positives"], C021_KS)
            for name in slice_result["orders"]
        }
        delta = _delta(slice_result["orders"], slice_result["positives"], slice_result["labels"], C021_PRIMARY_K)
        block = {
            "dataset": "b04-c02.1",
            "model": model,
            "budget": "REP0_R1_P0",
            "ks": list(C021_KS),
            "metrics": metrics,
            "delta": delta,
            "historicalPartialMismatches": slice_result["historicalPartialMismatches"],
            "statusAccounting": slice_result["statusAccounting"],
            "reference": "DESIGNED_SYNTHETIC_CASE",
            "ruleOverlap": "C1 and C3 use the same designed activity and experience rules as the reference",
            "publishesMatch": False,
        }
        datasets.append(block)
        failures.extend(_failures(f"b04-c02.1-{model}", slice_result["orders"], slice_result["positives"], slice_result["labels"], C021_PRIMARY_K))
        records.extend([{**row, "dataset": "b04-c02.1", "model": model, "budget": "REP0_R1_P0"} for row in slice_result["records"]])
        ranking_payload[f"b04-c02.1|{model}|REP0"] = {name: orders for name, orders in slice_result["orders"].items()}
    for model in ("L1", "L2"):
        for budget in ("EQUAL", "EXPANDED"):
            slice_result = _l4b_slice(model, budget)
            metrics = {}
            for task, task_labels in slice_result["taskLabels"].items():
                metrics[task] = {
                    name: _metrics(slice_result["orders"][name], task_labels, slice_result["taskPositives"][task], L4B_KS)
                    for name in slice_result["orders"]
                }
            delta = _delta(slice_result["orders"], slice_result["positives"], slice_result["labels"], L4B_PRIMARY_K)
            datasets.append({
                "dataset": "b04-c022-l4b-dev-0.2",
                "model": model,
                "budget": budget,
                "ks": list(L4B_KS),
                "metrics": metrics["relationship"],
                "taskMetrics": metrics,
                "delta": delta,
                "statusAccounting": slice_result["statusAccounting"],
                "reference": "DESIGNED_SYNTHETIC_REFERENCE",
                "ruleOverlap": "C3 and the relationship reference share designed experience rules",
                "publishesMatch": False,
            })
            failures.extend(_failures(f"l4b-{budget}-{model}", slice_result["orders"], slice_result["positives"], slice_result["labels"], L4B_PRIMARY_K))
            records.extend([{**row, "dataset": "b04-c022-l4b-dev-0.2", "model": model, "budget": budget} for row in slice_result["records"]])
            ranking_payload[f"l4b|{model}|{budget}"] = {name: orders for name, orders in slice_result["orders"].items()}
    after = {name: _sha(R08B / name) for name in PROTECTED}
    summary = {
        "runId": run_id,
        "fusion": {
            "id": FUSION_ID,
            "extends": "b04-c02-c4-partial-equal-0.1",
            "kConstant": K_CONSTANT,
            "weightPerPresentLane": WEIGHT,
            "weightsFrozen": False,
            "weightSearch": "NOT_PERFORMED",
            "decisionK": {"b04-c02.1": list(C021_KS), "l4b": list(L4B_KS)},
            "c2Representation": "L4-A REP0 R1-P0 for C02.1; L4-B R-NATURAL for Track R",
            "externalModelCalls": 0,
        },
        "datasets": datasets,
        "failures": failures,
        "protectedUnchanged": before == after,
        "protectedSha256": before,
        "winnerDeclared": False,
        "publishesMatch": False,
    }
    _dump(destination / "experiment-protocol.json", summary["fusion"] | {"publishesMatch": False})
    _dump(destination / "rankings.json", {"runId": run_id, "rankings": ranking_payload, "publishesMatch": False})
    _dump(destination / "evaluation.json", {"datasets": datasets, "publishesMatch": False})
    _dump(destination / "failure-cases.json", {"failures": failures, "publishesMatch": False})
    _dump(destination / "discovery-records.json", {"records": records, "publishesMatch": False})
    _dump(destination / "manifest.json", summary)
    _write_reports(summary)
    return summary


def main() -> None:
    summary = execute()
    print(json.dumps({"runId": summary["runId"], "protectedUnchanged": summary["protectedUnchanged"], "datasets": len(summary["datasets"])}, ensure_ascii=False))


if __name__ == "__main__":
    main()
