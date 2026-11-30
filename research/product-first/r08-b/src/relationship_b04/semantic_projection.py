"""Deterministic text projections for B04-C02.2.

Persona, preference, and experience documents are built separately.
No model rewrites them. Reference labels are not an input.

Formal projection calls the C02.1 knowledge verifier and the snapshot
eligibility check. The fixed smoke bundles stay on a separate path so the
frozen fixture file does not change, and that path cannot authorize a request.
"""

from __future__ import annotations

import hashlib
import json

from relationship_b04 import DICTIONARY_VERSION, POLICY_VERSION, SCHEMA_VERSION
from relationship_b04.discovery import ACCOUNT_CONSENT
from relationship_b04.eligibility import receipt_reasons
from relationship_b04.knowledge import public_retrieval_view, verify_discovery_knowledge
from relationship_b04.snapshot import parse_research_time, recommendation_blocking_problems, time_window_problems

TEMPLATE_VERSION = "b04-c022-projection-0.1"
SMOKE_SELECTOR_ID = "b04-c022-smoke-selector-0.1"
FORMAL_SELECTOR_VERSION = "b04-c022-formal-selector-0.2"
FORMAL_SELECTOR_CONFIG = {
    "id": FORMAL_SELECTOR_VERSION,
    "templateVersion": TEMPLATE_VERSION,
    "epistemicAllow": ["OBSERVED"],
    "negativeActivity": "NOT_RENDERED",
    "negativePreference": "NOT_RENDERED",
    "unrecognizedEpistemic": "EXCLUDED",
    "smokePathSeparate": True,
}
KNOWLEDGE_VERSION = "b04-c02.1"
MAX_TEXT_CHARS = 8000
PROJECTION_TYPES = ("PERSONA_DOCUMENT", "PREFERENCE_QUERY", "EXPERIENCE_DOCUMENT")
PERSONA_SCOPE = "R1-P0 ACTIVITY_BASED_PERSONA_BASELINE"
ACCEPTED_RESEARCH_CONSENT = frozenset({"SYNTHETIC_RESEARCH", "DETERMINISTIC_QUESTIONNAIRE"})
ACCEPTED_ACCOUNT_CONSENT = ACCOUNT_CONSENT - {"REVOKED", "WITHDRAWN"}
REVOCATION_STATES = frozenset({"REVOKED", "WITHDRAWN"})
NEGATIVE_POLARITY = frozenset({"MUST_NOT", "AVOIDS", "DISLIKES", "NOT", "NEGATIVE"})
POSITIVE_PREFERENCE_POLARITY = frozenset({"PREFERS"})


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
    def __init__(self, code: str, problems: list[str] | None = None):
        super().__init__(code)
        self.code = code
        self.problems = list(problems) if problems is not None else [code]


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
    if predicate == "ACTIVITY" and isinstance(obj, str):
        if claim.get("polarity") in NEGATIVE_POLARITY:
            excluded.append({"claimId": claim.get("claimId"), "reason": "NEGATIVE_ACTIVITY_NOT_RENDERED"})
            return None
        if _confirmed_fact(claim):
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


def _project_smoke_documents(bundle: dict) -> list[dict]:
    """Approved smoke fixtures only. This path is not a formal authorization."""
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


def projection_selector_distinction() -> dict:
    """Smoke fixtures and the formal selector do not share a cache identity."""
    return {
        "templateVersion": TEMPLATE_VERSION,
        "smokeSelectorId": SMOKE_SELECTOR_ID,
        "smokeFunction": "_select",
        "smokeRecordOmitsSelectorField": True,
        "formalSelectorVersion": FORMAL_SELECTOR_VERSION,
        "formalFunction": "_select_formal",
        "formalSelectorConfig": FORMAL_SELECTOR_CONFIG,
        "formalSelectorConfigDigest": _digest(FORMAL_SELECTOR_CONFIG),
        "behaviorRecordedOnFormalPath": [
            "NEGATIVE_ACTIVITY_NOT_RENDERED",
            "UNRECOGNIZED_EPISTEMIC",
        ],
        "frozenProjectionManifest": "datasets/b04-c022/l3/projection-manifest.json",
        "frozenManifestOmitsSelectorField": True,
        "cacheRule": "SELECTOR_VERSION_MISMATCH",
        "publishesMatch": False,
    }


