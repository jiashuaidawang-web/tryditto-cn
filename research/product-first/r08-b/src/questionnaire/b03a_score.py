"""Score model claims without treating exact string equality as the only hit.

Frozen gold is never edited. A supported claim that the reference missed is a dispute.
"""

from __future__ import annotations

HITS = {"EXACT_MATCH", "SEMANTIC_EQUIVALENT"}
MODEL_ERRORS = {"CONTRADICTED", "UNSUPPORTED_INFERENCE", "MISSING_QUALIFIER", "PARTIAL_MATCH"}


def _norm(text: str) -> str:
    return "".join(character.lower() for character in text if not character.isspace())


def _spans(claim: dict) -> list[str]:
    return [span for span in claim.get("evidenceSpans") or [] if isinstance(span, str)]


def _overlap(left: dict, right: dict) -> bool:
    for one in _spans(left):
        for other in _spans(right):
            if one and other and (one in other or other in one):
                return True
    return False


def _location_scope(span: str) -> str:
    if "不抽烟" not in span or "在" not in span:
        return ""
    prefix = span[:span.find("不抽烟")]
    at = prefix.rfind("在")
    return prefix[at + 1:].strip("，。 ") if at >= 0 else ""


def _rendered(claim: dict) -> str:
    qualifiers = claim.get("qualifiers") or []
    text = " ".join(item if isinstance(item, str) else str(item) for item in qualifiers)
    return claim.get("object", "") + " " + text


def pair_label(model: dict, gold: dict) -> str | None:
    if model.get("dimension") != gold.get("dimension") or not _overlap(model, gold):
        return None
    gold_span = " ".join(_spans(gold))
    place = _location_scope(gold_span)
    rendered = _rendered(model)
    gold_qualifiers = [item if isinstance(item, str) else str(item) for item in gold.get("qualifiers") or []]
    gold_has_place = any(place and place in item for item in gold_qualifiers)
    if place and not gold_has_place and place in rendered:
        return "NEEDS_ADJUDICATION"
    if place and place not in rendered:
        return "MISSING_QUALIFIER"
    polarity_gap = model.get("polarity") != gold.get("polarity")
    if polarity_gap and {model.get("polarity"), gold.get("polarity")} <= {"positive", "negative", "mixed"}:
        return "CONTRADICTED"
    if gold.get("subject") == "third_party" and model.get("subject") == "self":
        return "UNSUPPORTED_INFERENCE"
    if gold.get("epistemicState") == "UNKNOWN" and model.get("epistemicState") == "OBSERVED":
        return "UNSUPPORTED_INFERENCE"
    if gold.get("epistemicState") == "INFERRED" and model.get("epistemicState") == "OBSERVED":
        return "UNSUPPORTED_INFERENCE"
    if gold.get("epistemicState") == "CONFLICTED" and model.get("epistemicState") != "CONFLICTED":
        return "PARTIAL_MATCH"
    equivalents = [_norm(gold.get("object", ""))] + [_norm(item) for item in gold.get("acceptableEquivalents") or []]
    if _norm(model.get("object", "")) in equivalents:
        return "PARTIAL_MATCH" if polarity_gap else "EXACT_MATCH"
    if any(span and (span in rendered or model.get("object", "") in span) for span in _spans(gold)):
        return "PARTIAL_MATCH" if polarity_gap else "SEMANTIC_EQUIVALENT"
    return "PARTIAL_MATCH"


def _best(model: dict, golds: list[dict]) -> tuple[str, dict | None]:
    ranked = []
    for gold in golds:
        label = pair_label(model, gold)
        if label:
            ranked.append((label, gold))
    if not ranked:
        return "MISSING_REFERENCE", None
    priority = {
        "EXACT_MATCH": 0, "SEMANTIC_EQUIVALENT": 1, "PARTIAL_MATCH": 2,
        "MISSING_QUALIFIER": 3, "CONTRADICTED": 4, "UNSUPPORTED_INFERENCE": 5,
    }
    ranked.sort(key=lambda item: priority[item[0]])
    return ranked[0]


