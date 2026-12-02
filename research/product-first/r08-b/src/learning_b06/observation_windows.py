"""Per-target observation windows and maturity. Prefrozen synthetic durations."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from learning_b06.b06_02_constants import WINDOWS
from learning_b06.versioning import digest, with_gate_flags


def _parse(ts: str) -> datetime:
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def _fmt(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def build_window(
    *,
    window_id: str,
    window_type: str,
    start_at: str,
    matching_decision_id: str,
    subject_user_id: str,
) -> dict:
    spec = WINDOWS[window_type]
    start = _parse(start_at)
    end = start + timedelta(hours=spec["hours"])
    body = {
        "observationWindowId": window_id,
        "windowType": window_type,
        "definitionVersion": spec["definitionVersion"],
        "windowStart": start_at,
        "windowEnd": _fmt(end),
        "durationHours": spec["hours"],
        "matchingDecisionId": matching_decision_id,
        "subjectUserId": subject_user_id,
        "productionDurationLocked": False,
    }
    row = with_gate_flags(body)
    row["contentDigest"] = digest({k: row[k] for k in row if k != "contentDigest"})
    return row


def maturity_for_window(*, window: dict, as_of: str, outcome_observed: bool, consent_active: bool) -> dict:
    if not consent_active:
        return {"maturity": "CENSORED", "labelHint": "CENSORED", "reason": "CONSENT_REVOKED_OR_MISSING"}
    if as_of < window["windowEnd"] and not outcome_observed:
        return {"maturity": "IMMATURE", "labelHint": "IMMATURE", "reason": "WINDOW_OPEN"}
    if outcome_observed:
        return {"maturity": "MATURE", "labelHint": None, "reason": "OUTCOME_OBSERVED"}
    if as_of >= window["windowEnd"]:
        return {"maturity": "MATURE", "labelHint": "UNKNOWN", "reason": "WINDOW_CLOSED_NO_OUTCOME"}
    return {"maturity": "IMMATURE", "labelHint": "IMMATURE", "reason": "DEFAULT"}
