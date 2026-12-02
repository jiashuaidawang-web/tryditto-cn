"""B05-02 versioned snapshot and utility identifiers.

Does not rewrite historical B05-01 IDs. New IDs bind content digests.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone

from decision_b05.constants import MAPPING_VERSION


def digest(payload) -> str:
    blob = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def feature_content_digest(features: list[dict]) -> str:
    rows = []
    for item in features:
        rows.append(
            {
                "dimension": item.get("dimension"),
                "scope": item.get("scope"),
                "status": item.get("status"),
                "value": item.get("value"),
                "evidenceRefs": item.get("evidenceRefs") or [],
                "provenance": item.get("provenance"),
            }
        )
    rows.sort(key=lambda row: (row["dimension"], row["scope"] or ""))
    return digest(rows)


def policy_config_digest(policy: dict) -> str:
    return digest({"policyId": policy.get("policyId"), "weights": policy.get("weights"), "version": policy.get("policyVersion")})


def versioned_feature_snapshot_id(
    *,
    pair_id: str,
    direction: str,
    purpose: str,
    snapshot_revision_owner: str,
    snapshot_revision_candidate: str,
    feature_content_digest_value: str,
    assessment_digest: str,
    mapping_version: str = MAPPING_VERSION,
) -> str:
    body = {
        "pairId": pair_id,
        "direction": direction,
        "purpose": purpose,
        "snapshotRevisionOwner": snapshot_revision_owner,
        "snapshotRevisionCandidate": snapshot_revision_candidate,
        "featureContentDigest": feature_content_digest_value,
        "assessmentDigest": assessment_digest,
        "mappingVersion": mapping_version,
        "schema": "b05-02-feature-snapshot-id-0.1",
    }
    return f"fs2__{digest(body)[:24]}"


def versioned_directional_utility_id(
    *,
    pair_id: str,
    direction: str,
    purpose: str,
    feature_snapshot_id: str,
    policy_version: str,
    policy_config_digest_value: str,
    mapping_version: str,
    run_identity: str,
) -> str:
    body = {
        "pairId": pair_id,
        "direction": direction,
        "purpose": purpose,
        "featureSnapshotId": feature_snapshot_id,
        "policyVersion": policy_version,
        "policyConfigDigest": policy_config_digest_value,
        "mappingVersion": mapping_version,
        "runIdentity": run_identity,
        "schema": "b05-02-directional-utility-id-0.1",
    }
    return f"du2__{digest(body)[:24]}"


def evidence_content_digest(features: list[dict]) -> str:
    refs = []
    for item in features:
        for ref in item.get("evidenceRefs") or []:
            refs.append({"ref": ref, "dimension": item.get("dimension"), "scope": item.get("scope"), "value": item.get("value"), "status": item.get("status")})
    refs.sort(key=lambda row: (row["ref"], row["dimension"], row["scope"] or ""))
    return digest(refs)


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_time(value: str | None):
    if not value:
        return None
    # revision strings must not be treated as timestamps
    if value.startswith("snap-"):
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))
