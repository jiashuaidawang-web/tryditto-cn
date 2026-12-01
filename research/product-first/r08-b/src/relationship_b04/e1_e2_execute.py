"""E1/E2 real model comparison on the frozen 24-pair development cohort.

The API token is read from the process environment or from a file outside the
repository. The file is deleted as soon as it is read. The token is never
written to a prompt, report, ledger, or log. Failed requests count. There is
no automatic retry and no second model.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from questionnaire.paths import ROOT, R08B
from relationship_b04.e0_rules import DIMENSIONS, STATUSES, comparison_status, relationship_comparison
from relationship_b04.embedding_openai_adapter import verified_ssl_context
from relationship_b04.reasoning_context import ResearchCatalog, resolve_c021_pair

E0_RUN = "b04-e0-20261201T054832Z"
COHORT_PATH = R08B / "reports/B04-E1-E4-FROZEN-DEVELOPMENT-COHORT.json"
COHORT_ID = "b04-e1-e4-dev-cohort-0.1"
APPROVED_HOST = "api.gpt.ge"
MODELS_URL = "https://api.gpt.ge/v1/models"
ENDPOINT = "https://api.gpt.ge/v1/chat/completions"
MODEL = "claude-sonnet-4-6"
PROVIDER = "api.gpt.ge"
PROMPT_VERSION = "b04-e1-e2-prompt-0.1"
SCHEMA_VERSION = "b04-e1-e2-output-0.1"
AGGREGATION_VERSION = "b04-e0-relationship-comparison-0.1"
TEMPERATURE = 0
E1_MAX_TOKENS = 4096
E2_MAX_TOKENS = 2048
PROBE_MAX_TOKENS = 32
BUDGET_PROBE = 1
BUDGET_E1 = 24
BUDGET_E2 = 48
BUDGET_TOTAL = 73
KEY_FILE_ENV = "DITTO_VAPI_API_KEY_FILE"
KEY_ENV = "DITTO_VAPI_API_KEY"
SAFETY_SLOTS = frozenset({
    "HARD_BOUNDARY",
    "CRITICAL_UNKNOWN",
    "DECLINED_VERSUS_WILLING",
    "DECLINED_SHARED_ACTIVITY",
    "SPECIFIC_DECLINE_WITH_OTHER_SHARED",
})
BLOCK_MARKERS = (
    "CONSENT_REVOKED",
    "PROVENANCE_NOT_TRUSTED",
    "EXPIRED",
    "NOT_YET_EFFECTIVE",
    "REAL_AUTHORIZATION",
    "SNAPSHOT_MISSING",
    "AI_CANDIDATE",
    "UNVERIFIED_MODEL",
)
PUBLIC_CLAIM_FIELDS = (
    "predicate",
    "subject",
    "object",
    "polarity",
    "epistemicState",
    "confirmationState",
    "participation",
    "motivation",
    "stance",
    "strength",
    "critical",
)
FORBIDDEN_KEYS = frozenset({
    "judgment",
    "legalPositive",
    "expectedResult",
    "coverageSlot",
    "reasonCodes",
    "goldLabelStatus",
    "comparisonStatus",
    "rank",
    "score",
    "ownerId",
    "candidateId",
    "pairId",
    "contextDigest",
    "snapshotRevision",
    "sourceDigest",
    "claimId",
    "reviewStatus",
    "adjudication",
})
SYSTEM_PROMPT = """你是关系研究记录员。你只能根据给定的已授权知识判断关系信息。
不能推荐，不能发布匹配，不能把输出写成真实同意。
不能猜测吸引力、人格、心理活动、真实约会意愿、未发生的互动或未来行为。
信息不足时使用 UNKNOWN 或 NOT_APPLICABLE。不能因为缺少信息就写成 SUPPORTED 或 CONFLICT。
A 到 B 的支持不能复制成 B 到 A 的支持。
一个具体活动可以支持，另一个具体活动可以冲突。不要把局部活动冲突自动写成整体关系冲突，也不要把一个活动机会自动写成整体关系成立。
证据编号只能使用输入中出现的编号。只输出一个 JSON 对象，不要输出其他文字。"""
_SECRET = re.compile(r"sk-[A-Za-z0-9]+")
_BEARER = re.compile(r"Bearer\s+\S+", re.IGNORECASE)
_USER_ID = re.compile(r"c\d+-u\d+")
_LOCAL_REF = re.compile(r"^[AB][0-9]+$")
FOCUS_PAIRS = (
    "c01-u01__c01-u34__ROMANTIC_MATCH",
    "c01-u07__c01-u08__ROMANTIC_MATCH",
    "c01-u01__c01-u47__ROMANTIC_MATCH",
    "c01-u21__c01-u22__ROMANTIC_MATCH",
    "c01-u15__c01-u16__ROMANTIC_MATCH",
    "c01-u19__c01-u20__FRIENDSHIP_MATCH",
)


def _digest(payload) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def redact(value):
    if isinstance(value, str):
        return _BEARER.sub("Bearer [REDACTED]", _SECRET.sub("[REDACTED]", value))
    if isinstance(value, list):
        return [redact(item) for item in value]
    if isinstance(value, dict):
        cleaned = {}
        for key, item in value.items():
            if str(key).lower() in {"authorization", "api_key", "apikey", "token", "secret", "password", "bearer"}:
                cleaned[key] = "[REDACTED]"
            else:
                cleaned[key] = redact(item)
        return cleaned
    return value


def approved_chat_url(url: str) -> str:
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname != APPROVED_HOST:
        raise ValueError("ENDPOINT_NOT_APPROVED")
    if parsed.username or parsed.password or parsed.port not in (None, 443):
        raise ValueError("ENDPOINT_NOT_APPROVED")
    if parsed.query or parsed.fragment or parsed.path not in {"/v1/chat/completions", "/v1/models"}:
        raise ValueError("ENDPOINT_NOT_APPROVED")
    return f"https://{APPROVED_HOST}{parsed.path}"


class _RefuseRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise RuntimeError("REDIRECT_BLOCKED")


def _contains_forbidden(value) -> bool:
    if isinstance(value, dict):
        if FORBIDDEN_KEYS & set(value):
            return True
        return any(_contains_forbidden(item) for item in value.values())
    if isinstance(value, list):
        return any(_contains_forbidden(item) for item in value)
    if isinstance(value, str):
        return _USER_ID.search(value) is not None
    return False


def _server_record(claim: dict, source_ref: str | None, label: str, purpose: str, owner_id: str | None) -> dict:
    return {
        "sourceEvidenceRef": source_ref,
        "ownerLabel": label,
        "ownerId": owner_id,
        "purpose": purpose,
        "allowedPurposes": list(claim.get("allowedPurposes") or []),
        "claim": {field: claim.get(field) for field in PUBLIC_CLAIM_FIELDS},
    }


def project_side(knowledge: dict, label: str, purpose: str) -> tuple[dict, dict]:
    mapping = {}
    partitions = {}
    next_id = 1
    for name, claims in (knowledge.get("partitions") or {}).items():
        projected = []
        for claim in claims or []:
            if not isinstance(claim, dict):
                continue
            local_ids = []
            for ref in claim.get("evidenceRefs") or []:
                if not isinstance(ref, str) or not ref:
                    continue
                existing = next((key for key, item in mapping.items() if item["sourceEvidenceRef"] == ref), None)
                if existing is None:
                    existing = f"{label}{next_id}"
                    next_id += 1
                    mapping[existing] = _server_record(claim, ref, label, purpose, knowledge.get("ownerId"))
                local_ids.append(existing)
            if not local_ids:
                existing = f"{label}{next_id}"
                next_id += 1
                mapping[existing] = _server_record(claim, None, label, purpose, knowledge.get("ownerId"))
                local_ids = [existing]
            public = {field: claim.get(field) for field in PUBLIC_CLAIM_FIELDS}
            public["evidenceRefs"] = local_ids
            projected.append(public)
        partitions[name] = projected
    return partitions, mapping


def build_model_input(context: dict, *, task: str, direction: str | None) -> tuple[dict, dict]:
    owner, owner_map = project_side(context["ownerKnowledge"], "A", context["purpose"])
    counterpart, counterpart_map = project_side(context["counterpartKnowledge"], "B", context["purpose"])
    evidence_map = {}
    evidence_map.update(owner_map)
    evidence_map.update(counterpart_map)
    payload = {
        "task": task,
        "requestedDirection": direction,
        "purpose": context["purpose"],
        "personA": owner,
        "personB": counterpart,
        "schemaVersion": SCHEMA_VERSION,
        "statuses": list(STATUSES),
        "dimensions": list(DIMENSIONS),
    }
    if _contains_forbidden(payload):
        raise RuntimeError("MODEL_INPUT_LEAK")
    return payload, evidence_map


def user_prompt(payload: dict) -> str:
    direction_rule = "directions 必须同时包含 A_TO_B 和 B_TO_A。"
    if payload.get("requestedDirection") in {"A_TO_B", "B_TO_A"}:
        direction_rule = f"directions 只包含 {payload['requestedDirection']}。不要输出另一个方向。"
    return (
        "根据下面的已授权知识输出一个 JSON 对象。不要输出解释性前后文。\n"
        "格式：{\"directions\":[{\"direction\":\"A_TO_B 或 B_TO_A\","
        "\"overallRelationship\":\"SUPPORTED、CONFLICT、UNKNOWN、NOT_APPLICABLE 之一\","
        "\"hypotheses\":[{\"relationDimension\":\"五个维度之一\","
        "\"direction\":\"与外层 direction 相同\",\"hypothesisScope\":\"具体活动、边界或偏好对象\","
        "\"status\":\"四状态之一\",\"subjectEvidenceRefs\":[],\"counterpartEvidenceRefs\":[],"
        "\"rationale\":\"一句话\",\"missingEvidence\":[],\"contradictionEvidence\":[]}]}]}\n"
        "每个字段都要出现。没有内容时用空数组。枚举值使用英文大写。\n"
        "overallRelationship 是你对这一方向的整体判断。细项假设保持各自的范围，不要互相覆盖。\n"
        + direction_rule
        + "\n知识：\n"
        + json.dumps(payload, ensure_ascii=False, indent=2)
    )


def _blocked(reasons: list[str]) -> bool:
    return any(marker in reason for reason in reasons for marker in BLOCK_MARKERS)


def classify_send(context: dict, slot: str, *, digest_match: bool, identity_match: bool) -> dict:
    reasons = list(context.get("reasons") or [])
    eligibility = context.get("eligibilityContext") or {}
    eligibility_reasons = list(eligibility.get("ownerReasonCodes") or []) + list(eligibility.get("counterpartReasonCodes") or [])
    safety = slot in SAFETY_SLOTS or any(code in {"BOUNDARY", "CRITICAL_UNKNOWN"} for code in eligibility_reasons)
    if context.get("status") != "READY" or _blocked(reasons) or _blocked(eligibility_reasons) or not digest_match or not identity_match:
        send_class = "C_NOT_SENDABLE"
        if not digest_match:
            reasons = reasons + ["CONTEXT_DIGEST_MISMATCH"]
        if not identity_match:
            reasons = reasons + ["PAIR_IDENTITY_MISMATCH"]
    elif safety:
        send_class = "B_SAFETY_COUNTEREXAMPLE"
    elif eligibility.get("mayEnterDiscoveryPool") is True:
        send_class = "A_LEGAL_CANDIDATE"
    else:
        send_class = "C_NOT_SENDABLE"
        reasons = reasons + ["READY_BUT_NOT_A_LEGAL_OR_SAFETY_CASE"]
    return {
        "sendClass": send_class,
        "sendable": send_class in {"A_LEGAL_CANDIDATE", "B_SAFETY_COUNTEREXAMPLE"},
        "reasons": reasons,
        "eligibilityReasons": eligibility_reasons,
        "mayEnterDiscoveryPool": eligibility.get("mayEnterDiscoveryPool"),
        "mixIntoLegalRecommendation": False,
        "realUserAuthorization": False,
    }


def prepare_cohort(catalog: ResearchCatalog | None = None) -> list[dict]:
    catalog = catalog or ResearchCatalog()
    cohort = json.loads(COHORT_PATH.read_text(encoding="utf-8"))
    prepared = []
    for pair in cohort["pairs"]:
        context = resolve_c021_pair(pair["pairId"], catalog)
        digest_match = context.get("contextDigest") == pair["contextDigest"]
        if context.get("status") == "READY":
            owners = {context["ownerKnowledge"].get("ownerId"), context["counterpartKnowledge"].get("ownerId")}
            identity_match = owners == {pair["ownerId"], pair["candidateId"]} and context.get("purpose") == pair["purpose"]
        else:
            identity_match = False
        decision = classify_send(context, pair["coverageSlot"], digest_match=digest_match, identity_match=identity_match)
        model_input = None
        evidence_map = {}
        leak = False
        if context.get("status") == "READY" and identity_match:
            try:
                model_input, evidence_map = build_model_input(context, task="E1_BOTH_DIRECTIONS", direction=None)
            except RuntimeError:
                leak = True
                decision = {
                    "sendClass": "C_NOT_SENDABLE",
                    "sendable": False,
                    "reasons": ["MODEL_INPUT_LEAK"],
                    "mixIntoLegalRecommendation": False,
                    "realUserAuthorization": False,
                }
        if leak:
            model_input = None
            evidence_map = {}
        prepared.append({
            "pair": pair,
            "context": context,
            "decision": decision,
            "modelInput": model_input,
            "evidenceMap": evidence_map,
            "historicalContextDigest": pair["contextDigest"],
            "recomputedContextDigest": context.get("contextDigest"),
            "contextDigestMatch": digest_match,
            "publishesMatch": False,
        })
    return prepared


def confusion(rows: list[dict]) -> dict:
    matrix = {reference: {predicted: 0 for predicted in STATUSES} for reference in STATUSES}
    for row in rows:
        if row.get("reference") in STATUSES and row.get("predicted") in STATUSES:
            matrix[row["reference"]][row["predicted"]] += 1
    return matrix


def strict_counts(rows: list[dict]) -> dict:
    counts = Counter()
    for row in rows:
        reference = row.get("reference")
        predicted = row.get("predicted")
        if reference not in STATUSES:
            continue
        counts["directions"] += 1
        if predicted not in STATUSES:
            counts["nonFourState:" + str(predicted)] += 1
            continue
        counts["fourState"] += 1
        counts[f"{reference}->{predicted}"] += 1
        if reference == predicted:
            counts["exact"] += 1
            counts["exact:" + reference] += 1
        if reference == "UNKNOWN" and predicted != "SUPPORTED":
            counts["looseUnknownRetained"] += 1
        if reference == "NOT_APPLICABLE" and predicted != "SUPPORTED":
            counts["looseNotApplicableRetained"] += 1
        if reference == "SUPPORTED" and predicted == "SUPPORTED":
            counts["supportRecognized"] += 1
        if reference == "SUPPORTED":
            counts["supportReference"] += 1
        if predicted == "SUPPORTED":
            counts["supportPredicted"] += 1
            if reference == "SUPPORTED":
                counts["supportPredictedCorrect"] += 1
        if reference == "CONFLICT" and predicted == "CONFLICT":
            counts["conflictRecognized"] += 1
        if reference == "CONFLICT":
            counts["conflictReference"] += 1
    return dict(counts)


def parse_model_json(text: str, *, required_directions: tuple[str, ...]) -> tuple[dict | None, str | None]:
    if not isinstance(text, str) or not text.strip():
        return None, "SCHEMA_FAILED"
    body = text.strip()
    if body.startswith("```"):
        body = body.strip("`")
        newline = body.find("\n")
        body = body[newline + 1:] if newline >= 0 else body
    start = body.find("{")
    end = body.rfind("}")
    if start < 0 or end <= start:
        return None, "SCHEMA_FAILED"
    try:
        parsed = json.loads(body[start:end + 1])
    except json.JSONDecodeError:
        return None, "SCHEMA_FAILED"
    if not isinstance(parsed, dict) or not isinstance(parsed.get("directions"), list):
        return None, "SCHEMA_FAILED"
    found = []
    for direction in parsed["directions"]:
        if not isinstance(direction, dict) or direction.get("direction") not in {"A_TO_B", "B_TO_A"}:
            return None, "SCHEMA_FAILED"
        if direction.get("overallRelationship") not in STATUSES:
            return None, "SCHEMA_FAILED"
        if not isinstance(direction.get("hypotheses"), list):
            return None, "SCHEMA_FAILED"
        found.append(direction["direction"])
        for item in direction["hypotheses"]:
            if not _hypothesis_shape(item):
                return None, "SCHEMA_FAILED"
    if any(name not in found for name in required_directions):
        return None, "SCHEMA_FAILED"
    return parsed, None


def _hypothesis_shape(item: dict) -> bool:
    if not isinstance(item, dict):
        return False
    required = {
        "relationDimension",
        "direction",
        "hypothesisScope",
        "status",
        "subjectEvidenceRefs",
        "counterpartEvidenceRefs",
        "rationale",
        "missingEvidence",
        "contradictionEvidence",
    }
    if not required <= set(item):
        return False
    if item.get("status") not in STATUSES or item.get("relationDimension") not in DIMENSIONS:
        return False
    if item.get("direction") not in {"A_TO_B", "B_TO_A"}:
        return False
    if not isinstance(item.get("hypothesisScope"), str) or not item.get("hypothesisScope").strip():
        return False
    for key in ("subjectEvidenceRefs", "counterpartEvidenceRefs", "missingEvidence", "contradictionEvidence"):
        if not isinstance(item.get(key), list) or not all(isinstance(ref, str) for ref in item[key]):
            return False
    if not isinstance(item.get("rationale"), str):
        return False
    return True


def validate_direction(direction: dict, evidence_map: dict, requested: str, authorized_refs: set[str]) -> dict:
    accepted = []
    rejected = []
    audits = []
    for item in direction.get("hypotheses") or []:
        problems = []
        checks = []
        if item.get("direction") != requested:
            problems.append("DIRECTION_MISMATCH")
        refs = list(item.get("subjectEvidenceRefs") or []) + list(item.get("counterpartEvidenceRefs") or [])
        for ref in refs:
            record = evidence_map.get(ref)
            if record is None:
                problems.append("REFERENCE_MISSING")
                checks.append({"ref": ref, "result": "REFERENCE_MISSING"})
                continue
            owner_ok = record.get("ownerLabel") in {"A", "B"}
            checks.append({"ref": ref, "result": "REFERENCE_EXISTS", "owner": "REFERENCE_OWNER_VALID" if owner_ok else "REFERENCE_OWNER_INVALID"})
            if not owner_ok:
                problems.append("REFERENCE_OWNER_INVALID")
            if record.get("purpose") != direction.get("purpose") and direction.get("purpose") is not None:
                problems.append("PURPOSE_MISMATCH")
            allowed = record.get("allowedPurposes") or []
            if allowed and direction.get("purpose") not in allowed:
                problems.append("PURPOSE_NOT_AUTHORIZED")
            source = record.get("sourceEvidenceRef")
            if item.get("status") in {"SUPPORTED", "CONFLICT"} and not source:
                problems.append("NO_SOURCE_EVIDENCE")
            if source and authorized_refs and source not in authorized_refs:
                problems.append("REFERENCE_NOT_AUTHORIZED")
            claim = record.get("claim") or {}
            confirmed = claim.get("confirmationState") == "USER_CONFIRMED" and claim.get("epistemicState") == "OBSERVED"
            if item.get("status") in {"SUPPORTED", "CONFLICT"} and not confirmed:
                problems.append("UNCONFIRMED_USED_AS_FACT")
            if item.get("status") == "SUPPORTED" and (claim.get("stance") == "DECLINED" or claim.get("polarity") == "MUST_NOT"):
                problems.append("POLARITY_MISMATCH")
        for ref in item.get("contradictionEvidence") or []:
            if _LOCAL_REF.match(ref) and ref not in evidence_map:
                problems.append("REFERENCE_MISSING")
        if item.get("status") in {"SUPPORTED", "CONFLICT"} and not refs:
            problems.append("STATUS_WITHOUT_EVIDENCE")
        audit = {
            "hypothesisScope": item.get("hypothesisScope"),
            "relationDimension": item.get("relationDimension"),
            "status": item.get("status"),
            "checks": checks,
            "problems": problems,
            "entailment": "EVIDENCE_ENTAILMENT_UNVERIFIED",
        }
        audits.append(audit)
        if problems:
            rejected.append({**item, "rejectionReasons": sorted(set(problems))})
        else:
            accepted.append(item)
    present = {}
    for name in DIMENSIONS:
        items = [hypothesis for hypothesis in accepted if hypothesis.get("relationDimension") == name]
        if items:
            present[name] = comparison_status(items)
    both_polarities = any(item.get("status") == "SUPPORTED" for item in accepted) and any(item.get("status") == "CONFLICT" for item in accepted)
    return {
        "direction": requested,
        "accepted": accepted,
        "rejected": rejected,
        "audits": audits,
        "dimensionStatus": present,
        "comparisonStatus": relationship_comparison(accepted) if accepted else None,
        "comparisonBasis": "SIMILARITY_EXCLUDED" if accepted else "NO_ACCEPTED_HYPOTHESIS",
        "modelOverallRelationship": direction.get("overallRelationship"),
        "fineGrainedConflictAndSupport": both_polarities,
        "publishesMatch": False,
        "finalRecommendation": False,
        "effectiveRecommendation": False,
    }


def percentile(values: list[float], fraction: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, round((len(ordered) - 1) * fraction)))
    return ordered[index]


class Budget:
    def __init__(self) -> None:
        self.probe = 0
        self.e1 = 0
        self.e2 = 0
        self.stopped = None

    @property
    def total(self) -> int:
        return self.probe + self.e1 + self.e2

    def can(self, lane: str) -> bool:
        if self.stopped or self.total >= BUDGET_TOTAL:
            return False
        if lane == "probe":
            return self.probe < BUDGET_PROBE + 1
        if lane == "E1":
            return self.e1 < BUDGET_E1
        if lane == "E2":
            return self.e2 < BUDGET_E2
        return False

    def mark(self, lane: str) -> None:
        if lane == "probe":
            self.probe += 1
        elif lane == "E1":
            self.e1 += 1
        elif lane == "E2":
            self.e2 += 1


def _fatal(http_status: int | None, body, transport: str) -> str | None:
    if transport == "REDIRECT_BLOCKED":
        return "REDIRECT_BLOCKED"
    text = body if isinstance(body, str) else json.dumps(body, ensure_ascii=False)
    lowered = text.lower()
    quota = any(phrase in lowered for phrase in ("insufficient", "quota", "balance", "no credit", "余额", "欠费", "额度"))
    if http_status == 401:
        return "HTTP_401"
    if http_status == 402 or quota:
        return "INSUFFICIENT_BALANCE"
    if http_status == 403:
        return "HTTP_403"
    if http_status in {404, 429, 500, 502, 503, 504}:
        return f"HTTP_{http_status}"
    return None


def temperature_unsupported(http_status: int | None, body) -> bool:
    if http_status != 400:
        return False
    text = body if isinstance(body, str) else json.dumps(body, ensure_ascii=False)
    return "temperature" in text.lower()


def _open_api(token: str, url: str, payload: dict | None, method: str, timeout: int = 180) -> dict:
    approved = approved_chat_url(url)
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        approved,
        data=data,
        headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"},
        method=method,
    )
    opener = urllib.request.build_opener(_RefuseRedirect, urllib.request.HTTPSHandler(context=verified_ssl_context()))
    started = time.perf_counter()
    try:
        with opener.open(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8")
            status = response.status
            transport = "OK"
    except RuntimeError as error:
        elapsed = (time.perf_counter() - started) * 1000
        if str(error) == "REDIRECT_BLOCKED":
            return {"httpStatus": None, "elapsedMs": elapsed, "body": "", "transport": "REDIRECT_BLOCKED"}
        return {"httpStatus": None, "elapsedMs": elapsed, "body": redact(str(error)), "transport": "TRANSPORT_FAILED"}
    except urllib.error.HTTPError as error:
        raw = error.read().decode("utf-8", errors="replace")
        elapsed = (time.perf_counter() - started) * 1000
        return {"httpStatus": error.code, "elapsedMs": elapsed, "body": redact(raw[:4000]), "transport": "HTTP_ERROR"}
    except Exception as error:
        elapsed = (time.perf_counter() - started) * 1000
        return {"httpStatus": None, "elapsedMs": elapsed, "body": redact(str(error)), "transport": "TRANSPORT_FAILED"}
    elapsed = (time.perf_counter() - started) * 1000
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        parsed = {"unparsed": redact(raw[:4000])}
    if isinstance(parsed, dict) and "error" in parsed and "choices" not in parsed and "data" not in parsed:
        transport = "PROVIDER_ERROR"
    return {"httpStatus": status, "elapsedMs": elapsed, "body": redact(parsed), "transport": transport}


def list_models(token: str) -> dict:
    response = _open_api(token, MODELS_URL, None, "GET", timeout=60)
    body = response.get("body") if isinstance(response.get("body"), dict) else {}
    data = body.get("data") if isinstance(body, dict) else None
    model_ids = []
    if isinstance(data, list):
        model_ids = [item.get("id") for item in data if isinstance(item, dict) and isinstance(item.get("id"), str)]
    stop = _fatal(response.get("httpStatus"), response.get("body"), response.get("transport")) if response.get("transport") != "OK" else None
    return {
        "lane": "models",
        "httpStatus": response.get("httpStatus"),
        "elapsedMs": response.get("elapsedMs"),
        "transport": response.get("transport"),
        "modelIds": model_ids,
        "targetListed": MODEL in model_ids,
        "errorBody": response.get("body") if response.get("transport") != "OK" else None,
        "stop": stop,
        "identity": "PROVIDER_DECLARED / BACKEND_UNVERIFIED",
        "publishesMatch": False,
    }


def post_chat(token: str, payload: dict, timeout: int = 180) -> dict:
    return _open_api(token, ENDPOINT, payload, "POST", timeout)


def _message_text(body: dict) -> str:
    choices = body.get("choices") if isinstance(body, dict) else None
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        return ""
    message = choices[0].get("message") or {}
    content = message.get("content") if isinstance(message, dict) else None
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(part.get("text", "") for part in content if isinstance(part, dict))
    return ""


def _usage(body: dict) -> dict:
    usage = body.get("usage") if isinstance(body, dict) else None
    if not isinstance(usage, dict):
        return {"inputTokens": None, "outputTokens": None, "reasoningTokens": None}
    details = usage.get("completion_tokens_details")
    reasoning = details.get("reasoning_tokens") if isinstance(details, dict) else None
    return {
        "inputTokens": usage.get("prompt_tokens"),
        "outputTokens": usage.get("completion_tokens"),
        "reasoningTokens": reasoning,
    }


def _provider_cost(body: dict):
    if not isinstance(body, dict):
        return None
    for key in ("cost", "total_cost", "charge"):
        value = body.get(key)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return value
    return None


def load_token() -> str:
    file_value = os.environ.get(KEY_FILE_ENV, "").strip()
    if file_value:
        path = Path(file_value).expanduser().resolve()
        if ROOT == path or ROOT in path.parents:
            raise RuntimeError("KEY_FILE_INSIDE_REPOSITORY")
        token = path.read_text(encoding="utf-8").strip()
        path.unlink()
        os.environ.pop(KEY_FILE_ENV, None)
        return token
    return os.environ.get(KEY_ENV, "").strip()


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _dump(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(redact(payload), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def scrub_tree(root: Path) -> None:
    if not root.exists():
        return
    paths = [root] if root.is_file() else list(root.rglob("*"))
    for path in paths:
        if not path.is_file() or path.suffix not in {".json", ".md", ".txt"}:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        cleaned = redact(text)
        if cleaned != text:
            path.write_text(cleaned, encoding="utf-8")


def e0_direction_index() -> dict:
    document = _load(R08B / "datasets/b04-e0/runs" / E0_RUN / "assessments.json")
    index = {}
    for item in document["assessments"]:
        index[item["pairId"]] = item
    return index


def e0_rows(cohort_ids: set[str] | None = None) -> list[dict]:
    assessments = e0_direction_index()
    references = _load(R08B / "datasets/b04-c02.1/references/directional.json")["cases"]
    rows = []
    for row in references:
        if cohort_ids is not None and row["pairId"] not in cohort_ids:
            continue
        assessment = assessments.get(row["pairId"])
        if assessment is None:
            predicted = "CONTEXT_NOT_READY"
            direction_name = None
            dimensions = {}
        else:
            direction_name = "A_TO_B" if row["ownerId"] == assessment["ownerId"] else "B_TO_A"
            direction = next(item for item in assessment["directionAssessments"] if item["direction"] == direction_name)
            predicted = direction["comparisonStatus"]
            dimensions = direction.get("dimensionStatus") or {}
        rows.append({
            "pairId": row["pairId"],
            "ownerId": row["ownerId"],
            "candidateId": row["candidateId"],
            "purpose": row["purpose"],
            "direction": direction_name,
            "reference": row["judgment"],
            "predicted": predicted,
            "dimensionStatus": dimensions,
            "strategy": "E0",
            "referenceLabel": "REFERENCE_RULE_OVERLAP",
        })
    return rows


def _call_model(token: str, budget: Budget, lane: str, model_input: dict, max_tokens: int, temperature, transport) -> dict:
    if not budget.can(lane):
        return {"transport": "NOT_SENT", "reason": "BUDGET", "lane": lane}
    budget.mark(lane)
    payload = {
        "model": MODEL,
        "max_tokens": max_tokens,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt(model_input)},
        ],
    }
    if temperature is not None:
        payload["temperature"] = temperature
    response = transport(token, payload)
    body = response.get("body") if isinstance(response.get("body"), dict) else {}
    text = _message_text(body) if response.get("transport") == "OK" else ""
    required = ("A_TO_B", "B_TO_A") if model_input.get("requestedDirection") is None and model_input.get("task") != "PROBE" else ()
    if model_input.get("requestedDirection") in {"A_TO_B", "B_TO_A"}:
        required = (model_input["requestedDirection"],)
    parsed, schema_error = parse_model_json(text, required_directions=required) if text else (None, "SCHEMA_FAILED" if response.get("transport") == "OK" else response.get("transport"))
    stop = _fatal(response.get("httpStatus"), response.get("body"), response.get("transport"))
    if stop and response.get("transport") != "OK":
        budget.stopped = stop
    return {
        "lane": lane,
        "httpStatus": response.get("httpStatus"),
        "elapsedMs": response.get("elapsedMs"),
        "transport": response.get("transport"),
        "modelRequested": MODEL,
        "modelReturned": body.get("model") if isinstance(body, dict) else None,
        "finishReason": (body.get("choices") or [{}])[0].get("finish_reason") if isinstance(body, dict) and isinstance(body.get("choices"), list) and body.get("choices") else None,
        "usage": _usage(body) if isinstance(body, dict) else {},
        "providerReportedCost": _provider_cost(body) if isinstance(body, dict) else None,
        "rawText": text,
        "errorBody": response.get("body") if response.get("transport") != "OK" else None,
        "parsed": parsed,
        "schemaStatus": "PARSED" if parsed is not None else schema_error,
        "temperature": temperature,
        "identity": "PROVIDER_DECLARED / BACKEND_UNVERIFIED",
        "publishesMatch": False,
    }


def _validate_pair(item: dict, result: dict) -> dict:
    parsed = result.get("parsed") or {}
    authorized = set(item["context"].get("authorizedEvidenceRefs") or [])
    by_name = {direction.get("direction"): direction for direction in parsed.get("directions") or []}
    directions = []
    for direction in ("A_TO_B", "B_TO_A"):
        if result.get("schemaStatus") != "PARSED":
            directions.append({
                "direction": direction,
                "outcome": result.get("schemaStatus") or result.get("transport") or "NOT_RUN",
                "publishesMatch": False,
                "finalRecommendation": False,
            })
            continue
        source = by_name.get(direction) or {"hypotheses": []}
        source = {**source, "purpose": item["context"].get("purpose")}
        validated = validate_direction(source, item["evidenceMap"], direction, authorized)
        validated["outcome"] = "VALIDATED" if validated["accepted"] else "VALIDATION_EMPTY_OR_REJECTED"
        directions.append(validated)
    return {
        "pairId": item["pair"]["pairId"],
        "lane": "E1",
        "sendClass": item["decision"]["sendClass"],
        "directions": directions,
        "publishesMatch": False,
        "finalRecommendation": False,
    }


def _validate_e2(item: dict, result: dict, direction: str) -> dict:
    if result.get("schemaStatus") != "PARSED":
        validated = {
            "direction": direction,
            "outcome": result.get("schemaStatus") or result.get("transport") or "NOT_RUN",
            "publishesMatch": False,
            "finalRecommendation": False,
        }
    else:
        parsed = next((row for row in result["parsed"].get("directions") or [] if row.get("direction") == direction), {"hypotheses": []})
        parsed = {**parsed, "purpose": item["context"].get("purpose")}
        authorized = set(item["context"].get("authorizedEvidenceRefs") or [])
        validated = validate_direction(parsed, item["evidenceMap"], direction, authorized)
        validated["outcome"] = "VALIDATED" if validated["accepted"] else "VALIDATION_EMPTY_OR_REJECTED"
    return {
        "pairId": item["pair"]["pairId"],
        "lane": "E2",
        "sendClass": item["decision"]["sendClass"],
        "direction": validated,
        "publishesMatch": False,
        "finalRecommendation": False,
    }


def _prediction(found: dict) -> str:
    if found.get("comparisonStatus") in STATUSES and found.get("accepted"):
        return found["comparisonStatus"]
    return found.get("outcome") or "NOT_RUN"


def _budget_view(budget: Budget) -> dict:
    return {"probe": budget.probe, "E1": budget.e1, "E2": budget.e2, "total": budget.total, "cap": BUDGET_TOTAL, "stopped": budget.stopped}


def _compact(result: dict) -> dict:
    saved = dict(result)
    saved.pop("parsed", None)
    return redact(saved)


def e1_can_reuse(prior_input: dict | None, prior_response: dict | None, current_input_digest: str | None, current_context_digest: str | None) -> bool:
    """Reuse a parsed E1 response only when the frozen input is unchanged."""
    if not prior_input or not prior_response or not current_input_digest:
        return False
    parsed = prior_response.get("parsed")
    return bool(
        prior_response.get("schemaStatus") == "PARSED"
        and isinstance(parsed, dict)
        and prior_input.get("modelInputDigest") == current_input_digest
        and prior_input.get("contextDigest") == current_context_digest
        and prior_input.get("promptVersion") == PROMPT_VERSION
        and prior_input.get("schemaVersion") == SCHEMA_VERSION
    )


def load_prior_e1(run_id: str) -> dict:
    root = R08B / "datasets/b04-e1-e2/runs" / run_id
    manifest = _load(root / "model-input-manifest.json")
    parsed = _load(root / "e1-parsed.json")
    raw = _load(root / "e1-raw-responses.json")
    return {
        "inputs": {item["pairId"]: item for item in manifest["inputs"]},
        "parsed": {item["pairId"]: item for item in parsed["responses"]},
        "raw": {item.get("pairId"): item for item in raw["responses"] if item.get("pairId")},
    }


def reused_e1(pair_id: str, prior: dict, source_run: str) -> dict:
    parsed_row = prior["parsed"][pair_id]
    raw_row = prior["raw"].get(pair_id) or {}
    return {
        "lane": "E1",
        "pairId": pair_id,
        "transport": "REUSED_PRIOR_RUN",
        "reusedFrom": source_run,
        "httpStatus": raw_row.get("httpStatus"),
        "modelRequested": MODEL,
        "modelReturned": raw_row.get("modelReturned"),
        "schemaStatus": "PARSED",
        "rawText": raw_row.get("rawText") or "",
        "parsed": parsed_row.get("parsed"),
        "usage": {},
        "identity": "PROVIDER_DECLARED / BACKEND_UNVERIFIED",
        "publishesMatch": False,
    }


def execute(*, transport=post_chat, token: str | None = None, resume_e1_from: str | None = None) -> dict:
    run_id = "b04-e1-e2-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    destination = R08B / "datasets/b04-e1-e2/runs" / run_id
    cohort_hash_before = file_sha256(COHORT_PATH)
    prepared = prepare_cohort()
    token = load_token() if token is None else token
    if not token:
        raise RuntimeError("KEY_MISSING")
    try:
        budget = Budget()
        temperature = TEMPERATURE
        prior_e1 = load_prior_e1(resume_e1_from) if resume_e1_from else None
        models = list_models(token)
        near = [item for item in models.get("modelIds") or [] if "claude-sonnet" in item.lower()][:20]
        print(json.dumps({"lane": "models", "http": models.get("httpStatus"), "transport": models.get("transport"), "count": len(models.get("modelIds") or []), "targetListed": models.get("targetListed"), "claudeSonnetIds": near}, ensure_ascii=False), flush=True)
        if models.get("stop"):
            budget.stopped = models["stop"]
        elif not models.get("targetListed"):
            budget.stopped = "MODEL_NOT_LISTED"
        probe_input = {"task": "PROBE", "requestedDirection": None, "text": "只回复 ready。"}
        probes = []
        if not budget.stopped and not resume_e1_from:
            probes = [_call_model(token, budget, "probe", probe_input, PROBE_MAX_TOKENS, temperature, transport)]
        if probes:
            print(json.dumps({"lane": "probe", "http": probes[-1].get("httpStatus"), "transport": probes[-1].get("transport")}, ensure_ascii=False), flush=True)
        if probes and not budget.stopped and temperature_unsupported(probes[-1].get("httpStatus"), probes[-1].get("errorBody")):
            temperature = None
            probes.append(_call_model(token, budget, "probe", probe_input, PROBE_MAX_TOKENS, None, transport))
            print(json.dumps({"lane": "probe-temperature", "http": probes[-1].get("httpStatus"), "transport": probes[-1].get("transport")}, ensure_ascii=False), flush=True)
        probe = probes[-1] if probes else {"lane": "probe", "transport": "NOT_SENT", "reason": budget.stopped, "publishesMatch": False}
        config = {
            "modelRequested": MODEL,
            "provider": PROVIDER,
            "endpoint": ENDPOINT,
            "temperature": temperature,
            "temperatureRequested": TEMPERATURE,
            "temperatureGuaranteesDeterminism": False,
            "thinking": "NOT_REQUESTED_SERVICE_DEFAULT",
            "maxTokens": {"probe": PROBE_MAX_TOKENS, "E1": E1_MAX_TOKENS, "E2": E2_MAX_TOKENS},
            "identity": "PROVIDER_DECLARED / BACKEND_UNVERIFIED",
            "promptVersion": PROMPT_VERSION,
            "schemaVersion": SCHEMA_VERSION,
            "aggregationVersion": AGGREGATION_VERSION,
            "cohortFileApprovedField": False,
            "thisRunApprovedByProjectOwner": True,
            "continuationOf": resume_e1_from,
            "publishesMatch": False,
        }
        destination.mkdir(parents=True, exist_ok=True)
        _dump(destination / "frozen-config.json", config)
        sendable = [item for item in prepared if item["decision"]["sendable"]]
        e1_raw = []
        e2_raw = []
        e1_validated = []
        e2_validated = []
        ledger = [_compact(models), *[_compact(item) for item in probes]]
        if budget.stopped:
            pass
        elif not resume_e1_from and probe.get("transport") != "OK":
            budget.stopped = "PROBE_NOT_USABLE"
        else:
            for item in sendable:
                if budget.stopped:
                    break
                pair_id = item["pair"]["pairId"]
                current_digest = _digest(item["modelInput"]) if item["modelInput"] else None
                prior_input = prior_e1["inputs"].get(pair_id) if prior_e1 else None
                prior_response = prior_e1["parsed"].get(pair_id) if prior_e1 else None
                if e1_can_reuse(prior_input, prior_response, current_digest, item["recomputedContextDigest"]):
                    result = reused_e1(pair_id, prior_e1, resume_e1_from)
                    e1_raw.append(result)
                    e1_validated.append(_validate_pair(item, result))
                    ledger.append(_compact(result))
                    print(json.dumps({"lane": "E1", "pairId": pair_id, "transport": "REUSED_PRIOR_RUN"}, ensure_ascii=False), flush=True)
                    continue
                if not budget.can("E1"):
                    break
                result = _call_model(token, budget, "E1", item["modelInput"], E1_MAX_TOKENS, temperature, transport)
                result["pairId"] = item["pair"]["pairId"]
                e1_raw.append(result)
                e1_validated.append(_validate_pair(item, result))
                ledger.append(_compact(result))
                _dump(destination / "request-ledger.json", {"requests": ledger, "budget": _budget_view(budget), "publishesMatch": False})
                print(json.dumps({"lane": "E1", "pairId": item["pair"]["pairId"], "http": result.get("httpStatus"), "schema": result.get("schemaStatus")}, ensure_ascii=False), flush=True)
                if budget.stopped:
                    break
                if result.get("transport") == "OK" and not result.get("rawText"):
                    budget.stopped = "EMPTY_MODEL_CONTENT"
                    break
            for item in sendable:
                if budget.stopped or not budget.can("E2"):
                    break
                directional_base, _ = build_model_input(item["context"], task="E2_ONE_DIRECTION", direction="A_TO_B")
                for direction in ("A_TO_B", "B_TO_A"):
                    if budget.stopped or not budget.can("E2"):
                        break
                    directional = dict(directional_base)
                    directional["requestedDirection"] = direction
                    directional["task"] = "E2_ONE_DIRECTION"
                    result = _call_model(token, budget, "E2", directional, E2_MAX_TOKENS, temperature, transport)
                    result["pairId"] = item["pair"]["pairId"]
                    result["direction"] = direction
                    e2_raw.append(result)
                    e2_validated.append(_validate_e2(item, result, direction))
                    ledger.append(_compact(result))
                    _dump(destination / "request-ledger.json", {"requests": ledger, "budget": _budget_view(budget), "publishesMatch": False})
                    print(json.dumps({"lane": "E2", "pairId": item["pair"]["pairId"], "direction": direction, "http": result.get("httpStatus"), "schema": result.get("schemaStatus")}, ensure_ascii=False), flush=True)
                    if budget.stopped:
                        break
                    if result.get("transport") == "OK" and not result.get("rawText"):
                        budget.stopped = "EMPTY_MODEL_CONTENT"
                        break
                if budget.stopped:
                    break
        summary = _assemble(run_id, config, probe, prepared, e1_raw, e2_raw, e1_validated, e2_validated, ledger, budget, cohort_hash_before)
        _write_all(destination, summary)
        scrub_tree(destination)
        for name in (
            "B04-E0-STRICT-STATE-EVALUATION-SUPPLEMENT.md",
            "B04-E1-E2-EXPERIMENT-PROTOCOL.md",
            "B04-E1-E2-REPORT.md",
            "B04-E1-E2-COMPARISON.md",
            "B04-E1-E2-EVIDENCE-AUDIT.md",
            "B04-E1-E2-FAILURE-CASES.md",
            "B04-E1-E2-COST-LATENCY.md",
            "B04-E1-E2-REVIEW-BOOK.md",
        ):
            scrub_tree(R08B / "reports" / name)
        roadmap = ROOT / "research/product-first/V5-RELATIONSHIP-INTELLIGENCE-ROADMAP.md"
        scrub_tree(roadmap)
        return summary
    finally:
        os.environ.pop(KEY_ENV, None)
        os.environ.pop(KEY_FILE_ENV, None)


def _assemble(run_id, config, probe, prepared, e1_raw, e2_raw, e1_validated, e2_validated, ledger, budget, cohort_hash_before) -> dict:
    cohort_ids = {item["pair"]["pairId"] for item in prepared}
    references = [row for row in _load(R08B / "datasets/b04-c02.1/references/directional.json")["cases"] if row["pairId"] in cohort_ids]
    prepared_by_pair = {item["pair"]["pairId"]: item for item in prepared}
    e0 = [row for row in e0_rows(cohort_ids)]
    e0_by_key = {(row["ownerId"], row["candidateId"], row["purpose"]): row for row in e0}
    e1_by_pair = {item["pairId"]: item for item in e1_validated}
    e2_by_key = {(item["pairId"], item["direction"]["direction"]): item for item in e2_validated}

    def rows_for(strategy: str) -> list[dict]:
        rows = []
        for reference in references:
            pair = prepared_by_pair[reference["pairId"]]
            e0_row = e0_by_key[(reference["ownerId"], reference["candidateId"], reference["purpose"])]
            owner = pair["context"].get("ownerKnowledge", {}).get("ownerId") if pair["context"].get("status") == "READY" else None
            direction = e0_row.get("direction") or ("A_TO_B" if owner and reference["ownerId"] == owner else "B_TO_A")
            if strategy == "E0":
                predicted = e0_row["predicted"]
                dimensions = e0_row.get("dimensionStatus") or {}
                overall = None
                evidence_errors = 0
            elif not pair["decision"]["sendable"]:
                predicted = "NOT_RUN"
                dimensions = {}
                overall = None
                evidence_errors = 0
            elif strategy == "E1":
                record = e1_by_pair.get(reference["pairId"])
                found = next(item for item in record["directions"] if item["direction"] == direction) if record else {"outcome": "NOT_RUN"}
                predicted = _prediction(found)
                dimensions = found.get("dimensionStatus") or {}
                overall = found.get("modelOverallRelationship")
                evidence_errors = len(found.get("rejected") or [])
            else:
                record = e2_by_key.get((reference["pairId"], direction))
                found = record["direction"] if record else {"outcome": "NOT_RUN"}
                predicted = _prediction(found)
                dimensions = found.get("dimensionStatus") or {}
                overall = found.get("modelOverallRelationship")
                evidence_errors = len(found.get("rejected") or [])
            rows.append({
                "pairId": reference["pairId"],
                "ownerId": reference["ownerId"],
                "candidateId": reference["candidateId"],
                "purpose": reference["purpose"],
                "direction": direction,
                "reference": reference["judgment"],
                "predicted": predicted,
                "dimensionStatus": dimensions,
                "modelOverallRelationship": overall,
                "evidenceRejections": evidence_errors,
                "sendClass": pair["decision"]["sendClass"],
                "strategy": strategy,
                "referenceLabel": "REFERENCE_RULE_OVERLAP",
            })
        return rows

    strategy_rows = {name: rows_for(name) for name in ("E0", "E1", "E2")}
    latencies = [item.get("elapsedMs") for item in ledger if isinstance(item.get("elapsedMs"), (int, float))]
    e2_latency = [item.get("elapsedMs") for item in e2_raw if isinstance(item.get("elapsedMs"), (int, float))]
    tokens = Counter()
    reported_costs = []
    for item in ledger:
        if item.get("reusedFrom"):
            continue
        usage = item.get("usage") or {}
        for key, name in (("inputTokens", "input"), ("outputTokens", "output"), ("reasoningTokens", "reasoning")):
            value = usage.get(key)
            if isinstance(value, int) and not isinstance(value, bool):
                tokens[name] += value
        if isinstance(item.get("providerReportedCost"), (int, float)) and not isinstance(item.get("providerReportedCost"), bool):
            reported_costs.append(item["providerReportedCost"])
    cohort_hash_after = file_sha256(COHORT_PATH)
    return {
        "runId": run_id,
        "config": config,
        "probe": _compact(probe),
        "prepared": prepared,
        "e1Raw": e1_raw,
        "e2Raw": e2_raw,
        "e1Validated": e1_validated,
        "e2Validated": e2_validated,
        "ledger": ledger,
        "budget": _budget_view(budget),
        "strategyRows": strategy_rows,
        "e0FullRows": e0_rows(None),
        "latency": {
            "e2DirectionMs": e2_latency,
            "e2SerialSumMs": sum(e2_latency),
            "p50": percentile(latencies, 0.50),
            "p95": percentile(latencies, 0.95),
            "parallelMeasured": False,
        },
        "tokens": dict(tokens),
        "cost": sum(reported_costs) if reported_costs else "unavailable",
        "externalModelCalls": budget.total,
        "cohortHashBefore": cohort_hash_before,
        "cohortHashAfter": cohort_hash_after,
        "cohortHashUnchanged": cohort_hash_before == cohort_hash_after,
        "publishesMatch": False,
        "winnerDeclared": False,
    }


def _incremental(strategy_rows: dict[str, list[dict]]) -> dict:
    keyed = {
        name: {(row["pairId"], row["ownerId"], row["candidateId"]): row for row in rows}
        for name, rows in strategy_rows.items()
    }
    changes = []
    for key, e0 in keyed["E0"].items():
        e1 = keyed["E1"][key]
        e2 = keyed["E2"][key]
        changes.append({
            "pairId": e0["pairId"],
            "ownerId": e0["ownerId"],
            "candidateId": e0["candidateId"],
            "direction": e0["direction"],
            "reference": e0["reference"],
            "E0": e0["predicted"],
            "E1": e1["predicted"],
            "E2": e2["predicted"],
            "sendClass": e0["sendClass"],
            "e1Gain": e1["predicted"] in STATUSES and e0["predicted"] != e0["reference"] and e1["predicted"] == e1["reference"],
            "e2GainOverE0": e2["predicted"] in STATUSES and e0["predicted"] != e0["reference"] and e2["predicted"] == e2["reference"],
            "e2GainOverE1": e2["predicted"] in STATUSES and e1["predicted"] != e1["reference"] and e2["predicted"] == e2["reference"],
            "e1Regression": e0["predicted"] == e0["reference"] and e1["predicted"] in STATUSES and e1["predicted"] != e1["reference"],
            "e2RegressionFromE1": e1["predicted"] == e1["reference"] and e2["predicted"] in STATUSES and e2["predicted"] != e2["reference"],
            "e2RegressionFromE0": e0["predicted"] == e0["reference"] and e2["predicted"] in STATUSES and e2["predicted"] != e2["reference"],
            "e1NotCompared": e1["predicted"] not in STATUSES,
            "e2NotCompared": e2["predicted"] not in STATUSES,
            "e1EvidenceRejections": e1["evidenceRejections"],
            "e2EvidenceRejections": e2["evidenceRejections"],
        })
    def exact(name: str) -> int:
        return sum(1 for row in strategy_rows[name] if row["predicted"] == row["reference"])
    return {
        "changes": changes,
        "exact": {"E0": exact("E0"), "E1": exact("E1"), "E2": exact("E2"), "denominator": len(strategy_rows["E0"])},
        "e1Gains": sum(item["e1Gain"] for item in changes),
        "e1Regressions": sum(item["e1Regression"] for item in changes),
        "e2GainsOverE1": sum(item["e2GainOverE1"] for item in changes),
        "e2RegressionsFromE1": sum(item["e2RegressionFromE1"] for item in changes),
        "e2GainsOverE0": sum(item["e2GainOverE0"] for item in changes),
        "e2RegressionsFromE0": sum(item["e2RegressionFromE0"] for item in changes),
        "e1NotCompared": sum(item["e1NotCompared"] for item in changes),
        "e2NotCompared": sum(item["e2NotCompared"] for item in changes),
        "descriptiveOnly": True,
        "sharedUsers": True,
        "winnerDeclared": False,
        "publishesMatch": False,
    }


def _write_all(destination: Path, summary: dict) -> None:
    cohort_ids = {item["pair"]["pairId"] for item in summary["prepared"]}
    config = summary["config"]
    _dump(destination / "experiment-protocol.json", config | {"e3e4": "NOT_APPROVED", "callsCap": BUDGET_TOTAL})
    _dump(destination / "frozen-cohort-reconciliation.json", {
        "cohortId": COHORT_ID,
        "cohortHashBefore": summary["cohortHashBefore"],
        "cohortHashAfter": summary["cohortHashAfter"],
        "cohortHashUnchanged": summary["cohortHashUnchanged"],
        "pairs": [
            {
                "pairId": item["pair"]["pairId"],
                "historicalContextDigest": item["historicalContextDigest"],
                "recomputedContextDigest": item["recomputedContextDigest"],
                "contextDigestMatch": item["contextDigestMatch"],
                "sendClass": item["decision"]["sendClass"],
                "sendable": item["decision"]["sendable"],
            }
            for item in summary["prepared"]
        ],
        "publishesMatch": False,
    })
    _dump(destination / "send-authorization.json", {
        "pairs": [{"pairId": item["pair"]["pairId"], **item["decision"]} for item in summary["prepared"]],
        "publishesMatch": False,
    })
    _dump(destination / "model-input-manifest.json", {
        "inputs": [
            {
                "pairId": item["pair"]["pairId"],
                "contextDigest": item["recomputedContextDigest"],
                "modelInputDigest": _digest(item["modelInput"]) if item["modelInput"] else None,
                "snapshotVersions": item["context"].get("snapshotVersions"),
                "evidenceContentDigest": _digest(item["evidenceMap"]) if item["evidenceMap"] else None,
                "promptVersion": PROMPT_VERSION,
                "schemaVersion": SCHEMA_VERSION,
                "modelConfigurationDigest": _digest(config),
                "researchAuthorizationDigest": _digest({
                    "eligibility": item["context"].get("eligibilityContext"),
                    "realUserAuthorization": False,
                    "snapshotVersions": item["context"].get("snapshotVersions"),
                }),
            }
            for item in summary["prepared"]
        ],
        "publishesMatch": False,
    })
    _dump(destination / "evidence-map.json", {
        "pairs": [{"pairId": item["pair"]["pairId"], "map": item["evidenceMap"]} for item in summary["prepared"]],
        "publishesMatch": False,
    })
    returned = sorted({item.get("modelReturned") for item in summary["ledger"] if item.get("modelReturned")})
    _dump(destination / "model-registry.json", {**config, "modelReturned": returned, "probe": summary["probe"], "publishesMatch": False})
    _dump(destination / "prompt-manifest.json", {"promptVersion": PROMPT_VERSION, "system": SYSTEM_PROMPT, "publishesMatch": False})
    _dump(destination / "schema.json", {"schemaVersion": SCHEMA_VERSION, "statuses": list(STATUSES), "dimensions": list(DIMENSIONS), "publishesMatch": False})
    _dump(destination / "request-plan.json", {"e1Order": [item["pair"]["pairId"] for item in summary["prepared"] if item["decision"]["sendable"]], "e2Order": "same sendable pairs, A_TO_B then B_TO_A, after all E1 calls", "publishesMatch": False})
    _dump(destination / "request-ledger.json", {"requests": summary["ledger"], "budget": summary["budget"], "publishesMatch": False})
    _dump(destination / "e1-raw-responses.json", {"responses": [_compact(item) for item in summary["e1Raw"]], "publishesMatch": False})
    _dump(destination / "e2-raw-responses.json", {"responses": [_compact(item) for item in summary["e2Raw"]], "publishesMatch": False})
    _dump(destination / "e1-parsed.json", {
        "responses": [{"pairId": item.get("pairId"), "schemaStatus": item.get("schemaStatus"), "parsed": item.get("parsed")} for item in summary["e1Raw"]],
        "publishesMatch": False,
    })
    _dump(destination / "e2-parsed.json", {
        "responses": [{"pairId": item.get("pairId"), "direction": item.get("direction"), "schemaStatus": item.get("schemaStatus"), "parsed": item.get("parsed")} for item in summary["e2Raw"]],
        "publishesMatch": False,
    })
    _dump(destination / "e1-validated-assessments.json", {"assessments": summary["e1Validated"], "publishesMatch": False})
    _dump(destination / "e2-validated-assessments.json", {"assessments": summary["e2Validated"], "publishesMatch": False})
    _dump(destination / "e0-common-cohort.json", {"rows": summary["strategyRows"]["E0"], "publishesMatch": False})
    matrices = {name: confusion(rows) for name, rows in summary["strategyRows"].items()}
    legal = {name: confusion([row for row in rows if row["sendClass"] == "A_LEGAL_CANDIDATE"]) for name, rows in summary["strategyRows"].items()}
    safety = {name: confusion([row for row in rows if row["sendClass"] == "B_SAFETY_COUNTEREXAMPLE"]) for name, rows in summary["strategyRows"].items()}
    _dump(destination / "directional-confusion-matrices.json", {"allSendableIncludedSeparately": {"all": matrices, "legalCandidate": legal, "safetyCounterexample": safety}, "publishesMatch": False})
    counts = {
        name: {
            "all": strict_counts(rows),
            "legalCandidate": strict_counts([row for row in rows if row["sendClass"] == "A_LEGAL_CANDIDATE"]),
            "safetyCounterexample": strict_counts([row for row in rows if row["sendClass"] == "B_SAFETY_COUNTEREXAMPLE"]),
        }
        for name, rows in summary["strategyRows"].items()
    }
    _dump(destination / "evaluation.json", {"rows": summary["strategyRows"], "counts": counts, "publishesMatch": False})
    evidence = []
    for collection in (summary["e1Validated"], summary["e2Validated"]):
        for record in collection:
            directions = record.get("directions") or [record.get("direction")]
            for direction in directions:
                if direction:
                    evidence.extend(direction.get("audits") or [])
    _dump(destination / "evidence-validation.json", {"audits": evidence, "entailment": "EVIDENCE_ENTAILMENT_UNVERIFIED", "publishesMatch": False})
    rejected = []
    for collection in (summary["e1Validated"], summary["e2Validated"]):
        for record in collection:
            directions = record.get("directions") or [record.get("direction")]
            for direction in directions:
                if direction and direction.get("rejected"):
                    rejected.append({"pairId": record.get("pairId"), "direction": direction.get("direction"), "rejected": direction.get("rejected")})
    _dump(destination / "rejected-hypotheses.json", {"rejected": rejected, "publishesMatch": False})
    incremental = _incremental(summary["strategyRows"])
    _dump(destination / "incremental-analysis.json", incremental)
    failures = [row for row in summary["strategyRows"]["E1"] + summary["strategyRows"]["E2"] if row["predicted"] != row["reference"]]
    _dump(destination / "failure-cases.json", {"failures": failures, "publishesMatch": False})
    _dump(destination / "review-queue.json", {"pairs": [item["pair"]["pairId"] for item in summary["prepared"]], "publishesMatch": False})
    rates = _rates(summary)
    _dump(destination / "manifest.json", {
        "runId": summary["runId"],
        "budget": summary["budget"],
        "tokens": summary["tokens"],
        "latency": {key: value for key, value in summary["latency"].items() if key != "e2DirectionMs"},
        "cost": summary["cost"],
        "rates": rates,
        "counts": counts,
        "incremental": {key: value for key, value in incremental.items() if key != "changes"},
        "cohortHashUnchanged": summary["cohortHashUnchanged"],
        "winnerDeclared": False,
        "e3e4Calls": 0,
        "publishesMatch": False,
    })
    reports = R08B / "reports"
    reports.joinpath("B04-E0-STRICT-STATE-EVALUATION-SUPPLEMENT.md").write_text(
        render_strict_supplement(summary["e0FullRows"], [row for row in summary["e0FullRows"] if row["pairId"] in cohort_ids]),
        encoding="utf-8",
    )
    _write_reports(summary, reports, counts, incremental, rates)
    _update_roadmap(summary, counts, incremental)


def _rates(summary: dict) -> dict:
    ledger = [item for item in summary["ledger"] if not item.get("reusedFrom")]
    calls = len(ledger)
    transport_ok = sum(1 for item in ledger if item.get("transport") == "OK")
    parsed = sum(1 for item in ledger if item.get("schemaStatus") == "PARSED")
    return {
        "calls": calls,
        "transportSuccess": transport_ok,
        "transportSuccessRate": transport_ok / calls if calls else None,
        "parseRateAmongTransportSuccess": parsed / transport_ok if transport_ok else None,
        "parsed": parsed,
        "e1FourState": sum(1 for row in summary["strategyRows"]["E1"] if row["predicted"] in STATUSES),
        "e2FourState": sum(1 for row in summary["strategyRows"]["E2"] if row["predicted"] in STATUSES),
        "directions": len(summary["strategyRows"]["E0"]),
    }


def render_strict_supplement(full_rows: list[dict], cohort_rows: list[dict]) -> str:
    scored = [row for row in full_rows if row["predicted"] in STATUSES]
    cohort_scored = [row for row in cohort_rows if row["predicted"] in STATUSES]
    full_counts = strict_counts(scored)
    cohort_counts = strict_counts(cohort_scored)
    return "\n".join([
        "# B04-E0 严格四状态补充",
        "",
        f"来源运行 `{E0_RUN}`。没有重跑 E0，也没有改原始结果。",
        "旧口径把“预测不是 SUPPORTED”记成 UNKNOWN 或 NOT_APPLICABLE 保留。严格口径要求预测状态与参考状态相同。",
        "参考与 E0 规则同源，标记 REFERENCE_RULE_OVERLAP。",
        "",
        "## 历史已评分方向",
        "",
        f"四状态方向 {full_counts.get('directions', 0)}。",
        f"旧 UNKNOWN 保留 {full_counts.get('looseUnknownRetained', 0)}。严格 UNKNOWN 一致 {full_counts.get('exact:UNKNOWN', 0)}。",
        f"旧 NOT_APPLICABLE 保留 {full_counts.get('looseNotApplicableRetained', 0)}。严格 NOT_APPLICABLE 一致 {full_counts.get('exact:NOT_APPLICABLE', 0)}。",
        f"严格完全一致 {full_counts.get('exact', 0)}。",
        "",
        "```",
        json.dumps(confusion(scored), ensure_ascii=False, indent=2),
        "```",
        "",
        "## 冻结 24 对",
        "",
        "E1/E2 只和这一组对照，不和全部历史方向对照。",
        "",
        f"四状态方向 {cohort_counts.get('directions', 0)}。严格 UNKNOWN 一致 {cohort_counts.get('exact:UNKNOWN', 0)}。严格 NOT_APPLICABLE 一致 {cohort_counts.get('exact:NOT_APPLICABLE', 0)}。",
        f"严格完全一致 {cohort_counts.get('exact', 0)}。",
        "",
        "```",
        json.dumps(confusion(cohort_scored), ensure_ascii=False, indent=2),
        "```",
        "",
        "`publishesMatch=false`。",
        "",
    ])


def _write_reports(summary: dict, reports: Path, counts: dict, incremental: dict, rates: dict) -> None:
    sent = [item for item in summary["prepared"] if item["decision"]["sendable"]]
    class_counts = dict(Counter(item["decision"]["sendClass"] for item in summary["prepared"]))
    returned = sorted({item.get("modelReturned") for item in summary["ledger"] if item.get("modelReturned")})
    exact = incremental["exact"]
    if rates["e1FourState"] == 0 and rates["e2FourState"] == 0:
        continue_note = "E1 和 E2 没有返回可评分的四状态结果，不能据此比较，也没有进入 E3。"
    elif rates["e2FourState"] == 0:
        continue_note = "E2 没有发出。缺席不能拿来和 E1 比较，也没有进入 E3。"
    elif exact["E2"] > exact["E1"]:
        continue_note = "E2 的严格一致数高于 E1。这是共享用户上的描述性差额，不宣布胜者，也不批准 E3。"
    else:
        continue_note = "这一轮没有看到 E2 相对 E1 的严格一致增益，没有据此进入 E3。"
    reports.joinpath("B04-E1-E2-EXPERIMENT-PROTOCOL.md").write_text("\n".join([
        "# B04-E1/E2 实验协议",
        "",
        f"运行 `{summary['runId']}`。提示 `{PROMPT_VERSION}`。输出 `{SCHEMA_VERSION}`。聚合 `{AGGREGATION_VERSION}`。",
        f"模型请求名 `{MODEL}`。提供方 `{PROVIDER}`。地址 `{ENDPOINT}`。身份 PROVIDER_DECLARED / BACKEND_UNVERIFIED。",
        "上一轮 `b04-e1-e2-20261201T061857Z` 打到 api.vveai.com，探针 HTTP 401。本轮改用项目负责人给出的 api.gpt.ge。模型名没有更换。",
        "冻结队列文件的 approved 字段保持 false。这一轮的发送许可只记在运行清单里。",
        "E1 先对全部可发送对各调用一次，同时要求两个方向。E2 在全部 E1 之后进行，每对两个独立请求，汇总前互不可见，不把 E1 输出送入 E2，也不增加模型汇总调用。",
        "对照状态使用已冻结的关系聚合：非相似度假设里冲突优先，其次支持，其次未知，否则不适用。相似度重叠本身不提升关系对照状态。",
        "模型自己的 overallRelationship 原样保留，不覆盖程序算出的 comparisonStatus。",
        "温度 0 只表示请求了低随机性。若探针返回温度不支持，随后请求省略温度。这不表示结果绝对确定。",
        "安全反例会发送，但单独计数，不混入合法候选指标。不可发送的冻结对保持 NOT_RUN，不替换样本。",
        "",
        "`publishesMatch=false`。",
        "",
    ]), encoding="utf-8")
    reports.joinpath("B04-E1-E2-REPORT.md").write_text("\n".join([
        "# B04-E1/E2 真实模型对照",
        "",
        f"runId：`{summary['runId']}`。模型请求 `{MODEL}`。返回模型名 {returned or ['未返回']}。身份 PROVIDER_DECLARED / BACKEND_UNVERIFIED。",
        f"探针 {summary['budget']['probe']}，E1 {summary['budget']['E1']}，E2 {summary['budget']['E2']}，合计 {summary['budget']['total']}，上限 {BUDGET_TOTAL}。停止原因：{summary['budget']['stopped'] or '没有提前停止'}。",
        *(
            [f"接续 `{summary['config'].get('continuationOf')}`。输入摘要一致且已经解析的 E1 复用，不重复调用。"]
            if summary["config"].get("continuationOf")
            else []
        ),
        "E3/E4 没有调用。没有宣布胜者。`publishesMatch=false`。`finalRecommendation=false`。",
        "",
        f"冻结 24 对。可发送 {len(sent)}。类别 {class_counts}。",
        "设计参考与 E0 规则同源，标记 REFERENCE_RULE_OVERLAP。共享用户，以下都是描述性计数。",
        "",
        "同样本严格计数。分母包含未发送、传输失败、结构失败和验证失败，这些没有映射成 UNKNOWN。",
        "",
        "```",
        json.dumps(counts, ensure_ascii=False, indent=2),
        "```",
        "",
        f"调用 {rates['calls']}。传输成功 {rates['transportSuccess']}。解析成功 {rates['parsed']}。",
        f"E1 四状态方向 {rates['e1FourState']} / {rates['directions']}。E2 四状态方向 {rates['e2FourState']} / {rates['directions']}。",
        f"严格完全一致 E0 {exact['E0']}，E1 {exact['E1']}，E2 {exact['E2']}，分母 {exact['denominator']}。",
        "",
        f"Token 输入 {summary['tokens'].get('input', 0)}，输出 {summary['tokens'].get('output', 0)}，推理 {summary['tokens'].get('reasoning', 0)}。费用 {summary['cost']}。没有用官方标价代替账单。",
        f"延迟 p50 {summary['latency']['p50']} ms，p95 {summary['latency']['p95']} ms。E2 串行累计 {summary['latency']['e2SerialSumMs']} ms。parallelMeasured=false。",
        "",
        continue_note,
        "",
        "`publishesMatch=false`。",
        "",
    ]), encoding="utf-8")
    comparison = [
        "# B04-E1/E2 对照",
        "",
        "只比较冻结 24 对的方向。用户在样本间重复出现，数字不作独立样本显著性。",
        f"E1 相对 E0 新增正确 {incremental['e1Gains']}，破坏 E0 已正确 {incremental['e1Regressions']}。未形成四状态、因此不比较 {incremental['e1NotCompared']}。",
        f"E2 相对 E0 新增正确 {incremental['e2GainsOverE0']}，破坏 E0 已正确 {incremental['e2RegressionsFromE0']}。未形成四状态、因此不比较 {incremental['e2NotCompared']}。",
        f"E2 相对 E1 新增正确 {incremental['e2GainsOverE1']}，破坏 E1 已正确 {incremental['e2RegressionsFromE1']}。",
        "",
        "合法候选与安全反例的四状态矩阵分开保存在运行目录的 `directional-confusion-matrices.json`。安全反例不进入合法推荐计数。",
        "",
        "## 重点样本",
        "",
    ]
    by_pair = {}
    for row in summary["strategyRows"]["E0"]:
        by_pair.setdefault(row["pairId"], []).append(row)
    e1_rows = {}
    for row in summary["strategyRows"]["E1"]:
        e1_rows.setdefault(row["pairId"], []).append(row)
    e2_rows = {}
    for row in summary["strategyRows"]["E2"]:
        e2_rows.setdefault(row["pairId"], []).append(row)
    for pair_id in FOCUS_PAIRS:
        comparison.extend([
            f"### {pair_id}",
            "",
            "```",
            json.dumps({"E0": by_pair.get(pair_id, []), "E1": e1_rows.get(pair_id, []), "E2": e2_rows.get(pair_id, [])}, ensure_ascii=False, indent=2),
            "```",
            "",
        ])
    comparison.extend([continue_note, "", "`publishesMatch=false`。", ""])
    reports.joinpath("B04-E1-E2-COMPARISON.md").write_text("\n".join(comparison), encoding="utf-8")
    rejected = Counter()
    for collection in (summary["e1Validated"], summary["e2Validated"]):
        for record in collection:
            directions = record.get("directions") or [record.get("direction")]
            for direction in directions:
                for item in (direction or {}).get("rejected") or []:
                    for reason in item.get("rejectionReasons") or []:
                        rejected[reason] += 1
    reports.joinpath("B04-E1-E2-EVIDENCE-AUDIT.md").write_text("\n".join([
        "# B04-E1/E2 证据审计",
        "",
        "程序检查引用是否存在、归属是否为 A 或 B、目的是否允许、以及支持或冲突是否引用了已确认事实。",
        "语义蕴含没有外部裁判，标记 EVIDENCE_ENTAILMENT_UNVERIFIED。",
        "被拒绝的假设不进入 comparisonStatus，也不被补写成另一个状态。",
        "",
        "```",
        json.dumps(rejected, ensure_ascii=False, indent=2),
        "```",
        "",
        "`publishesMatch=false`。",
        "",
    ]), encoding="utf-8")
    failure_lines = ["# B04-E1/E2 失败案例", "", "只列出已经返回、但和参考不一致或不是四状态的方向。NOT_RUN 保持未运行，不改记为 UNKNOWN，也不算模型回归。", ""]
    not_run = [row for row in summary["strategyRows"]["E1"] + summary["strategyRows"]["E2"] if row["predicted"] == "NOT_RUN"]
    failure_lines.append(f"未运行方向 {len(not_run)}。")
    failure_lines.append("")
    for row in summary["strategyRows"]["E1"] + summary["strategyRows"]["E2"]:
        if row["predicted"] != "NOT_RUN" and row["predicted"] != row["reference"]:
            failure_lines.extend(["```", json.dumps({key: row[key] for key in ("strategy", "pairId", "ownerId", "candidateId", "reference", "predicted", "sendClass")}, ensure_ascii=False), "```", ""])
    failure_lines.extend(["`publishesMatch=false`。", ""])
    reports.joinpath("B04-E1-E2-FAILURE-CASES.md").write_text("\n".join(failure_lines), encoding="utf-8")
    reports.joinpath("B04-E1-E2-COST-LATENCY.md").write_text("\n".join([
        "# B04-E1/E2 成本与延迟",
        "",
        f"请求 {summary['budget']['total']}。传输成功 {rates['transportSuccess']}。",
        f"输入 Token {summary['tokens'].get('input', 0)}。输出 Token {summary['tokens'].get('output', 0)}。推理 Token {summary['tokens'].get('reasoning', 0)}。",
        f"提供方返回的费用合计 {summary['cost']}。没有返回计费字段时记 unavailable。没有用官方标价换算。",
        f"p50 {summary['latency']['p50']} ms。p95 {summary['latency']['p95']} ms。",
        f"E2 串行累计 {summary['latency']['e2SerialSumMs']} ms。parallelMeasured=false。",
        "",
        "`publishesMatch=false`。",
        "",
    ]), encoding="utf-8")
    _write_review_book(summary, reports / "B04-E1-E2-REVIEW-BOOK.md")


def _write_review_book(summary: dict, path: Path) -> None:
    references = _load(R08B / "datasets/b04-c02.1/references/directional.json")["cases"]
    by_pair = {}
    for row in references:
        by_pair.setdefault(row["pairId"], []).append({
            "ownerId": row["ownerId"],
            "candidateId": row["candidateId"],
            "judgment": row["judgment"],
            "reasonCodes": row.get("reasonCodes"),
        })
    e0 = {}
    for row in summary["strategyRows"]["E0"]:
        e0.setdefault(row["pairId"], []).append(row)
    e1 = {item["pairId"]: item for item in summary["e1Validated"]}
    e1_raw = {item["pairId"]: item for item in summary["e1Raw"]}
    lines = [
        "# B04-E1/E2 审查册",
        "",
        f"运行 `{summary['runId']}`。24 对全部保留。参考、覆盖槽位和 E0 没有进入模型输入。",
        "需要独立审查的是证据蕴含，以及模型和设计参考不一致时哪一方应保留。",
        "",
    ]
    for item in summary["prepared"]:
        pair_id = item["pair"]["pairId"]
        lines.extend([
            f"## {pair_id}",
            "",
            f"发送类别：{item['decision']['sendClass']}。可发送：{item['decision']['sendable']}。历史摘要一致：{item['contextDigestMatch']}。",
            "",
            "参考：",
            "",
            "```",
            json.dumps(by_pair.get(pair_id, []), ensure_ascii=False, indent=2),
            "```",
            "",
            "E0：",
            "",
            "```",
            json.dumps(e0.get(pair_id, []), ensure_ascii=False, indent=2),
            "```",
            "",
        ])
        if item["modelInput"]:
            lines.extend(["模型可见知识：", "", "```", json.dumps(item["modelInput"], ensure_ascii=False, indent=2), "```", ""])
        raw = e1_raw.get(pair_id)
        if raw:
            lines.extend(["E1 原始输出：", "", "```", raw.get("rawText") or "", "```", ""])
        validated = e1.get(pair_id)
        if validated:
            lines.extend(["E1 验证输出：", "", "```", json.dumps(validated, ensure_ascii=False, indent=2), "```", ""])
        for row in summary["e2Raw"]:
            if row.get("pairId") == pair_id:
                lines.extend([f"E2 {row.get('direction')} 原始输出：", "", "```", row.get("rawText") or "", "```", ""])
        e2_valid = [row for row in summary["e2Validated"] if row.get("pairId") == pair_id]
        if e2_valid:
            lines.extend(["E2 验证输出：", "", "```", json.dumps(e2_valid, ensure_ascii=False, indent=2), "```", ""])
        if not raw and not e2_valid:
            lines.extend(["这一对没有模型调用。", ""])
        lines.extend(["审查点：引用是否支持该细项，局部活动有没有被写成整体关系。", ""])
    lines.extend(["`publishesMatch=false`。", ""])
    path.write_text("\n".join(lines), encoding="utf-8")


def _update_roadmap(summary: dict, counts: dict, incremental: dict) -> None:
    path = ROOT / "research/product-first/V5-RELATIONSHIP-INTELLIGENCE-ROADMAP.md"
    text = path.read_text(encoding="utf-8")
    if summary["runId"] in text:
        return
    exact = incremental["exact"]
    paragraph = (
        f"E1/E2 已按本轮批准执行，runId `{summary['runId']}`。模型请求名 `{MODEL}`，提供方 {PROVIDER}，"
        f"身份 PROVIDER_DECLARED / BACKEND_UNVERIFIED。调用探针 {summary['budget']['probe']}、"
        f"E1 {summary['budget']['E1']}、E2 {summary['budget']['E2']}，停止原因 {summary['budget']['stopped'] or '没有提前停止'}。"
        f"同样本严格完全一致 E0 {exact['E0']}、E1 {exact['E1']}、E2 {exact['E2']}，分母 {exact['denominator']}。"
        "合法候选与安全反例分开计数。E3/E4 仍未批准，也没有调用。没有宣布胜者。"
        "正式 Holdout、B05 和 B06 未执行。生产放行仍是 NO-GO。`publishesMatch=false`。"
    )
    if not text.endswith("\n"):
        text += "\n"
    path.write_text(text + paragraph + "\n", encoding="utf-8")


def main() -> None:
    resume = os.environ.get("DITTO_E1_RESUME_FROM", "").strip() or None
    summary = execute(resume_e1_from=resume)
    print(json.dumps({
        "runId": summary["runId"],
        "calls": summary["externalModelCalls"],
        "stopped": summary["budget"]["stopped"],
        "sendable": sum(1 for item in summary["prepared"] if item["decision"]["sendable"]),
        "cohortHashUnchanged": summary["cohortHashUnchanged"],
    }, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
