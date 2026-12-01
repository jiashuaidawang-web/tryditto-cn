"""Retrieval metrics for candidate discovery.

The evaluator receives explicit rankings and references. It does not open the
development population or the reference files, and it does not invent a score
when the reference itself is missing.
"""

from __future__ import annotations

import math
import time


def _result(status: str, value: float | None = None, **extra) -> dict:
    payload = {"status": status, "value": value}
    payload.update(extra)
    return payload


def _top(ranked: list, k: int) -> list:
    seen = []
    for item in ranked:
        if item in seen:
            continue
        seen.append(item)
        if len(seen) == k:
            break
    return seen


def recall_at_k(ranked: list | None, relevant: list | None, k: int) -> dict:
    if relevant is None or ranked is None or k < 1:
        return _result("NOT_APPLICABLE")
    if len(relevant) == 0:
        return _result("UNRESOLVED", reason="no positive reference")
    hits = len(set(_top(ranked, k)) & set(relevant))
    return _result("OK", hits / len(relevant), hits=hits, relevant=len(relevant), k=k)


def precision_at_k(ranked: list | None, relevant: list | None, k: int) -> dict:
    """Denominator is the number of distinct returned candidates, never padded to K."""
    if relevant is None or ranked is None or k < 1:
        return _result("NOT_APPLICABLE")
    if len(relevant) == 0:
        return _result("UNRESOLVED", reason="no positive reference")
    top = _top(ranked, k)
    if not top:
        return _result("UNRESOLVED", reason="empty ranking")
    hits = len(set(top) & set(relevant))
    return _result("OK", hits / len(top), hits=hits, returned=len(top), k=k, denominator="returned_not_padded")


def ndcg_at_k(ranked: list | None, grades: dict | None, k: int, *, trusted: bool) -> dict:
    """Grade divided by log2(rank + 1), rank starting at 1. Untrusted grades are not scored."""
    if not trusted:
        return _result("NOT_APPLICABLE", reason="grade is not an independent trusted reference")
    if grades is None or ranked is None or k < 1:
        return _result("NOT_APPLICABLE")
    if not grades:
        return _result("UNRESOLVED", reason="no graded reference")
    top = _top(ranked, k)

    def dcg(items: list) -> float:
        total = 0.0
        for index, item in enumerate(items, start=1):
            total += grades.get(item, 0) / math.log2(index + 1)
        return total

    ideal = sorted(grades, key=lambda item: (-grades[item], str(item)))[:k]
    ideal_dcg = dcg(ideal)
    if ideal_dcg == 0:
        return _result("UNRESOLVED", reason="ideal gain is zero")
    return _result("OK", dcg(top) / ideal_dcg, k=k)


def mutual_recall_at_k(rankings: dict | None, mutual_pairs: list | None, k: int) -> dict:
    if rankings is None or mutual_pairs is None or k < 1:
        return _result("NOT_APPLICABLE")
    if len(mutual_pairs) == 0:
        return _result("UNRESOLVED", reason="no mutual positive reference")
    hits = 0
    for left, right in mutual_pairs:
        if right in _top(rankings.get(left, []), k) and left in _top(rankings.get(right, []), k):
            hits += 1
    return _result("OK", hits / len(mutual_pairs), hits=hits, relevant=len(mutual_pairs), k=k)


def labeled_recall_at_k(ranked: list | None, labeled_relevant: list | None, k: int) -> dict:
    return recall_at_k(ranked, labeled_relevant, k)


def eligibility_violation(returned: list | None, eligible: set | None) -> dict:
    if returned is None or eligible is None:
        return _result("NOT_APPLICABLE")
    distinct = _top(returned, len(returned) or 1)
    if not returned:
        return _result("NOT_APPLICABLE", reason="no returned candidate")
    leaked = [item for item in distinct if item not in eligible]
    return _result("OK", len(leaked) / len(distinct), leaked=len(leaked), returned=len(distinct))


