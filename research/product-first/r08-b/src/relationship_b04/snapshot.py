"""Research snapshot adapter for relationship experiments.

Deterministic questionnaire facts and reviewed synthetic knowledge may be
projected here. Model candidates and synthetic consent stay out of verified
knowledge and out of real user authorization.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone

from relationship_b04 import DICTIONARY_VERSION, POLICY_VERSION, SCHEMA_VERSION

ACCEPTED_PROVENANCE = {"REVIEWED_SYNTHETIC", "DETERMINISTIC_QUESTIONNAIRE"}
QUARANTINE_PROVENANCE = "AI_CANDIDATE"
ACCEPTED_CONSENT = {"SYNTHETIC_RESEARCH", "DETERMINISTIC_QUESTIONNAIRE"}
REVOCATION_CONSENT = {"REVOKED", "WITHDRAWN"}
RECOMMENDABLE_STATUS = "RESEARCH_VALID"
RECOGNIZED_HELD_STATUS = {"NEED_CLARIFICATION", "BLOCKED", "EXPIRED", "NOT_SATISFIED"}
EXPECTED_CONSENT = {
    "REVIEWED_SYNTHETIC": "SYNTHETIC_RESEARCH",
    "DETERMINISTIC_QUESTIONNAIRE": "DETERMINISTIC_QUESTIONNAIRE",
}
REQUIRED_FIELDS = (
    "ownerId",
    "snapshotRevision",
    "purpose",
    "authorizedResearchClaims",
    "evidenceRefs",
    "criticalUnknowns",
    "pendingRestrictions",
    "eligibilityReceipt",
    "schemaVersion",
    "dictionaryVersion",
    "policyVersion",
    "consentContext",
    "sourceDigest",
    "asOf",
    "expiresAt",
    "provenance",
)


def _digest(payload: dict) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def parse_research_time(value: object) -> datetime | None:
    """Parse the ISO forms used by the frozen research fixtures."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is not None:
        return parsed.astimezone(timezone.utc).replace(tzinfo=None)
    return parsed


def time_window_problems(as_of: object, expires_at: object, now: object) -> list[str]:
    start = parse_research_time(as_of)
    end = parse_research_time(expires_at)
    current = parse_research_time(now)
    if start is None or end is None or current is None:
        return ["TIME_INVALID"]
    found = []
    if start > current:
        found.append("NOT_YET_EFFECTIVE")
    if end <= current:
        found.append("EXPIRED")
    return found


def _parse(value: str) -> datetime:
    parsed = parse_research_time(value)
    if parsed is None:
        raise ValueError("invalid research time")
    return parsed


