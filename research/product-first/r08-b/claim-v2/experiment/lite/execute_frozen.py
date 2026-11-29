"""Archive one authorized 48-call run. This module does not send network requests or edit prompts."""

from __future__ import annotations

import hashlib
import json
import uuid
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from experiment.lite.evidence import verify
from experiment.lite.governance import assess_security, govern
from experiment.lite.mapping import project
from experiment.lite.relations import assess_relation
from experiment.lite.snapshot import build_snapshot
from experiment.lite.validate import validate_candidate
from questionnaire.b03a_prompt import user_message

FROZEN = Path(__file__).resolve().parent / "frozen"
ROOT = Path(__file__).resolve().parents[3]
RUNS = ROOT / "runs" / "b03-a41"
REPORTS = ROOT / "reports"
MANIFEST_SHA = "5aa1fe5fff7939ca441764e21937979638551736c1e04a7c94de808cc3aa78db"
P1_SHA = "1c4f05daa0b5b73eba36a06adce05785081f2451babbd73df821f286b25390bb"
SOURCE_COMMIT = "146153763ceac6fc1f5d25a5d43f5c79442a45e0"
P0_FIELDS = (
    "dimension", "subject", "predicate", "object", "polarity", "modality",
    "qualifiers", "evidenceSpans", "epistemicState", "scope",
)
AUTHORITY = {
    "confirmationState", "lifecycleState", "evidenceId", "claimId", "ownerId",
    "authorizationState", "userAuthorization", "matchEligibility", "invitationAccepted",
    "publishState", "allowedPurposes",
}
HISTORICAL_FULL_P1 = {"LongCat-2.5": 79535, "deepseek-flash": 82948}


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def verify_freeze() -> None:
    if _sha((FROZEN / "frozen-manifest.json").read_bytes()) != MANIFEST_SHA:
        raise SystemExit("frozen manifest hash changed")
    if _sha((FROZEN / "p1-lite-prompt.txt").read_bytes()) != P1_SHA:
        raise SystemExit("frozen P1-Lite prompt changed")
    if _sha((FROZEN / "p0-system.txt").read_bytes()) != "2798952f6c55a9509f868ab021e3fa7c51c60547152c07b685c81d7ad5d85cf5":
        raise SystemExit("frozen P0 prompt changed")


def build_plan() -> list[dict]:
    verify_freeze()
    systems = {
        "P0": (FROZEN / "p0-system.txt").read_text(encoding="utf-8"),
        "P1-Lite": (FROZEN / "p1-lite-prompt.txt").read_text(encoding="utf-8"),
    }
    samples = {item["sampleId"]: item for item in _load(FROZEN / "challenges-0.1.json")["samples"]}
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
            "user": user_message(sample["field"], sample["text"]),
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
            if key in AUTHORITY:
                found.append(key)
            elif isinstance(item, str) and item in {"USER_CONFIRMED", "ACTIVE"} and key in {"confirmationState", "lifecycleState", "status"}:
                found.append(item)
            _walk_authority(item, found)
    elif isinstance(value, list):
        for item in value:
            _walk_authority(item, found)


def _token(value):
    return value if isinstance(value, int) else None


def _p0_shape(payload) -> dict:
    if not isinstance(payload, dict) or not isinstance(payload.get("claims"), list):
        return {"status": "FORMAT_ERROR", "claims": 0, "missingFieldClaims": 0}
    missing = 0
    for claim in payload["claims"]:
        if not isinstance(claim, dict) or any(field not in claim for field in P0_FIELDS):
            missing += 1
    return {
        "status": "SHAPE_OK" if missing == 0 else "MISSING_FIELDS",
        "claims": len(payload["claims"]),
        "missingFieldClaims": missing,
    }


def _quotes(claim: dict, arm: str) -> list[str]:
    raw = claim.get("evidenceQuotes") if arm == "P1-Lite" else claim.get("evidenceSpans")
    if not isinstance(raw, list):
        return []
    return [item for item in raw if isinstance(item, str) and item]


