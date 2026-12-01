"""Domestic multi-model E1/E2 runner for the frozen 24-pair cohort.

Reuses the Claude E1/E2 prompts, projection, schema, and scoring. Chat calls go
only to tokenhub.tencentmaas.com. The API key is read from the environment or
from a file outside the repository and is never written to a prompt, report,
ledger, or log. Failed calls count. There is no retry, no model swap after a
failure, and no second model call to repair JSON.

Claude run assets under datasets/b04-e1-e2/ are read only for the frozen
reference counts. This module does not call Claude and does not write those
paths.
"""

from __future__ import annotations

import json
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from questionnaire.paths import ROOT, R08B
from relationship_b04.e0_rules import DIMENSIONS, STATUSES
from relationship_b04.e1_e2_execute import (
    AGGREGATION_VERSION,
    BUDGET_E1,
    BUDGET_E2,
    BUDGET_PROBE,
    BUDGET_TOTAL,
    COHORT_ID,
    COHORT_PATH,
    E0_RUN,
    E1_MAX_TOKENS,
    E2_MAX_TOKENS,
    FOCUS_PAIRS,
    PROMPT_VERSION,
    SCHEMA_VERSION,
    SYSTEM_PROMPT,
    TEMPERATURE,
    Budget,
    _budget_view,
    _compact,
    _digest,
    _dump,
    _fatal,
    _incremental,
    _load,
    _prediction,
    _provider_cost,
    _usage,
    _validate_e2,
    _validate_pair,
    build_model_input,
    confusion,
    e0_rows,
    file_sha256,
    parse_model_json,
    percentile,
    prepare_cohort,
    redact,
    scrub_tree,
    strict_counts,
    temperature_unsupported,
    user_prompt,
)
from relationship_b04.embedding_openai_adapter import verified_ssl_context

APPROVED_HOST = "tokenhub.tencentmaas.com"
PROVIDER = "tokenhub.tencentmaas.com"
MODELS_URL = "https://tokenhub.tencentmaas.com/v1/models"
ENDPOINT = "https://tokenhub.tencentmaas.com/v1/chat/completions"
KEY_ENV = "DITTO_TOKENHUB_API_KEY"
KEY_FILE_ENV = "DITTO_TOKENHUB_API_KEY_FILE"
IDENTITY_STATUS = "PROVIDER_DECLARED/BACKEND_UNVERIFIED"
DOMESTIC_DATASET = R08B / "datasets" / "b04-e1-e2-domestic"
CLAUDE_DATASET = R08B / "datasets" / "b04-e1-e2"
CLAUDE_REFERENCE_RUN = "b04-e1-e2-20261201T064814Z"
CLAUDE_REFERENCE_EXACT = {"E0": 27, "E1": 32, "E2": 31, "denominator": 48}
LEGAL_DIRECTIONS = 38
SAFETY_DIRECTIONS = 10
DOMESTIC_PROBE_MAX_TOKENS = 256
PROBE_TEXT = "只回复 ready。"
# Smoke evidence: with TokenHub service-default thinking, hy4-flash often spent the entire
# Claude-comparable max_tokens budget on reasoning_tokens and returned empty content
# (CONTENT_CONSUMED_BY_REASONING). Formal domestic E1/E2 therefore freeze a content-capable
# config: disable thinking when the provider documents that it can be disabled; keep service
# default thinking for models that cannot disable it and raise their max_tokens instead.
THINKING_DISABLED = {"type": "disabled"}
THINKING_REQUEST_DISABLED = "DISABLED_FOR_CONTENT_UNDER_CLAUDE_COMPARABLE_MAX_TOKENS"
THINKING_REQUEST_DEFAULT = "NOT_REQUESTED_SERVICE_DEFAULT_CANNOT_DISABLE"
THINKING_OBSERVED = "SERVICE_RETURNED_REASONING"
GLM_E1_MAX_TOKENS = 16384
GLM_E2_MAX_TOKENS = 8192
DEFAULT_CHAT_TIMEOUT_S = 180
GLM_CHAT_TIMEOUT_S = 300
RUN_PREFIX = "b04-e1-e2-domestic-"
REPORT_PREFIX = "B04-E1-E2-DOMESTIC-"
FILTER_ENV = "DITTO_DOMESTIC_MODELS"
RUN_ID_ENV = "DITTO_DOMESTIC_RUN_ID"
WORKERS_ENV = "DITTO_DOMESTIC_E2_WORKERS"
GROUP_TITLES = {
    "G1": "Hy3 / Hy4 / Hy4 Flash",
    "G2": "GLM-5.2 / GLM-5.3",
    "G3": "GLM-5.3 / Flash / FlashX",
    "G4": "DeepSeek-V4-Pro versions",
    "G5": "DeepSeek-V4.1-Flash versions",
    "G6": "Pro vs Flash",
    "G7": "Kimi K2.6 / K2.7 Code",
    "G8": "Hy-Role",
    "G9": "Hy-MT3",
    "G10": "vs Claude reference",
}
G6_PAIRS = (
    {"label": "Hy4 vs Hy4 Flash", "pro": ("D02",), "flash": ("D01",)},
    {"label": "GLM-5.3 vs Flash / FlashX", "pro": ("D06",), "flash": ("D05", "D04")},
    {"label": "DeepSeek-V4-Pro vs V4.1-Flash", "pro": ("D10", "D09"), "flash": ("D11", "D08")},
)
MT3_NOTE = "documented 8k context and 4k max output; E1 still requests 4096 and E2 requests 2048"
ROLE_NOTE = "documented 4k max output; E1 still requests 4096 and E2 requests 2048"
MODEL_STOPS = frozenset({
    "HTTP_401",
    "HTTP_402",
    "HTTP_403",
    "HTTP_404",
    "HTTP_429",
    "INSUFFICIENT_BALANCE",
    "REDIRECT_BLOCKED",
    "KEY_MISSING",
})
FATAL_MODEL_STOPS = MODEL_STOPS | frozenset({"PROBE_NOT_USABLE", "MODELS_UNPARSEABLE"})
DOMESTIC_REPORTS = (
    "B04-E1-E2-DOMESTIC-REPORT.md",
    "B04-E1-E2-DOMESTIC-MODEL-MATRIX.md",
    "B04-E1-E2-DOMESTIC-ARCHITECTURE-COMPARISON.md",
    "B04-E1-E2-DOMESTIC-FAMILY-COMPARISON.md",
    "B04-E1-E2-DOMESTIC-EVIDENCE-AUDIT.md",
    "B04-E1-E2-DOMESTIC-COST-LATENCY.md",
    "B04-E1-E2-DOMESTIC-FAILURE-CASES.md",
    "B04-E1-E2-DOMESTIC-REVIEW-INDEX.md",
)


def _model(code, display, preferred, aliases, family, kind, groups, note=None) -> dict:
    return {
        "code": code,
        "displayName": display,
        "preferredModelId": preferred,
        "aliases": tuple(aliases),
        "modelFamily": family,
        "modelType": kind,
        "comparisonGroups": tuple(groups),
        "contextNote": note,
    }


MODEL_CATALOG = (
    _model("D01", "Hy4 Flash", "hy4-flash", (), "Hy4Flash", "flash", ("G1", "G6")),
    _model("D02", "Hy4", "hy4", (), "Hy4", "general", ("G1", "G6")),
    _model("D03", "Hy3", "hy3", (), "Hy3", "general", ("G1",)),
    _model("D04", "GLM-5.3-FlashX", "glm-5.3-flashx", (), "GLM-5.3", "flash", ("G2", "G3", "G6")),
    _model("D05", "GLM-5.3-Flash", "glm-5.3-flash", (), "GLM-5.3", "flash", ("G2", "G3", "G6")),
    _model("D06", "GLM-5.3", "glm-5.3", (), "GLM-5.3", "general", ("G2", "G3", "G6")),
    _model("D07", "GLM-5.2", "glm-5.2", (), "GLM-5.2", "general", ("G2",)),
    _model("D08", "DeepSeek-V4.1-Flash-1017", "deepseek-v4.1-flash-1017", ("deepseek/deepseek-flash",), "DeepSeek-V4.1-Flash", "flash", ("G5", "G6")),
    _model(
        "D09",
        "DeepSeek-V4-Pro 0813",
        "deepseek-v4-pro-0813",
        ("deepseek-v4-pro-202606", "deepseek/deepseek-v4-pro-0813"),
        "DeepSeek-V4-Pro",
        "general",
        ("G4", "G6"),
    ),
    _model("D10", "DeepSeek-V4-Pro", "deepseek-v4-pro", (), "DeepSeek-V4-Pro", "general", ("G4", "G6")),
    _model("D11", "DeepSeek-V4.1-Flash", "deepseek-v4.1-flash", (), "DeepSeek-V4.1-Flash", "flash", ("G5", "G6")),
    _model("D12", "Kimi K2.6", "kimi-k2.6", (), "Kimi", "general", ("G7",)),
    _model("D13", "Kimi K2.7 Code", "kimi-k2.7-code", (), "Kimi", "code", ("G7",)),
    _model("D14", "Hy-MT3-Pro", "hy-mt3-pro", ("hy-mt2-pro",), "Hy-MT3", "translation", ("G9",), MT3_NOTE),
    _model("D15", "Hy-MT3-Plus", "hy-mt3-plus", ("hy-mt2-plus",), "Hy-MT3", "translation", ("G9",), MT3_NOTE),
    _model("D16", "Hy-MT3-Lite", "hy-mt3-lite", ("hy-mt2-lite",), "Hy-MT3", "translation", ("G9",), MT3_NOTE),
    _model("D17", "Hy-Role", "hy-role", (), "Hy-Role", "role", ("G8",), ROLE_NOTE),
    _model("D18", "Hy-Role-Latest", "hunyuan-role-latest", (), "Hy-Role", "role", ("G8",), ROLE_NOTE),
)


def progress(payload: dict) -> None:
    print(json.dumps(payload, ensure_ascii=False), flush=True)