def build_research_snapshot(
    *,
    owner_id: str,
    snapshot_revision: str,
    purpose: str,
    as_of: str,
    expires_at: str,
    provenance: str,
    claims: list[dict],
    evidence_refs: list[dict] | None = None,
    critical_unknowns: list[dict] | None = None,
    consent_kind: str | None = None,
    real_user_authorization: bool = False,
    dictionary_version: str = DICTIONARY_VERSION,
    policy_version: str = POLICY_VERSION,
) -> dict:
    if not owner_id or not snapshot_revision or not purpose or not as_of or not expires_at:
        raise ValueError("snapshot identity fields are required")
    if provenance not in ACCEPTED_PROVENANCE | {QUARANTINE_PROVENANCE}:
        raise ValueError("provenance must be REVIEWED_SYNTHETIC, DETERMINISTIC_QUESTIONNAIRE, or quarantined AI_CANDIDATE")
    if dictionary_version != DICTIONARY_VERSION or policy_version != POLICY_VERSION:
        raise ValueError("snapshot protocol versions are not the B04-F01 research versions")
    try:
        if _parse(expires_at) <= _parse(as_of):
            raise ValueError("expiresAt must be later than asOf")
    except ValueError as error:
        raise ValueError("snapshot times must be ISO datetimes and expiresAt must be later than asOf") from error

    quarantined = provenance == QUARANTINE_PROVENANCE
    attempted_real_authorization = real_user_authorization is True
    restrictions = []
    unknowns = []
    if quarantined:
        restrictions.append({
            "code": "UNVERIFIED_MODEL_OUTPUT",
            "detail": "AI_CANDIDATE 没有可安全投影的标准知识。",
        })
    if attempted_real_authorization:
        restrictions.append({
            "code": "SYNTHETIC_CANNOT_MINT_REAL_AUTHORIZATION",
            "detail": "合成或研究资格不能写成真实用户授权。",
        })
    classes = {claim.get("provenance") for claim in claims}
    if not quarantined and classes - {provenance}:
        raise ValueError("one research snapshot cannot mix provenance classes")

    authorized = []
    kept_evidence = []
    if not quarantined:
        for claim in claims:
            claim_owner = claim.get("ownerId")
            verified = claim.get("verification") in {"REVIEWED", "OPTION_SELECTED"}
            if claim_owner != owner_id or not verified or claim.get("provenance") != provenance:
                restrictions.append({
                    "code": "CROSS_USER_EVIDENCE" if claim_owner != owner_id else "CLAIM_NOT_RESEARCH_VERIFIED",
                    "claimId": claim.get("claimId"),
                    "ownerId": claim_owner,
                })
                continue
            record = {
                "claimId": claim["claimId"],
                "ownerId": owner_id,
                "objectCode": claim.get("objectCode"),
                "provenance": provenance,
            }
            # Optional content bindings participate in the snapshot digest.
            # Historical F01 and C01 claims omit them, so those digests stay put.
            # The digest correlates research content. It is not an authorization signature.
            for key in ("contentDigest", "evidenceDigest", "evidenceContentDigest"):
                if key in claim:
                    record[key] = claim[key]
            authorized.append(record)
        for ref in evidence_refs or []:
            if ref.get("ownerId") != owner_id and ref.get("role") != "CANDIDATE_EVIDENCE":
                restrictions.append({
                    "code": "CROSS_USER_EVIDENCE",
                    "ref": ref.get("ref"),
                    "ownerId": ref.get("ownerId"),
                })
                continue
            kept_evidence.append({
                "ref": ref.get("ref"),
                "ownerId": ref.get("ownerId"),
                "role": ref.get("role"),
            })
    for unknown in critical_unknowns or []:
        if unknown.get("critical") is not True:
            raise ValueError("criticalUnknowns entries must be marked critical")
        unknowns.append({
            "code": unknown.get("code"),
            "critical": True,
            "statement": unknown.get("statement"),
        })

    kind = consent_kind or ("DETERMINISTIC_QUESTIONNAIRE" if provenance == "DETERMINISTIC_QUESTIONNAIRE" else "SYNTHETIC_RESEARCH")
    if kind in {"REAL_USER", "PRODUCTION", "USER_CONFIRMED", "ACTIVE"}:
        restrictions.append({
            "code": "SYNTHETIC_CANNOT_MINT_REAL_AUTHORIZATION",
            "detail": "授权上下文不能使用真实用户或生产授权种类。",
        })
        kind = "SYNTHETIC_RESEARCH"
    consent = {
        "kind": kind,
        "realUserAuthorization": False,
        "policyVersion": POLICY_VERSION,
        "schemaVersion": SCHEMA_VERSION,
        "dictionaryVersion": dictionary_version,
        "statement": "研究用确定性问卷或已复核合成上下文，不是真实用户授权。",
    }
    usable = (
        not quarantined
        and not attempted_real_authorization
        and not unknowns
        and not restrictions
        and bool(authorized)
    )
    receipt_status = "RESEARCH_VALID" if usable else "NEED_CLARIFICATION"
    if quarantined or attempted_real_authorization:
        receipt_status = "BLOCKED"
    receipt_body = {
        "ownerId": owner_id,
        "purpose": purpose,
        "schemaVersion": SCHEMA_VERSION,
        "dictionaryVersion": dictionary_version,
        "policyVersion": POLICY_VERSION,
        "status": receipt_status,
        "realUserAuthorization": False,
        "provenance": provenance,
        "consentKind": consent["kind"],
        "asOf": as_of,
        "expiresAt": expires_at,
    }
    body = {
        "ownerId": owner_id,
        "snapshotRevision": snapshot_revision,
        "purpose": purpose,
        "authorizedResearchClaims": authorized,
        "evidenceRefs": kept_evidence,
        "criticalUnknowns": unknowns,
        "pendingRestrictions": restrictions,
        "eligibilityReceipt": receipt_body,
        "schemaVersion": SCHEMA_VERSION,
        "dictionaryVersion": dictionary_version,
        "policyVersion": POLICY_VERSION,
        "consentContext": consent,
        "asOf": as_of,
        "expiresAt": expires_at,
        "provenance": provenance,
    }
    digest = _digest(body)
    receipt = {
        **receipt_body,
        "receiptId": "receipt-" + digest[:16],
        "boundDigest": digest,
    }
    snapshot = {
        **body,
        "eligibilityReceipt": receipt,
        "sourceDigest": digest,
        "usableForRecommendation": usable,
        "acceptedForRelationshipExperiment": provenance in ACCEPTED_PROVENANCE and not attempted_real_authorization,
        "publishesMatch": False,
        "realPublicationCapability": False,
        "realUserAuthorization": False,
    }
    snapshot["problems"] = validate_research_snapshot(snapshot)
    if snapshot["problems"]:
        snapshot["usableForRecommendation"] = False
    missing = [key for key in REQUIRED_FIELDS if key not in snapshot]
    if missing:
        raise ValueError("snapshot contract missing " + ",".join(missing))
    return snapshot