def fixed_projections() -> dict:
    documents = []
    for bundle in fixed_bundles():
        documents.extend(_project_smoke_documents(bundle))
    return {
        "templateVersion": TEMPLATE_VERSION,
        "knowledgeVersion": KNOWLEDGE_VERSION,
        "notRetrievalInput": False,
        "notReferenceLabels": True,
        "notModelRewrite": True,
        "publishesMatch": False,
        "documents": documents,
    }


def _state_code(value: object, *, present: bool, kind: str) -> str | None:
    """Classify one authorization field. None means the field may proceed."""
    prefix = "CONSENT_STATE" if kind == "consent" else "RECEIPT_STATUS"
    if not present:
        return prefix + "_MISSING"
    if value in REVOCATION_STATES:
        return "REVOKED_OR_WITHDRAWN"
    if value == "UNKNOWN":
        return prefix + "_UNKNOWN"
    if value == "BLOCKED":
        return prefix + "_BLOCKED"
    if kind == "consent":
        return None if value in ACCEPTED_RESEARCH_CONSENT else prefix + "_UNRECOGNIZED"
    return None if value == "RESEARCH_VALID" else prefix + "_UNRECOGNIZED"


def _account_consent_code(account: object) -> str | None:
    if not isinstance(account, dict) or "consent" not in account:
        return "CONSENT_STATE_MISSING"
    consent = account.get("consent")
    if consent in REVOCATION_STATES:
        return "REVOKED_OR_WITHDRAWN"
    if consent == "UNKNOWN":
        return "CONSENT_STATE_UNKNOWN"
    if consent == "BLOCKED":
        return "CONSENT_STATE_BLOCKED"
    if consent not in ACCEPTED_ACCOUNT_CONSENT:
        return "CONSENT_STATE_UNRECOGNIZED"
    if account.get("adult") is not True or account.get("status") != "ACTIVE":
        return "ACCOUNT_NOT_USABLE"
    if account.get("ownerId") is None:
        return "ACCOUNT_NOT_USABLE"
    return None


def _receipt_authorization_codes(receipt: object) -> list[str]:
    if not isinstance(receipt, dict):
        return ["CONSENT_STATE_MISSING", "RECEIPT_STATUS_MISSING"]
    found = []
    consent_code = _state_code(receipt.get("consentState"), present="consentState" in receipt, kind="consent")
    # Direction receipts carry consentState. Snapshot receipts carry consentKind.
    if consent_code is not None and "consentState" not in receipt and "consentKind" in receipt:
        consent_code = _state_code(receipt.get("consentKind"), present=True, kind="consent")
    status_code = _state_code(receipt.get("status"), present="status" in receipt, kind="receipt")
    if "consentState" in receipt and "consentKind" in receipt and receipt.get("consentState") != receipt.get("consentKind"):
        consent_code = "CONSENT_STATE_UNRECOGNIZED"
    if consent_code is not None:
        found.append(consent_code)
    if status_code is not None:
        found.append(status_code)
    return found


def _authorization_problems(owner_input: dict) -> list[str]:
    problems = []
    receipt = owner_input.get("eligibilityReceipt")
    if isinstance(receipt, dict):
        if receipt.get("ownerId") != owner_input.get("ownerId"):
            problems.append("CROSS_USER_EVIDENCE")
        if receipt.get("purpose") != owner_input.get("purpose"):
            problems.append("PURPOSE_MISMATCH")
    problems.extend(_receipt_authorization_codes(receipt))
    snapshot = owner_input.get("snapshot") if isinstance(owner_input.get("snapshot"), dict) else {}
    problems.extend(_receipt_authorization_codes(snapshot.get("eligibilityReceipt")))
    context = snapshot.get("consentContext") if isinstance(snapshot.get("consentContext"), dict) else {}
    context_code = _state_code(context.get("kind"), present="kind" in context, kind="consent")
    if context_code is not None:
        problems.append(context_code)
    account = owner_input.get("account")
    account_code = _account_consent_code(account)
    if account_code is not None:
        problems.append(account_code)
    if (
        isinstance(account, dict)
        and isinstance(account.get("ownerId"), str)
        and account.get("ownerId") != owner_input.get("ownerId")
    ):
        problems.append("CROSS_USER_EVIDENCE")
    unique = []
    for problem in problems:
        if problem not in unique:
            unique.append(problem)
    return unique


