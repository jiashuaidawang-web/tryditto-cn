"""Per-user, per-purpose learning consent receipts.

MATCH ≠ PERSONAL_LEARNING ≠ GLOBAL_MODEL_TRAINING.
A's personal learning consent never authorizes updates to B.
"""

from __future__ import annotations

from learning_b06.constants import CONSENT_STATES, LEARNING_PURPOSE, PURPOSES
from learning_b06.versioning import digest, with_gate_flags


ALLOWED_DATA_SCOPES = (
    "OWN_MATCH_EVENTS",
    "OWN_FEEDBACK",
    "OWN_EPISODIC_MEMORY",
    "OWN_PREFERENCE_HYPOTHESIS",
    "OWN_KNOWLEDGE_REVISION",
    "OWN_POLICY_PROPOSAL",
)


def build_consent_receipt(
    *,
    consent_id: str,
    user_id: str,
    purpose: str,
    allowed_data_scopes: list[str],
    consent_state: str,
    issued_at: str,
    effective_at: str,
    expires_at: str | None,
    revoked_at: str | None,
    consent_version: str,
    source: str,
) -> dict:
    if purpose not in PURPOSES:
        raise ValueError(f"PURPOSE_UNSUPPORTED:{purpose}")
    if consent_state not in CONSENT_STATES:
        raise ValueError(f"CONSENT_STATE_UNSUPPORTED:{consent_state}")
    body = {
        "consentId": consent_id,
        "userId": user_id,
        "purpose": purpose,
        "allowedDataScopes": list(allowed_data_scopes),
        "consentState": consent_state,
        "issuedAt": issued_at,
        "effectiveAt": effective_at,
        "expiresAt": expires_at,
        "revokedAt": revoked_at,
        "consentVersion": consent_version,
        "source": source,
        "ownerBound": True,
        "authorizesOtherUsers": False,
        "authorizesGlobalTraining": purpose == "GLOBAL_MODEL_TRAINING",
        "authorizesPersonalLearning": purpose == "PERSONAL_LEARNING",
        "authorizesMatchOnly": purpose == "MATCH",
    }
    receipt = with_gate_flags(body)
    receipt["receiptDigest"] = digest({k: receipt[k] for k in receipt if k != "receiptDigest"})
    return receipt


def issue_personal_learning_consent(
    *,
    user_id: str,
    issued_at: str,
    effective_at: str,
    expires_at: str | None = None,
    consent_version: str = "plc-0.1",
    source: str = "B06-01-SYNTHETIC_CONSENT",
) -> dict:
    return build_consent_receipt(
        consent_id=f"lc__{user_id}__personal_learning__{consent_version}",
        user_id=user_id,
        purpose=LEARNING_PURPOSE,
        allowed_data_scopes=list(ALLOWED_DATA_SCOPES),
        consent_state="ACTIVE",
        issued_at=issued_at,
        effective_at=effective_at,
        expires_at=expires_at,
        revoked_at=None,
        consent_version=consent_version,
        source=source,
    )


def issue_match_consent(
    *,
    user_id: str,
    issued_at: str,
    effective_at: str,
    expires_at: str | None = None,
    consent_version: str = "mc-0.1",
) -> dict:
    return build_consent_receipt(
        consent_id=f"lc__{user_id}__match__{consent_version}",
        user_id=user_id,
        purpose="MATCH",
        allowed_data_scopes=["OWN_MATCH_EVENTS"],
        consent_state="ACTIVE",
        issued_at=issued_at,
        effective_at=effective_at,
        expires_at=expires_at,
        revoked_at=None,
        consent_version=consent_version,
        source="B06-01-SYNTHETIC_CONSENT",
    )


def revoke_consent(receipt: dict, *, revoked_at: str) -> dict:
    out = dict(receipt)
    out["consentState"] = "REVOKED"
    out["revokedAt"] = revoked_at
    out["receiptDigest"] = digest({k: out[k] for k in out if k != "receiptDigest"})
    return with_gate_flags(out)


def expire_consent(receipt: dict) -> dict:
    out = dict(receipt)
    out["consentState"] = "EXPIRED"
    out["receiptDigest"] = digest({k: out[k] for k in out if k != "receiptDigest"})
    return with_gate_flags(out)


def evaluate_consent(
    *,
    receipt: dict | None,
    user_id: str,
    purpose: str,
    as_of: str,
    required_scopes: list[str] | None = None,
) -> dict:
    """Fail-closed consent evaluation for personal learning consumption."""
    reasons = []
    if receipt is None:
        return {
            "allowed": False,
            "status": "CONSENT_MISSING",
            "reasons": ["CONSENT_MISSING"],
            "consentId": None,
            "receiptDigest": None,
        }
    if receipt.get("userId") != user_id:
        reasons.append("OWNER_MISMATCH")
    if receipt.get("purpose") != purpose:
        reasons.append("PURPOSE_NOT_ALLOWED")
        if receipt.get("purpose") == "MATCH" and purpose == LEARNING_PURPOSE:
            reasons.append("MATCH_DOES_NOT_IMPLY_PERSONAL_LEARNING")
        if receipt.get("purpose") == LEARNING_PURPOSE and purpose == "GLOBAL_MODEL_TRAINING":
            reasons.append("PERSONAL_DOES_NOT_IMPLY_GLOBAL_TRAINING")
    state = receipt.get("consentState")
    if state == "REVOKED":
        reasons.append("CONSENT_REVOKED")
    elif state == "EXPIRED":
        reasons.append("CONSENT_EXPIRED")
    elif state == "MISSING":
        reasons.append("CONSENT_MISSING")
    elif state == "UNKNOWN":
        reasons.append("CONSENT_UNKNOWN")
    elif state != "ACTIVE":
        reasons.append(f"CONSENT_STATE_INVALID:{state}")

    expires_at = receipt.get("expiresAt")
    if expires_at and as_of > expires_at and state == "ACTIVE":
        reasons.append("CONSENT_EXPIRED_BY_CLOCK")

    effective_at = receipt.get("effectiveAt")
    if effective_at and as_of < effective_at:
        reasons.append("CONSENT_NOT_YET_EFFECTIVE")

    scopes = set(receipt.get("allowedDataScopes") or [])
    for scope in required_scopes or []:
        if scope not in scopes:
            reasons.append(f"SCOPE_NOT_ALLOWED:{scope}")

    expected = digest({k: receipt[k] for k in receipt if k != "receiptDigest"})
    if receipt.get("receiptDigest") != expected:
        reasons.append("RECEIPT_DIGEST_MISMATCH")

    if reasons:
        status = "PURPOSE_NOT_ALLOWED" if "PURPOSE_NOT_ALLOWED" in reasons else (
            "CONSENT_REVOKED" if "CONSENT_REVOKED" in reasons else (
                "CONSENT_MISSING" if "CONSENT_MISSING" in reasons else "QUARANTINED"
            )
        )
        return {
            "allowed": False,
            "status": status,
            "reasons": reasons,
            "consentId": receipt.get("consentId"),
            "receiptDigest": receipt.get("receiptDigest"),
        }
    return {
        "allowed": True,
        "status": "ACTIVE",
        "reasons": [],
        "consentId": receipt.get("consentId"),
        "receiptDigest": receipt.get("receiptDigest"),
    }