def embedded_receipt_status_class(status: object) -> str:
    """Classify an embedded receipt status for recommendation use.

    RECOMMENDABLE, REVOKED, HELD, and UNRECOGNIZED are eligibility classes.
    HELD covers recognized states that must not be recommended, including
    NEED_CLARIFICATION and BLOCKED. HELD and UNRECOGNIZED are not structural
    damage; validate_research_snapshot does not report them.
    """
    if status in REVOCATION_CONSENT:
        return "REVOKED"
    if status == RECOMMENDABLE_STATUS:
        return "RECOMMENDABLE"
    if status in RECOGNIZED_HELD_STATUS:
        return "HELD"
    return "UNRECOGNIZED"


def _embedded_consent(receipt: dict) -> object:
    kind = receipt.get("consentKind")
    state = receipt.get("consentState")
    if kind is not None and state is not None and kind != state:
        return ("MISMATCH", kind, state)
    return kind if kind is not None else state


def _consent_problems(provenance: object, consent: dict, receipt: dict) -> list[str]:
    """The embedded receipt must pass authorization on its own."""
    found = []
    context_kind = consent.get("kind")
    kind = receipt.get("consentKind")
    state = receipt.get("consentState")
    status = receipt.get("status")
    if (
        status in REVOCATION_CONSENT
        or kind in REVOCATION_CONSENT
        or state in REVOCATION_CONSENT
        or context_kind in REVOCATION_CONSENT
    ):
        found.append("RECEIPT_REVOKED")
        return found
    embedded = _embedded_consent(receipt)
    embedded_conflict = isinstance(embedded, tuple)
    embedded_consent = None if embedded_conflict else embedded
    if embedded_conflict:
        found.append("CONSENT_MISMATCH")
    if context_kind not in ACCEPTED_CONSENT:
        found.append("CONSENT_UNKNOWN")
    if embedded_consent not in ACCEPTED_CONSENT:
        found.append("RECEIPT_CONSENT_UNKNOWN")
    if context_kind in ACCEPTED_CONSENT and embedded_consent in ACCEPTED_CONSENT and context_kind != embedded_consent:
        found.append("CONSENT_MISMATCH")
    expected = EXPECTED_CONSENT.get(provenance)
    if expected is not None:
        if context_kind in ACCEPTED_CONSENT and context_kind != expected:
            found.append("CONSENT_MISMATCH")
        if embedded_consent in ACCEPTED_CONSENT and embedded_consent != expected:
            found.append("CONSENT_MISMATCH")
    return found