def _outer_receipt_problems(owner_input: dict, evaluated_at: str) -> list[str]:
    """Bind the direction receipt to the snapshot. This does not invent a pair."""
    if not owner_input.get("candidateId") or not owner_input.get("pairId"):
        return ["RECEIPT_INVALID"]
    snapshot = owner_input.get("snapshot") if isinstance(owner_input.get("snapshot"), dict) else {}
    expected = {
        "ownerId": owner_input.get("ownerId"),
        "candidateId": owner_input.get("candidateId"),
        "purpose": owner_input.get("purpose"),
        "pairId": owner_input.get("pairId"),
        "policyVersion": POLICY_VERSION,
        "schemaVersion": SCHEMA_VERSION,
        "dictionaryVersion": DICTIONARY_VERSION,
        "snapshotRevision": snapshot.get("snapshotRevision"),
        "snapshotDigest": snapshot.get("sourceDigest"),
        "asOf": evaluated_at,
    }
    reasons = receipt_reasons(owner_input.get("eligibilityReceipt"), expected)
    receipt = owner_input.get("eligibilityReceipt") if isinstance(owner_input.get("eligibilityReceipt"), dict) else {}
    embedded = snapshot.get("eligibilityReceipt") if isinstance(snapshot.get("eligibilityReceipt"), dict) else {}
    if receipt and embedded:
        embedded_consent = embedded.get("consentState", embedded.get("consentKind"))
        if receipt.get("provenance") != snapshot.get("provenance"):
            reasons.append("RECEIPT_SNAPSHOT_PROVENANCE_CONFLICT")
        if receipt.get("status") != embedded.get("status"):
            reasons.append("RECEIPT_STATUS_MISMATCH")
        if receipt.get("consentState") != embedded_consent:
            reasons.append("RECEIPT_CONSENT_MISMATCH")
        if receipt.get("ownerId") != snapshot.get("ownerId") or receipt.get("purpose") != snapshot.get("purpose"):
            reasons.append("RECEIPT_INVALID")
    unique = []
    for reason in reasons:
        if reason not in unique:
            unique.append(reason)
    return unique


def _formal_line(kind: str, claim: dict, excluded: list[dict]) -> str | None:
    """Render one claim, or record why it stays out of the model text."""
    predicate = claim.get("predicate")
    subject = claim.get("subject")
    polarity = claim.get("polarity")
    if kind == "PREFERENCE_QUERY" and predicate == "PREFERS":
        if polarity in NEGATIVE_POLARITY:
            excluded.append({"claimId": claim.get("claimId"), "reason": "NEGATIVE_PREFERENCE_NOT_RENDERED"})
            return None
        if subject != "PARTNER":
            excluded.append({"claimId": claim.get("claimId"), "reason": "SUBJECT_NOT_PARTNER"})
            return None
        if polarity not in POSITIVE_PREFERENCE_POLARITY:
            excluded.append({"claimId": claim.get("claimId"), "reason": "POLARITY_NOT_POSITIVE"})
            return None
        if claim.get("object") == "NO_PREFERENCE":
            excluded.append({"claimId": claim.get("claimId"), "reason": "NO_PREFERENCE_NOT_A_QUERY"})
            return None
        line = _line(kind, claim)
        if line is None:
            excluded.append({"claimId": claim.get("claimId"), "reason": "UNKNOWN_NOT_NEGATED"})
        return line
    if kind == "PERSONA_DOCUMENT":
        if predicate != "ACTIVITY":
            return None
        if subject != "SELF":
            excluded.append({"claimId": claim.get("claimId"), "reason": "PERSONA_REQUIRES_SELF_ACTIVITY"})
            return None
        if polarity in NEGATIVE_POLARITY:
            excluded.append({"claimId": claim.get("claimId"), "reason": "NEGATIVE_ACTIVITY_NOT_RENDERED"})
            return None
        return _line(kind, claim)
    if kind == "EXPERIENCE_DOCUMENT":
        if subject != "SELF":
            excluded.append({"claimId": claim.get("claimId"), "reason": "EXPERIENCE_REQUIRES_SELF"})
            return None
        return _experience_lines(claim, excluded)
    return None


