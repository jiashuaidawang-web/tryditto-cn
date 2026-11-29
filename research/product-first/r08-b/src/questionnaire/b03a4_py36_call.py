# Python 3.6 caller for the frozen B03-A4 plan. One pass, no retries, no fallback.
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


def call(base, key, model, system, user, max_tokens, timeout):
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
        response = urlopen(request, timeout=timeout)
        status = response.getcode()
        raw = response.read().decode("utf-8", "replace")
    except HTTPError as exc:
        status = exc.code
        try:
            raw = exc.read().decode("utf-8", "replace")
        except Exception:
            raw = ""
        error = "http"
    except URLError as exc:
        error = "timeout" if "timed out" in str(exc).lower() else "transport"
    except Exception as exc:
        error = "timeout" if "timed out" in str(exc).lower() else "transport"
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
    plan_path, output_path, env_path = sys.argv[1], sys.argv[2], sys.argv[3]
    timeout = int(sys.argv[4]) if len(sys.argv) > 4 else 150
    plan = json.load(open(plan_path))
    if len(plan) != 48:
        sys.stderr.write("plan is not 48\n")
        return 2
    env = load_env(env_path)
    mapping = {
        "LongCat-2.5": ("LLM_PRIMARY_BASE_URL", "LLM_PRIMARY_API_KEY", "LLM_PRIMARY_MODEL"),
        "deepseek-flash": ("LLM_FALLBACK_BASE_URL", "LLM_FALLBACK_API_KEY", "LLM_FALLBACK_MODEL"),
    }
    for model, fields in mapping.items():
        if env.get(fields[2], "").strip() != model or not env.get(fields[1], "").strip():
            sys.stderr.write("configured model pair does not match the frozen plan\n")
            return 2
    done = set()
    try:
        with open(output_path) as handle:
            for line in handle:
                if not line.strip():
                    continue
                row = json.loads(line)
                done.add(row["sequence"])
    except IOError:
        pass
    out = open(output_path, "a")
    for item in plan:
        if item["sequence"] in done:
            continue
        fields = mapping[item["model"]]
        result = call(
            env[fields[0]].strip(), env[fields[1]].strip(), item["model"],
            item["system"], item["user"], item["maxTokens"], timeout,
        )
        out.write(json.dumps({
            "sequence": item["sequence"],
            "sampleId": item["sampleId"],
            "model": item["model"],
            "arm": item["arm"],
            "call": result,
        }, ensure_ascii=False) + "\n")
        out.flush()
        sys.stdout.write("call %s %s %s %s status=%s error=%s finish=%s\n" % (
            item["sequence"], item["model"], item["arm"], item["sampleId"],
            result["httpStatus"], result["error"], result["finishReason"],
        ))
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
