"""Offline token-length preflight for the frozen L3 request plan.

This encodes text with the tokenizer files that match the Windows content
hashes. It does not load embedding weights and it does not open a socket.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from questionnaire.paths import R08B

LIMIT = 512
REPORT_NAME = "B04-C02.2-L3-TOKENIZER-PREFLIGHT.json"
CACHE = R08B / ".cache" / "tokenizers"
PLAN = R08B / "datasets" / "b04-c022" / "l3" / "request-plan.json"
MODELS = {
    "L1": {
        "modelId": "Qwen/Qwen3-Embedding-0.6B",
        "apiModel": "qwen3-embedding-0.6b",
        "contentMatchesOfficialRevision": "97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3",
        "poolingMethod": "lasttoken",
        "historicalContinuityTokenCount": 9,
        "directory": CACHE / "l1",
        "files": {
            "tokenizer.json": "def76fb086971c7867b829c23a26261e38d9d74e02139253b38aeb9df8b4b50a",
            "tokenizer_config.json": "253153d0738ceb4c668d2eff957714dd2bea0b56de772a9fdccd96cbf517e6a0",
            "vocab.json": "ca10d7e9fb3ed18575dd1e277a2579c16d108e32f27439684afa0e10b1440910",
            "merges.txt": "8831e4f1a044471340f7c0a83d7bd71306a5b867e95fd870f74d0c5308a904d5",
        },
    },
    "L2": {
        "modelId": "BAAI/bge-m3",
        "apiModel": "bge-m3",
        "contentMatchesOfficialRevision": "5617a9f61b028005a4858fdac845db406aefb181",
        "poolingMethod": "cls_token",
        "historicalContinuityTokenCount": 10,
        "directory": CACHE / "l2",
        "files": {
            "tokenizer.json": "21106b6d7dab2952c1d496fb21d5dc9db75c28ed361a05f5020bbba27810dd08",
            "tokenizer_config.json": "a62b2b6784f990259fddef5f16388693a8043be4f69179e6a5257eeb3f9abac4",
            "sentencepiece.bpe.model": "cfc8146abe2a0488e9e2a0c56de7952f7c11ab059eca145a0a727afce0db2865",
            "special_tokens_map.json": "8c785abebea9ae3257b61681b4e6fd8365ceafde980c21970d001e834cf10835",
        },
    },
}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _token_name(value: object) -> object:
    if isinstance(value, dict):
        return value.get("content")
    return value


def _config_summary(path: Path) -> dict:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return {
        "tokenizerClass": payload.get("tokenizer_class"),
        "modelMaxLength": payload.get("model_max_length"),
        "addBosToken": payload.get("add_bos_token"),
        "bosToken": _token_name(payload.get("bos_token")),
        "eosToken": _token_name(payload.get("eos_token")),
        "padToken": _token_name(payload.get("pad_token")),
        "clsToken": _token_name(payload.get("cls_token")),
        "sepToken": _token_name(payload.get("sep_token")),
        "chatTemplatePresentInFile": "chat_template" in payload,
        "chatTemplateApplied": False,
    }


def _file_report(spec: dict) -> dict:
    files = {}
    for name, expected in spec["files"].items():
        path = spec["directory"] / name
        actual = _sha256(path) if path.is_file() else None
        files[name] = {
            "sha256": actual,
            "expectedSha256": expected,
            "bytes": path.stat().st_size if path.is_file() else 0,
            "match": actual == expected,
        }
    return files


def _encode(tokenizer, text: str) -> dict:
    tokenizer.no_truncation()
    full = tokenizer.encode(text)
    plain = tokenizer.encode(text, add_special_tokens=False)
    special_ids = [token_id for token_id, mask in zip(full.ids, full.special_tokens_mask) if mask]
    count = len(full.ids)
    return {
        "tokenCount": count,
        "contentTokenCount": len(plain.ids),
        "specialTokenCount": len(special_ids),
        "specialTokenIds": special_ids,
        "includesSpecialTokens": bool(special_ids),
        "truncation": tokenizer.truncation is not None,
        "preflightStatus": "PASS" if tokenizer.truncation is None and count <= LIMIT else "STOP_OVER_LIMIT",
    }


def build_preflight() -> dict:
    import tokenizers

    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    items = list(plan["batchesAreDigests"])
    items.append({
        "projectionType": "CONTINUITY_PROBE",
        "textDigest": hashlib.sha256(plan["continuityText"].encode("utf-8")).hexdigest(),
        "text": plan["continuityText"],
        "charLength": len(plan["continuityText"]),
        "role": "CONTINUITY_PROBE",
    })
    rows = []
    models = {}
    for slot, spec in MODELS.items():
        files = _file_report(spec)
        files_match = all(item["match"] for item in files.values())
        tokenizer = tokenizers.Tokenizer.from_file(str(spec["directory"] / "tokenizer.json"))
        post = json.loads((spec["directory"] / "tokenizer.json").read_text(encoding="utf-8")).get("post_processor") or {}
        config = _config_summary(spec["directory"] / "tokenizer_config.json")
        config["postProcessorType"] = post.get("type")
        config["addSpecialTokens"] = True
        config["truncation"] = False
        config["instructionMode"] = "Q0"
        encoded = []
        for item in items:
            row = {
                "slot": slot,
                "modelId": spec["modelId"],
                "apiModel": spec["apiModel"],
                "contentMatchesOfficialRevision": spec["contentMatchesOfficialRevision"],
                "resolvedRevision": "UNVERIFIED",
                "tokenizerIdentity": files["tokenizer.json"]["sha256"],
                "tokenizerFileDigest": files["tokenizer.json"]["sha256"],
                "tokenizerFiles": files,
                "textDigest": item["textDigest"],
                "projectionType": item["projectionType"],
                "role": item.get("role", "FORMAL_TEXT"),
                "charLength": item["charLength"],
                "tokenizerConfig": config,
                "weightsLoaded": False,
            }
            row.update(_encode(tokenizer, item["text"]))
            if not files_match:
                row["preflightStatus"] = "FILE_DIGEST_MISMATCH"
            encoded.append(row)
            rows.append({key: value for key, value in row.items() if key != "tokenizerFiles"})
        continuity = next(row for row in encoded if row["role"] == "CONTINUITY_PROBE")
        models[slot] = {
            "modelId": spec["modelId"],
            "apiModel": spec["apiModel"],
            "contentMatchesOfficialRevision": spec["contentMatchesOfficialRevision"],
            "resolvedRevision": "UNVERIFIED",
            "poolingMethod": spec["poolingMethod"],
            "tokenizerIdentity": files["tokenizer.json"]["sha256"],
            "tokenizerFileDigest": files["tokenizer.json"]["sha256"],
            "tokenizerFiles": files,
            "tokenizerLibrary": "tokenizers",
            "tokenizerLibraryVersion": tokenizers.__version__,
            "tokenizerConfig": config,
            "weightsLoaded": False,
            "cudaRequired": False,
            "fileDigestMatch": files_match,
            "rowCount": len(encoded),
            "maxTokenCount": max(row["tokenCount"] for row in encoded),
            "continuityTokenCount": continuity["tokenCount"],
            "historicalServiceTokenCount": spec["historicalContinuityTokenCount"],
            "continuityMatchesHistoricalServiceUsage": continuity["tokenCount"] == spec["historicalContinuityTokenCount"],
            "preflightStatus": "PASS" if files_match and all(row["preflightStatus"] == "PASS" for row in encoded) else "FAIL",
        }
    passed = all(model["preflightStatus"] == "PASS" for model in models.values()) and all(row["preflightStatus"] == "PASS" for row in rows)
    return {
        "status": "PASS" if passed else "FAIL",
        "limit": LIMIT,
        "truncation": False,
        "addSpecialTokens": True,
        "instructionMode": "Q0",
        "chatTemplateApplied": False,
        "weightsLoaded": False,
        "cudaRequired": False,
        "measurement": "TOKENIZER_ENCODE",
        "characterCountIsNotTheMeasurement": True,
        "requestPlan": "datasets/b04-c022/l3/request-plan.json",
        "requestPlanStatusLeftUnchanged": "FROZEN_NOT_SENT",
        "formalTextCount": len(plan["batchesAreDigests"]),
        "continuityProbeCount": 1,
        "models": models,
        "maxTokenCount": max(row["tokenCount"] for row in rows),
        "overLimit": [row["textDigest"] for row in rows if row["tokenCount"] > LIMIT],
        "rows": rows,
        "publishesMatch": False,
    }


def write_preflight(path: Path | None = None) -> dict:
    payload = build_preflight()
    destination = path or (R08B / "reports" / REPORT_NAME)
    destination.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return payload


if __name__ == "__main__":
    written = write_preflight()
    print(json.dumps({
        "status": written["status"],
        "maxTokenCount": written["maxTokenCount"],
        "overLimit": written["overLimit"],
        "models": {
            slot: {
                "preflightStatus": model["preflightStatus"],
                "maxTokenCount": model["maxTokenCount"],
                "continuityTokenCount": model["continuityTokenCount"],
                "fileDigestMatch": model["fileDigestMatch"],
            }
            for slot, model in written["models"].items()
        },
    }, ensure_ascii=False, indent=2))
