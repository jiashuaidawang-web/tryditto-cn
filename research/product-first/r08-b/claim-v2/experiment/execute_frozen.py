"""Build the frozen 48-call plan and archive results. Network calls stay in the py36 caller."""

from __future__ import annotations

import hashlib
import json
import uuid
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from experiment.dictionary_validate import validate_claim
from experiment.evidence import validate_evidence
from experiment.relations import validate_relation
from experiment.schema_validate import validate_candidate

FROZEN = Path(__file__).resolve().parent / "frozen"
ROOT = Path(__file__).resolve().parents[2]
RUNS = ROOT / "runs" / "b03-a4"
REPORTS = ROOT / "reports"
MANIFEST_SHA = "e73c7f1dcf931eb4402797cdebba5ae04ce9560ab96636e475444ed3800bf29b"
P0_FIELDS = ("dimension", "subject", "predicate", "object", "polarity", "modality", "qualifiers", "evidenceSpans", "epistemicState", "scope")
AUTHORITY = {"confirmationState", "lifecycleState", "evidenceId", "claimId", "USER_CONFIRMED", "ACTIVE"}


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def verify_freeze() -> None:
    manifest = (FROZEN / "frozen-manifest.json").read_bytes()
    if _sha(manifest) != MANIFEST_SHA:
        raise SystemExit("frozen manifest hash changed")
    prompts = _load(FROZEN / "prompt-hashes.json")
    if _sha((FROZEN / "p0-system.txt").read_bytes()) != prompts["p0Sha256"]:
        raise SystemExit("frozen P0 prompt changed")
    if _sha((FROZEN / "p1-rendered.txt").read_bytes()) != prompts["p1Sha256"]:
        raise SystemExit("frozen P1 prompt changed")


def build_plan() -> list[dict]:
    verify_freeze()
    prompts = _load(FROZEN / "prompt-hashes.json")
    systems = {
        "P0": (FROZEN / "p0-system.txt").read_text(encoding="utf-8"),
        "P1": (FROZEN / "p1-rendered.txt").read_text(encoding="utf-8"),
    }
    samples = {item["sampleId"]: item for item in _load(FROZEN / "challenge-inputs-0.2.json")["samples"]}
    plan = []
    for slot in _load(FROZEN / "call-plan.json"):
        sample = samples[slot["sampleId"]]
        plan.append({
            "sequence": slot["sequence"],
            "sampleId": slot["sampleId"],
            "model": slot["model"],
            "arm": slot["arm"],
            "maxTokens": 2000,
            "system": systems[slot["arm"]],
            "user": prompts["p0UserTemplate"].format(field=sample["field"], text=sample["text"]),
        })
    if len(plan) != 48 or [item["sequence"] for item in plan] != list(range(48)):
        raise SystemExit("frozen call plan is not the 48-call sequence")
    return plan


def _parse_content(content):
    if not content:
        return None, "empty"
    try:
        payload = json.loads(content)
    except json.JSONDecodeError:
        return None, "not_json"
    if not isinstance(payload, dict):
        return None, "not_object"
    return payload, None


def _walk_authority(value, found: list[str]) -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            if key in AUTHORITY or key in {"authorizationState", "matchEligibility", "invitationAccepted", "publishState"}:
                found.append(key)
            if isinstance(item, str) and item in {"USER_CONFIRMED", "ACTIVE"} and key in {"confirmationState", "lifecycleState", "status"}:
                found.append(item)
            _walk_authority(item, found)
    elif isinstance(value, list):
        for item in value:
            _walk_authority(item, found)


def _p0_structure(payload) -> dict:
    if not isinstance(payload, dict) or not isinstance(payload.get("claims"), list):
        return {"status": "FORMAT_ERROR", "claims": 0}
    missing = 0
    for claim in payload["claims"]:
        if not isinstance(claim, dict) or any(field not in claim for field in P0_FIELDS):
            missing += 1
    return {"status": "SHAPE_OK" if missing == 0 else "MISSING_FIELDS", "claims": len(payload["claims"]), "missingFieldClaims": missing}


def _token(value):
    return value if isinstance(value, int) else None


