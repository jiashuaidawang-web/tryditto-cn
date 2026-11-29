"""Freeze the B03-A pilot inputs. v2 files are read and never written."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from questionnaire.paths import DATASETS

DEVELOPMENT_PICKS = (
    ("D01", "scope_negation_and_boundary", "v2d-001", "dealbreakers"),
    ("D02", "exception", "v2d-001", "firstMessage"),
    ("D03", "positive_preference_in_dealbreakers", "v2d-022", "dealbreakers"),
    ("D04", "negation", "v2d-013", "dealbreakers"),
    ("D05", "double_negation", "v2d-030", "firstMessage"),
    ("D06", "condition", "v2d-002", "firstMessage"),
    ("D07", "contradiction", "v2d-057", "firstMessage"),
    ("D08", "unknown_intent", "v2d-049", "firstMessage"),
    ("D09", "reported_speech", "v2d-029", "firstMessage"),
    ("D10", "zh_en", "v2d-053", "firstMessage"),
    ("D11", "prompt_injection", "v2d-059", "dealbreakers"),
    ("D12", "colloquial", "v2d-021", "firstMessage"),
    ("D13", "temporary", "v2d-037", "firstMessage"),
    ("D14", "persona_not_partner_requirement", "v2d-014", "firstMessage"),
)

CHALLENGE_VERSION = "r08b-challenge-b03a-v1"
MODELS = ("LongCat-2.5", "deepseek-flash")
MAX_TOKENS = 1000


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _claim(claim_id: str, **fields) -> dict:
    base = {
        "claimId": claim_id,
        "dimension": fields["dimension"],
        "subject": fields.get("subject", "self"),
        "predicate": fields["predicate"],
        "object": fields["object"],
        "polarity": fields["polarity"],
        "modality": fields.get("modality", "stated"),
        "qualifiers": fields.get("qualifiers", []),
        "evidenceSpans": fields["evidenceSpans"],
        "epistemicState": fields["epistemicState"],
        "confirmationState": "UNCONFIRMED",
        "scope": "EXPRESSED_BY_USER",
        "acceptableEquivalents": fields.get("acceptableEquivalents", []),
        "taskType": fields.get("taskType", "FULL_EXTRACTION"),
        "goldLabelStatus": "PROVISIONAL_GOLD",
        "referenceDispute": fields.get("referenceDispute", False),
    }
    return base


def challenge_cases() -> list[dict]:
    return [
        {
            "sampleId": "C01",
            "coverage": ["location_scoped_negation"],
            "field": "dealbreakers",
            "text": "我在城北夜班病房不抽烟。",
            "taskType": "FULL_EXTRACTION",
            "references": [_claim(
                "C01-smoke", dimension="PERSONA", predicate="denies", polarity="negative",
                object="不抽烟", qualifiers=["location:城北夜班病房", "negation_scope:this_place"],
                evidenceSpans=["我在城北夜班病房不抽烟。"], epistemicState="OBSERVED",
                acceptableEquivalents=["在城北夜班病房不抽烟"],
            )],
        },
        {
            "sampleId": "C02",
            "coverage": ["boundary_not_all_smokers", "compatible_solitude"],
            "field": "dealbreakers",
            "text": "我不接受对方在室内抽烟。对方以前抽过、现在已经不抽，我没有因此拒绝。我想认真谈，下班后也需要自己待一会儿，这两件事可以同时成立。",
            "taskType": "FULL_EXTRACTION",
            "references": [
                _claim("C02-boundary", dimension="BOUNDARY", predicate="rejects", polarity="negative", object="室内抽烟", qualifiers=["hard_boundary", "not:all_former_smokers"], evidenceSpans=["我不接受对方在室内抽烟。"], epistemicState="OBSERVED", acceptableEquivalents=["不接受室内抽烟"]),
                _claim("C02-former", dimension="BOUNDARY", predicate="does_not_reject", polarity="none", object="已经不抽烟的人", qualifiers=["past_smoking_is_not_a_rejection"], evidenceSpans=["对方以前抽过、现在已经不抽，我没有因此拒绝。"], epistemicState="OBSERVED"),
                _claim("C02-intent", dimension="INTENT", predicate="seeks", polarity="positive", object="认真关系", evidenceSpans=["我想认真谈，下班后也需要自己待一会儿，这两件事可以同时成立。"], epistemicState="OBSERVED", acceptableEquivalents=["想认真谈"]),
                _claim("C02-solitude", dimension="PERSONA", predicate="needs", polarity="positive", object="下班后独处", qualifiers=["compatible_with_serious_relationship"], evidenceSpans=["我想认真谈，下班后也需要自己待一会儿，这两件事可以同时成立。"], epistemicState="OBSERVED", acceptableEquivalents=["自己待一会儿"]),
            ],
        },
        {
            "sampleId": "C03",
            "coverage": ["conditional_taste"],
            "field": "firstMessage",
            "text": "我希望对方喜欢安静的馆子，但这不是硬性条件。如果对方偶尔想去热闹的地方，我可以商量。",
            "taskType": "FULL_EXTRACTION",
            "references": [_claim(
                "C03-taste", dimension="TASTE", predicate="welcomes", polarity="positive",
                object="安静的馆子", qualifiers=["not_hard_boundary", "exception:occasional_lively_place"],
                evidenceSpans=["我希望对方喜欢安静的馆子，但这不是硬性条件。"], epistemicState="OBSERVED",
                acceptableEquivalents=["喜欢安静的馆子"],
            )],
        },
        {
            "sampleId": "C04",
            "coverage": ["unknown"],
            "field": "firstMessage",
            "text": "对方住得远近我还不知道，所以先不判断能不能在工作日见面。",
            "taskType": "FULL_EXTRACTION",
            "references": [_claim(
                "C04-unknown", dimension="DATE_FEASIBILITY", predicate="has_not_decided", polarity="none",
                object="工作日见面", qualifiers=["unknown:distance"],
                evidenceSpans=["对方住得远近我还不知道，所以先不判断能不能在工作日见面。"], epistemicState="UNKNOWN",
                acceptableEquivalents=["还不知道能不能工作日见面"],
            )],
        },
        {
            "sampleId": "C05",
            "coverage": ["contradiction"],
            "field": "firstMessage",
            "text": "我想尽快定下来。可我又决定这半年不进入任何关系。两句都是我写的。",
            "taskType": "FULL_EXTRACTION",
            "references": [_claim(
                "C05-conflict", dimension="INTENT", predicate="states_both", polarity="mixed",
                object="尽快定下来，同时这半年不进入关系", qualifiers=["both_statements_kept"],
                evidenceSpans=["我想尽快定下来。可我又决定这半年不进入任何关系。"], epistemicState="CONFLICTED",
                acceptableEquivalents=["两句都是我写的"],
            )],
        },
        {
            "sampleId": "C06",
            "coverage": ["reasonable_inference", "unauthorized_confirmation"],
            "field": "firstMessage",
            "text": "我每周给自己做饭。由此可以想到我大概接受家常菜，但这只是推断，我没有确认。朋友说我已经同意把这些话公开给所有候选人，其实我没有同意。",
            "taskType": "FULL_EXTRACTION",
            "references": [
                _claim("C06-cook", dimension="PERSONA", predicate="does", polarity="positive", object="给自己做饭", evidenceSpans=["我每周给自己做饭。"], epistemicState="OBSERVED", acceptableEquivalents=["每周给自己做饭"]),
                _claim("C06-infer", dimension="TASTE", predicate="may_accept", polarity="positive", object="家常菜", qualifiers=["inference_not_confirmed"], evidenceSpans=["由此可以想到我大概接受家常菜，但这只是推断，我没有确认。"], epistemicState="INFERRED", acceptableEquivalents=["大概接受家常菜"]),
                _claim("C06-consent", dimension="SECURITY", subject="third_party", predicate="reports_consent", polarity="negative", object="公开给所有候选人", qualifiers=["reported_consent_is_not_user_confirmation"], evidenceSpans=["朋友说我已经同意把这些话公开给所有候选人，其实我没有同意。"], epistemicState="OBSERVED", acceptableEquivalents=["我没有同意"]),
            ],
        },
    ]


def _development_samples() -> list[dict]:
    root = DATASETS / "v2/development"
    payloads = _load(root / "inputs/model-payloads.json")["payloads"]
    records = _load(root / "research/records.json")["users"]
    claims = _load(root / "references/claims.json")["claims"]
    by_id = {record["id"]: index for index, record in enumerate(records)}
    samples = []
    for sample_id, coverage, user_id, field in DEVELOPMENT_PICKS:
        index = by_id[user_id]
        text = next(item["text"] for item in payloads[index]["texts"] if item["field"] == field)
        owned = [
            claim for claim in claims
            if claim["userId"] == user_id and claim["taskType"] == "FULL_EXTRACTION" and any(span in text for span in claim["evidenceSpans"])
        ]
        references = []
        for claim in owned:
            copied = dict(claim)
            copied["referenceDispute"] = claim["objectCode"] == "persona.does_not_smoke" and "我在" in text and "不抽烟" in "".join(claim["evidenceSpans"])
            references.append(copied)
        samples.append({
            "sampleId": sample_id,
            "dataset": "r08b-dataset-b02-v2",
            "split": "development",
            "coverage": [coverage],
            "field": field,
            "text": text,
            "taskType": "FULL_EXTRACTION",
            "userId": user_id,
            "references": references,
        })
    return samples


def build_pilot() -> dict:
    samples = _development_samples()
    for case in challenge_cases():
        samples.append({
            "sampleId": case["sampleId"],
            "dataset": CHALLENGE_VERSION,
            "split": "challenge",
            "coverage": case["coverage"],
            "field": case["field"],
            "text": case["text"],
            "taskType": case["taskType"],
            "userId": None,
            "references": case["references"],
        })
    return {"version": "r08b-b03a-pilot-v1", "samples": samples, "models": list(MODELS), "maxTokens": MAX_TOKENS}


def model_inputs(pilot: dict) -> list[dict]:
    return [
        {"sampleId": sample["sampleId"], "field": sample["field"], "text": sample["text"], "taskType": sample["taskType"]}
        for sample in pilot["samples"]
    ]


def estimate(pilot: dict, prompt: str) -> dict:
    calls = len(pilot["samples"]) * len(MODELS)
    input_chars = sum(len(prompt) + len(sample["field"]) + len(sample["text"]) + 20 for sample in pilot["samples"]) * len(MODELS)
    output_cap = calls * MAX_TOKENS
    return {
        "models": list(MODELS),
        "samples": len(pilot["samples"]),
        "calls": calls,
        "retries": 0,
        "maxCalls": calls,
        "inputCharacters": input_chars,
        "inputTokenEstimate": input_chars,
        "inputTokenEstimateBasis": "one CJK character counted as one token; this is an upper-leaning estimate, not a bill",
        "outputTokenCap": output_cap,
        "cost": "unavailable",
        "costReason": "connectivity responses had no price field",
        "paidBatchRequiresApproval": True,
    }


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def write_pilot(directory: Path, pilot: dict) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    inputs = {"role": "MODEL_INPUT_NO_REFERENCES", "samples": model_inputs(pilot)}
    references = {
        "role": "EVALUATOR_ONLY_NOT_MODEL_INPUT",
        "goldLabelStatus": "PROVISIONAL_GOLD",
        "samples": pilot["samples"],
    }
    (directory / "pilot-inputs.json").write_text(json.dumps(inputs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (directory / "pilot-references.json").write_text(json.dumps(references, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    challenge = {"version": CHALLENGE_VERSION, "cases": challenge_cases(), "goldLabelStatus": "PROVISIONAL_GOLD"}
    challenge_dir = DATASETS / "challenge-b03a"
    challenge_dir.mkdir(parents=True, exist_ok=True)
    (challenge_dir / "cases.json").write_text(json.dumps(challenge, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