def approved_chat_url(url: str) -> str:
    parsed = urllib.parse.urlsplit(url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or host != APPROVED_HOST:
        raise ValueError("ENDPOINT_NOT_APPROVED")
    if "api.gpt.ge" in url.lower() or "vveai" in url.lower():
        raise ValueError("ENDPOINT_NOT_APPROVED")
    if parsed.username or parsed.password or parsed.port not in (None, 443):
        raise ValueError("ENDPOINT_NOT_APPROVED")
    if parsed.query or parsed.fragment or parsed.path not in {"/v1/chat/completions", "/v1/models"}:
        raise ValueError("ENDPOINT_NOT_APPROVED")
    return f"https://{APPROVED_HOST}{parsed.path}"


class _RefuseRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise RuntimeError("REDIRECT_BLOCKED")


def assert_output_allowed(path: Path) -> Path:
    resolved = path.resolve()
    claude_root = CLAUDE_DATASET.resolve()
    if resolved == claude_root or claude_root in resolved.parents:
        raise RuntimeError("REFUSING_CLAUDE_DATASET_OVERWRITE")
    reports = (R08B / "reports").resolve()
    if resolved == reports or reports in resolved.parents:
        if resolved.parent == reports and not resolved.name.startswith(REPORT_PREFIX):
            raise RuntimeError("REFUSING_CLAUDE_REPORT_OVERWRITE")
    return resolved


def run_directory(run_id: str) -> Path:
    if not run_id.startswith(RUN_PREFIX):
        raise RuntimeError("REFUSING_CLAUDE_RUN_ID")
    return assert_output_allowed(DOMESTIC_DATASET / "runs" / run_id)


def resolve_run_id(explicit: str | None = None, now: datetime | None = None) -> str:
    raw = explicit if explicit is not None else os.environ.get(RUN_ID_ENV, "")
    raw = raw.strip()
    if not raw:
        clock = now or datetime.now(timezone.utc)
        raw = RUN_PREFIX + clock.strftime("%Y%m%dT%H%M%SZ")
    elif raw.startswith("b04-e1-e2-") and not raw.startswith(RUN_PREFIX):
        raise RuntimeError("REFUSING_CLAUDE_RUN_ID")
    elif not raw.startswith(RUN_PREFIX):
        raw = RUN_PREFIX + raw
    run_directory(raw)
    return raw


def safe_model_id(model_id: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", model_id).strip("._")
    if not cleaned or cleaned in {".", ".."} or "/" in cleaned or "\\" in cleaned:
        raise RuntimeError("UNSAFE_MODEL_ID")
    return cleaned


def key_file_path(file_value: str) -> Path:
    path = Path(file_value).expanduser().resolve()
    if ROOT == path or ROOT in path.parents:
        raise RuntimeError("KEY_FILE_INSIDE_REPOSITORY")
    return path


def load_token() -> str:
    file_value = os.environ.get(KEY_FILE_ENV, "").strip()
    if file_value:
        path = key_file_path(file_value)
        token = path.read_text(encoding="utf-8").strip()
        path.unlink()
        os.environ.pop(KEY_FILE_ENV, None)
        return token
    return os.environ.get(KEY_ENV, "").strip()


def scrub_known_secret(text: str, secret: str) -> str:
    cleaned = text.replace(secret, "[REDACTED]") if secret and len(secret) >= 8 else text
    redacted = redact(cleaned)
    return redacted if isinstance(redacted, str) else cleaned


def filter_catalog(catalog, raw: str | None):
    if raw is None or not str(raw).strip():
        return tuple(catalog)
    wanted = {part.strip() for part in str(raw).split(",") if part.strip()}
    selected = []
    for item in catalog:
        keys = {item["code"], item["displayName"], item["preferredModelId"], *item["aliases"]}
        if keys & wanted:
            selected.append(item)
    return tuple(selected)


def reconcile_models(listed_ids, catalog=None) -> dict:
    """Map catalog rows onto listed ids. Alias checks are not chat calls."""
    source = MODEL_CATALOG if catalog is None else tuple(catalog)
    listed = set(listed_ids or [])
    entries = []
    for item in source:
        preferred = item["preferredModelId"]
        aliases = list(item.get("aliases") or [])
        matched_alias = None
        if preferred in listed:
            requested = preferred
            available = True
            reason = "PREFERRED_LISTED"
        else:
            matched_alias = next((alias for alias in aliases if alias in listed), None)
            if matched_alias:
                requested = matched_alias
                available = True
                reason = "ALIAS_LISTED"
            else:
                requested = preferred
                available = False
                reason = "NOT_LISTED"
        entries.append({
            "code": item["code"],
            "displayName": item["displayName"],
            "preferredModelId": preferred,
            "aliases": aliases,
            "requestedModelId": requested,
            "matchedAlias": matched_alias,
            "available": available,
            "availabilityReason": reason,
            "aliasCoincidence": False,
            "sharedWith": [],
            "modelFamily": item["modelFamily"],
            "modelType": item["modelType"],
            "comparisonGroups": list(item["comparisonGroups"]),
            "contextNote": item.get("contextNote"),
            "provider": PROVIDER,
            "identityStatus": IDENTITY_STATUS,
            "publishesMatch": False,
            "finalRecommendation": False,
        })
    grouped = {}
    for entry in entries:
        if entry["available"]:
            grouped.setdefault(entry["requestedModelId"], []).append(entry)
    execution = []
    deduped = []
    for entry in entries:
        if not entry["available"]:
            continue
        group = grouped[entry["requestedModelId"]]
        if group[0]["code"] != entry["code"]:
            continue
        codes = [item["code"] for item in group]
        shared = len(group) > 1
        for item in group:
            item["aliasCoincidence"] = shared
            item["sharedWith"] = [code for code in codes if code != item["code"]]
        record = {
            "requestedModelId": entry["requestedModelId"],
            "codes": codes,
            "displayNames": [item["displayName"] for item in group],
            "preferredModelIds": [item["preferredModelId"] for item in group],
            "aliases": sorted({alias for item in group for alias in item["aliases"]}),
            "matchedAliases": [item["matchedAlias"] for item in group if item["matchedAlias"]],
            "aliasCoincidence": shared,
            "modelFamily": entry["modelFamily"],
            "modelType": entry["modelType"],
            "comparisonGroups": entry["comparisonGroups"],
            "contextNote": entry["contextNote"],
            "entries": group,
        }
        execution.append(record)
        if shared:
            deduped.append({
                "requestedModelId": entry["requestedModelId"],
                "codes": codes,
                "aliasCoincidence": True,
            })
    alias_mappings = [
        {
            "code": entry["code"],
            "displayName": entry["displayName"],
            "preferredModelId": entry["preferredModelId"],
            "requestedModelId": entry["requestedModelId"],
        }
        for entry in entries
        if entry["matchedAlias"]
    ]
    probe_targets = [item["requestedModelId"] for item in execution]
    return {
        "host": APPROVED_HOST,
        "entries": entries,
        "executionPlan": execution,
        "probeTargets": probe_targets,
        "deduped": deduped,
        "aliasMappings": alias_mappings,
        "listedCount": len(listed),
        "matchedIds": sorted({entry["requestedModelId"] for entry in entries if entry["available"]}),
        "unrelatedListedIdsStored": False,
        "managementCalls": 0,
        "publishesMatch": False,
        "finalRecommendation": False,
    }


def should_skip_model(manifest: dict, requested_model_id: str) -> bool:
    if not isinstance(manifest, dict) or manifest.get("requestedModelId") != requested_model_id:
        return False
    if manifest.get("e1Complete") and manifest.get("e2Complete"):
        return True
    return bool(manifest.get("checkpointComplete") and manifest.get("stopped") in FATAL_MODEL_STOPS)


def normalize_e2_workers(raw: str | None = None) -> int:
    if raw is None:
        raw = os.environ.get(WORKERS_ENV, "1")
    raw = str(raw).strip() or "1"
    if raw in {"1", "2"}:
        return int(raw)
    raise RuntimeError("E2_WORKERS_NOT_ALLOWED")


def probe_temperature_after(probe: dict, requested):
    if temperature_unsupported(probe.get("httpStatus"), probe.get("errorBody")):
        return None
    return requested


def build_messages(model_input: dict) -> list[dict]:
    if model_input.get("task") == "PROBE":
        user = model_input.get("text") or PROBE_TEXT
    else:
        user = user_prompt(model_input)
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user},
    ]


def thinking_cannot_disable(model_id: str) -> bool:
    low = str(model_id or "").lower()
    return low.startswith("glm-5.2") or low.startswith("glm-5.3")


def model_token_budgets(model_id: str) -> dict:
    if thinking_cannot_disable(model_id):
        return {"probe": DOMESTIC_PROBE_MAX_TOKENS, "E1": GLM_E1_MAX_TOKENS, "E2": GLM_E2_MAX_TOKENS}
    return {"probe": DOMESTIC_PROBE_MAX_TOKENS, "E1": E1_MAX_TOKENS, "E2": E2_MAX_TOKENS}


def model_thinking_request(model_id: str) -> str:
    return THINKING_REQUEST_DEFAULT if thinking_cannot_disable(model_id) else THINKING_REQUEST_DISABLED


def build_chat_payload(model_id: str, model_input: dict, max_tokens: int, temperature) -> dict:
    payload = {
        "model": model_id,
        "max_tokens": max_tokens,
        "messages": build_messages(model_input),
    }
    if temperature is not None:
        payload["temperature"] = temperature
    if not thinking_cannot_disable(model_id):
        payload["thinking"] = dict(THINKING_DISABLED)
    return payload


def split_message(body: dict) -> tuple[str, str]:
    choices = body.get("choices") if isinstance(body, dict) else None
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        return "", ""
    message = choices[0].get("message") or {}
    if not isinstance(message, dict):
        return "", ""
    reasoning_parts = []
    for key in ("reasoning_content", "reasoning"):
        value = message.get(key)
        if isinstance(value, str) and value:
            reasoning_parts.append(value)
    content = message.get("content")
    text_parts = []
    if isinstance(content, str):
        text_parts.append(content)
    elif isinstance(content, list):
        for part in content:
            if not isinstance(part, dict):
                continue
            kind = str(part.get("type") or "").lower()
            text = part.get("text") if isinstance(part.get("text"), str) else part.get("content")
            text = text if isinstance(text, str) else ""
            if kind in {"reasoning", "thinking"}:
                if text:
                    reasoning_parts.append(text)
            elif text:
                text_parts.append(text)
    return "\n".join(text_parts), "\n".join(reasoning_parts)


def response_structure(body) -> str:
    if not isinstance(body, dict):
        return "NON_OBJECT"
    choices = body.get("choices")
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        return "NO_CHOICES"
    message = choices[0].get("message")
    if not isinstance(message, dict):
        return "NO_MESSAGE"
    return "CHAT_MESSAGE"


def finish_reason(body):
    if not isinstance(body, dict):
        return None
    choices = body.get("choices")
    if isinstance(choices, list) and choices and isinstance(choices[0], dict):
        return choices[0].get("finish_reason")
    return None


def json_ability(text: str) -> bool:
    if not isinstance(text, str) or not text.strip():
        return False
    body = text.strip()
    if body.startswith("```"):
        body = body.strip("`")
        newline = body.find("\n")
        body = body[newline + 1:] if newline >= 0 else body
    start = body.find("{")
    end = body.rfind("}")
    if start < 0 or end <= start:
        return False
    try:
        json.loads(body[start:end + 1])
    except json.JSONDecodeError:
        return False
    return True


def content_status(text: str, usage: dict) -> str:
    if isinstance(text, str) and text.strip():
        return "PRESENT"
    reasoning = usage.get("reasoningTokens") if isinstance(usage, dict) else None
    if isinstance(reasoning, int) and not isinstance(reasoning, bool) and reasoning > 0:
        return "CONTENT_CONSUMED_BY_REASONING"
    return "EMPTY_CONTENT"


def thinking_observed(usage: dict, reasoning_text: str, request_label: str) -> str:
    tokens = usage.get("reasoningTokens") if isinstance(usage, dict) else None
    if (isinstance(tokens, int) and not isinstance(tokens, bool) and tokens > 0) or (isinstance(reasoning_text, str) and reasoning_text.strip()):
        return THINKING_OBSERVED
    return request_label


