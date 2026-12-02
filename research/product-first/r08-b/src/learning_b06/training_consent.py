"""Independent GLOBAL_MODEL_TRAINING consent. Distinct from MATCH and PERSONAL_LEARNING."""

from __future__ import annotations

from learning_b06.b06_02_constants import MATCH_PURPOSE, PERSONAL_PURPOSE, TRAINING_PURPOSE
from learning_b06.versioning import digest, with_gate_flags

TRAINING_SCOPES = (
    "OWN_DECISION_FEATURES",
    "OWN_EXPOSURE",
    "OWN_FEEDBACK_LABELS",
    "OWN_DIRECTIONAL_OUTCOMES",
)


def issue_training_consent(
    *,
    user_id: str,
    issued_at: str,
    effective_at: str,
    expires_at: str | None = None,
    consent_version: str = "gtc-0.1",
    allowed_data_scopes: list[str] | None = None,
) -> dict:
    body = {
        "consentId": f"lc__{user_id}__global_training__{consent_version}",
        "userId": user_id,
        "purpose": TRAINING_PURPOSE,
        "allowedDataScopes": list(allowed_data_scopes or TRAINING_SCOPES),
        "consentState": "ACTIVE",
        "issuedAt": issued_at,
        "effectiveAt": effective_at,
        "expiresAt": expires_at,
        "revokedAt": None,
        "consentVersion": consent_version,
        "source": "B06-02-SYNTHETIC_TRAINING_CONSENT",
        "authorizesOtherUsers": False,
        "authorizesGlobalTraining": True,
        "authorizesPersonalLearning": False,
        "authorizesMatchOnly": False,
    }
    row = with_gate_flags(body)
    row["trustedReceiptDigest"] = digest({k: row[k] for k in row if k != "trustedReceiptDigest"})
    return row


def revoke_training_consent(receipt: dict, *, revoked_at: str) -> dict:
    out = dict(receipt)
    out["consentState"] = "REVOKED"
    out["revokedAt"] = revoked_at
    out["trustedReceiptDigest"] = digest({k: out[k] for k in out if k != "trustedReceiptDigest"})
    return with_gate_flags(out)


def evaluate_training_consent(
    *,
    receipt: dict | None,
    user_id: str,
    as_of: str,
    required_scopes: list[str] | None = None,
    expected_consent_ref: str | None = None,
) -> dict:
    """Fail-closed training consent at build / export / train-start time."""
    reasons = []
    if receipt is None:
        return {"allowed": False, "status": "CONSENT_MISSING", "reasons": ["CONSENT_MISSING"], "consentId": None}
    if expected_consent_ref and receipt.get("consentId") != expected_consent_ref:
        reasons.append("CONSENT_REF_MISMATCH")
    if receipt.get("userId") != user_id:
        reasons.append("OWNER_MISMATCH")
    purpose = receipt.get("purpose")
    if purpose != TRAINING_PURPOSE:
        reasons.append("PURPOSE_NOT_ALLOWED")
        if purpose == MATCH_PURPOSE:
            reasons.append("MATCH_DOES_NOT_IMPLY_GLOBAL_TRAINING")
        if purpose == PERSONAL_PURPOSE:
            reasons.append("PERSONAL_DOES_NOT_IMPLY_GLOBAL_TRAINING")
    state = receipt.get("consentState")
    if state == "REVOKED":
        reasons.append("CONSENT_REVOKED")
    elif state == "EXPIRED":
        reasons.append("CONSENT_EXPIRED")
    elif state != "ACTIVE":
        reasons.append(f"CONSENT_STATE_INVALID:{state}")
    if receipt.get("expiresAt") and as_of > receipt["expiresAt"] and state == "ACTIVE":
        reasons.append("CONSENT_EXPIRED_BY_CLOCK")
    if receipt.get("effectiveAt") and as_of < receipt["effectiveAt"]:
        reasons.append("CONSENT_NOT_YET_EFFECTIVE")
    scopes = set(receipt.get("allowedDataScopes") or [])
    for scope in required_scopes or []:
        if scope not in scopes:
            reasons.append(f"SCOPE_NOT_ALLOWED:{scope}")
    expected = digest({k: receipt[k] for k in receipt if k != "trustedReceiptDigest"})
    if receipt.get("trustedReceiptDigest") != expected:
        reasons.append("RECEIPT_DIGEST_MISMATCH")
    if reasons:
        status = "CONSENT_REVOKED" if "CONSENT_REVOKED" in reasons else (
            "CONSENT_MISSING" if "CONSENT_MISSING" in reasons else (
                "PURPOSE_NOT_ALLOWED" if "PURPOSE_NOT_ALLOWED" in reasons else "QUARANTINED"
            )
        )
        return {
            "allowed": False,
            "status": status,
            "reasons": reasons,
            "consentId": receipt.get("consentId"),
            "trustedReceiptDigest": receipt.get("trustedReceiptDigest"),
        }
    return {
        "allowed": True,
        "status": "ACTIVE",
        "reasons": [],
        "consentId": receipt.get("consentId"),
        "trustedReceiptDigest": receipt.get("trustedReceiptDigest"),
    }


def both_users_training_allowed(
    *,
    subject_receipt: dict | None,
    counterpart_receipt: dict | None,
    subject_user_id: str,
    counterpart_user_id: str,
    as_of: str,
    counterpart_scopes_needed: bool,
) -> dict:
    """When sample uses counterpart personal data, both consents required."""
    subj = evaluate_training_consent(
        receipt=subject_receipt,
        user_id=subject_user_id,
        as_of=as_of,
        required_scopes=["OWN_DECISION_FEATURES", "OWN_FEEDBACK_LABELS"],
    )
    if not subj["allowed"]:
        return {"allowed": False, "subject": subj, "counterpart": None, "reasons": subj["reasons"]}
    if counterpart_scopes_needed:
        ctr = evaluate_training_consent(
            receipt=counterpart_receipt,
            user_id=counterpart_user_id,
            as_of=as_of,
            required_scopes=["OWN_DECISION_FEATURES"],
        )
        if not ctr["allowed"]:
            return {
                "allowed": False,
                "subject": subj,
                "counterpart": ctr,
                "reasons": ["COUNTERPART_TRAINING_CONSENT_MISSING_OR_INVALID"] + ctr["reasons"],
            }
        return {"allowed": True, "subject": subj, "counterpart": ctr, "reasons": []}
    return {"allowed": True, "subject": subj, "counterpart": None, "reasons": []}
