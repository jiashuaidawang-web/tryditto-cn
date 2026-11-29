"""Research snapshot. Unverified model output and synthetic review stay out of real authorization."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta

from experiment.dictionary_validate import load_dictionary
from experiment.lite import SCHEMA_VERSION

PROVENANCE = {"DETERMINISTIC", "AI_CANDIDATE", "REVIEWED_SYNTHETIC"}
FIELDS = (
    "snapshotId",
    "ownerId",
    "revision",
    "schemaVersion",
    "dictionaryVersion",
    "policyVersion",
    "consentVersion",
    "purpose",
    "verifiedClaimRefs",
    "authorizedProjections",
    "unresolvedSemanticRefs",
    "criticalPendingRestrictions",
    "unknownRequiredFacts",
    "sourceDigest",
    "eligibilityStatus",
    "reasonCodes",
    "provenance",
    "asOf",
    "expiresAt",
)


def _expires(as_of: str) -> str:
    start = datetime.fromisoformat(as_of if "T" in as_of else as_of + "T00:00:00")
    return (start + timedelta(hours=24)).isoformat()


def _digest(payload: dict) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _verified(record: dict, provenance: str) -> bool:
    if provenance != "DETERMINISTIC" or record.get("sourceClass") != "DETERMINISTIC":
        return False
    if record.get("verification") != "OPTION_SELECTED":
        return False
    if record.get("protectiveHold") or record.get("sensitiveIsolated"):
        return False
    return bool(record.get("reliableValueState") or record.get("canonicalAccepted"))


def build_snapshot(
    owner_id: str,
    purpose: str,
    as_of: str,
    source_revision: str,
    policy_version: str,
    provenance: str,
    records: list[dict],
    consent_version: str = "NONE",
) -> dict:
    if provenance not in PROVENANCE:
        raise ValueError("provenance must be DETERMINISTIC, AI_CANDIDATE, or REVIEWED_SYNTHETIC")
    if not owner_id or not purpose or not source_revision or not policy_version:
        raise ValueError("snapshot identity fields are required")
    if consent_version in {"USER_CONFIRMED", "ACTIVE"}:
        raise ValueError("consent version cannot be an authority flag")
    classes = {record.get("sourceClass") for record in records}
    if classes - {provenance}:
        raise ValueError("one snapshot cannot mix provenance classes")
    consent = "SYNTHETIC_NONE" if provenance == "REVIEWED_SYNTHETIC" else consent_version or "NONE"
    holds = [
        {"localId": record["localId"], "reasonCode": "PROTECTIVE_HOLD"}
        for record in records
        if record.get("protectiveHold")
    ]
    unknowns = [
        {"localId": record["localId"], "statement": record.get("statement")}
        for record in records
        if record.get("unknownRequired")
    ]
    verified = [record["localId"] for record in records if _verified(record, provenance)]
    blocked = bool(holds or unknowns or any(record.get("withheldRequired") for record in records))
    authorized = []
    if provenance == "DETERMINISTIC" and not blocked:
        authorized = [
            {"localId": record["localId"], "purpose": purpose}
            for record in records
            if _verified(record, provenance) and record.get("canonicalAccepted") and not record.get("sensitiveIsolated")
        ]
    if provenance == "AI_CANDIDATE":
        unresolved = [record["localId"] for record in records]
        verified = []
        authorized = []
    elif provenance == "REVIEWED_SYNTHETIC":
        unresolved = []
        verified = [record["localId"] for record in records if record.get("verification") == "REVIEWED"]
        authorized = []
    else:
        unresolved = [record["localId"] for record in records if record["localId"] not in verified]
    reasons = []
    if holds:
        reasons.append("PROTECTIVE_HOLD")
    if unknowns:
        reasons.append("UNKNOWN_CRITICAL")
    if any(record.get("withheldRequired") for record in records):
        reasons.append("WITHHELD_REQUIRED")
    if provenance == "AI_CANDIDATE":
        reasons.append("UNVERIFIED_MODEL_OUTPUT")
    if provenance == "REVIEWED_SYNTHETIC":
        reasons.append("SYNTHETIC_NOT_REAL_AUTHORIZATION")
    reasons.append("RESEARCH_INTERFACE_NO_PUBLICATION")
    if holds:
        eligibility = "BLOCKED"
    elif unknowns or any(record.get("withheldRequired") for record in records):
        eligibility = "NEED_CLARIFICATION"
    else:
        eligibility = "RESEARCH_ONLY"
    body = {
        "ownerId": owner_id,
        "purpose": purpose,
        "asOf": as_of,
        "sourceRevision": source_revision,
        "policyVersion": policy_version,
        "provenance": provenance,
        "records": records,
    }
    digest = _digest(body)
    snapshot = {
        "snapshotId": "snap-" + digest[:16],
        "ownerId": owner_id,
        "revision": source_revision,
        "schemaVersion": SCHEMA_VERSION,
        "dictionaryVersion": load_dictionary()["version"],
        "policyVersion": policy_version,
        "consentVersion": consent,
        "purpose": purpose,
        "verifiedClaimRefs": verified,
        "authorizedProjections": authorized,
        "unresolvedSemanticRefs": unresolved,
        "criticalPendingRestrictions": holds,
        "unknownRequiredFacts": unknowns,
        "sourceDigest": digest,
        "eligibilityStatus": eligibility,
        "reasonCodes": reasons,
        "provenance": provenance,
        "asOf": as_of,
        "expiresAt": _expires(as_of),
        "publishesMatch": False,
    }
    missing = [key for key in FIELDS if key not in snapshot]
    if missing:
        raise ValueError("snapshot contract missing " + ",".join(missing))
    return snapshot
