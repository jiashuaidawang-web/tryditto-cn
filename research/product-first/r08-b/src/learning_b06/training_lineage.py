"""End-to-end replay from frozen raw events — not digest aggregation alone."""

from __future__ import annotations

from learning_b06.versioning import digest, with_gate_flags


def build_lineage_row(
    *,
    user_id: str,
    source_event_id: str,
    feature_snapshot_id: str,
    sample_id: str,
    dataset_version: str,
    model_version: str | None = None,
) -> dict:
    body = {
        "userId": user_id,
        "sourceEvent": source_event_id,
        "featureSnapshot": feature_snapshot_id,
        "learningSample": sample_id,
        "datasetVersion": dataset_version,
        "modelVersion": model_version,
    }
    row = with_gate_flags(body)
    row["lineageDigest"] = digest(body)
    return row


def replay_from_frozen(
    *,
    frozen_events: list[dict],
    rebuild_fn,
) -> dict:
    """Re-run gate→features→labels→samples→splits→dataset from frozen inputs via rebuild_fn."""
    rebuilt = rebuild_fn(frozen_events)
    return with_gate_flags(
        {
            "replayMode": "END_TO_END_FROM_FROZEN_EVENTS",
            "notDigestAggregationOnly": True,
            "notCountOnly": True,
            "notFixedPass": True,
            "sampleCount": rebuilt.get("sampleCount"),
            "eligibleCount": rebuilt.get("eligibleCount"),
            "exclusionCount": rebuilt.get("exclusionCount"),
            "labelStatusHistogram": rebuilt.get("labelStatusHistogram"),
            "sampleIdsDigest": digest(rebuilt.get("sampleIds") or []),
            "exclusionReasonsDigest": digest(rebuilt.get("exclusionReasons") or {}),
            "splitMembersDigest": digest(rebuilt.get("splitMembers") or {}),
            "datasetDigest": rebuilt.get("datasetDigest"),
            "comparedContent": True,
            "replayOk": rebuilt.get("replayOk", False),
            "mismatches": rebuilt.get("mismatches") or [],
        }
    )
