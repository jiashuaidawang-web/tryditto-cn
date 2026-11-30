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


def macro_average(metrics: list[dict]) -> dict:
    usable = [item["value"] for item in metrics if item.get("status") == "OK" and item.get("value") is not None]
    unresolved = sum(1 for item in metrics if item.get("status") == "UNRESOLVED")
    if not usable:
        return _result("UNRESOLVED" if unresolved else "NOT_APPLICABLE", unresolvedUsers=unresolved, averagedUsers=0)
    return _result("OK", sum(usable) / len(usable), averagedUsers=len(usable), unresolvedUsers=unresolved)


def micro_recall(rows: list[dict]) -> dict:
    """rows contain hits and relevant counts for users that have a positive reference."""
    considered = [row for row in rows if row.get("relevant", 0) > 0]
    if not considered:
        return _result("UNRESOLVED", reason="no positive reference")
    hits = sum(row["hits"] for row in considered)
    relevant = sum(row["relevant"] for row in considered)
    return _result("OK", hits / relevant, hits=hits, relevant=relevant, users=len(considered))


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