def _select_formal(kind: str, claims: list[dict], purpose: object) -> tuple[list[str], list[str], list[str], list[dict]]:
    lines = []
    claim_refs = []
    evidence_refs = []
    excluded = []
    for claim in claims:
        predicate = claim.get("predicate")
        if predicate == "HARD_BOUNDARY":
            raise ProjectionRejected("HARD_BOUNDARY_EXPOSED")
        if purpose not in set(claim.get("allowedPurposes") or []):
            excluded.append({"claimId": claim.get("claimId"), "reason": "PURPOSE_NOT_AUTHORIZED"})
            continue
        if claim.get("provenance") == "AI_CANDIDATE":
            excluded.append({"claimId": claim.get("claimId"), "reason": "AI_CANDIDATE_NOT_A_FACT"})
            continue
        epistemic = claim.get("epistemicState")
        if epistemic in {"UNKNOWN", "WITHHELD"} or claim.get("confirmationState") != "USER_CONFIRMED":
            reason = "WITHHELD_NOT_RENDERED" if epistemic == "WITHHELD" else "UNKNOWN_NOT_NEGATED"
            excluded.append({"claimId": claim.get("claimId"), "reason": reason})
            continue
        if epistemic != "OBSERVED":
            excluded.append({"claimId": claim.get("claimId"), "reason": "UNRECOGNIZED_EPISTEMIC"})
            continue
        if predicate == "HABIT":
            excluded.append({"claimId": claim.get("claimId"), "reason": "HABIT_NOT_IN_MODEL_TEXT"})
            continue
        if predicate == "GOAL":
            excluded.append({"claimId": claim.get("claimId"), "reason": "GOAL_NOT_A_PROJECTION"})
            continue
        line = _formal_line(kind, claim, excluded)
        if line is None:
            continue
        lines.append(line)
        if isinstance(claim.get("claimId"), str):
            claim_refs.append(claim["claimId"])
        evidence_refs.extend(ref for ref in claim.get("evidenceRefs") or [] if isinstance(ref, str))
    return sorted(set(lines)), sorted(set(claim_refs)), sorted(set(evidence_refs)), excluded


def _snapshot_authorization_problems(owner_input: dict) -> list[str]:
    """Authorize one owner-purpose snapshot. A direction receipt is not consulted."""
    problems = []
    snapshot = owner_input.get("snapshot") if isinstance(owner_input.get("snapshot"), dict) else {}
    problems.extend(_receipt_authorization_codes(snapshot.get("eligibilityReceipt")))
    context = snapshot.get("consentContext") if isinstance(snapshot.get("consentContext"), dict) else {}
    context_code = _state_code(context.get("kind"), present="kind" in context, kind="consent")
    if context_code is not None:
        problems.append(context_code)
    account = owner_input.get("account")
    account_code = _account_consent_code(account)
    if account_code is not None:
        problems.append(account_code)
    if (
        isinstance(account, dict)
        and isinstance(account.get("ownerId"), str)
        and account.get("ownerId") != owner_input.get("ownerId")
    ):
        problems.append("CROSS_USER_EVIDENCE")
    unique = []
    for problem in problems:
        if problem not in unique:
            unique.append(problem)
    return unique


def _bound_snapshot(owner_input: dict, evaluated_at: str, *, direction_bound: bool) -> dict:
    if not isinstance(evaluated_at, str) or not evaluated_at.strip():
        raise ProjectionRejected("EVALUATED_AT_REQUIRED")
    if not isinstance(owner_input, dict):
        raise ProjectionRejected("UNVERIFIED_KNOWLEDGE")
    if "snapshot" not in owner_input or "knowledgeView" not in owner_input:
        raise ProjectionRejected("FORGED_VERIFICATION_VIEW")
    if owner_input.get("knowledgeVersion") != KNOWLEDGE_VERSION:
        raise ProjectionRejected("KNOWLEDGE_VERSION_MISMATCH")
    snapshot = owner_input.get("snapshot")
    if not isinstance(snapshot, dict):
        raise ProjectionRejected("SNAPSHOT_REVISION_MISSING")
    if not owner_input.get("snapshotRevision"):
        raise ProjectionRejected("SNAPSHOT_REVISION_MISSING")
    if owner_input.get("snapshotRevision") != snapshot.get("snapshotRevision"):
        raise ProjectionRejected("SNAPSHOT_REVISION_MISMATCH")
    if owner_input.get("purpose") != snapshot.get("purpose"):
        raise ProjectionRejected("PURPOSE_MISMATCH")
    if owner_input.get("sourceDigest") != snapshot.get("sourceDigest"):
        raise ProjectionRejected("SNAPSHOT_DIGEST_MISMATCH")
    if direction_bound:
        authorization = _authorization_problems(owner_input)
        authorization.extend(problem for problem in _outer_receipt_problems(owner_input, evaluated_at) if problem not in authorization)
    else:
        if owner_input.get("candidateId") or owner_input.get("pairId") or owner_input.get("eligibilityReceipt") is not None:
            raise ProjectionRejected("PAIR_AUTHORIZATION_NOT_OWNER_KNOWLEDGE")
        authorization = _snapshot_authorization_problems(owner_input)
    if authorization:
        raise ProjectionRejected(authorization[0], authorization)
    return snapshot