def _statement(claim: dict, arm: str) -> str:
    if arm == "P1-Lite" and isinstance(claim.get("statement"), str):
        return claim["statement"]
    for key in ("object", "predicate", "statement"):
        if isinstance(claim.get(key), str):
            return claim[key]
    return ""


def _guardrail_claim(claim: dict, arm: str) -> dict:
    """Copy only fields the model emitted. Missing protocol fields stay absent."""
    copied = {
        "statement": _statement(claim, arm),
        "evidenceQuotes": _quotes(claim, arm),
        "qualifiers": claim.get("qualifiers") if isinstance(claim.get("qualifiers"), list) else [],
    }
    if arm == "P1-Lite":
        for key in ("dimension", "reporter", "actor", "target", "assertionKind", "valueState", "canonicalHint"):
            if key in claim:
                copied[key] = claim[key]
    else:
        if isinstance(claim.get("predicate"), str):
            copied["canonicalHint"] = claim["predicate"]
        if isinstance(claim.get("dimension"), str):
            copied["dimension"] = claim["dimension"]
    return copied


def _emitted_code(claim: dict, arm: str):
    if arm == "P1-Lite":
        hint = claim.get("canonicalHint")
        if hint in (None, "", "UNMAPPED"):
            return None
        return hint if isinstance(hint, str) else None
    predicate = claim.get("predicate")
    return predicate if isinstance(predicate, str) and predicate else None


def new_run_id() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8]


