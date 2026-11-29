"""One-to-one alignment. A shared evidence span is not semantic equivalence."""

from __future__ import annotations

EQUIVALENT = "SEMANTIC_EQUIVALENT"
UNRESOLVED = {"NEEDS_ADJUDICATION", "SCHEMA_AMBIGUITY"}


def _spans(claim: dict) -> list[str]:
    return [span for span in claim.get("evidenceSpans") or [] if isinstance(span, str) and span]


def _overlap(left: dict, right: dict) -> bool:
    for one in _spans(left):
        for other in _spans(right):
            if one in other or other in one:
                return True
    return False


def _text(claim: dict) -> str:
    qualifiers = claim.get("qualifiers") or []
    extra = "".join(item if isinstance(item, str) else str(item.get("value") or "") for item in qualifiers)
    return f"{claim.get('predicate') or ''}{claim.get('object') or ''}{extra}"


def _compact(text: str) -> str:
    return "".join(character for character in text if character != "的")


_PREFIXES = ("可我又决定", "可我又", "可我", "我想", "我的班在", "我在", "但是", "但", "同时", "主要是")


def _core(piece: str) -> str:
    folded = _compact(piece.strip())
    for prefix in _PREFIXES:
        if folded.startswith(prefix) and len(folded) - len(prefix) >= 2:
            return folded[len(prefix):]
    return folded


def _clauses(text: str) -> list[str]:
    found = []
    for piece in text.replace("。", "，").replace("、", "，").split("，"):
        core = _core(piece)
        if len(core) >= 4:
            found.append(core)
    return found


def _object_covered(pred: dict, gold: dict) -> bool:
    """Equivalence needs the object, an authorized paraphrase, or every cited clause."""
    text = _compact(_text(pred))
    folded = _compact(str(gold.get("object") or ""))
    if len(folded) >= 2 and folded in text:
        return True
    for item in gold.get("acceptableEquivalents") or []:
        if isinstance(item, str) and len(_compact(item)) >= 2 and _compact(item) in text:
            return True
    segments = _clauses(str(gold.get("object") or ""))
    if len(segments) >= 2 and all(segment in text for segment in segments):
        return True
    clauses = [clause for span in _spans(gold) for clause in _clauses(span)]
    return bool(clauses) and all(clause in text for clause in clauses)


def _related(pred: dict, gold: dict) -> bool:
    if _object_covered(pred, gold):
        return True
    text = _compact(_text(pred))
    for clause in _clauses(str(gold.get("object") or "")) + [clause for span in _spans(gold) for clause in _clauses(span)]:
        if clause in text or (len(text) >= 4 and text in clause):
            return True
    pred_object = _compact(str(pred.get("object") or ""))
    blob = _compact("".join(_spans(gold)) + str(gold.get("object") or ""))
    return len(pred_object) >= 4 and pred_object in blob


def _conflict_key(text: str) -> str:
    folded = _compact(text)
    for token in ("我想", "可我又决定", "可我又", "同时", "相互冲突", "这", "内", "任何", "与", "和", "，", "。", "、", " "):
        folded = folded.replace(token, "")
    return folded


def _conflict_aligned(pred: dict, gold: dict) -> bool:
    if gold.get("epistemicState") != "CONFLICTED" or pred.get("epistemicState") != "CONFLICTED":
        return False
    left = _conflict_key(str(pred.get("object") or ""))
    right = _conflict_key(str(gold.get("object") or ""))
    if len(right) >= 8 and (right in left or left in right):
        return True
    return _object_covered(pred, gold)


def _location(span: str) -> str:
    if "不抽烟" not in span or "在" not in span:
        return ""
    stop = span.find("不抽烟")
    at = span.rfind("在", 0, stop)
    return span[at + 1:stop].strip("，。 ") if at >= 0 else ""


def _polarity_relation(pred: dict, gold: dict) -> str:
    left, right = pred.get("polarity"), gold.get("polarity")
    if left == right:
        return "same"
    pair = {left, right}
    if "mixed" in pair:
        return "mixed_difference"
    if pair <= {"positive", "none"}:
        return "none_positive"
    return "opposite"


