"""Stable digests and versioned identifiers for B06-01."""

from __future__ import annotations

import hashlib
import json
from copy import deepcopy
from datetime import datetime, timezone


def digest(payload) -> str:
    blob = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def short_digest(payload, n: int = 16) -> str:
    return digest(payload)[:n]


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_time(value: str | None):
    if not value:
        return None
    if value.startswith("snap-"):
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def clone(obj):
    return deepcopy(obj)


def with_gate_flags(row: dict) -> dict:
    out = dict(row)
    out.setdefault("publishesMatch", False)
    out.setdefault("finalRecommendation", False)
    out.setdefault("usableAsTrainingData", False)
    out.setdefault("synthetic", True)
    return out
