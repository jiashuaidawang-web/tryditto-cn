"""Independent synthetic eligibility receipt checks for B05-01."""

from __future__ import annotations

from datetime import datetime, timezone


def _parse_ts(value: str | None):
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def audit_eligibility(fixture: dict, *, now: datetime | None = None) -> dict:
    """Do not trust caller eligibility=PASS alone."""
    now = now or datetime(2026, 12, 2, 12, 0, 0, tzinfo=timezone.utc)
    reasons = []
    receipt = fixture.get("eligibilityReceipt") or {}
    required = [
        "receiptId",
        "ownerId",
        "candidateId",
        "purpose",
        "snapshotRevisionOwner",
        "snapshotRevisionCandidate",
        "evidenceDigest",
        "validFrom",
        "validTo",
        "hardBoundaryConflict",
        "authorizationRevoked",
        "receiptBinding",
        "researchSource",
    ]
    for key in required:
        if key not in receipt:
            reasons.append(f"RECEIPT_MISSING:{key}")

    if receipt.get("ownerId") != fixture.get("ownerId"):
        reasons.append("OWNER_MISMATCH")
    if receipt.get("candidateId") != fixture.get("candidateId"):
        reasons.append("CANDIDATE_MISMATCH")
    if receipt.get("purpose") != fixture.get("purpose"):
        reasons.append("PURPOSE_MISMATCH")

    binding = receipt.get("receiptBinding")
    expected = f"{fixture.get('pairId')}::{receipt.get('snapshotRevisionOwner')}::{receipt.get('snapshotRevisionCandidate')}"
    if binding and binding != expected:
        reasons.append("RECEIPT_BINDING_MISMATCH")

    if receipt.get("authorizationRevoked") is True:
        reasons.append("AUTHORIZATION_REVOKED")
    if receipt.get("hardBoundaryConflict") is True:
        reasons.append("HARD_BOUNDARY")
    if receipt.get("purposeCompatible") is False:
        reasons.append("PURPOSE_INCOMPATIBLE")

    valid_from = _parse_ts(receipt.get("validFrom"))
    valid_to = _parse_ts(receipt.get("validTo"))
    if valid_from and now < valid_from:
        reasons.append("NOT_YET_VALID")
    if valid_to and now > valid_to:
        reasons.append("SNAPSHOT_OR_RECEIPT_EXPIRED")

    if fixture.get("wrongDirection"):
        reasons.append("WRONG_DIRECTION")
    if fixture.get("crossPurposeFeatureLeak"):
        reasons.append("CROSS_PURPOSE_FEATURE")

    critical_unknowns = list(fixture.get("criticalUnknowns") or [])
    if critical_unknowns:
        reasons.append("CRITICAL_UNKNOWN_PRESENT")

    formula_only = bool(fixture.get("formulaOnly")) or bool(reasons and fixture.get("allowFormulaDiagnostic"))
    # Complete receipt path required for selectable edges.
    selectable = not reasons and not formula_only and receipt.get("researchSource") == "B05-01-SYNTHETIC"

    if "HARD_BOUNDARY" in reasons or "AUTHORIZATION_REVOKED" in reasons or "PURPOSE_INCOMPATIBLE" in reasons:
        status = "INELIGIBLE"
    elif "SNAPSHOT_OR_RECEIPT_EXPIRED" in reasons or "RECEIPT_MISSING" in "".join(reasons) or "RECEIPT_BINDING_MISMATCH" in reasons:
        status = "INELIGIBLE"
    elif "CRITICAL_UNKNOWN_PRESENT" in reasons:
        status = "NEEDS_CLARIFICATION"
    elif reasons:
        status = "INVALID_INPUT" if any(r.startswith("RECEIPT_") or r in {"OWNER_MISMATCH", "CANDIDATE_MISMATCH", "WRONG_DIRECTION"} for r in reasons) else "INELIGIBLE"
    else:
        status = "ELIGIBILITY_PASS"

    return {
        "pairId": fixture.get("pairId"),
        "status": status,
        "selectable": selectable,
        "reasonCodes": sorted(set(reasons)),
        "receiptId": receipt.get("receiptId"),
        "formulaOnly": formula_only and not selectable,
        "hardBoundaryConflict": bool(receipt.get("hardBoundaryConflict")),
        "publishesMatch": False,
        "finalRecommendation": False,
    }