def _not_sent(lane: str, model_id: str, reason: str) -> dict:
    request_label = model_thinking_request(model_id)
    return {
        "lane": lane,
        "transport": "NOT_SENT",
        "reason": reason,
        "httpStatus": None,
        "modelRequested": model_id,
        "schemaStatus": "NOT_RUN",
        "rawText": "",
        "reasoningContent": "",
        "thinkingRequest": request_label,
        "thinking": request_label,
        "usage": {},
        "publishesMatch": False,
        "finalRecommendation": False,
        "identityStatus": IDENTITY_STATUS,
    }


def call_model(token: str, budget: Budget, lane: str, model_id: str, model_input: dict, max_tokens: int, temperature, transport, *, already_marked: bool = False, budget_lock=None) -> dict:
    request_label = model_thinking_request(model_id)
    if not already_marked:
        if not budget.can(lane):
            reason = budget.stopped or "BUDGET"
            return _not_sent(lane, model_id, reason)
        budget.mark(lane)
    payload = build_chat_payload(model_id, model_input, max_tokens, temperature)
    response = transport(token, payload)
    body = response.get("body") if isinstance(response.get("body"), dict) else {}
    content, reasoning = split_message(body)
    usage = _usage(body) if isinstance(body, dict) else {}
    observed = thinking_observed(usage, reasoning, request_label)
    status_of_content = content_status(content, usage)
    probe = model_input.get("task") == "PROBE"
    if response.get("transport") != "OK":
        parsed = None
        schema_status = response.get("transport") or "TRANSPORT_FAILED"
    elif probe:
        parsed = None
        schema_status = "PROBE"
    elif not content.strip():
        parsed = None
        schema_status = status_of_content
    else:
        if model_input.get("requestedDirection") in {"A_TO_B", "B_TO_A"}:
            required = (model_input["requestedDirection"],)
        else:
            required = ("A_TO_B", "B_TO_A")
        parsed, schema_error = parse_model_json(content, required_directions=required)
        schema_status = "PARSED" if parsed is not None else (schema_error or "SCHEMA_FAILED")
    stop = _fatal(response.get("httpStatus"), response.get("body"), response.get("transport"))
    fatal = stop if stop and response.get("transport") != "OK" and stop in MODEL_STOPS else None
    if fatal:
        if budget_lock is None:
            budget.stopped = fatal
        else:
            with budget_lock:
                budget.stopped = fatal
    return {
        "lane": lane,
        "httpStatus": response.get("httpStatus"),
        "elapsedMs": response.get("elapsedMs"),
        "transport": response.get("transport"),
        "modelRequested": model_id,
        "modelReturned": body.get("model") if isinstance(body, dict) else None,
        "finishReason": finish_reason(body),
        "structure": response_structure(body),
        "jsonAbility": json_ability(content),
        "usage": usage,
        "providerReportedCost": _provider_cost(body) if isinstance(body, dict) else None,
        "rawText": content,
        "reasoningContent": reasoning,
        "contentStatus": status_of_content,
        "errorBody": response.get("body") if response.get("transport") != "OK" else None,
        "parsed": parsed,
        "schemaStatus": schema_status,
        "temperature": temperature,
        "maxTokens": max_tokens,
        "thinkingRequest": request_label,
        "thinking": observed,
        "fatalStop": fatal,
        "identityStatus": IDENTITY_STATUS,
        "publishesMatch": False,
        "finalRecommendation": False,
    }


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
    if response.get("transport") == "OK" and not isinstance(data, list):
        stop = stop or "MODELS_UNPARSEABLE"
    return {
        "lane": "models",
        "httpStatus": response.get("httpStatus"),
        "elapsedMs": response.get("elapsedMs"),
        "transport": response.get("transport"),
        "modelIds": model_ids,
        "errorBody": response.get("body") if response.get("transport") != "OK" else None,
        "stop": stop,
        "management": True,
        "identityStatus": IDENTITY_STATUS,
        "publishesMatch": False,
        "finalRecommendation": False,
    }


def post_chat(token: str, payload: dict, timeout: int | None = None) -> dict:
    model_id = payload.get("model") if isinstance(payload, dict) else None
    if timeout is None:
        timeout = GLM_CHAT_TIMEOUT_S if thinking_cannot_disable(str(model_id or "")) else DEFAULT_CHAT_TIMEOUT_S
    return _open_api(token, ENDPOINT, payload, "POST", timeout)


def wrong_upgrades(rows: list[dict]) -> dict:
    unknown_to_supported = sum(1 for row in rows if row.get("reference") == "UNKNOWN" and row.get("predicted") == "SUPPORTED")
    na_to_supported = sum(1 for row in rows if row.get("reference") == "NOT_APPLICABLE" and row.get("predicted") == "SUPPORTED")
    return {
        "unknownToSupported": unknown_to_supported,
        "notApplicableToSupported": na_to_supported,
        "unknownOrNaWrongUpgrades": unknown_to_supported + na_to_supported,
    }


def metrics_from_rows(rows: list[dict]) -> dict:
    counts = strict_counts(rows)
    legal_rows = [row for row in rows if row.get("sendClass") == "A_LEGAL_CANDIDATE"]
    safety_rows = [row for row in rows if row.get("sendClass") == "B_SAFETY_COUNTEREXAMPLE"]
    directions = counts.get("directions", 0)
    four_state = counts.get("fourState", 0)
    upgrades = wrong_upgrades(rows)
    return {
        "strictExact": counts.get("exact", 0),
        "denominator": directions,
        "supportRecognition": {
            "recognized": counts.get("supportRecognized", 0),
            "reference": counts.get("supportReference", 0),
        },
        "conflictRecognition": {
            "recognized": counts.get("conflictRecognized", 0),
            "reference": counts.get("conflictReference", 0),
        },
        "unknownStrictRetain": counts.get("exact:UNKNOWN", 0),
        "notApplicableStrictRetain": counts.get("exact:NOT_APPLICABLE", 0),
        "supportPredictedCorrect": counts.get("supportPredictedCorrect", 0),
        **upgrades,
        "e2eCoverage": {
            "directions": directions,
            "fourState": four_state,
            "notRun": sum(1 for row in rows if row.get("predicted") == "NOT_RUN"),
            "rate": (four_state / directions) if directions else None,
        },
        "legalDirections": len(legal_rows),
        "safetyDirections": len(safety_rows),
        "legalCandidate": strict_counts(legal_rows),
        "safetyCounterexample": strict_counts(safety_rows),
        "counts": counts,
        "referenceLabel": "REFERENCE_RULE_OVERLAP",
        "notGoldAccuracy": True,
        "publishesMatch": False,
        "finalRecommendation": False,
    }


def schema_pass_rate(raw_results: list[dict]) -> dict:
    attempts = [item for item in raw_results if item.get("transport") not in {None, "NOT_SENT", "REUSED_PRIOR_RUN"}]
    parsed = [item for item in attempts if item.get("schemaStatus") == "PARSED"]
    return {
        "attempts": len(attempts),
        "parsed": len(parsed),
        "rate": (len(parsed) / len(attempts)) if attempts else None,
    }


def evidence_accept_rate(validated: list[dict]) -> dict:
    accepted = 0
    rejected = 0
    for record in validated:
        directions = record.get("directions") or [record.get("direction")]
        for direction in directions:
            if not isinstance(direction, dict):
                continue
            accepted += len(direction.get("accepted") or [])
            rejected += len(direction.get("rejected") or [])
    total = accepted + rejected
    return {"accepted": accepted, "rejected": rejected, "rate": (accepted / total) if total else None}


def strategy_metrics(rows: list[dict], raw_results: list[dict], validated: list[dict]) -> dict:
    metrics = metrics_from_rows(rows)
    metrics["schemaPassRate"] = schema_pass_rate(raw_results)
    metrics["evidenceAcceptRate"] = evidence_accept_rate(validated)
    return metrics


def count_block(rows: list[dict]) -> dict:
    return {
        "all": strict_counts(rows),
        "legalCandidate": strict_counts([row for row in rows if row.get("sendClass") == "A_LEGAL_CANDIDATE"]),
        "safetyCounterexample": strict_counts([row for row in rows if row.get("sendClass") == "B_SAFETY_COUNTEREXAMPLE"]),
    }


def build_strategy_rows(prepared, e0, e1_validated, e2_validated) -> dict:
    prepared_by_pair = {item["pair"]["pairId"]: item for item in prepared}
    e1_by_pair = {item["pairId"]: item for item in e1_validated}
    e2_by_key = {(item["pairId"], item["direction"]["direction"]): item for item in e2_validated}

    def one(strategy: str) -> list[dict]:
        rows = []
        for e0_row in e0:
            pair = prepared_by_pair[e0_row["pairId"]]
            owner = pair["context"].get("ownerKnowledge", {}).get("ownerId") if pair["context"].get("status") == "READY" else None
            direction = e0_row.get("direction") or ("A_TO_B" if owner and e0_row["ownerId"] == owner else "B_TO_A")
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
                record = e1_by_pair.get(e0_row["pairId"])
                found = next((item for item in record["directions"] if item.get("direction") == direction), {"outcome": "NOT_RUN"}) if record else {"outcome": "NOT_RUN"}
                predicted = _prediction(found)
                dimensions = found.get("dimensionStatus") or {}
                overall = found.get("modelOverallRelationship")
                evidence_errors = len(found.get("rejected") or [])
            else:
                record = e2_by_key.get((e0_row["pairId"], direction))
                found = record["direction"] if record else {"outcome": "NOT_RUN"}
                predicted = _prediction(found)
                dimensions = found.get("dimensionStatus") or {}
                overall = found.get("modelOverallRelationship")
                evidence_errors = len(found.get("rejected") or [])
            rows.append({
                "pairId": e0_row["pairId"],
                "ownerId": e0_row["ownerId"],
                "candidateId": e0_row["candidateId"],
                "purpose": e0_row["purpose"],
                "direction": direction,
                "reference": e0_row["reference"],
                "predicted": predicted,
                "dimensionStatus": dimensions,
                "modelOverallRelationship": overall,
                "evidenceRejections": evidence_errors,
                "sendClass": pair["decision"]["sendClass"],
                "strategy": strategy,
                "referenceLabel": "REFERENCE_RULE_OVERLAP",
                "publishesMatch": False,
                "finalRecommendation": False,
            })
        return rows

    return {name: one(name) for name in ("E0", "E1", "E2")}


def plan_e2_tasks(sendable: list[dict]) -> list[dict]:
    tasks = []
    for item in sendable:
        base, _mapping = build_model_input(item["context"], task="E2_ONE_DIRECTION", direction="A_TO_B")
        for direction in ("A_TO_B", "B_TO_A"):
            payload = dict(base)
            payload["requestedDirection"] = direction
            payload["task"] = "E2_ONE_DIRECTION"
            tasks.append({
                "item": item,
                "pairId": item["pair"]["pairId"],
                "direction": direction,
                "modelInput": payload,
            })
    return tasks