def unknown_leakage(returned: list | None, unknown_ids: set | None, confirmed_flags: dict | None) -> dict:
    """Unknown shared intention must not be returned as a confirmed willingness."""
    if returned is None or unknown_ids is None or confirmed_flags is None:
        return _result("NOT_APPLICABLE")
    if not returned:
        return _result("NOT_APPLICABLE", reason="no returned candidate")
    distinct = _top(returned, len(returned) or 1)
    leaked = [
        item for item in distinct
        if item in unknown_ids and confirmed_flags.get(item) is True
    ]
    return _result("OK", len(leaked) / len(distinct), leaked=len(leaked), returned=len(distinct))


def candidate_coverage(returned: list | None, eligible: set | None) -> dict:
    if returned is None or eligible is None:
        return _result("NOT_APPLICABLE")
    if len(eligible) == 0:
        return _result("UNRESOLVED", reason="empty eligible space")
    found = len(set(_top(returned, len(returned) or 1)) & set(eligible))
    return _result("OK", found / len(eligible), found=found, eligible=len(eligible))


def reduction_ratio(kept: int | None, base: int | None) -> dict:
    if kept is None or base is None:
        return _result("NOT_APPLICABLE")
    if base == 0:
        return _result("UNRESOLVED", reason="empty base")
    return _result("OK", 1 - (kept / base), kept=kept, base=base)


def latency_ms(function) -> dict:
    started = time.perf_counter()
    function()
    elapsed = (time.perf_counter() - started) * 1000
    return _result("OK", elapsed, unit="ms", externalModelCalls=0)


def cost_report() -> dict:
    return {
        "status": "NO_EXTERNAL_CALL",
        "value": 0,
        "externalModelCalls": 0,
        "externalEmbeddingCalls": 0,
        "currency": None,
    }


def end_to_end_known_positive_recall(ranked: list | None, judgments: dict | None, k: int) -> dict:
    """Empty rankings count as recall zero when a known positive exists.

    judged_at_k and the frozen C02.1 macro stay unchanged. This is the
    next-stage denominator, not a replacement for the historical one.
    """
    metric = judged_at_k(ranked, judgments, k)
    positives = [item for item, value in (judgments or {}).items() if value == "POSITIVE"]
    if metric.get("reason") == "empty ranking" and positives:
        return _result(
            "OK",
            0.0,
            reason="empty ranking counts as a miss",
            hits=0,
            relevant=len(positives),
            misses=len(positives),
        )
    recall = metric.get("knownPositiveRecall")
    if isinstance(recall, dict):
        return recall
    return metric


def macro_average(metrics: list[dict]) -> dict:
    usable = [item["value"] for item in metrics if item.get("status") == "OK" and item.get("value") is not None]
    unresolved = sum(1 for item in metrics if item.get("status") == "UNRESOLVED")
    if not usable:
        return _result("UNRESOLVED" if unresolved else "NOT_APPLICABLE", unresolvedUsers=unresolved, averagedUsers=0)
    return _result("OK", sum(usable) / len(usable), averagedUsers=len(usable), unresolvedUsers=unresolved)


KNOWN_REFERENCE_LABELS = frozenset({"POSITIVE", "NEGATIVE", "AMBIGUOUS", "UNJUDGED"})


def invalid_reference_labels(judgments: dict | None) -> list[str]:
    if not isinstance(judgments, dict):
        return ["JUDGMENTS_MISSING"]
    return sorted({str(value) for value in judgments.values() if value not in KNOWN_REFERENCE_LABELS})