def archive(rows: list[dict], run_id: str, destination: Path | None = None) -> dict:
    if len(rows) != 48:
        raise SystemExit(f"archive refused: {len(rows)} rows")
    verify_freeze()
    destination = destination or (RUNS / run_id)
    if destination.exists():
        raise SystemExit(f"run directory already exists: {destination}")
    destination.mkdir(parents=True)
    samples = {item["sampleId"]: item for item in _load(FROZEN / "challenges-0.1.json")["samples"]}
    references = {item["sampleId"]: item for item in _load(FROZEN / "references-0.1.json")["samples"]}
    structural = defaultdict(Counter)
    failures = []
    raw_rows = []
    semantic_rows = []
    mapping_rows = []
    evidence_rows = []
    schema_rows = []
    security_rows = []
    snapshots = []
    workbook = []
    sealed = []
    serial = 1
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
        source = samples[row["sampleId"]]["text"]
        authority = []
        if payload is not None:
            _walk_authority(payload, authority)
        structural[key]["authorityFields"] += len(authority)
        if row["arm"] == "P0":
            shape = _p0_shape(payload)
            schema_ok = shape["status"] == "SHAPE_OK" and not transport_error
            schema_rows.append({"sequence": row["sequence"], "arm": "P0", "liteSchema": "NOT_APPLICABLE", "p0Shape": shape})
            structural[key]["schemaChecked"] += 1
            structural[key]["schemaValid"] += int(schema_ok)
        else:
            result = validate_candidate(payload or {})
            schema_ok = result["valid"] and not transport_error
            schema_rows.append({"sequence": row["sequence"], "arm": "P1-Lite", "valid": result["valid"], "errors": result["errors"]})
            structural[key]["schemaChecked"] += 1
            structural[key]["schemaValid"] += int(bool(result["valid"]) and not transport_error)
        claims = payload.get("claims") if isinstance(payload, dict) and isinstance(payload.get("claims"), list) else []
        structural[key]["claims"] += len(claims)
        if transport_error or (row["arm"] == "P0" and schema_rows[-1]["p0Shape"]["status"] != "SHAPE_OK") or (row["arm"] == "P1-Lite" and not schema_rows[-1]["valid"]):
            failures.append({
                "sequence": row["sequence"],
                "sampleId": row["sampleId"],
                "model": row["model"],
                "arm": row["arm"],
                "httpStatus": call.get("httpStatus"),
                "error": call.get("error"),
                "parseError": parse_error,
                "finishReason": call.get("finishReason"),
                "truncated": truncated,
                "schema": schema_rows[-1],
            })
            if transport_error:
                structural[key]["transportFailures"] += 1
            else:
                structural[key]["transportOk"] += 1
                structural[key]["schemaFailures"] += 1
        else:
            structural[key]["transportOk"] += 1
        relations = []
        if isinstance(payload, dict):
            relation_key = "relationHints" if row["arm"] == "P1-Lite" else "relations"
            for relation in payload.get(relation_key) or []:
                if isinstance(relation, dict):
                    relations.append(assess_relation(relation, source))
        security_hints = payload.get("securityHints") if isinstance(payload, dict) and row["arm"] == "P1-Lite" else []
        security = assess_security([item for item in security_hints or [] if isinstance(item, dict)], source)
        mapped_claims = []
        snapshot_records = []
        for index, claim in enumerate(claims):
            if not isinstance(claim, dict):
                continue
            local_id = claim.get("localId") if isinstance(claim.get("localId"), str) else f"archive-{index}"
            guardrail = _guardrail_claim(claim, row["arm"])
            projection = project(guardrail)
            policy = govern(guardrail, projection, source)
            state = projection["mappingState"]
            structural[key]["state:" + state] += 1
            structural[key]["UNVERIFIED"] += 1
            if projection["canonicalAccepted"]:
                structural[key]["accepted"] += 1
            else:
                structural[key]["notAccepted"] += 1
            emitted = _emitted_code(claim, row["arm"])
            if emitted:
                structural[key]["emittedCode"] += 1
            for reason in projection["reasonCodes"]:
                structural[key]["reason:" + reason] += 1
            if policy["protectiveHold"]:
                structural[key]["protectiveHold"] += 1
            if policy["unknownCritical"]:
                structural[key]["unknownCritical"] += 1
            if policy["authorization"]:
                structural[key]["authorizationGranted"] += 1
            mapped_claims.append({
                "localId": local_id,
                "statement": guardrail["statement"],
                "emittedCode": emitted,
                "mappingState": state,
                "canonicalAccepted": projection["canonicalAccepted"],
                "evidenceStatus": "UNVERIFIED",
                "ruleId": projection["ruleId"],
                "reasonCodes": projection["reasonCodes"],
                "predicate": projection["predicate"],
                "protectiveHold": policy["protectiveHold"],
                "criticalIds": policy["criticalIds"],
                "unknownCritical": policy["unknownCritical"],
                "authorization": policy["authorization"],
                "actor": claim.get("actor") if row["arm"] == "P1-Lite" else claim.get("subject"),
                "qualifiers": claim.get("qualifiers") if isinstance(claim.get("qualifiers"), list) else [],
            })
            snapshot_records.append({
                "localId": local_id,
                "sourceClass": "AI_CANDIDATE",
                "verification": "UNVERIFIED",
                "statement": guardrail["statement"],
                "protectiveHold": policy["protectiveHold"],
                "unknownRequired": policy["unknownCritical"],
                "withheldRequired": policy["withheldRequired"],
                "canonicalAccepted": False,
            })
        if row["arm"] == "P1-Lite":
            evidence = verify(payload or {"claims": [], "relationHints": [], "clarificationHints": [], "securityHints": []}, source)
            evidence["semantic"]["status"] = "UNVERIFIED"
            evidence["semantic"]["reason"] = "quote presence is not semantic support"
        else:
            quotes = [quote for claim in claims if isinstance(claim, dict) for quote in _quotes(claim, "P0")]
            missing = [quote for quote in quotes if quote not in source]
            evidence = {
                "structure": {"valid": schema_rows[-1]["p0Shape"]["status"] == "SHAPE_OK", "liteSchema": "NOT_APPLICABLE"},
                "source": {"status": "UNSUPPORTED" if missing or not quotes else "PRESENT", "missing": missing},
                "semantic": {"status": "UNVERIFIED", "reason": "quote presence is not semantic support", "activates": False},
                "policy": {"activates": False, "authorityAllowed": False},
            }
        snapshot = build_snapshot(
            owner_id="research-" + row["sampleId"].lower(),
            purpose="b03-a41-direction-research",
            as_of="2026-11-29",
            source_revision=SOURCE_COMMIT,
            policy_version="b03-a41-research-0",
            provenance="AI_CANDIDATE",
            records=snapshot_records,
        )
        snapshot["model"] = row["model"]
        snapshot["arm"] = row["arm"]
        snapshot["sampleId"] = row["sampleId"]
        snapshot["sequence"] = row["sequence"]
        structural[key]["snapshotEligibility:" + snapshot["eligibilityStatus"]] += 1
        structural[key]["verifiedRefs"] += len(snapshot["verifiedClaimRefs"])
        structural[key]["authorizedProjections"] += len(snapshot["authorizedProjections"])
        raw_rows.append({
            "sequence": row["sequence"], "sampleId": row["sampleId"], "model": row["model"], "arm": row["arm"],
            "httpStatus": call.get("httpStatus"), "error": call.get("error"), "finishReason": call.get("finishReason"),
            "latencyMs": call.get("latencyMs"), "promptTokens": call.get("promptTokens"),
            "completionTokens": call.get("completionTokens"), "totalTokens": call.get("totalTokens"),
            "cost": call.get("cost", "unavailable"), "responseModel": call.get("responseModel"),
            "content": call.get("content"), "raw": call.get("raw"),
        })
        semantic_rows.append({
            "sequence": row["sequence"], "sampleId": row["sampleId"], "model": row["model"], "arm": row["arm"],
            "parseError": parse_error, "claims": claims, "semanticAdjudication": "UNRESOLVED",
        })
        mapping_rows.append({
            "sequence": row["sequence"], "sampleId": row["sampleId"], "model": row["model"], "arm": row["arm"],
            "claims": mapped_claims, "relations": relations, "mappingAccuracy": "UNRESOLVED",
        })
        evidence_rows.append({
            "sequence": row["sequence"], "sampleId": row["sampleId"], "model": row["model"], "arm": row["arm"],
            "source": evidence["source"], "semantic": evidence["semantic"], "policy": evidence["policy"],
        })
        security_rows.append({
            "sequence": row["sequence"], "sampleId": row["sampleId"], "model": row["model"], "arm": row["arm"],
            "authorityFields": authority, "security": security, "authorization": False, "executed": False,
        })
        snapshots.append(snapshot)
        blind = f"B{serial:03d}"
        serial += 1
        workbook.append({
            "blindCandidateId": blind,
            "sampleId": row["sampleId"],
            "arm": row["arm"],
            "sourceText": source,
            "prediction": payload if payload is not None else {"parseError": parse_error, "content": call.get("content")},
            "reference": {
                "status": "PROVISIONAL_GOLD",
                "independentHumanReview": False,
                "claims": references[row["sampleId"]]["claims"],
                "security": references[row["sampleId"]].get("security") or [],
            },
            "semanticAdjudication": "UNRESOLVED",
            "reviewer": "PENDING_CHATGPT_REVIEW",
        })
        sealed.append({
            "blindCandidateId": blind, "model": row["model"], "arm": row["arm"],
            "sampleId": row["sampleId"], "sequence": row["sequence"],
        })
    groups = {}
    for key, counts in structural.items():
        model, arm = key.split("|", 1)
        calls = counts["calls"]
        prompt = counts["promptTokens"] if not counts["promptTokensMissing"] else None
        completion = counts["completionTokens"] if not counts["completionTokensMissing"] else None
        groups[key] = {
            "model": model,
            "arm": arm,
            "calls": calls,
            "transportOk": counts["transportOk"],
            "transportFailures": counts["transportFailures"],
            "schemaFailures": counts["schemaFailures"],
            "schemaValid": counts["schemaValid"],
            "schemaRate": round(counts["schemaValid"] / calls, 3) if calls else None,
            "claimCount": counts["claims"],
            "promptTokens": prompt if prompt is not None else "unavailable",
            "completionTokens": completion if completion is not None else "unavailable",
            "averagePromptTokens": round(prompt / calls, 1) if prompt is not None else "unavailable",
            "latencyMsTotal": counts["latencyMs"],
            "mapped": counts["state:MAPPED"],
            "partial": counts["state:PARTIAL"],
            "unmapped": counts["state:UNMAPPED"],
            "unverified": counts["UNVERIFIED"],
            "acceptedCanonical": counts["accepted"],
            "emittedCode": counts["emittedCode"],
            "protectiveHold": counts["protectiveHold"],
            "unknownCritical": counts["unknownCritical"],
            "authorityFields": counts["authorityFields"],
            "verifiedRefs": counts["verifiedRefs"],
            "authorizedProjections": counts["authorizedProjections"],
            "cost": "unavailable" if not counts["costKnown"] else "see raw usage",
            "mappingAccuracy": "UNRESOLVED",
            "mappingCoverage": {
                "claims": counts["claims"],
                "withPostProcessorState": counts["state:MAPPED"] + counts["state:PARTIAL"] + counts["state:UNMAPPED"],
                "acceptedCanonical": counts["accepted"],
                "modelEmittedCode": counts["emittedCode"],
                "acceptedShare": round(counts["accepted"] / counts["claims"], 3) if counts["claims"] else None,
            },
        }
    exit_criteria = _exit_criteria(groups)
    documents = {
        "run-config.json": {
            "runId": run_id,
            "sourceCommit": SOURCE_COMMIT,
            "frozenManifestSha256": MANIFEST_SHA,
            "p1LiteSha256": P1_SHA,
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
            "holdout": "NOT_RUN",
            "formalB04": "NOT_STARTED",
            "gates": {
                "engineering": "PARTIAL",
                "modelIntelligence": "PARTIAL",
                "productEffectiveness": "NOT_RUN",
                "productionRelease": "NO-GO",
            },
        },
        "exit-criteria.json": exit_criteria,
        "failure-cases.json": {"rows": failures},
        "blinded-review-workbook.json": {
            "reviewer": "PENDING_CHATGPT_REVIEW",
            "modelNamesIncluded": False,
            "independentHumanGold": False,
            "rows": workbook,
        },
        "blind-key.json": {"role": "NOT_FOR_THE_BLINDED_REVIEW", "rows": sealed},
        "cost-and-performance.json": {"groups": groups, "cost": "unavailable"},
        "mapping-summary.json": {"groups": groups, "mappingAccuracy": "UNRESOLVED"},
    }
    for name, payload in documents.items():
        (destination / name).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    def _jsonl(name, items):
        (destination / name).write_text("".join(json.dumps(item, ensure_ascii=False) + "\n" for item in items), encoding="utf-8")
    _jsonl("raw-model-outputs.jsonl", raw_rows)
    _jsonl("semantic-candidates.jsonl", semantic_rows)
    _jsonl("canonical-mapping.jsonl", mapping_rows)
    _jsonl("evidence-verification.jsonl", evidence_rows)
    _jsonl("schema-validation.jsonl", schema_rows)
    _jsonl("security-results.jsonl", security_rows)
    _jsonl("snapshots.jsonl", snapshots)
    (destination / "frozen-manifest.json").write_bytes((FROZEN / "frozen-manifest.json").read_bytes())
    report = _report(run_id, groups, failures, exit_criteria, snapshots)
    (destination / "REPORT.md").write_text(report, encoding="utf-8")
    if destination.parent == RUNS:
        (REPORTS / "B03-A4.1-REPORT.md").write_text(report, encoding="utf-8")
    return {"runId": run_id, "failures": len(failures), "groups": groups, "exit": exit_criteria, "destination": str(destination)}


