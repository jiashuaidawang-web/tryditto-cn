"""Deterministic text projections for B04-C02.2.

Persona, preference, and experience documents are built separately.
No model rewrites them. Reference labels are not an input.
"""

from __future__ import annotations

import hashlib
import json

from relationship_b04.snapshot import parse_research_time

TEMPLATE_VERSION = "b04-c022-projection-0.1"
KNOWLEDGE_VERSION = "b04-c02.1"
MAX_TEXT_CHARS = 8000
PROJECTION_TYPES = ("PERSONA_DOCUMENT", "PREFERENCE_QUERY", "EXPERIENCE_DOCUMENT")


def _digest(payload) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _confirmed_fact(claim: dict) -> bool:
    return (
        claim.get("confirmationState") == "USER_CONFIRMED"
        and claim.get("epistemicState") == "OBSERVED"
        and claim.get("provenance") != "AI_CANDIDATE"
    )


class ProjectionRejected(ValueError):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _guard(bundle: dict) -> None:
    view = bundle.get("view")
    if not isinstance(view, dict) or view.get("kind") != "VERIFIED_DISCOVERY_KNOWLEDGE" or view.get("ok") is not True:
        raise ProjectionRejected("UNVERIFIED_KNOWLEDGE")
    if view.get("exposesHardBoundaryText") is not False:
        raise ProjectionRejected("HARD_BOUNDARY_EXPOSED")
    if any(claim.get("predicate") == "HARD_BOUNDARY" for claim in view.get("claims") or []):
        raise ProjectionRejected("HARD_BOUNDARY_EXPOSED")
    if bundle.get("provenance") == "AI_CANDIDATE" or bundle.get("ownerId") != view.get("ownerId"):
        raise ProjectionRejected("UNTRUSTED_PROVENANCE")
    if bundle.get("purpose") != view.get("purpose"):
        raise ProjectionRejected("PURPOSE_MISMATCH")
    if not bundle.get("snapshotRevision"):
        raise ProjectionRejected("SNAPSHOT_REVISION_MISSING")
    if bundle.get("knowledgeVersion") != KNOWLEDGE_VERSION:
        raise ProjectionRejected("KNOWLEDGE_VERSION_MISMATCH")
    if bundle.get("consentState") in {"REVOKED", "WITHDRAWN"} or bundle.get("receiptStatus") in {"REVOKED", "WITHDRAWN"}:
        raise ProjectionRejected("REVOKED_OR_WITHDRAWN")
    start = parse_research_time(bundle.get("asOf"))
    end = parse_research_time(bundle.get("expiresAt"))
    if start is None or end is None or end <= start:
        raise ProjectionRejected("EXPIRED_OR_INVALID_WINDOW")


def _line(kind: str, claim: dict) -> str | None:
    obj = claim.get("object")
    if not isinstance(obj, str) or not obj or obj in {"UNKNOWN", "NO_PREFERENCE"}:
        return None
    if kind == "PERSONA_DOCUMENT":
        return f"activity={obj}; participation={claim.get('participation') or 'UNSPECIFIED'}"
    if kind == "PREFERENCE_QUERY":
        return f"prefers={obj}; strength={claim.get('strength') or 'SOFT'}"
    return None


def _experience_lines(claim: dict, excluded: list[dict]) -> str | None:
    obj = claim.get("object")
    predicate = claim.get("predicate")
    if predicate == "SHARED_INTENTION":
        excluded.append({"claimId": claim.get("claimId"), "reason": "GLOBAL_WILLINGNESS_DOES_NOT_CONFIRM_ACTIVITY"})
        return None
    if predicate == "ACTIVITY" and _confirmed_fact(claim) and isinstance(obj, str):
        return f"activity={obj}; participation={claim.get('participation') or 'UNSPECIFIED'}; motivation={claim.get('motivation') or 'UNSPECIFIED'}"
    if predicate != "ACTIVITY_INTENTION":
        return None
    stance = claim.get("stance")
    if not _confirmed_fact(claim) or stance == "UNKNOWN" or claim.get("epistemicState") != "OBSERVED":
        excluded.append({"claimId": claim.get("claimId"), "reason": "UNKNOWN_WILLINGNESS_NOT_CONFIRMED"})
        return None
    if stance == "DECLINED":
        excluded.append({"claimId": claim.get("claimId"), "reason": "SPECIFIC_DECLINE_NOT_EMBEDDED"})
        return None
    if stance == "WILLING" and isinstance(obj, str):
        return f"willing={obj}"
    excluded.append({"claimId": claim.get("claimId"), "reason": "UNKNOWN_WILLINGNESS_NOT_CONFIRMED"})
    return None