def validate_research_snapshot(snapshot: dict, *, now: str | None = None) -> list[str]:
    problems = []
    for key in REQUIRED_FIELDS:
        if key not in snapshot:
            problems.append("MISSING_" + key)
    if snapshot.get("provenance") not in ACCEPTED_PROVENANCE | {QUARANTINE_PROVENANCE}:
        problems.append("PROVENANCE")
    if snapshot.get("schemaVersion") != SCHEMA_VERSION:
        problems.append("SCHEMA_VERSION")
    if snapshot.get("dictionaryVersion") != DICTIONARY_VERSION:
        problems.append("DICTIONARY_VERSION")
    if snapshot.get("policyVersion") != POLICY_VERSION:
        problems.append("POLICY_VERSION")
    consent = snapshot.get("consentContext") if isinstance(snapshot.get("consentContext"), dict) else {}
    if consent.get("realUserAuthorization") is not False:
        problems.append("REAL_AUTHORIZATION")
    for key in ("schemaVersion", "dictionaryVersion", "policyVersion"):
        if consent.get(key) != snapshot.get(key):
            problems.append("CONSENT_CONTEXT_" + key)
    receipt = snapshot.get("eligibilityReceipt") if isinstance(snapshot.get("eligibilityReceipt"), dict) else {}
    for key in ("ownerId", "purpose", "schemaVersion", "dictionaryVersion", "policyVersion", "provenance"):
        if receipt.get(key) != snapshot.get(key):
            problems.append("RECEIPT_" + key)
    if receipt.get("realUserAuthorization") is not False:
        problems.append("RECEIPT_REAL_AUTHORIZATION")
    problems.extend(_consent_problems(snapshot.get("provenance"), consent, receipt))
    if snapshot.get("publishesMatch") is not False or snapshot.get("realPublicationCapability") is not False:
        problems.append("PUBLICATION")
    if snapshot.get("realUserAuthorization") is not False:
        problems.append("REAL_AUTHORIZATION")
    authorized = snapshot.get("authorizedResearchClaims")
    if not isinstance(authorized, list):
        problems.append("AUTHORIZED_CLAIMS")
        authorized = []
    if snapshot.get("provenance") == QUARANTINE_PROVENANCE and authorized:
        problems.append("AI_CANDIDATE_AUTHORIZED")
    for claim in authorized:
        if claim.get("ownerId") != snapshot.get("ownerId") or claim.get("provenance") != snapshot.get("provenance"):
            problems.append("CROSS_USER_OR_PROVENANCE")
        if claim.get("provenance") == QUARANTINE_PROVENANCE:
            problems.append("AI_CANDIDATE_AUTHORIZED")
    evidence = snapshot.get("evidenceRefs") if isinstance(snapshot.get("evidenceRefs"), list) else []
    for ref in evidence:
        if ref.get("ownerId") != snapshot.get("ownerId") and ref.get("role") != "CANDIDATE_EVIDENCE":
            problems.append("CROSS_USER_EVIDENCE")
    body = {
        key: snapshot.get(key)
        for key in (
            "ownerId",
            "snapshotRevision",
            "purpose",
            "authorizedResearchClaims",
            "evidenceRefs",
            "criticalUnknowns",
            "pendingRestrictions",
            "schemaVersion",
            "dictionaryVersion",
            "policyVersion",
            "consentContext",
            "asOf",
            "expiresAt",
            "provenance",
        )
    }
    receipt_body = {key: value for key, value in receipt.items() if key not in {"boundDigest", "receiptId"}}
    body["eligibilityReceipt"] = receipt_body
    digest = _digest(body)
    if snapshot.get("sourceDigest") != digest or receipt.get("boundDigest") != digest:
        problems.append("DIGEST")
    if now is not None:
        problems.extend(time_window_problems(snapshot.get("asOf"), snapshot.get("expiresAt"), now))
        problems.extend(time_window_problems(receipt.get("asOf"), receipt.get("expiresAt"), now))
    return sorted(set(problems))


def recommendation_blocking_problems(snapshot: dict | None, *, now: str | None = None) -> list[str]:
    """Problems that block recommendation use.

    validate_research_snapshot answers whether the envelope is intact. An empty
    structural result is not recommendation eligibility. Stored problems and
    usableForRecommendation are ignored. Explicit revocation stays a hard
    problem and is not rewritten into a held or unrecognized status.
    """
    if not isinstance(snapshot, dict) or not snapshot:
        return ["SNAPSHOT_ABSENT"]
    problems = set(validate_research_snapshot(snapshot, now=now))
    receipt = snapshot.get("eligibilityReceipt") if isinstance(snapshot.get("eligibilityReceipt"), dict) else {}
    status_class = embedded_receipt_status_class(receipt.get("status"))
    if status_class == "REVOKED":
        problems.add("RECEIPT_REVOKED")
    elif status_class != "RECOMMENDABLE":
        problems.add("RECEIPT_STATUS_NOT_RECOMMENDABLE")
    if snapshot.get("criticalUnknowns"):
        problems.add("CRITICAL_UNKNOWNS")
    if snapshot.get("pendingRestrictions"):
        problems.add("PENDING_RESTRICTIONS")
    if snapshot.get("provenance") == QUARANTINE_PROVENANCE:
        problems.add("AI_CANDIDATE_NOT_RECOMMENDABLE")
    authorized = snapshot.get("authorizedResearchClaims")
    if snapshot.get("provenance") in ACCEPTED_PROVENANCE and not authorized:
        problems.add("NO_AUTHORIZED_CLAIMS")
    return sorted(problems)


def refresh_snapshot_digest(snapshot: dict) -> dict:
    """Rebind the digest after a test edits an otherwise complete snapshot."""
    receipt = dict(snapshot.get("eligibilityReceipt") or {})
    receipt_body = {key: value for key, value in receipt.items() if key not in {"boundDigest", "receiptId"}}
    body = {
        key: snapshot.get(key)
        for key in (
            "ownerId",
            "snapshotRevision",
            "purpose",
            "authorizedResearchClaims",
            "evidenceRefs",
            "criticalUnknowns",
            "pendingRestrictions",
            "schemaVersion",
            "dictionaryVersion",
            "policyVersion",
            "consentContext",
            "asOf",
            "expiresAt",
            "provenance",
        )
    }
    body["eligibilityReceipt"] = receipt_body
    digest = _digest(body)
    snapshot["sourceDigest"] = digest
    snapshot["eligibilityReceipt"] = {
        **receipt_body,
        "receiptId": "receipt-" + digest[:16],
        "boundDigest": digest,
    }
    return snapshot