def _latency_summary(records: list[dict], e2_records: list[dict], wall_ms, workers: int) -> dict:
    latencies = [item["elapsedMs"] for item in records if isinstance(item.get("elapsedMs"), (int, float))]
    e2_latency = [item["elapsedMs"] for item in e2_records if isinstance(item.get("elapsedMs"), (int, float))]
    return {
        "p50": percentile(latencies, 0.50),
        "p95": percentile(latencies, 0.95),
        "e2DirectionMs": e2_latency,
        "e2SerialSumMs": sum(e2_latency) if e2_latency else 0,
        "e2WallMs": wall_ms,
        "e2Workers": workers,
        "parallelMeasured": bool(workers > 1 and len(e2_latency) >= 2),
        "callsWithLatency": len(latencies),
    }


def _token_cost(records: list[dict]) -> tuple[dict, object]:
    totals = {"input": 0, "output": 0, "reasoning": 0}
    reported = []
    seen_usage = False
    for item in records:
        usage = item.get("usage") or {}
        for key, name in (("inputTokens", "input"), ("outputTokens", "output"), ("reasoningTokens", "reasoning")):
            value = usage.get(key)
            if isinstance(value, int) and not isinstance(value, bool):
                totals[name] += value
                seen_usage = True
        cost = item.get("providerReportedCost")
        if isinstance(cost, (int, float)) and not isinstance(cost, bool):
            reported.append(cost)
    if not seen_usage:
        totals = {"input": None, "output": None, "reasoning": None}
    cost_value = sum(reported) if reported else "unavailable"
    return totals, cost_value


def load_claude_reference() -> dict:
    path = CLAUDE_DATASET / "runs" / CLAUDE_REFERENCE_RUN / "evaluation.json"
    loaded = dict(CLAUDE_REFERENCE_EXACT)
    legal = LEGAL_DIRECTIONS
    safety = SAFETY_DIRECTIONS
    found = False
    if path.is_file():
        document = json.loads(path.read_text(encoding="utf-8"))
        counts = document["counts"]
        loaded = {
            "E0": counts["E0"]["all"]["exact"],
            "E1": counts["E1"]["all"]["exact"],
            "E2": counts["E2"]["all"]["exact"],
            "denominator": counts["E0"]["all"]["directions"],
        }
        legal = counts["E0"]["legalCandidate"]["directions"]
        safety = counts["E0"]["safetyCounterexample"]["directions"]
        found = True
    return {
        "runId": CLAUDE_REFERENCE_RUN,
        "label": "REFERENCE_RULE_OVERLAP",
        "notGoldAccuracy": True,
        "hardcoded": dict(CLAUDE_REFERENCE_EXACT),
        "loaded": loaded,
        "exact": loaded,
        "legalDirections": legal,
        "safetyDirections": safety,
        "matchesHardcoded": loaded == CLAUDE_REFERENCE_EXACT and legal == LEGAL_DIRECTIONS and safety == SAFETY_DIRECTIONS,
        "filePresent": found,
        "recalledClaude": False,
        "publishesMatch": False,
        "finalRecommendation": False,
    }


def dump_doc(path: Path, payload: dict) -> None:
    assert_output_allowed(path)
    document = dict(payload)
    document["publishesMatch"] = False
    document["finalRecommendation"] = False
    _dump(path, document)


def write_run_preface(destination: Path, prepared: list[dict], cohort_hash_before: str, config: dict) -> None:
    dump_doc(destination / "frozen-cohort-reconciliation.json", {
        "cohortId": COHORT_ID,
        "cohortHashBefore": cohort_hash_before,
        "e0Run": E0_RUN,
        "pairs": [
            {
                "pairId": item["pair"]["pairId"],
                "historicalContextDigest": item["historicalContextDigest"],
                "recomputedContextDigest": item["recomputedContextDigest"],
                "contextDigestMatch": item["contextDigestMatch"],
                "sendClass": item["decision"]["sendClass"],
                "sendable": item["decision"]["sendable"],
            }
            for item in prepared
        ],
    })
    dump_doc(destination / "send-authorization.json", {
        "pairs": [{"pairId": item["pair"]["pairId"], **item["decision"]} for item in prepared],
    })
    dump_doc(destination / "model-input-manifest.json", {
        "inputs": [
            {
                "pairId": item["pair"]["pairId"],
                "contextDigest": item["recomputedContextDigest"],
                "modelInputDigest": _digest(item["modelInput"]) if item["modelInput"] else None,
                "snapshotVersions": item["context"].get("snapshotVersions"),
                "evidenceContentDigest": _digest(item["evidenceMap"]) if item["evidenceMap"] else None,
                "promptVersion": PROMPT_VERSION,
                "schemaVersion": SCHEMA_VERSION,
                "modelConfigurationDigest": _digest({"promptVersion": PROMPT_VERSION, "schemaVersion": SCHEMA_VERSION}),
            }
            for item in prepared
        ],
    })
    dump_doc(destination / "prompt-manifest.json", {
        "promptVersion": PROMPT_VERSION,
        "schemaVersion": SCHEMA_VERSION,
        "aggregationVersion": AGGREGATION_VERSION,
        "system": SYSTEM_PROMPT,
        "samePromptForAllModelTypes": True,
    })
    dump_doc(destination / "schema.json", {
        "schemaVersion": SCHEMA_VERSION,
        "statuses": list(STATUSES),
        "dimensions": list(DIMENSIONS),
    })
    dump_doc(destination / "evidence-map.json", {
        "pairs": [{"pairId": item["pair"]["pairId"], "map": item["evidenceMap"]} for item in prepared],
    })
    dump_doc(destination / "request-plan.json", {
        "planned": config,
        "e1Order": [item["pair"]["pairId"] for item in prepared if item["decision"]["sendable"]],
        "e2Order": "same sendable pairs, A_TO_B then B_TO_A, after that model's E1 calls",
    })


def _rejection_counts(validated: list[dict]) -> dict:
    counts = {}
    for record in validated:
        directions = record.get("directions") or [record.get("direction")]
        for direction in directions:
            for item in (direction or {}).get("rejected") or []:
                for reason in item.get("rejectionReasons") or []:
                    counts[reason] = counts.get(reason, 0) + 1
    return counts


def _failure_rows(strategy_rows: dict) -> dict:
    failures = []
    not_run = []
    for strategy in ("E1", "E2"):
        for row in strategy_rows[strategy]:
            if row["predicted"] == "NOT_RUN":
                not_run.append(row)
            elif row["predicted"] != row["reference"]:
                failures.append(row)
    return {"failures": failures, "notRun": not_run}


def run_one_model(token: str, transport, planned: dict, prepared: list[dict], e0: list[dict], workers: int) -> dict:
    model_id = planned["requestedModelId"]
    budget = Budget()
    temperature = TEMPERATURE
    token_budgets = model_token_budgets(model_id)
    thinking_request = model_thinking_request(model_id)
    sendable = [item for item in prepared if item["decision"]["sendable"]]
    probe_input = {"task": "PROBE", "requestedDirection": None, "text": PROBE_TEXT}
    probes = [call_model(token, budget, "probe", model_id, probe_input, token_budgets["probe"], temperature, transport)]
    progress({"lane": "probe", "model": model_id, "http": probes[-1].get("httpStatus"), "transport": probes[-1].get("transport"), "content": probes[-1].get("contentStatus"), "thinkingRequest": thinking_request})
    if not budget.stopped and probe_temperature_after(probes[-1], temperature) is None and probes[-1].get("httpStatus") == 400:
        temperature = None
        probes.append(call_model(token, budget, "probe", model_id, probe_input, token_budgets["probe"], None, transport))
        progress({"lane": "probe-temperature", "model": model_id, "http": probes[-1].get("httpStatus"), "transport": probes[-1].get("transport")})
    probe = probes[-1]
    if budget.stopped:
        pass
    elif probe.get("transport") != "OK":
        budget.stopped = budget.stopped or "PROBE_NOT_USABLE"
    config = {
        "modelRequested": model_id,
        "codes": planned["codes"],
        "displayNames": planned["displayNames"],
        "provider": PROVIDER,
        "endpoint": ENDPOINT,
        "temperature": temperature,
        "temperatureRequested": TEMPERATURE,
        "temperatureGuaranteesDeterminism": False,
        "thinkingRequest": thinking_request,
        "thinkingCannotDisable": thinking_cannot_disable(model_id),
        "thinkingObservedOnProbe": probe.get("thinking"),
        "maxTokens": token_budgets,
        "maxTokensNote": (
            "GLM family cannot disable thinking per TokenHub docs; raised max_tokens so content can survive reasoning budget share"
            if thinking_cannot_disable(model_id)
            else "thinking disabled so Claude-comparable max_tokens can produce evaluable content; smoke showed service-default thinking often returned CONTENT_CONSUMED_BY_REASONING"
        ),
        "providerLimitNote": planned.get("contextNote"),
        "requestedDespiteProviderLimit": bool(planned.get("contextNote")),
        "e2Workers": workers,
        "identityStatus": IDENTITY_STATUS,
        "promptVersion": PROMPT_VERSION,
        "schemaVersion": SCHEMA_VERSION,
        "aggregationVersion": AGGREGATION_VERSION,
        "aliasCoincidence": planned["aliasCoincidence"],
        "matchedAliases": planned["matchedAliases"],
    }
    e1_raw = []
    e2_raw = []
    e1_validated = []
    e2_validated = []
    ledger = [_compact(item) for item in probes]
    if not budget.stopped:
        for item in sendable:
            if budget.stopped or not budget.can("E1"):
                break
            result = call_model(token, budget, "E1", model_id, item["modelInput"], token_budgets["E1"], temperature, transport)
            if result.get("transport") == "NOT_SENT":
                break
            result["pairId"] = item["pair"]["pairId"]
            e1_raw.append(result)
            e1_validated.append(_validate_pair(item, result))
            ledger.append(_compact(result))
            progress({"lane": "E1", "model": model_id, "pairId": item["pair"]["pairId"], "http": result.get("httpStatus"), "schema": result.get("schemaStatus"), "content": result.get("contentStatus")})
            if budget.stopped:
                break
        tasks = plan_e2_tasks(sendable) if not budget.stopped else []
        started = time.perf_counter()
        if workers == 1:
            for task in tasks:
                if budget.stopped or not budget.can("E2"):
                    break
                result = call_model(token, budget, "E2", model_id, task["modelInput"], token_budgets["E2"], temperature, transport)
                if result.get("transport") == "NOT_SENT":
                    break
                result["pairId"] = task["pairId"]
                result["direction"] = task["direction"]
                e2_raw.append(result)
                e2_validated.append(_validate_e2(task["item"], result, task["direction"]))
                ledger.append(_compact(result))
                progress({"lane": "E2", "model": model_id, "pairId": task["pairId"], "direction": task["direction"], "http": result.get("httpStatus"), "schema": result.get("schemaStatus"), "content": result.get("contentStatus")})
                if budget.stopped:
                    break
        else:
            lock = threading.Lock()
            ordered = [None] * len(tasks)

            def work(index, task):
                with lock:
                    if budget.stopped or not budget.can("E2"):
                        return index, _not_sent("E2", model_id, budget.stopped or "BUDGET")
                    budget.mark("E2")
                result = call_model(token, budget, "E2", model_id, task["modelInput"], token_budgets["E2"], temperature, transport, already_marked=True, budget_lock=lock)
                result["pairId"] = task["pairId"]
                result["direction"] = task["direction"]
                progress({"lane": "E2", "model": model_id, "pairId": task["pairId"], "direction": task["direction"], "http": result.get("httpStatus"), "schema": result.get("schemaStatus"), "content": result.get("contentStatus"), "workers": 2})
                return index, result

            with ThreadPoolExecutor(max_workers=2) as pool:
                futures = [pool.submit(work, index, task) for index, task in enumerate(tasks)]
                for future in futures:
                    index, result = future.result()
                    ordered[index] = result
            for task, result in zip(tasks, ordered):
                if not result or result.get("transport") == "NOT_SENT":
                    continue
                e2_raw.append(result)
                e2_validated.append(_validate_e2(task["item"], result, task["direction"]))
                ledger.append(_compact(result))
        wall_ms = (time.perf_counter() - started) * 1000
    else:
        wall_ms = None
    strategy_rows = build_strategy_rows(prepared, e0, e1_validated, e2_validated)
    counts = {name: count_block(rows) for name, rows in strategy_rows.items()}
    metrics = {
        "E0": strategy_metrics(strategy_rows["E0"], [], []),
        "E1": strategy_metrics(strategy_rows["E1"], e1_raw, e1_validated),
        "E2": strategy_metrics(strategy_rows["E2"], e2_raw, e2_validated),
    }
    incremental = _incremental(strategy_rows)
    tokens, cost = _token_cost(ledger)
    latency = _latency_summary(ledger, e2_raw, wall_ms, workers)
    sendable_ids = [item["pair"]["pairId"] for item in sendable]
    e1_ids = {item.get("pairId") for item in e1_raw}
    e2_keys = {(item.get("pairId"), item.get("direction")) for item in e2_raw}
    e1_complete = set(sendable_ids) <= e1_ids and not budget.stopped
    e2_complete = all((pair_id, direction) in e2_keys for pair_id in sendable_ids for direction in ("A_TO_B", "B_TO_A")) and not budget.stopped
    returned = sorted({item.get("modelReturned") for item in ledger if item.get("modelReturned")})
    quota_status = "INSUFFICIENT_BALANCE" if budget.stopped == "INSUFFICIENT_BALANCE" else "unavailable"
    thinking_any = any(item.get("thinking") == THINKING_OBSERVED for item in probes + e1_raw + e2_raw)
    return {
        "planned": planned,
        "requestedModelId": model_id,
        "codes": planned["codes"],
        "displayNames": planned["displayNames"],
        "executed": True,
        "available": True,
        "availabilityReason": "LISTED",
        "stopped": budget.stopped,
        "budget": _budget_view(budget),
        "config": config,
        "probes": probes,
        "probe": probe,
        "e1Raw": e1_raw,
        "e2Raw": e2_raw,
        "e1Validated": e1_validated,
        "e2Validated": e2_validated,
        "ledger": ledger,
        "strategyRows": strategy_rows,
        "counts": counts,
        "metrics": metrics,
        "incremental": incremental,
        "tokens": tokens,
        "cost": cost,
        "latency": latency,
        "returnedModelIds": returned,
        "quotaStatus": quota_status,
        "e1Complete": e1_complete,
        "e2Complete": e2_complete,
        "checkpointComplete": True,
        "thinkingRequest": thinking_request,
        "thinkingObservedAny": thinking_any,
        "rejectionCounts": _rejection_counts(e1_validated + e2_validated),
        "failures": _failure_rows(strategy_rows),
        "identityStatus": IDENTITY_STATUS,
        "publishesMatch": False,
        "finalRecommendation": False,
    }


