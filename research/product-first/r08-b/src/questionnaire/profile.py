"""Validator-issued profile receipts. Callers cannot mint one with a boolean or an empty finding list."""

from __future__ import annotations

import hashlib
import json
from datetime import date

from questionnaire.validate import validate_record

_ISSUER = object()


def source_hash(record: dict) -> str | None:
    try:
        payload = {"id": record.get("id"), "answers": record.get("answers"), "context": record.get("context")}
        blob = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    except TypeError:
        return None
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def config_fingerprint(catalog: dict, matrix: dict, constraints: dict) -> str:
    payload = {
        "catalog": catalog.get("version"),
        "matrix": matrix.get("id"),
        "matrixStatus": matrix.get("status"),
        "constraints": constraints.get("id"),
    }
    blob = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


class ValidatedProfile:
    """Receipt bound to one user, one revision, one source hash, and one config fingerprint."""

    __slots__ = (
        "user_id",
        "revision",
        "source_hash",
        "catalog_version",
        "config_hash",
        "input_valid",
        "findings",
        "epistemic",
        "context_epistemic",
        "snapshot",
        "_issued",
    )

    def __init__(self, issued: object, **fields):
        if issued is not _ISSUER:
            raise TypeError("ValidatedProfile is issued only by the validator")
        for key, value in fields.items():
            setattr(self, key, value)
        self._issued = True

    @classmethod
    def issue(cls, record, catalog: dict, options: dict, as_of: date, config_hash: str) -> "ValidatedProfile":
        checked = validate_record(record if isinstance(record, dict) else {"id": None}, catalog, options, as_of)
        if not isinstance(record, dict):
            snapshot = {"id": None, "answers": {}, "context": {}}
            digest = None
            revision = None
            user_id = None
            valid = False
        else:
            snapshot = {
                "id": record.get("id"),
                "answers": record.get("answers") if isinstance(record.get("answers"), dict) else {},
                "context": record.get("context") if isinstance(record.get("context"), dict) else {},
            }
            digest = source_hash(record)
            context = record.get("context") if isinstance(record.get("context"), dict) else {}
            revision = context.get("revision")
            user_id = record.get("id")
            valid = bool(checked["inputValid"]) and digest is not None and isinstance(user_id, str) and user_id != ""
        return cls(
            _ISSUER,
            user_id=user_id,
            revision=revision,
            source_hash=digest,
            catalog_version=catalog.get("version") if isinstance(catalog, dict) else None,
            config_hash=config_hash,
            input_valid=valid,
            findings=checked["findings"],
            epistemic=checked["epistemic"],
            context_epistemic=checked["contextEpistemic"],
            snapshot=snapshot,
        )

    def rejection(self, current, catalog_version: str, config_hash: str) -> str | None:
        if not isinstance(current, dict):
            return "UNVALIDATED_PROFILE"
        if catalog_version != self.catalog_version or config_hash != self.config_hash:
            return "STALE_VALIDATION"
        if source_hash(current) != self.source_hash:
            return "STALE_VALIDATION"
        context = current.get("context") if isinstance(current.get("context"), dict) else {}
        if context.get("revision") != self.revision or current.get("id") != self.user_id:
            return "STALE_VALIDATION"
        if not self.input_valid:
            return "INVALID_PROFILE"
        return None


def screen_identities(profiles: list) -> dict:
    if any(type(item) is not ValidatedProfile for item in profiles):
        return {"decision": "FAIL_CLOSED", "reasons": ["UNVALIDATED_PROFILE"], "duplicateIds": []}
    grouped: dict[str, int] = {}
    for item in profiles:
        grouped[item.user_id] = grouped.get(item.user_id, 0) + 1
    duplicate_ids = sorted(user_id for user_id, count in grouped.items() if count > 1)
    if duplicate_ids:
        return {"decision": "FAIL_CLOSED", "reasons": ["DUPLICATE_ID"], "duplicateIds": duplicate_ids}
    return {"decision": "UNIQUE", "reasons": [], "duplicateIds": []}