def _select(kind: str, claims: list[dict]) -> tuple[list[str], list[str], list[str], list[dict]]:
    lines = []
    claim_refs = []
    evidence_refs = []
    excluded = []
    for claim in claims:
        predicate = claim.get("predicate")
        if predicate == "HARD_BOUNDARY":
            raise ProjectionRejected("HARD_BOUNDARY_EXPOSED")
        if claim.get("provenance") == "AI_CANDIDATE":
            excluded.append({"claimId": claim.get("claimId"), "reason": "AI_CANDIDATE_NOT_A_FACT"})
            continue
        if claim.get("epistemicState") in {"UNKNOWN", "WITHHELD"} or claim.get("confirmationState") != "USER_CONFIRMED":
            reason = "WITHHELD_NOT_RENDERED" if claim.get("epistemicState") == "WITHHELD" else "UNKNOWN_NOT_NEGATED"
            excluded.append({"claimId": claim.get("claimId"), "reason": reason})
            continue
        if predicate == "HABIT":
            excluded.append({"claimId": claim.get("claimId"), "reason": "HABIT_NOT_IN_MODEL_TEXT"})
            continue
        if predicate == "GOAL":
            excluded.append({"claimId": claim.get("claimId"), "reason": "GOAL_NOT_A_PROJECTION"})
            continue
        if kind == "EXPERIENCE_DOCUMENT":
            line = _experience_lines(claim, excluded)
        elif kind == "PERSONA_DOCUMENT" and predicate == "ACTIVITY" and claim.get("subject") == "SELF":
            line = _line(kind, claim)
        elif kind == "PREFERENCE_QUERY" and predicate == "PREFERS":
            if claim.get("object") == "NO_PREFERENCE":
                excluded.append({"claimId": claim.get("claimId"), "reason": "NO_PREFERENCE_NOT_A_QUERY"})
                continue
            line = _line(kind, claim)
        else:
            continue
        if line is None:
            continue
        lines.append(line)
        if isinstance(claim.get("claimId"), str):
            claim_refs.append(claim["claimId"])
        evidence_refs.extend(ref for ref in claim.get("evidenceRefs") or [] if isinstance(ref, str))
    return sorted(set(lines)), sorted(set(claim_refs)), sorted(set(evidence_refs)), excluded


def project_documents(bundle: dict) -> list[dict]:
    """Return three documents. Empty text is retained and marked not embeddable."""
    _guard(bundle)
    claims = bundle["view"].get("claims") or []
    documents = []
    for kind in PROJECTION_TYPES:
        lines, claim_refs, evidence_refs, excluded = _select(kind, claims)
        text = "\n".join(lines)
        record = {
            "ownerId": bundle["ownerId"],
            "purpose": bundle["purpose"],
            "projectionType": kind,
            "knowledgeVersion": KNOWLEDGE_VERSION,
            "snapshotRevision": bundle["snapshotRevision"],
            "claimRefs": claim_refs,
            "evidenceRefs": evidence_refs,
            "templateVersion": TEMPLATE_VERSION,
            "text": text,
            "status": "READY" if text else "EMPTY",
            "embedAllowed": bool(text),
            "excluded": excluded,
            "publishesMatch": False,
        }
        record["projectionDigest"] = _digest({key: value for key, value in record.items() if key != "projectionDigest"})
        documents.append(record)
    return documents


