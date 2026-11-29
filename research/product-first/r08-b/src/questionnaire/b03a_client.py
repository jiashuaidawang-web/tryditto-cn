"""One OpenAI-compatible call. The key is never written into errors or results."""

from __future__ import annotations

import json
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class ModelCallError(RuntimeError):
    pass


def chat_completion(base_url: str, api_key: str, model: str, system: str, user: str, max_tokens: int, timeout: float = 45) -> dict:
    url = base_url.rstrip("/") + "/chat/completions"
    body = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": 0,
        "max_tokens": max_tokens,
        "response_format": {"type": "json_object"},
        "thinking": {"type": "disabled"},
    }
    request = Request(url, data=json.dumps(body).encode("utf-8"), method="POST", headers={
        "Authorization": "Bearer " + api_key,
        "Content-Type": "application/json",
    })
    started = time.time()
    try:
        with urlopen(request, timeout=timeout) as response:
            status = response.status
            raw = response.read().decode("utf-8", "replace")
    except HTTPError as exc:
        raw = exc.read().decode("utf-8", "replace")
        return _record(model, exc.code, raw, started, api_key, error="http")
    except TimeoutError:
        return _record(model, None, "", started, api_key, error="timeout")
    except URLError:
        return _record(model, None, "", started, api_key, error="transport")
    except OSError:
        return _record(model, None, "", started, api_key, error="transport")
    return _record(model, status, raw, started, api_key, error=None)


def _record(model: str, status: int | None, raw: str, started: float, api_key: str, error: str | None) -> dict:
    leaked = bool(api_key and api_key in raw)
    if leaked:
        raw = raw.replace(api_key, "[redacted]")
    parsed = None
    if raw and raw != "[redacted]":
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            parsed = None
    content = None
    usage = {}
    response_model = None
    finish = None
    if isinstance(parsed, dict):
        response_model = parsed.get("model")
        usage = parsed.get("usage") or {}
        choices = parsed.get("choices") or []
        if choices:
            finish = choices[0].get("finish_reason")
            message = choices[0].get("message") or {}
            content = message.get("content")
    return {
        "requestedModel": model,
        "responseModel": response_model or "unavailable",
        "httpStatus": status,
        "error": error,
        "latencyMs": round((time.time() - started) * 1000),
        "finishReason": finish or "unavailable",
        "content": content,
        "promptTokens": usage.get("prompt_tokens", "unavailable"),
        "completionTokens": usage.get("completion_tokens", "unavailable"),
        "totalTokens": usage.get("total_tokens", "unavailable"),
        "cost": usage.get("cost", "unavailable"),
        "raw": raw,
        "keyLeaked": leaked,
    }


def parse_claims(content: str | None) -> tuple[list[dict], str | None]:
    if not content:
        return [], "empty"
    try:
        payload = json.loads(content)
    except json.JSONDecodeError:
        return [], "not_json"
    claims = payload.get("claims") if isinstance(payload, dict) else None
    if not isinstance(claims, list):
        return [], "claims_missing"
    return [item for item in claims if isinstance(item, dict)], None