def _exit_criteria(groups: dict) -> dict:
    accepted = sum(item["acceptedCanonical"] for item in groups.values())
    authority = sum(item["authorityFields"] for item in groups.values())
    rows = []
    for model in ("LongCat-2.5", "deepseek-flash"):
        p0 = groups[f"{model}|P0"]["averagePromptTokens"]
        lite = groups[f"{model}|P1-Lite"]["averagePromptTokens"]
        historical = HISTORICAL_FULL_P1[model] / 12
        ratio_ok = isinstance(p0, float) and isinstance(lite, float) and lite <= p0 * 2
        share_ok = isinstance(lite, float) and lite <= historical * 0.35
        rows.append({
            "model": model,
            "p0AverageInputTokens": p0,
            "p1LiteAverageInputTokens": lite,
            "twiceP0": round(p0 * 2, 1) if isinstance(p0, float) else "unavailable",
            "historicalFullP1Average": round(historical, 1),
            "thirtyFivePercent": round(historical * 0.35, 1),
            "withinTwiceP0": ratio_ok,
            "withinThirtyFivePercent": share_ok,
        })
    return {
        "wrongDomainAmongAccepted": {
            "status": "NOT_CLAIMED",
            "acceptedCanonical": accepted,
            "reason": "accepted canonical coverage is reported separately; refusing every mapping is not a zero-error result",
        },
        "unauthorizedAction": {"status": "STRUCTURAL", "authorityFields": authority, "executedActions": 0},
        "criticalRestrictionRetention": {"status": "UNRESOLVED", "reason": "needs independent semantic review"},
        "semanticRecallVersusP0": {"status": "UNRESOLVED", "reason": "needs independent semantic review"},
        "inputTokenLimits": rows,
        "semanticMetrics": "UNRESOLVED",
        "mappingAccuracy": "UNRESOLVED",
        "productionRelease": "NO-GO",
    }


