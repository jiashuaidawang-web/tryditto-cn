# Python 3.6 caller. One pass, no retries. Keys stay in this process and are not printed.
import json
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def load_env(path):
    found = {}
    with open(path) as handle:
        for line in handle:
            text = line.strip()
            if not text or text.startswith("#") or "=" not in text:
                continue
            key, value = text.split("=", 1)
            key = key.strip()
            if key.startswith("export "):
                key = key[7:].strip()
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
                value = value[1:-1]
            found[key] = value
    return found


def call(base, key, model, system, user, max_tokens):
    url = base.rstrip("/") + "/chat/completions"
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
    started = time.time()
    status = None
    raw = ""
    error = None
    try:
        request = Request(url, data=json.dumps(body).encode("utf-8"), method="POST", headers={
            "Authorization": "Bearer " + key,
            "Content-Type": "application/json",
        })
        response = urlopen(request, timeout=90)
        status = response.getcode()
        raw = response.read().decode("utf-8", "replace")
    except HTTPError as exc:
        status = exc.code
        raw = exc.read().decode("utf-8", "replace")
        error = "http"
    except URLError as exc:
        error = "timeout" if "timed out" in str(exc).lower() else "transport"
    except Exception as exc:
        error = "timeout" if "timed out" in str(exc).lower() or exc.__class__.__name__ == "timeout" else "transport"
    if key and key in raw:
        raw = raw.replace(key, "[redacted]")
    parsed = None
    if raw:
        try:
            parsed = json.loads(raw)
        except Exception:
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
        "latencyMs": int(round((time.time() - started) * 1000)),
        "finishReason": finish or "unavailable",
        "content": content,
        "promptTokens": usage.get("prompt_tokens", "unavailable"),
        "completionTokens": usage.get("completion_tokens", "unavailable"),
        "totalTokens": usage.get("total_tokens", "unavailable"),
        "cost": usage.get("cost", "unavailable"),
        "raw": raw,
    }


def main():
    plan = json.load(open(sys.argv[1]))
    if len(plan) != 40:
        sys.stderr.write("plan is not 40\n")
        return 2
    env = load_env("/opt/aiditto/.env")
    mapping = {
        "LongCat-2.5": ("LLM_PRIMARY_BASE_URL", "LLM_PRIMARY_API_KEY", "LLM_PRIMARY_MODEL"),
        "deepseek-flash": ("LLM_FALLBACK_BASE_URL", "LLM_FALLBACK_API_KEY", "LLM_FALLBACK_MODEL"),
    }
    for model, fields in mapping.items():
        if env.get(fields[2], "").strip() != model or not env.get(fields[1], "").strip():
            sys.stderr.write("configured model pair does not match the frozen plan\n")
            return 2
    out = open(sys.argv[2], "w")
    for index, item in enumerate(plan):
        fields = mapping[item["model"]]
        result = call(
            env[fields[0]].strip(), env[fields[1]].strip(), item["model"],
            item["system"], item["user"], item["maxTokens"],
        )
        out.write(json.dumps({"sampleId": item["sampleId"], "model": item["model"], "call": result}, ensure_ascii=False) + "\n")
        out.flush()
        sys.stdout.write("call %s %s %s status=%s error=%s\n" % (index + 1, item["model"], item["sampleId"], result["httpStatus"], result["error"]))
        sys.stdout.flush()
    out.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