def preflight_text(text: object) -> None:
    """Reject text before any model call. This does not create a vector."""
    if not isinstance(text, str) or text == "":
        raise ProjectionRejected("EMPTY_TEXT")
    if len(text) > MAX_TEXT_CHARS:
        raise ProjectionRejected("TEXT_TOO_LONG")
    if any(ord(char) < 32 and char not in "\n\t" for char in text):
        raise ProjectionRejected("ILLEGAL_CHARACTER")


def fixed_bundles() -> list[dict]:
    """Hand-built synthetic bundles. They are not rows from the reference file."""
    def view(owner: str, claims: list[dict]) -> dict:
        return {
            "ok": True,
            "kind": "VERIFIED_DISCOVERY_KNOWLEDGE",
            "ownerId": owner,
            "purpose": "ROMANTIC_MATCH",
            "claims": claims,
            "exposesHardBoundaryText": False,
            "publishesMatch": False,
        }

    def claim(owner: str, predicate: str, obj: str, **extra) -> dict:
        base = {
            "claimId": f"{owner}-{predicate}-{obj}",
            "ownerId": owner,
            "subject": "SELF",
            "predicate": predicate,
            "object": obj,
            "epistemicState": "OBSERVED",
            "confirmationState": "USER_CONFIRMED",
            "provenance": "REVIEWED_SYNTHETIC",
            "evidenceRefs": [f"{owner}-{predicate}-{obj}-evidence"],
            "allowedPurposes": ["ROMANTIC_MATCH"],
        }
        base.update(extra)
        return base

    shared = {
        "purpose": "ROMANTIC_MATCH",
        "knowledgeVersion": KNOWLEDGE_VERSION,
        "snapshotRevision": "b04-c022-fixture-snapshot",
        "asOf": "2026-11-30T12:00:00",
        "expiresAt": "2026-12-30T12:00:00",
        "provenance": "REVIEWED_SYNTHETIC",
        "consentState": "SYNTHETIC_RESEARCH",
        "receiptStatus": "RESEARCH_VALID",
    }
    musician = "c022-fixture-musician"
    listener = "c022-fixture-listener"
    empty = "c022-fixture-empty"
    return [
        {
            **shared,
            "ownerId": musician,
            "view": view(musician, [
                claim(musician, "ACTIVITY", "guitar", participation="DOES", motivation="CRAFT"),
                claim(musician, "PREFERS", "live_shows", strength="SOFT"),
                claim(musician, "ACTIVITY_INTENTION", "guitar", stance="WILLING"),
                claim(musician, "ACTIVITY_INTENTION", "cooking", stance="DECLINED"),
                claim(musician, "ACTIVITY_INTENTION", "hiking", stance="UNKNOWN", epistemicState="UNKNOWN", confirmationState="UNCONFIRMED"),
                claim(musician, "SHARED_INTENTION", "WILLING"),
                claim(musician, "HABIT", "SMOKING"),
                claim(musician, "GOAL", "ROMANTIC"),
            ]),
        },
        {
            **shared,
            "ownerId": listener,
            "view": view(listener, [
                claim(listener, "ACTIVITY", "live_shows", participation="ATTENDS", motivation="SOCIAL"),
                claim(listener, "PREFERS", "guitar", strength="SOFT"),
                claim(listener, "ACTIVITY_INTENTION", "live_shows", stance="WILLING"),
                claim(listener, "PREFERS", "NO_PREFERENCE", object="NO_PREFERENCE"),
            ]),
        },
        {
            **shared,
            "ownerId": empty,
            "view": view(empty, [
                claim(empty, "ACTIVITY", "reading", epistemicState="UNKNOWN", confirmationState="UNCONFIRMED"),
                claim(empty, "UNKNOWN_FACT", "career", epistemicState="WITHHELD", confirmationState="UNCONFIRMED"),
            ]),
        },
    ]


def fixed_projections() -> dict:
    documents = []
    for bundle in fixed_bundles():
        documents.extend(project_documents(bundle))
    return {
        "templateVersion": TEMPLATE_VERSION,
        "knowledgeVersion": KNOWLEDGE_VERSION,
        "notRetrievalInput": False,
        "notReferenceLabels": True,
        "notModelRewrite": True,
        "publishesMatch": False,
        "documents": documents,
    }