def complete_precision_scope(slices: list[dict], k: int) -> dict:
    """Scope-level precision. Unresolved slices stay in the decision.

    A macro average that drops UNRESOLVED slices is not complete precision.
    """
    invalid = []
    ambiguous = 0
    unjudged = 0
    positive = 0
    negative = 0
    binary_hits = 0
    binary_denominator = 0
    participating = 0
    excluded = 0
    returned = 0
    ratios = []
    for item in slices:
        bad = invalid_reference_labels(item.get("judgments"))
        if bad:
            invalid.extend(bad)
            continue
        judgments = item["judgments"]
        top = _top(item.get("ranked") or [], k)
        returned += len(top)
        labels = [judgments.get(name, "UNJUDGED") for name in top]
        ambiguous += sum(label == "AMBIGUOUS" for label in labels)
        unjudged += sum(label == "UNJUDGED" for label in labels)
        pos = sum(label == "POSITIVE" for label in labels)
        neg = sum(label == "NEGATIVE" for label in labels)
        positive += pos
        negative += neg
        if pos + neg:
            participating += 1
            binary_hits += pos
            binary_denominator += pos + neg
            ratios.append(pos / (pos + neg))
        else:
            excluded += 1
    coverage = None if returned == 0 else (positive + negative + ambiguous) / returned
    binary_micro = _result(
        "OK" if binary_denominator else "UNRESOLVED",
        (binary_hits / binary_denominator) if binary_denominator else None,
        hits=binary_hits,
        denominator=binary_denominator,
    )
    binary_macro = _result(
        "OK" if ratios else "UNRESOLVED",
        (sum(ratios) / len(ratios)) if ratios else None,
        averagedSlices=participating,
        excludedSlices=excluded,
    )
    incomplete = bool(ambiguous or unjudged or invalid)
    if invalid:
        complete = _result("INVALID_REFERENCE", reason="unknown reference label", invalidLabels=sorted(set(invalid)))
    elif incomplete:
        complete = _result("UNRESOLVED", reason="scope contains AMBIGUOUS or UNJUDGED", value=None)
    elif binary_denominator:
        complete = _result("OK", binary_hits / binary_denominator, hits=binary_hits, denominator=binary_denominator)
    else:
        complete = _result("UNRESOLVED", reason="no positive or negative candidate")
    return {
        "completePrecision": complete,
        "binaryPrecisionMacro": binary_macro,
        "binaryPrecisionMicro": binary_micro,
        "positiveCount": positive,
        "negativeCount": negative,
        "ambiguousCount": ambiguous,
        "unjudgedCount": unjudged,
        "binaryDenominator": binary_denominator,
        "macroParticipatingSlices": participating,
        "excludedSlices": excluded,
        "labelCoverage": coverage,
        "returned": returned,
        "publishesMatch": False,
    }


def micro_recall(rows: list[dict]) -> dict:
    """rows contain hits and relevant counts for users that have a positive reference."""
    considered = [row for row in rows if row.get("relevant", 0) > 0]
    if not considered:
        return _result("UNRESOLVED", reason="no positive reference")
    hits = sum(row["hits"] for row in considered)
    relevant = sum(row["relevant"] for row in considered)
    return _result("OK", hits / relevant, hits=hits, relevant=relevant, users=len(considered))