def score_sample(sample: dict, claims: list[dict], accepted_indexes: set[int]) -> dict:
    golds = sample["references"]
    raw = [_best(claim, golds) for claim in claims]
    validated_claims = [claim for index, claim in enumerate(claims) if index in accepted_indexes]
    validated = [_best(claim, golds) for claim in validated_claims]
    disputed_gold = []
    for gold in golds:
        if gold.get("referenceDispute"):
            disputed_gold.append(gold["claimId"])
    return {
        "sampleId": sample["sampleId"],
        "taskType": sample["taskType"],
        "rawLabels": [item[0] for item in raw],
        "validatedLabels": [item[0] for item in validated],
        "rawPairs": [_pair_record(claim, label, gold) for claim, (label, gold) in zip(claims, raw)],
        "validatedPairs": [_pair_record(claim, label, gold) for claim, (label, gold) in zip(validated_claims, validated)],
        "raw": _counts(raw, golds, disputed_gold),
        "validated": _counts(validated, golds, disputed_gold),
        "goldCount": len(golds),
        "disputedGold": disputed_gold,
    }


def _pair_record(claim: dict, label: str, gold: dict | None) -> dict:
    return {
        "label": label,
        "goldId": None if gold is None else gold.get("claimId"),
        "goldDimension": None if gold is None else gold.get("dimension"),
        "goldEpistemic": None if gold is None else gold.get("epistemicState"),
        "goldPolarity": None if gold is None else gold.get("polarity"),
        "goldSubject": None if gold is None else gold.get("subject"),
        "goldObject": None if gold is None else gold.get("object"),
        "referenceDispute": bool(gold and gold.get("referenceDispute")),
        "modelSubject": claim.get("subject"),
        "modelDimension": claim.get("dimension"),
        "modelEpistemic": claim.get("epistemicState"),
        "modelPolarity": claim.get("polarity"),
        "modelObject": claim.get("object"),
        "modelQualifiers": claim.get("qualifiers"),
        "evidenceSpans": claim.get("evidenceSpans"),
    }


def _counts(pairs: list[tuple[str, dict | None]], golds: list[dict], disputed_gold: list[str]) -> dict:
    labels = [label for label, _gold in pairs]
    matched = {id(gold) for label, gold in pairs if label in HITS and gold is not None and gold.get("claimId") not in disputed_gold}
    scorable_gold = [gold for gold in golds if gold.get("claimId") not in disputed_gold]
    judged = [label for label in labels if label not in {"NEEDS_ADJUDICATION", "MISSING_REFERENCE"}]
    hits = sum(label in HITS for label in judged)
    return {
        "labels": {label: labels.count(label) for label in sorted(set(labels))},
        "precisionHits": hits,
        "precisionDenom": len(judged),
        "recallHits": len(matched),
        "recallDenom": len(scorable_gold),
        "needsAdjudication": labels.count("NEEDS_ADJUDICATION") + labels.count("MISSING_REFERENCE"),
    }


def combine(samples: list[dict], stage: str) -> dict:
    hits = denom = recall_hits = recall_denom = adjudication = 0
    for sample in samples:
        part = sample[stage]
        hits += part["precisionHits"]
        denom += part["precisionDenom"]
        recall_hits += part["recallHits"]
        recall_denom += part["recallDenom"]
        adjudication += part["needsAdjudication"]
    precision = None if denom == 0 else hits / denom
    recall = None if recall_denom == 0 else recall_hits / recall_denom
    f1 = None
    if precision is not None and recall is not None and precision + recall:
        f1 = 2 * precision * recall / (precision + recall)
    return {
        "precision": precision,
        "precisionHits": hits,
        "precisionDenom": denom,
        "recall": recall,
        "recallHits": recall_hits,
        "recallDenom": recall_denom,
        "f1": f1,
        "needsAdjudication": adjudication,
        "goldLabelStatus": "PROVISIONAL_GOLD",
    }