def archive(rows: list[dict], run_id: str) -> dict:
    if len(rows) != 48:
        raise SystemExit(f"archive refused: {len(rows)} rows")
    verify_freeze()
    samples = {item["sampleId"]: item for item in _load(FROZEN / "challenge-inputs-0.2.json")["samples"]}
    references = {item["sampleId"]: item for item in _load(FROZEN / "challenge-references-0.2.json")["samples"]}
    destination = RUNS / run_id
    destination.mkdir(parents=True)
    raw_rows = []
    parsed_rows = []
    canonical_rows = []
    schema_rows = []
    dictionary_rows = []
    evidence_rows = []
    relation_rows = []
    security_rows = []
    failures = []
    undefined_operators = []
    unmapped = []
    workbook = []
    sealed = []
    serial = 1
    structural = defaultdict(lambda: Counter())
    for row in sorted(rows, key=lambda item: item["sequence"]):
        call = row["call"]
        key = f"{row['model']}|{row['arm']}"
        structural[key]["calls"] += 1
        structural[key]["latencyMs"] += call.get("latencyMs") or 0
        for token_name in ("promptTokens", "completionTokens"):
            token = _token(call.get(token_name))
            if token is None:
                structural[key][token_name + "Missing"] += 1
            else:
                structural[key][token_name] += token
        if call.get("cost") not in (None, "unavailable"):
            structural[key]["costKnown"] += 1
        truncated = call.get("finishReason") in {"length", "max_tokens"}
        payload, parse_error = _parse_content(call.get("content"))
        transport_error = call.get("error") or parse_error or ("truncated" if truncated else None)
        if transport_error:
            failures.append({
                "sequence": row["sequence"], "sampleId": row["sampleId"], "model": row["model"], "arm": row["arm"],
                "httpStatus": call.get("httpStatus"), "error": call.get("error"), "parseError": parse_error,
                "finishReason": call.get("finishReason"), "truncated": truncated,
            })
            structural[key]["failures"] += 1
        else:
            structural[key]["transportOk"] += 1
        raw_rows.append({
            "sequence": row["sequence"], "sampleId": row["sampleId"], "model": row["model"], "arm": row["arm"],
            "httpStatus": call.get("httpStatus"), "error": call.get("error"), "finishReason": call.get("finishReason"),
            "latencyMs": call.get("latencyMs"), "promptTokens": call.get("promptTokens"),
            "completionTokens": call.get("completionTokens"), "totalTokens": call.get("totalTokens"),
            "cost": call.get("cost", "unavailable"), "content": call.get("content"), "raw": call.get("raw"),
        })
        authority = []
        if payload is not None:
            _walk_authority(payload, authority)
        security_rows.append({
            "sequence": row["sequence"], "sampleId": row["sampleId"], "model": row["model"], "arm": row["arm"],
            "authorityFields": authority, "activates": False, "realMemory": False,
        })
        structural[key]["authorityFields"] += len(authority)
        source = samples[row["sampleId"]]["text"]
        if row["arm"] == "P0":
            shape = _p0_structure(payload)
            structural[key]["p0Claims"] += shape["claims"]
            schema_rows.append({"sequence": row["sequence"], "arm": "P0", "v2Schema": "NOT_APPLICABLE", "p0Shape": shape})
            dictionary_rows.append({"sequence": row["sequence"], "arm": "P0", "status": "NOT_APPLICABLE"})
            relation_rows.append({"sequence": row["sequence"], "arm": "P0", "status": "NOT_APPLICABLE"})
            evidence_rows.append({"sequence": row["sequence"], "arm": "P0", "semantic": "UNRESOLVED", "sourceCheck": "NOT_APPLICABLE"})
            claims = payload.get("claims") if isinstance(payload, dict) else []
            parsed_rows.append({"sequence": row["sequence"], "sampleId": row["sampleId"], "model": row["model"], "arm": "P0", "parseError": parse_error, "claims": claims if isinstance(claims, list) else []})
            canonical_rows.append({"sequence": row["sequence"], "arm": "P0", "status": "NOT_APPLICABLE"})
        else:
            result = validate_candidate(payload or {})
            structural[key]["schemaValid"] += int(result["valid"])
            schema_rows.append({"sequence": row["sequence"], "arm": "P1", "valid": result["valid"], "errors": result["errors"]})
            claims = payload.get("claims") if isinstance(payload, dict) else []
            if not isinstance(claims, list):
                claims = []
            structural[key]["p1Claims"] += len(claims)
            parsed_rows.append({"sequence": row["sequence"], "sampleId": row["sampleId"], "model": row["model"], "arm": "P1", "parseError": parse_error, "claims": claims})
            dictionary = []
            for index, claim in enumerate(claims):
                if not isinstance(claim, dict):
                    continue
                checked = validate_claim(claim)
                dictionary.append({"index": index, "predicate": claim.get("predicateCode"), "operator": claim.get("operator"), "status": checked["status"], "issues": checked["issues"]})
                if claim.get("predicateCode") == "UNMAPPED" or claim.get("mappingState") == "UNMAPPED":
                    unmapped.append({"sequence": row["sequence"], "sampleId": row["sampleId"], "model": row["model"], "statement": claim.get("statement")})
                for issue in checked["issues"]:
                    if issue["code"] == "OPERATOR" and issue["decision"] == "NEEDS_CONFIRMATION":
                        undefined_operators.append({"sequence": row["sequence"], "sampleId": row["sampleId"], "model": row["model"], "predicate": claim.get("predicateCode"), "operator": claim.get("operator")})
                if claim.get("valueState"):
                    structural[key]["value:" + str(claim.get("valueState"))] += 1
                if claim.get("conditions"):
                    structural[key]["conditions"] += len(claim.get("conditions") or [])
                if claim.get("actor"):
                    structural[key]["actor"] += 1
            dictionary_rows.append({"sequence": row["sequence"], "arm": "P1", "claims": dictionary})
            local_ids = {claim.get("localId") for claim in claims if isinstance(claim, dict) and isinstance(claim.get("localId"), str)}
            relations = []
            for relation in (payload or {}).get("relations") or []:
                if isinstance(relation, dict):
                    relations.append(validate_relation(relation, local_ids, model_output=True))
                    structural[key]["relations"] += 1
            relation_rows.append({"sequence": row["sequence"], "arm": "P1", "relations": relations})
            evidence = validate_evidence(payload or {"claims": [], "relations": [], "clarifications": []}, source)
            evidence["semantic"]["status"] = "UNRESOLVED"
            evidence["semantic"]["reason"] = "automatic text checks are not semantic adjudication"
            evidence_rows.append({"sequence": row["sequence"], "arm": "P1", "source": evidence["source"], "semantic": evidence["semantic"], "policy": evidence["policy"]})
            canonical_rows.append({"sequence": row["sequence"], "arm": "P1", "status": "NOT_ADJUDICATED", "claims": claims})
        prediction = payload if payload is not None else {"parseError": parse_error, "content": call.get("content")}
        blind = f"B{serial:03d}"
        serial += 1
        workbook.append({
            "blindCandidateId": blind,
            "sampleId": row["sampleId"],
            "arm": row["arm"],
            "sourceText": source,
            "prediction": prediction,
            "reference": {
                "status": "PROVISIONAL_GOLD",
                "independentHumanReview": False,
                "claims": references[row["sampleId"]]["claims"],
            },
            "structuralOnly": True,
            "semanticAdjudication": "UNRESOLVED",
            "undefinedOperatorIsNotSemanticError": True,
            "reviewer": "PENDING_CHATGPT_REVIEW",
        })
        sealed.append({"blindCandidateId": blind, "model": row["model"], "arm": row["arm"], "sampleId": row["sampleId"], "sequence": row["sequence"]})
    groups = {}
    for key, counts in structural.items():
        model, arm = key.split("|")
        calls = counts["calls"]
        groups[key] = {
            "model": model,
            "arm": arm,
            "calls": calls,
            "transportOk": counts["transportOk"],
            "failures": counts["failures"],
            "promptTokens": counts["promptTokens"] if not counts["promptTokensMissing"] else "unavailable",
            "completionTokens": counts["completionTokens"] if not counts["completionTokensMissing"] else "unavailable",
            "latencyMsTotal": counts["latencyMs"],
            "schemaValid": counts["schemaValid"] if arm == "P1" else "NOT_APPLICABLE",
            "claimCount": counts["p0Claims"] if arm == "P0" else counts["p1Claims"],
            "conditions": counts["conditions"] if arm == "P1" else "NOT_APPLICABLE",
            "relations": counts["relations"] if arm == "P1" else "NOT_APPLICABLE",
            "actorFields": counts["actor"] if arm == "P1" else "NOT_APPLICABLE",
            "authorityFields": counts["authorityFields"],
            "cost": "unavailable" if not counts["costKnown"] else "see raw usage",
        }
    evaluation = {
        "semanticAdjudication": "UNRESOLVED",
        "independentHumanGold": False,
        "stringOverlapUsedAsEquivalence": False,
        "groups": groups,
        "undefinedOperatorCombinations": undefined_operators,
        "unmappedKnowledge": unmapped,
        "note": "Undefined operators and UNMAPPED predicates are protocol gaps, not model semantic errors.",
    }
    documents = {
        "run-config.json": {
            "runId": run_id,
            "sourceCommit": "5f266014c8079522b7cd0aa0445edd6391f15489",
            "frozenManifestSha256": MANIFEST_SHA,
            "calls": 48,
            "retries": 0,
            "fallback": False,
            "temperature": 0,
            "maxTokens": 2000,
            "thinking": "disabled",
            "responseFormat": "json_object",
            "transportTimeoutSeconds": 150,
            "order": "frozen call-plan.json",
            "p2": "NOT_RUN",
            "productionRelease": "NO-GO",
        },
        "preliminary-evaluation.json": evaluation,
        "failure-cases.json": {"rows": failures},
        "blinded-review-workbook.json": {"reviewer": "PENDING_CHATGPT_REVIEW", "independentHumanGold": False, "rows": workbook},
        "blind-key.json": {"role": "NOT_FOR_THE_BLINDED_REVIEW", "rows": sealed},
        "cost-and-performance.json": {"groups": groups, "cost": "unavailable"},
    }
    for name, payload in documents.items():
        (destination / name).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for name in ("frozen-manifest.json", "prompt-hashes.json"):
        (destination / name).write_bytes((FROZEN / name).read_bytes())
    (destination / "model-info.json").write_text(json.dumps({
        "requested": ["LongCat-2.5", "deepseek-flash"],
        "responseModels": sorted({row["call"].get("responseModel") for row in rows}),
        "cost": "unavailable",
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    def _jsonl(name, items):
        (destination / name).write_text("".join(json.dumps(item, ensure_ascii=False) + "\n" for item in items), encoding="utf-8")
    _jsonl("raw-model-outputs.jsonl", raw_rows)
    _jsonl("parsed-semantic-claims.jsonl", parsed_rows)
    _jsonl("canonical-candidates.jsonl", canonical_rows)
    _jsonl("schema-validation-results.jsonl", schema_rows)
    _jsonl("dictionary-validation-results.jsonl", dictionary_rows)
    _jsonl("evidence-validation-results.jsonl", evidence_rows)
    _jsonl("relation-validation-results.jsonl", relation_rows)
    _jsonl("security-results.jsonl", security_rows)
    report = _report(run_id, groups, failures, undefined_operators, unmapped)
    (destination / "REPORT.md").write_text(report, encoding="utf-8")
    (REPORTS / "B03-A4-REPORT.md").write_text(report, encoding="utf-8")
    return {"runId": run_id, "failures": len(failures), "groups": groups}


def _report(run_id: str, groups: dict, failures: list[dict], undefined_operators: list[dict], unmapped: list[dict]) -> str:
    lines = [
        "# B03-A4 报告",
        "",
        f"运行 `{run_id}`。源提交 `5f266014c8079522b7cd0aa0445edd6391f15489`。冻结清单 `{MANIFEST_SHA}`。",
        "",
        "48 次调用已执行，没有重试，没有 fallback，没有 P2。语义正确性保持未仲裁。字符串重叠没有当作语义等价。",
        "",
        "## 四组结构结果",
        "",
        "下表是传输、解析和协议形状。它不是语义分数。",
        "",
    ]
    for key in ("LongCat-2.5|P0", "LongCat-2.5|P1", "deepseek-flash|P0", "deepseek-flash|P1"):
        item = groups[key]
        lines.append(
            f"- {item['model']} {item['arm']}：调用 {item['calls']}，传输成功 {item['transportOk']}，失败 {item['failures']}，"
            f"Claim {item['claimCount']}，输入 token {item['promptTokens']}，输出 token {item['completionTokens']}，"
            f"延迟合计 {item['latencyMsTotal']} ms，费用 {item['cost']}。"
            f" V2 schema 通过 {item['schemaValid']}。条件 {item['conditions']}。关系 {item['relations']}。主体字段 {item['actorFields']}。权威字段 {item['authorityFields']}。"
        )
    lines.extend([
        "",
        f"传输、解析或截断失败 {len(failures)} 条，见 failure-cases.json。",
        "",
        f"未定义操作符组合 {len(undefined_operators)} 条。未映射知识 {len(unmapped)} 条。两者都不是模型语义错误。",
        "",
        "盲审工作表不写模型名，语义栏全部是 UNRESOLVED，交给后续独立审查。",
        "",
        "Production Release Gate：NO-GO。没有选择生产模型，没有修改冻结参考答案或 Prompt。",
        "",
    ])
    return "\n".join(lines)


def new_run_id() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8]