def write_model_checkpoint(model_dir: Path, bundle: dict) -> None:
    assert_output_allowed(model_dir)
    model_dir.mkdir(parents=True, exist_ok=True)
    dump_doc(model_dir / "probe.json", {"attempts": [_compact(item) for item in bundle["probes"]], "selected": _compact(bundle["probe"])})
    dump_doc(model_dir / "frozen-config.json", bundle["config"])
    e1_saved = [_compact(item) for item in bundle["e1Raw"]]
    e2_saved = [_compact(item) for item in bundle["e2Raw"]]
    e1_dir = model_dir / "e1-raw"
    e2_dir = model_dir / "e2-raw"
    for index, item in enumerate(e1_saved):
        dump_doc(e1_dir / f"{index:02d}-{safe_model_id(str(item.get('pairId') or 'pair'))}.json", item)
    for index, item in enumerate(e2_saved):
        dump_doc(e2_dir / f"{index:02d}-{safe_model_id(str(item.get('pairId') or 'pair'))}-{item.get('direction')}.json", item)
    dump_doc(model_dir / "e1-raw-responses.json", {"responses": e1_saved})
    dump_doc(model_dir / "e2-raw-responses.json", {"responses": e2_saved})
    dump_doc(model_dir / "e1-parsed.json", {
        "responses": [{"pairId": item.get("pairId"), "schemaStatus": item.get("schemaStatus"), "parsed": item.get("parsed")} for item in bundle["e1Raw"]],
    })
    dump_doc(model_dir / "e2-parsed.json", {
        "responses": [{"pairId": item.get("pairId"), "direction": item.get("direction"), "schemaStatus": item.get("schemaStatus"), "parsed": item.get("parsed")} for item in bundle["e2Raw"]],
    })
    dump_doc(model_dir / "e1-validated-assessments.json", {"assessments": bundle["e1Validated"]})
    dump_doc(model_dir / "e2-validated-assessments.json", {"assessments": bundle["e2Validated"]})
    rejected = []
    for collection in (bundle["e1Validated"], bundle["e2Validated"]):
        for record in collection:
            directions = record.get("directions") or [record.get("direction")]
            for direction in directions:
                if direction and direction.get("rejected"):
                    rejected.append({"pairId": record.get("pairId"), "direction": direction.get("direction"), "rejected": direction["rejected"]})
    dump_doc(model_dir / "rejected-hypotheses.json", {"rejected": rejected})
    dump_doc(model_dir / "request-ledger.json", {"requests": bundle["ledger"], "budget": bundle["budget"]})
    dump_doc(model_dir / "evaluation.json", {"rows": bundle["strategyRows"], "counts": bundle["counts"], "metrics": bundle["metrics"]})
    matrices = {name: confusion(rows) for name, rows in bundle["strategyRows"].items()}
    legal = {name: confusion([row for row in rows if row["sendClass"] == "A_LEGAL_CANDIDATE"]) for name, rows in bundle["strategyRows"].items()}
    safety = {name: confusion([row for row in rows if row["sendClass"] == "B_SAFETY_COUNTEREXAMPLE"]) for name, rows in bundle["strategyRows"].items()}
    dump_doc(model_dir / "directional-confusion-matrices.json", {"all": matrices, "legalCandidate": legal, "safetyCounterexample": safety})
    audits = []
    for collection in (bundle["e1Validated"], bundle["e2Validated"]):
        for record in collection:
            directions = record.get("directions") or [record.get("direction")]
            for direction in directions:
                if direction:
                    audits.extend(direction.get("audits") or [])
    dump_doc(model_dir / "evidence-validation.json", {"audits": audits, "rejectionCounts": bundle["rejectionCounts"], "entailment": "EVIDENCE_ENTAILMENT_UNVERIFIED"})
    dump_doc(model_dir / "failure-cases.json", bundle["failures"])
    public_latency = {key: value for key, value in bundle["latency"].items() if key != "e2DirectionMs"}
    dump_doc(model_dir / "cost-latency.json", {"tokens": bundle["tokens"], "cost": bundle["cost"], "latency": public_latency, "officialPriceUsed": False})
    dump_doc(model_dir / "quota-usage.json", {
        "quotaStatus": bundle["quotaStatus"],
        "quotaUnitsRead": False,
        "chatCalls": bundle["budget"]["total"],
        "managementCallsExcluded": True,
        "cap": {"probe": BUDGET_PROBE, "probeWithTemperatureFallback": BUDGET_PROBE + 1, "E1": BUDGET_E1, "E2": BUDGET_E2, "total": BUDGET_TOTAL},
        "used": bundle["budget"],
    })
    dump_doc(model_dir / "manifest.json", {
        "requestedModelId": bundle["requestedModelId"],
        "codes": bundle["codes"],
        "displayNames": bundle["displayNames"],
        "returnedModelIds": bundle["returnedModelIds"],
        "safeModelId": safe_model_id(bundle["requestedModelId"]),
        "executed": True,
        "available": True,
        "stopped": bundle["stopped"],
        "budget": bundle["budget"],
        "e1Complete": bundle["e1Complete"],
        "e2Complete": bundle["e2Complete"],
        "checkpointComplete": True,
        "exact": bundle["incremental"]["exact"],
        "tokens": bundle["tokens"],
        "cost": bundle["cost"],
        "latency": public_latency,
        "quotaStatus": bundle["quotaStatus"],
        "thinkingRequest": bundle.get("thinkingRequest") or model_thinking_request(bundle["requestedModelId"]),
        "thinkingObservedAny": bundle["thinkingObservedAny"],
        "identityStatus": IDENTITY_STATUS,
        "provider": PROVIDER,
        "aliasCoincidence": bundle["planned"]["aliasCoincidence"],
        "winnerDeclared": False,
    })


def bundle_from_checkpoint(model_dir: Path, planned: dict) -> dict:
    manifest = _load(model_dir / "manifest.json")
    evaluation = _load(model_dir / "evaluation.json")
    strategy_rows = evaluation["rows"]
    incremental = _incremental(strategy_rows)
    cost_path = model_dir / "cost-latency.json"
    cost_doc = _load(cost_path) if cost_path.is_file() else {}
    quota_path = model_dir / "quota-usage.json"
    quota_doc = _load(quota_path) if quota_path.is_file() else {}
    failure_path = model_dir / "failure-cases.json"
    failures = _load(failure_path) if failure_path.is_file() else _failure_rows(strategy_rows)
    return {
        "planned": planned,
        "requestedModelId": manifest.get("requestedModelId") or planned["requestedModelId"],
        "codes": manifest.get("codes") or planned["codes"],
        "displayNames": manifest.get("displayNames") or planned["displayNames"],
        "executed": True,
        "available": True,
        "availabilityReason": "CHECKPOINT",
        "stopped": manifest.get("stopped"),
        "budget": manifest.get("budget") or {},
        "strategyRows": strategy_rows,
        "counts": evaluation.get("counts") or {name: count_block(rows) for name, rows in strategy_rows.items()},
        "metrics": evaluation.get("metrics") or {},
        "incremental": incremental,
        "tokens": manifest.get("tokens") or cost_doc.get("tokens") or {},
        "cost": manifest.get("cost", cost_doc.get("cost", "unavailable")),
        "latency": manifest.get("latency") or cost_doc.get("latency") or {},
        "returnedModelIds": manifest.get("returnedModelIds") or [],
        "quotaStatus": quota_doc.get("quotaStatus") or manifest.get("quotaStatus") or "unavailable",
        "e1Complete": manifest.get("e1Complete"),
        "e2Complete": manifest.get("e2Complete"),
        "checkpointComplete": True,
        "resumed": True,
        "thinkingRequest": manifest.get("thinkingRequest") or model_thinking_request(manifest.get("requestedModelId") or planned["requestedModelId"]),
        "thinkingObservedAny": manifest.get("thinkingObservedAny"),
        "rejectionCounts": {},
        "failures": failures,
        "identityStatus": IDENTITY_STATUS,
        "publishesMatch": False,
        "finalRecommendation": False,
    }