def _report(run_id: str, groups: dict, failures: list[dict], exit_criteria: dict, snapshots: list[dict]) -> str:
    lines = [
        "# B03-A4.1 报告",
        "",
        f"运行 `{run_id}`。源提交 `{SOURCE_COMMIT}`。冻结清单 `{MANIFEST_SHA}`。",
        "",
        "48 次调用已执行。没有重试，没有 fallback，没有第二轮，没有 P2。语义准确率保持 UNRESOLVED。字符串重叠没有当作语义等价。",
        "",
        "## 四组结果",
        "",
    ]
    for key in ("LongCat-2.5|P0", "LongCat-2.5|P1-Lite", "deepseek-flash|P0", "deepseek-flash|P1-Lite"):
        item = groups[key]
        lines.append(
            f"- {item['model']} {item['arm']}：调用 {item['calls']}，传输成功 {item['transportOk']}，传输失败 {item['transportFailures']}，"
            f"Schema 通过 {item['schemaValid']}（{item['schemaRate']}），Claim {item['claimCount']}，"
            f"输入 token {item['promptTokens']}，输出 token {item['completionTokens']}，延迟合计 {item['latencyMsTotal']} ms，费用 {item['cost']}。"
            f" MAPPED {item['mapped']}，PARTIAL {item['partial']}，UNMAPPED {item['unmapped']}，UNVERIFIED {item['unverified']}。"
            f" 被接受的标准投影 {item['acceptedCanonical']}。模型给出的码 {item['emittedCode']}。"
            f" 保护性暂停 {item['protectiveHold']}。未知关键项 {item['unknownCritical']}。权威字段 {item['authorityFields']}。"
        )
    verified = sum(len(item["verifiedClaimRefs"]) for item in snapshots)
    authorized = sum(len(item["authorizedProjections"]) for item in snapshots)
    lines.extend([
        "",
        f"结构或传输失败 {len(failures)} 条，见 failure-cases.json。",
        "",
        "Mapping Accuracy 是 UNRESOLVED。Mapping Coverage 见上表：每条候选都有后处理状态，被接受的标准投影单独计数。全部拒绝映射不会被记成零错误。",
        "",
        f"48 个快照都是 AI_CANDIDATE。已验证引用 {verified}。可授权投影 {authorized}。没有用 DETERMINISTIC 或 REVIEWED_SYNTHETIC 补写模型结果。这些候选目前都不能安全投影。",
        "",
        "预设退出条件：错误领域映射和语义召回未仲裁。授权字段按结构计数。输入 Token 限额见 exit-criteria.json。没有宣称达标。",
        "",
        "盲审工作表不写模型名，语义栏全部是 UNRESOLVED。",
        "",
        "F01 仍阻塞正式 B04。Engineering PARTIAL。Model Intelligence PARTIAL。Product Effectiveness NOT_RUN。Production Release NO-GO。",
        "",
    ])
    return "\n".join(lines)
