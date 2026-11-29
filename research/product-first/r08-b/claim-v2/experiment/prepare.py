"""Freeze the preparation stage. This module never calls a model."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from experiment.dictionary_validate import dictionary_report, load_dictionary
from experiment.prompts import prompt_manifest, rendered_lengths
from experiment.runner import call_config, call_plan
from experiment.schema_validate import load_schema

ROOT = Path(__file__).resolve().parents[1]
R08 = ROOT.parent
DATA = Path(__file__).resolve().parent / "datasets"
FROZEN = Path(__file__).resolve().parent / "frozen"
REPORTS = R08 / "reports"


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _write(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(payload, str):
        path.write_text(payload, encoding="utf-8")
    else:
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def verify_draft_blobs() -> dict:
    manifest = _load(ROOT / "DRAFT-MANIFEST.json")
    rows = []
    for asset in manifest["assets"]:
        data = (ROOT / asset["file"]).read_bytes()
        blob = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
        rows.append({
            "file": asset["file"],
            "gitBlobSha": blob,
            "recordedBlobSha": asset["gitBlobSha"],
            "bytes": len(data),
            "recordedLength": asset["length"],
            "blobMatch": blob == asset["gitBlobSha"],
            "lengthMatch": len(data) == asset["length"],
        })
    return {"rows": rows, "allBlobsMatch": all(row["blobMatch"] for row in rows)}


def lint_references(inputs: dict, references: dict, dictionary: dict) -> dict:
    by_id = {sample["sampleId"]: sample["text"] for sample in inputs["samples"]}
    rules = {item["predicate"]: set(item["operators"]) for item in dictionary["rules"]}
    codes = {item["code"] for item in dictionary["predicates"]}
    issues = []
    claim_count = 0
    for sample in references["samples"]:
        source = by_id[sample["sampleId"]]
        for claim in sample["claims"]:
            claim_count += 1
            if claim["evidence"] not in source:
                issues.append({"id": claim["id"], "code": "EVIDENCE"})
            if claim["predicateCode"] not in codes:
                issues.append({"id": claim["id"], "code": "PREDICATE"})
            known = claim["valueState"] == "KNOWN"
            if known and claim["value"] is None:
                issues.append({"id": claim["id"], "code": "KNOWN_NULL"})
            if not known and claim["value"] is not None:
                issues.append({"id": claim["id"], "code": "VALUE_NOT_NULL"})
            if claim["operator"] is None and claim["operatorStatus"] != "NEEDS_CONFIRMATION":
                issues.append({"id": claim["id"], "code": "NULL_OPERATOR"})
            if claim["operator"] is not None and claim["predicateCode"] in rules and claim["operator"] not in rules[claim["predicateCode"]]:
                issues.append({"id": claim["id"], "code": "OPERATOR_RULE"})
        for item in sample["notPromoted"]:
            if item["text"] not in source:
                issues.append({"id": sample["sampleId"], "code": "NOT_PROMOTED"})
    if references.get("humanGold") or references.get("independentHumanReview"):
        issues.append({"id": "set", "code": "HUMAN_GOLD"})
    return {"claimCount": claim_count, "sampleCount": len(references["samples"]), "issues": issues}


def copy_inputs() -> dict:
    original = _load(ROOT / "challenge-inputs.json")
    copied = {
        "version": "claim-v2-challenge-dev-0.2",
        "status": "PROPOSED_AI_AUTHORED_NOT_INDEPENDENT_GOLD",
        "copiedFrom": original["version"],
        "textChanges": 0,
        "samples": original["samples"],
    }
    return copied


def schema_report() -> dict:
    schema = load_schema()
    dictionary = load_dictionary()
    schema_codes = set(schema["properties"]["claims"]["items"]["properties"]["predicateCode"]["enum"])
    dictionary_codes = {item["code"] for item in dictionary["predicates"]}
    relation_enum = set(schema["properties"]["relations"]["items"]["properties"]["type"]["enum"])
    return {
        "schemaId": schema["$id"],
        "predicateEnumCount": len(schema_codes),
        "dictionaryCount": len(dictionary_codes),
        "enumEqualsDictionary": schema_codes == dictionary_codes,
        "modelRelations": sorted(relation_enum),
        "modelCanEmitSupersedes": "SUPERSEDES" in relation_enum,
        "additionalProperties": schema["additionalProperties"],
    }


def budget(inputs: dict) -> dict:
    lengths = rendered_lengths()
    texts = [len(sample["text"]) for sample in inputs["samples"]]
    proposed = 48
    return {
        "authorizedCalls": 0,
        "executedCalls": 0,
        "proposedCalls": proposed,
        "models": ["LongCat-2.5", "deepseek-flash"],
        "arms": ["P0", "P1"],
        "temperature": 0,
        "maxTokens": 2000,
        "thinking": "disabled",
        "retry": False,
        "p2Calls": 0,
        "cost": "unavailable",
        "costSource": "B03-A model-info and cost files record unavailable; no new price was verified",
        "estimateMethod": "character counts only; not a tokenizer and not a bill",
        "p0SystemChars": lengths["p0SystemChars"],
        "p1SystemChars": lengths["p1SystemChars"],
        "inputTextCharsMin": min(texts),
        "inputTextCharsMax": max(texts),
        "outputTokenCeiling": proposed * 2000,
        "contextWindow": "unavailable",
        "contextRisk": "P1 injects the full schema and dictionary. Whether both models accept that prompt at max_tokens 2000 was not tested.",
    }


def prepare() -> dict:
    blobs = verify_draft_blobs()
    if not blobs["allBlobsMatch"]:
        raise RuntimeError("draft blob mismatch")
    inputs = copy_inputs()
    references = _load(DATA / "challenge-references-0.2.json")
    lint = lint_references(inputs, references, load_dictionary())
    if lint["issues"]:
        raise RuntimeError(json.dumps(lint["issues"], ensure_ascii=False))
    prompts = prompt_manifest()
    plan = call_plan([sample["sampleId"] for sample in inputs["samples"]])
    config = call_config()
    pinned = {
        "inputs": inputs,
        "references": references,
        "dictionary": _load(ROOT / "predicate-dictionary.json"),
        "schema": load_schema(),
        "operatorConstraints": _load(Path(__file__).resolve().parent / "operator-constraints.json"),
        "prompts": prompts,
        "callConfig": config,
        "callPlan": plan,
    }
    manifest = {
        "status": "EXPERIMENT_FREEZE_PREPARATION",
        "callsAuthorized": False,
        "files": {},
    }
    _write(DATA / "challenge-inputs-0.2.json", inputs)
    frozen_payloads = {
        "challenge-inputs-0.2.json": inputs,
        "challenge-references-0.2.json": references,
        "predicate-dictionary.json": pinned["dictionary"],
        "candidate-output.schema.json": pinned["schema"],
        "operator-constraints.json": pinned["operatorConstraints"],
        "prompt-hashes.json": prompts,
        "call-config.json": config,
        "call-plan.json": plan,
    }
    for name, payload in frozen_payloads.items():
        text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
        _write(FROZEN / name, payload)
        manifest["files"][name] = {"sha256": _sha(text.encode("utf-8")), "bytes": len(text.encode("utf-8"))}
    from experiment.prompts import p0_system, p1_system
    for name, text in (("p0-system.txt", p0_system()), ("p1-rendered.txt", p1_system())):
        _write(FROZEN / name, text)
        manifest["files"][name] = {"sha256": _sha(text.encode("utf-8")), "bytes": len(text.encode("utf-8"))}
    manifest_text = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    _write(FROZEN / "frozen-manifest.json", manifest)
    manifest_sha = _sha(manifest_text.encode("utf-8"))
    _write(REPORTS / "claim-v2-schema-validation-report.json", schema_report())
    _write(REPORTS / "predicate-dictionary-validation-report.json", dictionary_report())
    _write(REPORTS / "b03-a4-budget-estimate.json", budget(inputs))
    return {
        "blobs": blobs,
        "lint": lint,
        "prompts": prompts,
        "budget": budget(inputs),
        "schema": schema_report(),
        "dictionary": dictionary_report(),
        "manifestSha256": manifest_sha,
        "planLength": len(plan),
    }


if __name__ == "__main__":
    print(json.dumps(prepare(), ensure_ascii=False, indent=2))