def unavailable_bundle(entry: dict) -> dict:
    model_id = entry["requestedModelId"]
    return {
        "planned": {"codes": [entry["code"]], "displayNames": [entry["displayName"]], "aliasCoincidence": False, "comparisonGroups": entry["comparisonGroups"]},
        "requestedModelId": model_id,
        "codes": [entry["code"]],
        "displayNames": [entry["displayName"]],
        "executed": False,
        "available": False,
        "availabilityReason": entry["availabilityReason"],
        "stopped": None,
        "budget": {"probe": 0, "E1": 0, "E2": 0, "total": 0, "cap": BUDGET_TOTAL, "stopped": None},
        "strategyRows": None,
        "counts": None,
        "metrics": None,
        "incremental": None,
        "tokens": {"input": None, "output": None, "reasoning": None},
        "cost": "unavailable",
        "latency": {"parallelMeasured": False, "e2Workers": 0},
        "returnedModelIds": [],
        "quotaStatus": "unavailable",
        "e1Complete": False,
        "e2Complete": False,
        "checkpointComplete": False,
        "thinkingRequest": model_thinking_request(model_id) if model_id else THINKING_REQUEST_DISABLED,
        "rejectionCounts": {},
        "failures": {"failures": [], "notRun": []},
        "identityStatus": IDENTITY_STATUS,
        "exact": None,
        "publishesMatch": False,
        "finalRecommendation": False,
    }


def registry_row(entry: dict, bundle: dict | None) -> dict:
    returned = None
    if bundle and bundle.get("returnedModelIds"):
        returned = bundle["returnedModelIds"][0] if len(bundle["returnedModelIds"]) == 1 else bundle["returnedModelIds"]
    version = returned if isinstance(returned, str) else entry["requestedModelId"]
    return {
        "displayName": entry["displayName"],
        "code": entry["code"],
        "requestedModelId": entry["requestedModelId"],
        "preferredModelId": entry["preferredModelId"],
        "returnedModelId": returned,
        "provider": PROVIDER,
        "modelVersion": version,
        "modelVersionStatus": "UNVERIFIED",
        "modelFamily": entry["modelFamily"],
        "modelType": entry["modelType"],
        "comparisonGroups": entry["comparisonGroups"],
        "available": entry["available"],
        "availabilityReason": entry["availabilityReason"],
        "aliasCoincidence": entry["aliasCoincidence"],
        "matchedAlias": entry["matchedAlias"],
        "sharedWith": entry["sharedWith"],
        "contextNote": entry.get("contextNote"),
        "quotaStatus": (bundle or {}).get("quotaStatus") or "unavailable",
        "identityStatus": IDENTITY_STATUS,
        "executed": bool(bundle and bundle.get("executed")),
        "stopped": None if bundle is None else bundle.get("stopped"),
    }


def _exact_view(bundle: dict) -> dict:
    if not bundle.get("executed") or not bundle.get("incremental"):
        return {"E0": None, "E1": None, "E2": None, "denominator": CLAUDE_REFERENCE_EXACT["denominator"], "status": "NOT_RUN"}
    exact = dict(bundle["incremental"]["exact"])
    exact["status"] = "SCORED"
    return exact


def bundle_for_code(bundles: list[dict], code: str) -> dict | None:
    for bundle in bundles:
        if code in (bundle.get("codes") or []):
            return bundle
    return None


def unrun_bundles(bundles: list[dict], entries: list[dict], stop: str | None) -> list[dict]:
    covered = {code for bundle in bundles for code in (bundle.get("codes") or [])}
    grouped = {}
    for entry in entries:
        if entry["code"] in covered:
            continue
        if entry["available"] and not stop:
            continue
        grouped.setdefault(entry["requestedModelId"], []).append(entry)
    extra = []
    for group in grouped.values():
        bundle = unavailable_bundle(group[0])
        bundle["codes"] = [item["code"] for item in group]
        bundle["displayNames"] = [item["displayName"] for item in group]
        bundle["planned"]["codes"] = bundle["codes"]
        bundle["planned"]["displayNames"] = bundle["displayNames"]
        bundle["planned"]["aliasCoincidence"] = len(group) > 1
        if stop and group[0]["available"]:
            bundle["available"] = True
            bundle["availabilityReason"] = stop
            bundle["stopped"] = stop
        extra.append(bundle)
    return extra


def family_comparison(bundles: list[dict], claude_reference: dict, entries: list[dict] | None = None) -> dict:
    by_code = {}
    for bundle in bundles:
        for code in bundle.get("codes") or []:
            by_code[code] = bundle
    selected = None if entries is None else {entry["code"] for entry in entries}
    groups = {}
    for code, title in GROUP_TITLES.items():
        if code == "G10":
            continue
        members = []
        for item in MODEL_CATALOG:
            if code not in item["comparisonGroups"]:
                continue
            if selected is not None and item["code"] not in selected:
                members.append({
                    "code": item["code"],
                    "displayName": item["displayName"],
                    "requestedModelId": item["preferredModelId"],
                    "exact": {"status": "FILTERED_OUT"},
                    "executed": False,
                })
                continue
            bundle = by_code.get(item["code"])
            members.append({
                "code": item["code"],
                "displayName": item["displayName"],
                "requestedModelId": None if bundle is None else bundle.get("requestedModelId"),
                "exact": None if bundle is None else _exact_view(bundle),
                "executed": bool(bundle and bundle.get("executed")),
            })
        groups[code] = {"title": title, "members": members, "winnerDeclared": False}
    groups["G6"]["pairs"] = []
    for pair in G6_PAIRS:
        groups["G6"]["pairs"].append({
            "label": pair["label"],
            "pro": [{"code": code, "exact": None if by_code.get(code) is None else _exact_view(by_code[code])} for code in pair["pro"]],
            "flash": [{"code": code, "exact": None if by_code.get(code) is None else _exact_view(by_code[code])} for code in pair["flash"]],
            "winnerDeclared": False,
        })
    groups["G10"] = {
        "title": GROUP_TITLES["G10"],
        "claudeReference": claude_reference,
        "models": [
            {
                "requestedModelId": bundle.get("requestedModelId"),
                "codes": bundle.get("codes"),
                "exact": _exact_view(bundle),
                "executed": bundle.get("executed"),
            }
            for bundle in bundles
        ],
        "winnerDeclared": False,
        "notGoldAccuracy": True,
    }
    return {"groups": groups, "descriptiveOnly": True, "winnerDeclared": False}


def architecture_comparison(bundles: list[dict]) -> dict:
    models = []
    for bundle in bundles:
        if not bundle.get("executed") or not bundle.get("incremental"):
            models.append({
                "requestedModelId": bundle.get("requestedModelId"),
                "codes": bundle.get("codes"),
                "status": "NOT_RUN",
                "winnerDeclared": False,
            })
            continue
        incremental = bundle["incremental"]
        models.append({
            "requestedModelId": bundle["requestedModelId"],
            "codes": bundle["codes"],
            "status": "SCORED",
            "exact": incremental["exact"],
            "e2GainsOverE1": incremental["e2GainsOverE1"],
            "e2RegressionsFromE1": incremental["e2RegressionsFromE1"],
            "e2GainsOverE0": incremental["e2GainsOverE0"],
            "e2RegressionsFromE0": incremental["e2RegressionsFromE0"],
            "e1Gains": incremental["e1Gains"],
            "e1Regressions": incremental["e1Regressions"],
            "e1NotCompared": incremental["e1NotCompared"],
            "e2NotCompared": incremental["e2NotCompared"],
            "winnerDeclared": False,
        })
    return {"models": models, "descriptiveOnly": True, "sharedUsers": True, "winnerDeclared": False}


def load_review_material(model_dir: Path) -> dict:
    def read(name, fallback):
        path = model_dir / name
        return _load(path) if path.is_file() else fallback
    return {
        "e1Raw": read("e1-raw-responses.json", {}).get("responses") or [],
        "e2Raw": read("e2-raw-responses.json", {}).get("responses") or [],
        "e1Validated": read("e1-validated-assessments.json", {}).get("assessments") or [],
        "e2Validated": read("e2-validated-assessments.json", {}).get("assessments") or [],
        "evaluation": read("evaluation.json", {}),
    }


def render_model_review(path: Path, prepared: list[dict], bundle: dict, material: dict) -> None:
    assert_output_allowed(path)
    rows = (material.get("evaluation") or {}).get("rows") or bundle.get("strategyRows") or {}
    by_pair = {}
    for strategy, items in rows.items():
        for row in items:
            by_pair.setdefault(row["pairId"], {}).setdefault(strategy, []).append({
                "direction": row["direction"],
                "reference": row["reference"],
                "predicted": row["predicted"],
                "sendClass": row["sendClass"],
            })
    e1_raw = {item.get("pairId"): item for item in material.get("e1Raw") or []}
    e1_valid = {item.get("pairId"): item for item in material.get("e1Validated") or []}
    prepared_by_id = {item["pair"]["pairId"]: item for item in prepared}
    lines = [
        f"# B04-E1/E2 国内审查 {bundle.get('requestedModelId')}",
        "",
        f"模型请求 `{bundle.get('requestedModelId')}`。代码 {bundle.get('codes')}。",
        "翻译、角色和代码模型使用同一关系提示，没有改任务。失败保持原状态，不补成 UNKNOWN。",
        "参考是 REFERENCE_RULE_OVERLAP，不是人工金标。`publishesMatch=false`。`finalRecommendation=false`。",
        "",
        "## 全部样本（缩写）",
        "",
    ]
    for pair_id, strategies in by_pair.items():
        if pair_id in FOCUS_PAIRS:
            continue
        lines.extend(["```", json.dumps({"pairId": pair_id, **strategies}, ensure_ascii=False), "```", ""])
    lines.extend(["## 重点样本", ""])
    for pair_id in FOCUS_PAIRS:
        item = prepared_by_id.get(pair_id)
        lines.extend([f"### {pair_id}", ""])
        if item and item.get("modelInput"):
            lines.extend(["模型可见知识：", "", "```", json.dumps(item["modelInput"], ensure_ascii=False, indent=2), "```", ""])
        lines.extend(["对照：", "", "```", json.dumps(by_pair.get(pair_id, {}), ensure_ascii=False, indent=2), "```", ""])
        raw = e1_raw.get(pair_id)
        if raw:
            lines.extend(["E1 内容：", "", "```", raw.get("rawText") or "", "```", ""])
            if raw.get("reasoningContent"):
                lines.extend(["E1 推理通道（不参与评分）：", "", "```", raw.get("reasoningContent") or "", "```", ""])
        validated = e1_valid.get(pair_id)
        if validated:
            lines.extend(["E1 验证：", "", "```", json.dumps(validated, ensure_ascii=False, indent=2), "```", ""])
        for row in material.get("e2Raw") or []:
            if row.get("pairId") == pair_id:
                lines.extend([f"E2 {row.get('direction')} 内容：", "", "```", row.get("rawText") or "", "```", ""])
        e2_valid = [row for row in material.get("e2Validated") or [] if row.get("pairId") == pair_id]
        if e2_valid:
            lines.extend(["E2 验证：", "", "```", json.dumps(e2_valid, ensure_ascii=False, indent=2), "```", ""])
        lines.append("")
    lines.extend(["`publishesMatch=false`。`finalRecommendation=false`。", ""])
    path.write_text("\n".join(lines), encoding="utf-8")