def project_owner_knowledge(owner_input: dict, *, evaluated_at: str) -> list[dict]:
    """Project owner-purpose knowledge. Pair eligibility stays a separate check."""
    snapshot = _bound_snapshot(owner_input, evaluated_at, direction_bound=False)
    return _project_bound(owner_input, snapshot, evaluated_at)


def project_documents(owner_input: dict, *, evaluated_at: str) -> list[dict]:
    """Project one verified owner. A forged view.ok flag is not accepted."""
    snapshot = _bound_snapshot(owner_input, evaluated_at, direction_bound=True)
    return _project_bound(owner_input, snapshot, evaluated_at)


def _project_bound(owner_input: dict, snapshot: dict, evaluated_at: str) -> list[dict]:
    window = time_window_problems(snapshot.get("asOf"), snapshot.get("expiresAt"), evaluated_at)
    if window:
        raise ProjectionRejected(window[0], window)
    receipt = snapshot.get("eligibilityReceipt") if isinstance(snapshot.get("eligibilityReceipt"), dict) else {}
    receipt_window = time_window_problems(receipt.get("asOf"), receipt.get("expiresAt"), evaluated_at)
    if receipt_window:
        raise ProjectionRejected(receipt_window[0], receipt_window)
    blocking = recommendation_blocking_problems(snapshot, now=evaluated_at)
    if blocking:
        raise ProjectionRejected(blocking[0], blocking)
    verified = verify_discovery_knowledge(owner_input)
    if not verified.get("ok"):
        problems = list(verified.get("problems") or ["UNVERIFIED_KNOWLEDGE"])
        raise ProjectionRejected(problems[0], problems)
    view = public_retrieval_view(verified)
    if view.get("ok") is not True or view.get("kind") != "VERIFIED_DISCOVERY_KNOWLEDGE":
        raise ProjectionRejected("UNVERIFIED_KNOWLEDGE")
    if view.get("exposesHardBoundaryText") is not False:
        raise ProjectionRejected("HARD_BOUNDARY_EXPOSED")
    if view.get("ownerId") != owner_input.get("ownerId") or view.get("purpose") != owner_input.get("purpose"):
        raise ProjectionRejected("UNTRUSTED_PROVENANCE")
    claims = view.get("claims") or []
    documents = []
    for kind in PROJECTION_TYPES:
        lines, claim_refs, evidence_refs, excluded = _select_formal(kind, claims, owner_input.get("purpose"))
        text = "\n".join(lines)
        record = {
            "ownerId": owner_input["ownerId"],
            "purpose": owner_input["purpose"],
            "projectionType": kind,
            "knowledgeVersion": KNOWLEDGE_VERSION,
            "snapshotRevision": snapshot["snapshotRevision"],
            "claimRefs": claim_refs,
            "evidenceRefs": evidence_refs,
            "templateVersion": TEMPLATE_VERSION,
            "formalSelectorVersion": FORMAL_SELECTOR_VERSION,
            "selectorConfigDigest": _digest(FORMAL_SELECTOR_CONFIG),
            "text": text,
            "status": "READY" if text else "EMPTY",
            "embedAllowed": bool(text),
            "excluded": excluded,
            "formalProjection": True,
            "evaluatedAt": evaluated_at,
            "sourceDigest": snapshot.get("sourceDigest"),
            "publishesMatch": False,
        }
        if kind == "PERSONA_DOCUMENT":
            record["personaScope"] = PERSONA_SCOPE
        record["projectionDigest"] = _digest({key: value for key, value in record.items() if key != "projectionDigest"})
        documents.append(record)
    return documents
