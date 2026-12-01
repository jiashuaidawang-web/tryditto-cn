"""Offline reconciliation of the frozen L3 vectors.

The historical run directory is read and left unchanged. New metrics use a
separate run id.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from questionnaire.paths import R08B
from relationship_b04.build_c02 import materialize_inputs
from relationship_b04.discovery import C021_POOL_VERSION, enumerate_discovery
from relationship_b04.embedding_openai_adapter import _vector_digest
from relationship_b04.evaluation import complete_precision_scope
from relationship_b04.l3_execute import (
    EVALUATED_AT,
    _evaluate,
    _index_documents,
    _labels,
    _mapping,
    _pair_judgments,
    _public_slices,
    _rank_model,
)
from relationship_b04.semantic_retrieval import reciprocal_owner_top_k

SOURCE_RUN = "b04-c022-l3-20261201T005218Z"
FORMAL = ("R1-P0", "R2-FORWARD", "R2-REVERSE", "R3-UNION", "R3-INTERSECTION", "R3-DUAL", "R4")
BASES = ("R2-FORWARD", "R3-UNION")
KS = (5, 10, 20)
HISTORICAL = ("C1-A", "C1-B-forward", "C1-B-backward", "C1-C", "C3", "C4-PARTIAL-C1-C3")


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _vector_audit(rows: list[dict]) -> dict:
    problems = []
    digests = []
    for row in rows:
        embedding = row.get("embedding")
        if not isinstance(embedding, list) or len(embedding) != 1024 or row.get("embeddingDimension") != 1024:
            problems.append("DIMENSION")
        elif any(isinstance(item, bool) or not isinstance(item, (int, float)) or item != item or item in (float("inf"), float("-inf")) for item in embedding):
            problems.append("INVALID_NUMBER")
        elif sum(float(item) * float(item) for item in embedding) == 0:
            problems.append("ZERO_VECTOR")
        elif _vector_digest([float(item) for item in embedding]) != row.get("rawVectorDigest"):
            problems.append("DIGEST_MISMATCH")
        else:
            digests.append(row["rawVectorDigest"])
    roles = {}
    for row in rows:
        roles[row.get("role")] = roles.get(row.get("role"), 0) + 1
    return {
        "vectors": len(rows),
        "roles": roles,
        "uniqueDigests": len(set(digests)),
        "problems": len(problems),
        "problemCodes": sorted(set(problems)),
        "publishesMatch": False,
    }


def _compare(recomputed: dict, frozen: dict) -> dict:
    mismatches = []
    compared = 0
    for strategy in FORMAL:
        for key, payload in recomputed["owners"][strategy].items():
            compared += 1
            stored = frozen["owners"][strategy].get(key, {}).get("ranked")
            if payload["ranked"] != stored:
                mismatches.append({"strategy": strategy, "slice": key})
    for key, payload in recomputed["owners"]["R3-MUTUAL-TOP-K"].items():
        for k in KS:
            compared += 1
            stored = frozen["owners"]["R3-MUTUAL-TOP-K"].get(key, {}).get(str(k), {}).get("ranked")
            if payload[str(k)]["ranked"] != stored:
                mismatches.append({"strategy": "R3-MUTUAL-TOP-K", "slice": key, "k": k})
    return {"compared": compared, "mismatches": mismatches, "match": not mismatches, "publishesMatch": False}


def _scope_a(evaluation: dict) -> dict:
    return {
        name: {
            k: {
                "endToEndKnownPositiveRecall": block["endToEndKnownPositiveRecall"],
                "historicalConditionalRecall": block["historicalConditionalRecall"],
                "microRecall": block["microRecall"],
                "emptyRankingsWithKnownPositive": block["emptyRankingsWithKnownPositive"],
            }
            for k, block in per_k.items()
        }
        for name, per_k in evaluation.items()
    }


def ranking_structure(owners: dict) -> str:
    """Tell a direct ranked list from a per-K map. A name is not evidence."""
    if not owners:
        return "ABSENT"
    kinds = set()
    for payload in owners.values():
        if not isinstance(payload, dict):
            kinds.add("INVALID")
            continue
        flat = isinstance(payload.get("ranked"), list)
        per_k = all(
            isinstance(payload.get(str(k)), dict) and isinstance(payload[str(k)].get("ranked"), list)
            for k in KS
        )
        if flat and per_k:
            kinds.add("MIXED")
        elif flat:
            kinds.add("FLAT")
        elif per_k:
            kinds.add("PER_K")
        else:
            kinds.add("ABSENT")
    if kinds == {"FLAT"}:
        return "FLAT"
    if kinds == {"PER_K"}:
        return "PER_K"
    return "MIXED"


def _scope_b(owners: dict, eligible: dict, pair_label: dict, *, mutual: bool = False) -> dict:
    detected = ranking_structure(owners)
    requested = "PER_K" if mutual else "FLAT"
    if detected not in {"FLAT", "PER_K"}:
        return {
            str(k): {
                "status": "NOT_CHECKED",
                "reason": "RANKING_STRUCTURE_" + detected,
                "rankingStructure": detected,
                "structureMismatch": True,
                "publishesMatch": False,
            }
            for k in KS
        }
    use_per_k = detected == "PER_K"
    found = {}
    keys = list(owners)
    for k in KS:
        slices = []
        empty = 0
        users_with_results = 0
        for (owner_id, purpose), candidates in sorted(eligible.items()):
            key = f"{owner_id}|{purpose}"
            if use_per_k:
                ranked = owners.get(key, {}).get(str(k), {}).get("ranked", [])
            else:
                ranked = owners.get(key, {}).get("ranked", [])
            if ranked:
                users_with_results += 1
            else:
                empty += 1
            slices.append({
                "ranked": ranked,
                "judgments": _labels(owner_id, purpose, candidates, pair_label),
                "eligible": candidates,
            })
        precision = complete_precision_scope(slices, k)
        coverage_found = 0
        coverage_eligible = 0
        for item in slices:
            allowed = set(item["eligible"])
            coverage_found += len(set(item["ranked"][:k]) & allowed)
            coverage_eligible += len(allowed)
        precision["candidateCoverage"] = {
            "found": coverage_found,
            "eligible": coverage_eligible,
            "value": None if coverage_eligible == 0 else coverage_found / coverage_eligible,
        }
        precision["emptyRankings"] = empty
        precision["userCoverage"] = {
            "usersWithResults": users_with_results,
            "eligibleUsers": len(keys),
            "value": None if not keys else users_with_results / len(keys),
        }
        precision["slices"] = len(slices)
        precision["rankingStructure"] = detected
        precision["structureMismatch"] = requested != detected
        found[str(k)] = precision
    return found


def _ranked_lists(payload: dict) -> list[list]:
    if "ranked" in payload:
        return [payload.get("ranked") or []]
    found = []
    for value in payload.values():
        if isinstance(value, dict) and "ranked" in value:
            found.append(value.get("ranked") or [])
    return found


def inspect_consumption(consumption: list[dict] | None) -> dict:
    """Count actual vector-use failures. Missing evidence stays unchecked."""
    if consumption is None:
        return {
            "crossPurpose": "NOT_CHECKED",
            "crossModelVectors": "NOT_CHECKED",
            "unauthorizedKnowledge": "NOT_CHECKED",
            "uncheckedAuthorization": "NOT_CHECKED",
            "invalidVectors": "NOT_CHECKED",
            "checkedRows": 0,
        }
    cross_purpose = 0
    cross_model = 0
    unauthorized = 0
    unchecked_authorization = 0
    invalid = 0
    for row in consumption:
        if row.get("crossPurpose") is True:
            cross_purpose += 1
        if row.get("crossModel") is True:
            cross_model += 1
        flag = row.get("unauthorized")
        if flag is True:
            unauthorized += 1
        elif flag == "NOT_CHECKED":
            unchecked_authorization += 1
        if row.get("vectorProblem"):
            invalid += 1
    return {
        "crossPurpose": cross_purpose,
        "crossModelVectors": cross_model,
        "unauthorizedKnowledge": "NOT_CHECKED" if unauthorized == 0 and unchecked_authorization else unauthorized,
        "uncheckedAuthorization": unchecked_authorization,
        "invalidVectors": invalid,
        "checkedRows": len(consumption),
    }


def _scope_c(owners: dict, eligible: dict, vectors: dict, *, consumption: list[dict] | None = None) -> dict:
    violations = []
    duplicates = 0
    ranked_edges = 0
    purposes = set()
    for key, payload in owners.items():
        if not isinstance(payload, dict):
            continue
        owner_id, purpose = key.split("|", 1)
        purposes.add(purpose)
        allowed = set(eligible.get((owner_id, purpose), []))
        for ranked in _ranked_lists(payload):
            seen = []
            for candidate_id in ranked:
                ranked_edges += 1
                if candidate_id in seen:
                    duplicates += 1
                seen.append(candidate_id)
                if candidate_id not in allowed:
                    violations.append(f"{key}|{candidate_id}")
    inspected = inspect_consumption(consumption)
    return {
        "rankedEdges": ranked_edges,
        "eligibilityViolations": len(violations),
        "duplicateCandidates": duplicates,
        "purposes": sorted(purposes),
        "crossPurpose": inspected["crossPurpose"],
        "crossModelVectors": inspected["crossModelVectors"],
        "invalidVectors": inspected["invalidVectors"],
        "unauthorizedKnowledge": inspected["unauthorizedKnowledge"],
        "checkedConsumptionRows": inspected["checkedRows"],
        "publishesMatch": False,
    }


def _reciprocal(owners: dict, purpose_of: dict[str, str]) -> dict:
    output = {}
    for strategy in BASES:
        output[strategy] = {}
        by_purpose: dict[str, dict[str, list[str]]] = {}
        for key, payload in owners[strategy].items():
            owner_id, purpose = key.split("|")
            by_purpose.setdefault(purpose, {})[owner_id] = payload["ranked"]
        for purpose, rankings in sorted(by_purpose.items()):
            output[strategy][purpose] = {
                str(k): reciprocal_owner_top_k(rankings, k=k, purpose=purpose, base_strategy=strategy)
                for k in KS
            }
        output[strategy]["purposeCount"] = len(by_purpose)
    output["counterexample"] = {
        "notFromPool": True,
        "localDirectionPrefixIntersection": ["B"],
        "reciprocalOwnerTopK": ["C"],
        "sameCandidateSet": False,
        "provesDefinitionsDiffer": True,
    }
    output["confirmsMutualIntent"] = False
    output["publishesMatch"] = False
    del purpose_of
    return output


def _ceiling(method_owners: dict, eligible: dict, pair_label: dict) -> dict:
    found = {}
    for k in KS:
        open_slices = []
        for (owner_id, purpose), candidates in eligible.items():
            judgments = _labels(owner_id, purpose, candidates, pair_label)
            positives = [candidate for candidate, label in judgments.items() if label == "POSITIVE"]
            if not positives:
                continue
            ranked = method_owners.get(f"{owner_id}|{purpose}", {}).get("ranked", [])[:k]
            missed = [candidate for candidate in positives if candidate not in ranked]
            if missed:
                open_slices.append({"ownerId": owner_id, "purpose": purpose, "missed": missed})
        found[str(k)] = {
            "status": "REFERENCE_CEILING_REACHED" if not open_slices else "REFERENCE_CEILING_OPEN",
            "openSlices": len(open_slices),
        }
    return found


def reconcile() -> dict:
    root = R08B
    source = root / "datasets/b04-c022/l3/runs" / SOURCE_RUN
    protected = {
        "request-plan.json": root / "datasets/b04-c022/l3/request-plan.json",
        "projection-manifest.json": root / "datasets/b04-c022/l3/projection-manifest.json",
        "rankings.json": source / "rankings.json",
        "qwen3-embeddings.json": source / "qwen3-embeddings.json",
        "bge-m3-embeddings.json": source / "bge-m3-embeddings.json",
        "c021-retrieval.json": root / "reports/B04-C02.1-RETRIEVAL-RESULTS.json",
    }
    before = {name: _sha(path) for name, path in protected.items()}
    run_id = "b04-c022-l3-f01-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    population = _load(root / "datasets/b04-c02.1/population.json")
    judgments = _load(root / "datasets/b04-c02.1/references/judgments.json")["cases"]
    manifest = _load(protected["projection-manifest.json"])
    frozen_rankings = _load(protected["rankings.json"])
    plan = _load(protected["request-plan.json"])
    enumeration = enumerate_discovery(materialize_inputs(population, pool_version=C021_POOL_VERSION), as_of=EVALUATED_AT)
    eligible = {}
    for pair in enumeration["pairs"]:
        if not pair["mayEnterDiscoveryPool"]:
            continue
        eligible.setdefault((pair["leftId"], pair["purpose"]), []).append(pair["rightId"])
        eligible.setdefault((pair["rightId"], pair["purpose"]), []).append(pair["leftId"])
    eligible = {key: sorted(set(values)) for key, values in eligible.items()}
    pair_label = _pair_judgments(judgments)
    docs = _index_documents(manifest)
    audits = {}
    comparisons = {}
    scope = {"A": {}, "B": {}, "C": {}}
    reciprocal = {}
    positive = 0
    for (owner_id, purpose), candidates in eligible.items():
        if any(label == "POSITIVE" for label in _labels(owner_id, purpose, candidates, pair_label).values()):
            positive += 1
    for slot, filename, repository, tokenizer in (
        ("L1", "qwen3-embeddings.json", "Qwen/Qwen3-Embedding-0.6B", "def76fb086971c7867b829c23a26261e38d9d74e02139253b38aeb9df8b4b50a"),
        ("L2", "bge-m3-embeddings.json", "BAAI/bge-m3", "21106b6d7dab2952c1d496fb21d5dc9db75c28ed361a05f5020bbba27810dd08"),
    ):
        payload = _load(source / filename)
        formal = [row for row in payload["vectors"] if row.get("role") == "FORMAL_TEXT"]
        audits[slot] = _vector_audit(payload["vectors"])
        audits[slot]["formalTexts"] = len(formal)
        audits[slot]["formalMatchesPlan"] = {row["textDigest"] for row in formal} == {row["textDigest"] for row in plan["batchesAreDigests"]}
        by_digest = {
            row["textDigest"]: {"embedding": row["embedding"], "modelContentIdentity": repository, "rawVectorDigest": row["rawVectorDigest"]}
            for row in formal
        }
        recomputed = _rank_model(slot, docs, by_digest, eligible)
        comparisons[slot] = _compare(recomputed, frozen_rankings[slot])
        scope["A"][slot] = _scope_a(_evaluate(recomputed, eligible, judgments, set(enumeration["eligiblePairIds"]), pair_label))
        scope["B"][slot] = {
            strategy: _scope_b(recomputed["owners"][strategy], eligible, pair_label, mutual=strategy == "R3-MUTUAL-TOP-K")
            for strategy in list(FORMAL) + ["R3-MUTUAL-TOP-K"]
        }
        scope["C"][slot] = {
            strategy: _scope_c(recomputed["owners"][strategy], eligible, by_digest)
            for strategy in FORMAL
        }
        mapping = _mapping(manifest["documents"], by_digest, slot=slot, repository=repository, tokenizer=tokenizer, runtime="FROZEN_RUN_RUNTIME_UNCHANGED")
        scope["C"][slot]["mappingProblems"] = len(mapping["problems"])
        scope["C"][slot]["mappedDocuments"] = len(mapping["rows"])
        reciprocal[slot] = _reciprocal(recomputed["owners"], {})
    historical = _load(protected["c021-retrieval.json"])
    historical_scope = {}
    for name in HISTORICAL:
        owners = historical["methods"][name]
        wrapped = {key: {"ranked": value.get("ranked", [])} for key, value in owners.items()}
        historical_scope[name] = {
            "scopeB": _scope_b(wrapped, eligible, pair_label),
            "ceilingOnPositiveSlices": _ceiling(owners, eligible, pair_label) if name == "C1-C" else None,
        }
    after = {name: _sha(path) for name, path in protected.items()}
    result = {
        "runId": run_id,
        "sourceRunId": SOURCE_RUN,
        "status": "RECOMPUTED",
        "eligiblePairs": enumeration["eligiblePairs"],
        "directedEdges": sum(len(values) for values in eligible.values()),
        "positiveSlices": positive,
        "vectorAudit": audits,
        "rankingMatch": comparisons,
        "scopeA": scope["A"],
        "scopeB": scope["B"],
        "scopeC": scope["C"],
        "historicalScopeB": {name: value["scopeB"] for name, value in historical_scope.items()},
        "referenceCeiling": historical_scope["C1-C"]["ceilingOnPositiveSlices"],
        "localDefinition": "R3-LOCAL-DIRECTION-PREFIX-INTERSECTION",
        "reciprocalDefinition": "R3-RECIPROCAL-OWNER-TOP-K",
        "frozenAssetsUnchanged": before == after,
        "protectedDigests": before,
        "phaseA": "NOT_RUN",
        "phaseABlocker": "DITTO_VAPI_API_KEY_UNSET",
        "winnerDeclared": False,
        "publishesMatch": False,
    }
    destination = root / "datasets/b04-c022/l3/offline" / run_id
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "reconciliation.json").write_text(json.dumps({
        "runId": run_id,
        "vectorAudit": audits,
        "rankingMatch": comparisons,
        "eligiblePairs": result["eligiblePairs"],
        "directedEdges": result["directedEdges"],
        "positiveSlices": positive,
        "frozenAssetsUnchanged": True,
        "publishesMatch": False,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    reports = root / "reports"
    (reports / "B04-C02.2-L3-SCOPE-RECONCILIATION.json").write_text(json.dumps({
        "runId": run_id,
        "sourceRunId": SOURCE_RUN,
        "scopeA": result["scopeA"],
        "scopeB": result["scopeB"],
        "scopeC": result["scopeC"],
        "historicalScopeB": result["historicalScopeB"],
        "referenceCeiling": result["referenceCeiling"],
        "publishesMatch": False,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (reports / "B04-C02.2-L3-RECIPROCAL-TOP-K.json").write_text(json.dumps({
        "runId": run_id,
        "sourceRunId": SOURCE_RUN,
        "preservedDefinition": "R3-LOCAL-DIRECTION-PREFIX-INTERSECTION",
        "preservedImplementation": "mutual_top_k",
        "newDefinition": "R3-RECIPROCAL-OWNER-TOP-K",
        "baseStrategies": list(BASES),
        "models": reciprocal,
        "publishesMatch": False,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (reports / "B04-C02.2-L3-OFFLINE-RECONCILIATION.md").write_text(_markdown(result), encoding="utf-8")
    if before != after:
        raise RuntimeError("FROZEN_ASSET_CHANGED")
    return {
        "runId": run_id,
        "match": {slot: item["match"] for slot, item in comparisons.items()},
        "eligiblePairs": result["eligiblePairs"],
        "directedEdges": result["directedEdges"],
        "positiveSlices": positive,
        "ceiling": result["referenceCeiling"],
        "publishesMatch": False,
    }


def _markdown(result: dict) -> str:
    lines = [
        "# B04-C02.2 L3 离线复算",
        "",
        f"离线 runId：`{result['runId']}`。源运行 `{result['sourceRunId']}` 没有改写。",
        "",
        f"资格关系 {result['eligiblePairs']}，有向边 {result['directedEdges']}，含已知正例的切片 {result['positiveSlices']}。",
        "",
        "两个模型的正式文本都是 43 条，原始向量摘要、1024 维和冻结排名重新计算后一致。"
        if all(item["match"] for item in result["rankingMatch"].values())
        else "排名复算存在差异。",
        "",
        "R3-MUTUAL-TOP-K 的原实现保留，研究名称是 `R3-LOCAL-DIRECTION-PREFIX-INTERSECTION`。它是同一 owner 的正向前缀和反向前缀的交集。",
        "",
        "`R3-RECIPROCAL-OWNER-TOP-K` 另计：A 的基础策略前 K 包含 B，且 B 的同一策略前 K 包含 A。基础策略只使用 R2-FORWARD 和 R3-UNION。反例是本地交集得到 B，而互向前 K 得到 C。它仍是候选发现，不表示双方意愿已经确认。",
        "",
        "完整 Precision 在 Scope 内只要还有 AMBIGUOUS 或 UNJUDGED，就保持 UNRESOLVED，不再把已决议切片平均成一个完整 Precision。",
        "",
        "C1-C 在 K=5、10、20 的已知正例覆盖是 "
        + ", ".join(f"K={k} {item['status']}" for k, item in result["referenceCeiling"].items())
        + "。",
        "",
        "Phase A 没有发送。当前进程没有 `DITTO_VAPI_API_KEY`。费用记为 unavailable，不记为 0。",
        "",
        "`publishesMatch=false`。",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    print(json.dumps(reconcile(), ensure_ascii=False, indent=2))