def _md_exact(exact) -> str:
    if not exact or exact.get("status") == "NOT_RUN" or exact.get("E1") is None:
        return "NOT_RUN"
    return f"E0 {exact.get('E0')} / E1 {exact.get('E1')} / E2 {exact.get('E2')} / {exact.get('denominator')}"


def write_reports(reports: Path, summary: dict) -> None:
    claude = summary["claudeReference"]
    exact = claude["exact"]
    lines = [
        "# B04-E1/E2 国内多模型对照",
        "",
        f"runId：`{summary['runId']}`。提供方 `{PROVIDER}`。身份 {IDENTITY_STATUS}。",
        "同一套 E1/E2 提示、投影和严格四状态评分。翻译、角色、代码模型不改任务。",
        "思考模式保持服务默认，没有强制关闭。评分只看 content。reasoning_content 和 reasoning_tokens 单独记录。",
        f"管理调用（GET /v1/models）{summary['managementCalls']}，不计入聊天预算。聊天调用合计 {summary['chatCalls']}。",
        f"Claude 冻结参照 `{claude['runId']}` 只读 evaluation.json，没有重调 Claude。",
        f"参照严格完全一致 E0 {exact['E0']}、E1 {exact['E1']}、E2 {exact['E2']}，分母 {exact['denominator']}。这是 REFERENCE_RULE_OVERLAP，不是人工金标，也不是胜者。",
        "",
    ]
    for bundle in summary["bundles"]:
        view = _exact_view(bundle)
        lines.append(
            f"- {bundle.get('codes')} `{bundle.get('requestedModelId')}` { _md_exact(view) }；停止 {bundle.get('stopped') or '没有提前停止'}；费用 {bundle.get('cost')}；额度 {bundle.get('quotaStatus')}。"
        )
    lines.extend([
        "",
        "E3/E4 没有调用。没有宣布胜者。`publishesMatch=false`。`finalRecommendation=false`。",
        "",
    ])
    (reports / "B04-E1-E2-DOMESTIC-REPORT.md").write_text("\n".join(lines), encoding="utf-8")
    matrix = [
        "# B04-E1/E2 国内模型矩阵",
        "",
        "| code | display | requested | returned | available | exact | stopped |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in summary["registry"]:
        bundle = next((item for item in summary["bundles"] if row["code"] in (item.get("codes") or [])), None)
        returned = row.get("returnedModelId") or ""
        matrix.append(
            f"| {row['code']} | {row['displayName']} | {row['requestedModelId']} | {returned} | {row['available']} | {_md_exact(_exact_view(bundle) if bundle else {'status': 'NOT_RUN'})} | {row.get('stopped') or ''} |"
        )
    matrix.extend(["", "别名映射：", "", "```", json.dumps(summary["reconciliation"].get("aliasMappings") or [], ensure_ascii=False, indent=2), "```", "", "`publishesMatch=false`。", ""])
    (reports / "B04-E1-E2-DOMESTIC-MODEL-MATRIX.md").write_text("\n".join(matrix), encoding="utf-8")
    architecture = ["# B04-E1/E2 国内架构对照", "", "每个模型自己的 E2 对 E1。共享用户，描述性差额，不宣布胜者。NOT_RUN 保持未运行。", ""]
    for item in summary["architecture"]["models"]:
        architecture.extend(["```", json.dumps(item, ensure_ascii=False, indent=2), "```", ""])
    architecture.extend(["`publishesMatch=false`。", ""])
    (reports / "B04-E1-E2-DOMESTIC-ARCHITECTURE-COMPARISON.md").write_text("\n".join(architecture), encoding="utf-8")
    family = ["# B04-E1/E2 国内家族对照", "", "G10 使用冻结 Claude 参照，没有新的 Claude 调用。", ""]
    family.extend(["```", json.dumps(summary["families"], ensure_ascii=False, indent=2), "```", "", "`publishesMatch=false`。", ""])
    (reports / "B04-E1-E2-DOMESTIC-FAMILY-COMPARISON.md").write_text("\n".join(family), encoding="utf-8")
    audit = ["# B04-E1/E2 国内证据审计", "", "语义蕴含没有外部裁判，标记 EVIDENCE_ENTAILMENT_UNVERIFIED。被拒绝的假设不改写成另一个状态。", ""]
    for bundle in summary["bundles"]:
        if bundle.get("executed"):
            audit.extend([f"## {bundle.get('requestedModelId')}", "", "```", json.dumps(bundle.get("rejectionCounts") or {}, ensure_ascii=False, indent=2), "```", ""])
    audit.extend(["`publishesMatch=false`。", ""])
    (reports / "B04-E1-E2-DOMESTIC-EVIDENCE-AUDIT.md").write_text("\n".join(audit), encoding="utf-8")
    cost_lines = [
        "# B04-E1/E2 国内成本与延迟",
        "",
        f"管理调用 {summary['managementCalls']}。聊天调用 {summary['chatCalls']}。每模型上限探针 {BUDGET_PROBE}（温度回退可到 {BUDGET_PROBE + 1}）、E1 {BUDGET_E1}、E2 {BUDGET_E2}、合计 {BUDGET_TOTAL}。",
        "没有账单字段时费用记 unavailable。没有读到账户额度时 quotaStatus 记 unavailable。没有用官方标价换算。",
        "延迟来自实际请求耗时。parallelMeasured 只在 E2 工作线程大于 1 且确实发出至少两次调用时为 true。串行累计是各次耗时之和，不是虚构的并行收益。",
        "",
    ]
    for bundle in summary["bundles"]:
        cost_lines.extend([
            f"## {bundle.get('requestedModelId')}",
            "",
            f"执行 {bundle.get('executed')}。费用 {bundle.get('cost')}。额度 {bundle.get('quotaStatus')}。",
            "```",
            json.dumps({"budget": bundle.get("budget"), "tokens": bundle.get("tokens"), "latency": bundle.get("latency")}, ensure_ascii=False, indent=2),
            "```",
            "",
        ])
    cost_lines.extend(["`publishesMatch=false`。", ""])
    (reports / "B04-E1-E2-DOMESTIC-COST-LATENCY.md").write_text("\n".join(cost_lines), encoding="utf-8")
    failure_lines = ["# B04-E1/E2 国内失败案例", "", "NOT_RUN 保持未运行，不改记为 UNKNOWN，也不算模型回归。空 content 在推理 token 占满 max_tokens 时记 CONTENT_CONSUMED_BY_REASONING。", ""]
    for bundle in summary["bundles"]:
        failure_doc = bundle.get("failures") or {}
        failure_lines.append(f"## {bundle.get('requestedModelId')}")
        failure_lines.append("")
        failure_lines.append(f"未运行 {(len(failure_doc.get('notRun') or []))}。已返回但不一致 {len(failure_doc.get('failures') or [])}。")
        failure_lines.append("")
        for row in failure_doc.get("failures") or []:
            failure_lines.extend(["```", json.dumps({key: row.get(key) for key in ("strategy", "pairId", "direction", "reference", "predicted", "sendClass")}, ensure_ascii=False), "```", ""])
    failure_lines.extend(["`publishesMatch=false`。", ""])
    (reports / "B04-E1-E2-DOMESTIC-FAILURE-CASES.md").write_text("\n".join(failure_lines), encoding="utf-8")
    index = ["# B04-E1/E2 国内审查索引", "", f"运行 `{summary['runId']}`。重点样本全文在各模型审查册。", ""]
    for name in summary["reviewFiles"]:
        index.append(f"- `{name}`")
    index.extend(["", "`publishesMatch=false`。", ""])
    (reports / "B04-E1-E2-DOMESTIC-REVIEW-INDEX.md").write_text("\n".join(index), encoding="utf-8")


def append_roadmap_paragraph(text: str, run_id: str, paragraph: str) -> str:
    if run_id in text:
        return text
    if not text.endswith("\n"):
        text += "\n"
    return text + paragraph.rstrip() + "\n"


def roadmap_paragraph(summary: dict) -> str:
    claude = summary["claudeReference"]["exact"]
    parts = []
    for bundle in summary["bundles"]:
        if not bundle.get("executed"):
            parts.append(f"{bundle.get('requestedModelId')} 未调用")
            continue
        exact = _exact_view(bundle)
        parts.append(f"{bundle.get('requestedModelId')} E1 {exact.get('E1')} E2 {exact.get('E2')}")
    joined = "；".join(parts) if parts else "没有模型进入聊天调用"
    return (
        f"国内多模型 E1/E2 已按本轮批准准备执行记录，runId `{summary['runId']}`。提供方 {PROVIDER}，"
        f"身份 {IDENTITY_STATUS}。管理调用 {summary['managementCalls']}，聊天调用 {summary['chatCalls']}。"
        f"结果：{joined}。分母 {CLAUDE_REFERENCE_EXACT['denominator']}。对照是 REFERENCE_RULE_OVERLAP，不是人工金标。"
        f"Claude 冻结参照 `{CLAUDE_REFERENCE_RUN}` 的 E0 {claude['E0']}、E1 {claude['E1']}、E2 {claude['E2']} 只读，没有重调 Claude。"
        "没有宣布胜者。E3/E4 未调用。正式 Holdout、B05 和 B06 未执行。生产放行仍是 NO-GO。"
        "`publishesMatch=false`。`finalRecommendation=false`。"
    )


def update_roadmap(summary: dict) -> None:
    path = ROOT / "research/product-first/V5-RELATIONSHIP-INTELLIGENCE-ROADMAP.md"
    text = path.read_text(encoding="utf-8")
    path.write_text(append_roadmap_paragraph(text, summary["runId"], roadmap_paragraph(summary)), encoding="utf-8")


def scrub_domestic_outputs(run_dir: Path, secret: str = "") -> None:
    def apply(path: Path) -> None:
        if not path.is_file() or path.suffix not in {".json", ".md", ".txt"}:
            return
        text = path.read_text(encoding="utf-8", errors="ignore")
        cleaned = scrub_known_secret(text, secret)
        if cleaned != text:
            path.write_text(cleaned, encoding="utf-8")
    scrub_tree(run_dir)
    if secret:
        for path in [run_dir] if run_dir.is_file() else list(run_dir.rglob("*")):
            apply(path)
    reports = R08B / "reports"
    for path in reports.glob(REPORT_PREFIX + "*"):
        scrub_tree(path)
        apply(path)
    roadmap = ROOT / "research/product-first/V5-RELATIONSHIP-INTELLIGENCE-ROADMAP.md"
    if roadmap.is_file():
        apply(roadmap)


def execute(*, transport=None, models_fetcher=None, token: str | None = None, run_id: str | None = None, model_filter: str | None = None) -> dict:
    transport = transport or post_chat
    models_fetcher = models_fetcher or list_models
    selected_run = resolve_run_id(run_id)
    destination = run_directory(selected_run)
    reports = assert_output_allowed(R08B / "reports")
    cohort_hash_before = file_sha256(COHORT_PATH)
    prepared = prepare_cohort()
    supplied = token
    token = load_token() if supplied is None else supplied
    if not token:
        raise RuntimeError("KEY_MISSING")
    secret = token
    try:
        destination.mkdir(parents=True, exist_ok=True)
        workers = normalize_e2_workers()
        filter_raw = model_filter if model_filter is not None else os.environ.get(FILTER_ENV)
        catalog = filter_catalog(MODEL_CATALOG, filter_raw)
        sendable = [item for item in prepared if item["decision"]["sendable"]]
        plan_config = {
            "provider": PROVIDER,
            "endpoint": ENDPOINT,
            "modelsUrl": MODELS_URL,
            "perModelCap": {"probe": BUDGET_PROBE, "probeWithTemperatureFallback": BUDGET_PROBE + 1, "E1": BUDGET_E1, "E2": BUDGET_E2, "total": BUDGET_TOTAL},
            "e2Workers": workers,
            "modelFilter": None if not (filter_raw or "").strip() else [part.strip() for part in filter_raw.split(",") if part.strip()],
            "sendablePairs": len(sendable),
            "thinkingPolicy": {
                "disableableModels": THINKING_REQUEST_DISABLED,
                "cannotDisableModels": THINKING_REQUEST_DEFAULT,
                "glmRaisedMaxTokens": {"E1": GLM_E1_MAX_TOKENS, "E2": GLM_E2_MAX_TOKENS},
                "reason": "service-default thinking under Claude-comparable max_tokens produced CONTENT_CONSUMED_BY_REASONING in smoke",
            },
            "publishesMatch": False,
            "finalRecommendation": False,
        }
        write_run_preface(destination, prepared, cohort_hash_before, plan_config)
        listed = models_fetcher(token)
        management_calls = 1
        progress({"lane": "models", "http": listed.get("httpStatus"), "transport": listed.get("transport"), "listed": len(listed.get("modelIds") or []), "stop": listed.get("stop"), "managementCalls": management_calls})
        reconciliation = reconcile_models(listed.get("modelIds") or [], catalog)
        reconciliation["managementCalls"] = management_calls
        reconciliation["httpStatus"] = listed.get("httpStatus")
        reconciliation["transport"] = listed.get("transport")
        reconciliation["stop"] = listed.get("stop")
        reconciliation["modelFilter"] = plan_config["modelFilter"]
        dump_doc(destination / "model-id-reconciliation.json", {key: value for key, value in reconciliation.items() if key != "executionPlan"})
        if listed.get("stop"):
            bundles = []
        else:
            bundles = []
            cohort_ids = {item["pair"]["pairId"] for item in prepared}
            e0 = e0_rows(cohort_ids)
            for index, planned in enumerate(reconciliation["executionPlan"], start=1):
                model_dir = destination / "models" / safe_model_id(planned["requestedModelId"])
                manifest_path = model_dir / "manifest.json"
                progress({"lane": "model", "model": planned["requestedModelId"], "codes": planned["codes"], "index": index, "count": len(reconciliation["executionPlan"])})
                if manifest_path.is_file() and should_skip_model(_load(manifest_path), planned["requestedModelId"]):
                    progress({"lane": "skip", "model": planned["requestedModelId"], "reason": "CHECKPOINT"})
                    bundles.append(bundle_from_checkpoint(model_dir, planned))
                    continue
                bundle = run_one_model(token, transport, planned, prepared, e0, workers)
                write_model_checkpoint(model_dir, bundle)
                bundles.append(bundle)
                progress({"lane": "checkpoint", "model": planned["requestedModelId"], "stopped": bundle["stopped"], "calls": bundle["budget"]["total"], "e1Complete": bundle["e1Complete"], "e2Complete": bundle["e2Complete"]})
        bundles.extend(unrun_bundles(bundles, reconciliation["entries"], listed.get("stop")))
        claude_reference = load_claude_reference()
        registry = [registry_row(entry, bundle_for_code(bundles, entry["code"])) for entry in reconciliation["entries"]]
        families = family_comparison(bundles, claude_reference, reconciliation["entries"])
        architecture = architecture_comparison(bundles)
        chat_calls = sum(int((item.get("budget") or {}).get("total") or 0) for item in bundles if item.get("executed"))
        cohort_hash_after = file_sha256(COHORT_PATH)
        review_files = []
        for bundle in bundles:
            if not bundle.get("executed"):
                continue
            safe_name = safe_model_id(bundle["requestedModelId"])
            review_name = f"B04-E1-E2-DOMESTIC-REVIEW-{safe_name}.md"
            material = load_review_material(destination / "models" / safe_name)
            render_model_review(reports / review_name, prepared, bundle, material)
            review_files.append(review_name)
        summary = {
            "runId": selected_run,
            "managementCalls": management_calls,
            "chatCalls": chat_calls,
            "bundles": bundles,
            "registry": registry,
            "reconciliation": reconciliation,
            "families": families,
            "architecture": architecture,
            "claudeReference": claude_reference,
            "reviewFiles": review_files,
            "workers": workers,
            "cohortHashBefore": cohort_hash_before,
            "cohortHashAfter": cohort_hash_after,
            "cohortHashUnchanged": cohort_hash_before == cohort_hash_after,
            "winnerDeclared": False,
            "publishesMatch": False,
            "finalRecommendation": False,
        }
        write_run_aggregate(destination, summary)
        write_reports(reports, summary)
        update_roadmap(summary)
        compact = {
            "runId": selected_run,
            "managementCalls": management_calls,
            "chatCalls": chat_calls,
            "models": [
                {
                    "requestedModelId": bundle.get("requestedModelId"),
                    "executed": bundle.get("executed"),
                    "stopped": bundle.get("stopped"),
                    "exact": _exact_view(bundle),
                    "calls": (bundle.get("budget") or {}).get("total"),
                }
                for bundle in bundles
            ],
            "cohortHashUnchanged": summary["cohortHashUnchanged"],
            "claudeRecalled": False,
            "winnerDeclared": False,
            "publishesMatch": False,
            "finalRecommendation": False,
        }
        progress({"lane": "done", "runId": selected_run, "chatCalls": chat_calls, "managementCalls": management_calls})
        return compact
    finally:
        os.environ.pop(KEY_ENV, None)
        os.environ.pop(KEY_FILE_ENV, None)
        if destination.exists():
            scrub_domestic_outputs(destination, secret)


def write_run_aggregate(destination: Path, summary: dict) -> None:
    executed = [bundle for bundle in summary["bundles"] if bundle.get("executed")]
    dump_doc(destination / "evaluation.json", {
        "models": {
            bundle["requestedModelId"]: {
                "codes": bundle.get("codes"),
                "counts": bundle.get("counts"),
                "metrics": bundle.get("metrics"),
                "rows": bundle.get("strategyRows"),
                "stopped": bundle.get("stopped"),
            }
            for bundle in executed
        },
        "claudeReference": summary["claudeReference"],
        "referenceLabel": "REFERENCE_RULE_OVERLAP",
    })
    dump_doc(destination / "architecture-comparison.json", summary["architecture"])
    dump_doc(destination / "family-comparison.json", summary["families"])
    dump_doc(destination / "incremental-analysis.json", {
        "models": {
            bundle["requestedModelId"]: bundle.get("incremental")
            for bundle in executed
        },
    })
    dump_doc(destination / "evidence-validation.json", {
        "models": {bundle["requestedModelId"]: bundle.get("rejectionCounts") for bundle in executed},
        "entailment": "EVIDENCE_ENTAILMENT_UNVERIFIED",
    })
    dump_doc(destination / "failure-cases.json", {
        "models": {bundle["requestedModelId"]: bundle.get("failures") for bundle in executed},
    })
    dump_doc(destination / "cost-latency.json", {
        "managementCalls": summary["managementCalls"],
        "chatCalls": summary["chatCalls"],
        "models": {
            bundle["requestedModelId"]: {"tokens": bundle.get("tokens"), "cost": bundle.get("cost"), "latency": bundle.get("latency"), "budget": bundle.get("budget")}
            for bundle in executed
        },
        "officialPriceUsed": False,
    })
    dump_doc(destination / "quota-usage.json", {
        "quotaReadable": False,
        "models": {bundle["requestedModelId"]: bundle.get("quotaStatus") for bundle in summary["bundles"]},
    })
    dump_doc(destination / "review-queue.json", {
        "focusPairs": list(FOCUS_PAIRS),
        "reviews": summary["reviewFiles"],
    })
    dump_doc(destination / "request-ledger.json", {
        "index": [
            {
                "requestedModelId": bundle.get("requestedModelId"),
                "executed": bundle.get("executed"),
                "budget": bundle.get("budget"),
                "stopped": bundle.get("stopped"),
                "ledger": f"models/{safe_model_id(bundle['requestedModelId'])}/request-ledger.json" if bundle.get("executed") else None,
            }
            for bundle in summary["bundles"]
        ],
    })
    matrices = {}
    for bundle in executed:
        rows = bundle.get("strategyRows") or {}
        matrices[bundle["requestedModelId"]] = {name: confusion(items) for name, items in rows.items()}
    dump_doc(destination / "directional-confusion-matrices.json", {"models": matrices})
    dump_doc(destination / "model-registry.json", {"models": summary["registry"], "provider": PROVIDER, "identityStatus": IDENTITY_STATUS})
    public_reconciliation = {key: value for key, value in summary["reconciliation"].items() if key != "executionPlan"}
    public_reconciliation["executionPlan"] = [
        {key: value for key, value in item.items() if key != "entries"}
        for item in summary["reconciliation"].get("executionPlan") or []
    ]
    dump_doc(destination / "model-id-reconciliation.json", public_reconciliation)
    dump_doc(destination / "manifest.json", {
        "runId": summary["runId"],
        "provider": PROVIDER,
        "managementCalls": summary["managementCalls"],
        "chatCalls": summary["chatCalls"],
        "e2Workers": summary["workers"],
        "parallelMeasured": any((bundle.get("latency") or {}).get("parallelMeasured") for bundle in executed),
        "cohortHashBefore": summary["cohortHashBefore"],
        "cohortHashAfter": summary["cohortHashAfter"],
        "cohortHashUnchanged": summary["cohortHashUnchanged"],
        "claudeReferenceRun": CLAUDE_REFERENCE_RUN,
        "claudeRecalled": False,
        "winnerDeclared": False,
        "e3e4Calls": 0,
        "models": [item["requestedModelId"] for item in summary["registry"]],
    })


def main() -> None:
    summary = execute()
    progress({
        "runId": summary["runId"],
        "chatCalls": summary["chatCalls"],
        "managementCalls": summary["managementCalls"],
        "claudeRecalled": False,
        "publishesMatch": False,
        "finalRecommendation": False,
    })


if __name__ == "__main__":
    main()