def judged_at_k(ranked: list | None, judgments: dict | None, k: int) -> dict:
    """Known-positive recall and binary precision.

    POSITIVE is a known positive. NEGATIVE is a known negative.
    AMBIGUOUS and UNJUDGED are reported separately. Neither enters
    binary judged precision. Missing ids are UNJUDGED.
    Complete precision stays unresolved while any returned candidate is
    ambiguous or unjudged. Binary precision is unresolved when the prefix
    contains neither a positive nor a negative.
    """
    if ranked is None or judgments is None or k < 1:
        return _result("NOT_APPLICABLE")
    top = _top(ranked, k)
    positives = [item for item, value in judgments.items() if value == "POSITIVE"]

    def label(item: str) -> str:
        return judgments.get(item, "UNJUDGED")

    def pack(reason: str) -> dict:
        known = _result(
            "UNRESOLVED",
            reason=reason,
            hits=0,
            relevant=len(positives),
            misses=len(positives),
        )
        unresolved = _result("UNRESOLVED", reason=reason)
        return {
            "status": "UNRESOLVED",
            "reason": reason,
            "knownPositiveRecall": known,
            "binaryJudgedPrecision": unresolved,
            "binaryJudgedCount": 0,
            "ambiguousAtK": unresolved,
            "unjudgedAtK": unresolved,
            "judgedPrecision": unresolved,
            "completePrecision": unresolved,
            "knownPositiveMisses": len(positives),
            "k": k,
        }

    if not top:
        return pack("empty ranking")

    hits = [item for item in top if label(item) == "POSITIVE"]
    negatives = [item for item in top if label(item) == "NEGATIVE"]
    ambiguous = [item for item in top if label(item) == "AMBIGUOUS"]
    unjudged = [item for item in top if label(item) == "UNJUDGED"]
    binary_count = len(hits) + len(negatives)
    known = _result(
        "OK" if positives else "UNRESOLVED",
        (len(hits) / len(positives)) if positives else None,
        reason=None if positives else "no known positive",
        hits=len(hits),
        relevant=len(positives),
        misses=len(set(positives) - set(top)),
    )
    binary_precision = _result(
        "OK" if binary_count else "UNRESOLVED",
        (len(hits) / binary_count) if binary_count else None,
        reason=None if binary_count else "no positive or negative candidate in the prefix",
        hits=len(hits),
        negative=len(negatives),
        binaryJudged=binary_count,
    )
    incomplete = bool(ambiguous or unjudged)
    return {
        "status": "OK",
        "knownPositiveRecall": known,
        "binaryJudgedPrecision": binary_precision,
        "binaryJudgedCount": binary_count,
        "ambiguousAtK": _result("OK", len(ambiguous) / len(top), ambiguous=len(ambiguous), returned=len(top)),
        "unjudgedAtK": _result("OK", len(unjudged) / len(top), unjudged=len(unjudged), returned=len(top)),
        "judgedPrecision": binary_precision,
        "completePrecision": _result("UNRESOLVED", reason="prefix contains AMBIGUOUS or UNJUDGED candidates") if incomplete else binary_precision,
        "knownPositiveMisses": known["misses"] if positives else None,
        "k": k,
    }


def directional_recall_at_k(ranked: list | None, judgments: dict | None, k: int) -> dict:
    """SUPPORTED is the only directional positive. CONFLICT and UNKNOWN are not misses of a positive."""
    if judgments is None:
        return _result("NOT_APPLICABLE")
    positives = [item for item, value in judgments.items() if value == "SUPPORTED"]
    return recall_at_k(ranked, positives, k)


def duplicate_candidate_count(ranked: list | None) -> dict:
    if ranked is None:
        return _result("NOT_APPLICABLE")
    return _result("OK", len(ranked) - len(set(ranked)), returned=len(ranked), distinct=len(set(ranked)))


def user_coverage(users_with_results: int | None, users_with_eligible: int | None) -> dict:
    if users_with_results is None or users_with_eligible is None:
        return _result("NOT_APPLICABLE")
    if users_with_eligible == 0:
        return _result("UNRESOLVED", reason="no user has an eligible candidate")
    return _result("OK", users_with_results / users_with_eligible, users=users_with_results, eligibleUsers=users_with_eligible)


def relationship_coverage(returned_pairs: int | None, eligible_pairs: int | None) -> dict:
    if returned_pairs is None or eligible_pairs is None:
        return _result("NOT_APPLICABLE")
    if eligible_pairs == 0:
        return _result("UNRESOLVED", reason="empty eligible relationship space")
    return _result("OK", returned_pairs / eligible_pairs, returnedPairs=returned_pairs, eligiblePairs=eligible_pairs)


def by_relation_type(ranked: list, references: list[dict] | None, k: int) -> dict:
    if references is None:
        return {"status": "NOT_APPLICABLE", "types": {}}
    grouped = {}
    for item in references:
        grouped.setdefault(item["type"], []).append(item["id"])
    return {
        "status": "OK",
        "types": {name: recall_at_k(ranked, ids, k) for name, ids in sorted(grouped.items())},
    }