def _direction_conflict(pred: dict, gold: dict) -> bool:
    left = str(pred.get("predicate") or "")
    right = str(gold.get("predicate") or "")
    rejects = any(token in left for token in ("拒绝", "不接受", "反对"))
    accepts = any(token in left for token in ("接受", "希望", "同意")) and not rejects
    if rejects and right in {"accepts", "seeks", "prefers", "wants", "allows"} and pred.get("polarity") != "negative":
        return True
    if accepts and right in {"rejects", "refuses", "forbids", "avoids"} and pred.get("polarity") != "negative":
        return True
    return False


def claim_judgements(pred: dict, gold: dict | None) -> dict:
    if not gold:
        return {"subject": "no_reference", "predicate": "no_reference", "negation": "no_reference", "condition": "no_reference"}
    left = _compact(str(pred.get("predicate") or ""))
    right = _compact(str(gold.get("predicate") or ""))
    if not left or not right:
        predicate = "missing"
    elif left == right:
        predicate = "same"
    elif _direction_conflict(pred, gold):
        predicate = "direction_conflict"
    else:
        predicate = "different_string"
    place = _location(" ".join(_spans(gold)))
    rendered = _text(pred)
    if place and place in rendered:
        condition = "location_kept"
    elif place:
        condition = "location_dropped"
    elif "没有因此拒绝" in " ".join(_spans(pred) + _spans(gold)):
        condition = "exception_kept"
    else:
        condition = "no_extra_condition_detected"
    return {
        "subject": "match" if pred.get("subject") == gold.get("subject") else "different",
        "predicate": predicate,
        "negation": _polarity_relation(pred, gold),
        "condition": condition,
    }


def relate(pred: dict, gold: dict) -> str | None:
    if not _overlap(pred, gold) or not _related(pred, gold):
        return None
    span = " ".join(_spans(gold))
    rendered = _text(pred)
    place = _location(span)
    if place and place in rendered and "不抽" not in rendered and "no smoking" not in rendered.lower():
        return "NEEDS_ADJUDICATION"
    if place and place not in _text(gold) and place in rendered:
        return "GOLD_ERROR"
    if place and place not in rendered:
        return "MODEL_ERROR"
    if gold.get("subject") == "third_party" and pred.get("subject") == "self":
        return "MODEL_ERROR"
    polarity = _polarity_relation(pred, gold)
    if polarity == "mixed_difference":
        return "SCHEMA_AMBIGUITY"
    if polarity == "opposite":
        return "MODEL_ERROR"
    if gold.get("epistemicState") == "UNKNOWN" and pred.get("epistemicState") == "OBSERVED":
        return "SCHEMA_AMBIGUITY"
    if gold.get("epistemicState") == "INFERRED" and pred.get("epistemicState") == "OBSERVED":
        return "MODEL_ERROR"
    if pred.get("dimension") != gold.get("dimension"):
        return "SCHEMA_AMBIGUITY"
    if polarity == "none_positive":
        return "SCHEMA_AMBIGUITY"
    if pred.get("subject") not in {gold.get("subject"), None}:
        return "NEEDS_ADJUDICATION"
    if gold.get("epistemicState") == "CONFLICTED" or pred.get("epistemicState") == "CONFLICTED":
        return EQUIVALENT if _conflict_aligned(pred, gold) else "NEEDS_ADJUDICATION"
    if not _object_covered(pred, gold) or _direction_conflict(pred, gold):
        return "NEEDS_ADJUDICATION"
    return EQUIVALENT


def _priority(label: str) -> int:
    order = {
        EQUIVALENT: 0,
        "MODEL_ERROR": 1,
        "GOLD_ERROR": 2,
        "SCHEMA_AMBIGUITY": 3,
        "NEEDS_ADJUDICATION": 4,
    }
    if label not in order:
        raise KeyError(label)
    return order[label]


def align_sample(predictions: list[dict], golds: list[dict]) -> dict:
    edges = []
    for pred_index, pred in enumerate(predictions):
        for gold_index, gold in enumerate(golds):
            label = relate(pred, gold)
            if label:
                edges.append((_priority(label), pred_index, gold_index, label))
    edges.sort()
    used_gold = set()
    assigned = {}
    for _rank, pred_index, gold_index, label in edges:
        if label != EQUIVALENT or pred_index in assigned or gold_index in used_gold:
            continue
        used_gold.add(gold_index)
        assigned[pred_index] = {"label": EQUIVALENT, "goldIndex": gold_index, "goldId": golds[gold_index].get("claimId")}
    duplicates = []
    for _rank, pred_index, gold_index, label in edges:
        if label != EQUIVALENT or pred_index in assigned or gold_index not in used_gold:
            continue
        duplicates.append(pred_index)
        assigned[pred_index] = {"label": "DUPLICATE", "goldIndex": gold_index, "goldId": golds[gold_index].get("claimId")}
    omissions = []
    unresolved_golds = set()
    for pred_index, pred in enumerate(predictions):
        if pred_index in assigned:
            continue
        candidates = [item for item in edges if item[1] == pred_index]
        if candidates:
            _rank, _pred_index, gold_index, label = min(candidates, key=lambda item: _priority(item[3]))
            assigned[pred_index] = {"label": label, "goldIndex": gold_index, "goldId": golds[gold_index].get("claimId")}
            if label in UNRESOLVED and gold_index not in used_gold:
                unresolved_golds.add(gold_index)
        elif any(span in " ".join(_spans(gold)) or " ".join(_spans(gold)) in span for gold in golds for span in _spans(pred)):
            assigned[pred_index] = {"label": "NEEDS_ADJUDICATION", "goldIndex": None, "goldId": None}
        else:
            omissions.append(pred_index)
            assigned[pred_index] = {"label": "GOLD_OMISSION", "goldIndex": None, "goldId": None}
    missed = [index for index in range(len(golds)) if index not in used_gold]
    true_positive = [index for index, item in assigned.items() if item["label"] == EQUIVALENT]
    false_positive = [index for index, item in assigned.items() if item["label"] == "MODEL_ERROR"]
    return {
        "assigned": assigned,
        "truePositive": true_positive,
        "falsePositive": false_positive,
        "falseNegative": missed,
        "duplicates": duplicates,
        "goldOmissions": omissions,
        "unresolvedGoldIndexes": sorted(unresolved_golds),
    }


def micro_metrics(samples: list[dict]) -> dict:
    tp = fp = fn = unresolved_pred = schema = gold_error = omission = duplicate = 0
    unresolved_gold = 0
    for sample in samples:
        tp += len(sample["truePositive"])
        fp += len(sample["falsePositive"])
        fn += len(sample["falseNegative"])
        duplicate += len(sample["duplicates"])
        omission += len(sample["goldOmissions"])
        for item in sample["assigned"].values():
            if item["label"] in UNRESOLVED:
                unresolved_pred += 1
            if item["label"] == "SCHEMA_AMBIGUITY":
                schema += 1
            if item["label"] == "GOLD_ERROR":
                gold_error += 1
        unresolved_gold += len(sample.get("unresolvedGoldIndexes") or [])
    decided = tp + fp
    precision = None if decided == 0 else tp / decided
    recall = None if tp + fn == 0 else tp / (tp + fn)
    f1 = None
    if precision is not None and recall is not None and precision + recall:
        f1 = 2 * precision * recall / (precision + recall)
    low_p_denom = tp + fp + unresolved_pred
    low_r_denom = tp + fn
    recall_lift = min(unresolved_gold, fn)
    return {
        "truePositive": tp,
        "falsePositive": fp,
        "falseNegative": fn,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "duplicateClaims": duplicate,
        "goldOmissions": omission,
        "goldErrors": gold_error,
        "schemaAmbiguity": schema,
        "unresolvedPredictions": unresolved_pred,
        "unresolvedGoldMarkers": unresolved_gold,
        "precisionLow": None if low_p_denom == 0 else tp / low_p_denom,
        "precisionHigh": None if low_p_denom == 0 else (tp + unresolved_pred) / low_p_denom,
        "recallLow": None if low_r_denom == 0 else tp / low_r_denom,
        "recallHigh": None if low_r_denom == 0 else (tp + recall_lift) / low_r_denom,
        "coverage": None,
    }
