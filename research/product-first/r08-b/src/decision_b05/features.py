"""Relationship feature contract and mapping helpers."""

from __future__ import annotations

import hashlib
import json
from copy import deepcopy

from decision_b05.constants import (
    DIMENSIONS,
    FEATURE_STATUSES,
    MAPPING_VERSION,
    PROVENANCES,
    VALUE_MAX,
    VALUE_MIN,
)


def _digest(payload: dict) -> str:
    blob = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def make_feature(
    *,
    feature_id: str,
    direction: str,
    dimension: str,
    status: str,
    value,
    scope: str,
    evidence_refs: list[str] | None = None,
    source_snapshot_revision: str,
    source_assessment_digest: str,
    provenance: str,
    semantic_verification_status: str = "UNRESOLVED",
    critical: bool = False,
) -> dict:
    if dimension not in DIMENSIONS:
        raise ValueError(f"UNKNOWN_DIMENSION:{dimension}")
    if status not in FEATURE_STATUSES:
        raise ValueError(f"UNKNOWN_STATUS:{status}")
    if provenance not in PROVENANCES:
        raise ValueError(f"UNKNOWN_PROVENANCE:{provenance}")
    value_known = status == "KNOWN"
    if value_known:
        if not isinstance(value, (int, float)) or value != value or abs(value) == float("inf"):
            raise ValueError(f"INVALID_KNOWN_VALUE:{feature_id}")
        if value < VALUE_MIN or value > VALUE_MAX:
            raise ValueError(f"VALUE_OUT_OF_RANGE:{feature_id}")
        numeric = float(value)
    else:
        # Known-zero is only allowed under KNOWN. UNKNOWN / N/A keep null.
        numeric = None
    return {
        "featureId": feature_id,
        "direction": direction,
        "dimension": dimension,
        "scope": scope,
        "status": status,
        "value": numeric,
        "valueKnown": value_known,
        "evidenceRefs": list(evidence_refs or []),
        "sourceSnapshotRevision": source_snapshot_revision,
        "sourceAssessmentDigest": source_assessment_digest,
        "mappingVersion": MAPPING_VERSION,
        "provenance": provenance,
        "semanticVerificationStatus": semantic_verification_status,
        "critical": critical,
        "publishesMatch": False,
        "finalRecommendation": False,
    }


def features_from_spec(direction: str, spec: dict, *, pair_id: str, snapshot_revision: str, assessment_digest: str) -> list[dict]:
    """Build five-dimension features from a designed synthetic/deterministic spec."""
    rows = []
    for dimension in DIMENSIONS:
        item = deepcopy(spec.get(dimension) or {"status": "UNKNOWN", "value": None})
        status = item.get("status", "UNKNOWN")
        rows.append(
            make_feature(
                feature_id=f"{pair_id}__{direction}__{dimension}",
                direction=direction,
                dimension=dimension,
                status=status,
                value=item.get("value"),
                scope=item.get("scope") or "PAIR_GENERAL",
                evidence_refs=item.get("evidenceRefs") or [],
                source_snapshot_revision=snapshot_revision,
                source_assessment_digest=assessment_digest,
                provenance=item.get("provenance") or "DESIGNED_SYNTHETIC_FEATURE",
                semantic_verification_status=item.get("semanticVerificationStatus") or "SYNTHETIC_DESIGNED",
                critical=bool(item.get("critical")),
            )
        )
    return rows


def map_assessment_hypotheses_to_features(assessment: dict, *, direction: str) -> list[dict]:
    """Deterministic mapping from a synthetic RelationshipAssessment to features.

    SUPPORTED is NOT auto-mapped to 100. Mapping table is explicit and versioned.
    MODEL_INFERENCE hypotheses remain MODEL_INFERENCE_FEATURE and stay unverified.
    """
    snapshot_revision = (assessment.get("snapshotVersions") or {}).get(
        "owner" if direction == "A_TO_B" else "candidate",
        assessment.get("snapshotRevision") or "unknown",
    )
    assessment_digest = assessment.get("assessmentDigest") or _digest(assessment)
    pair_id = assessment.get("pairId") or "unknown-pair"
    status_to_feature = {
        "SUPPORTED": ("KNOWN", None),  # value must come from explicit researchScore
        "CONFLICT": ("CONFLICT", None),
        "UNKNOWN": ("UNKNOWN", None),
        "NOT_APPLICABLE": ("NOT_APPLICABLE", None),
    }
    by_dim = {dim: None for dim in DIMENSIONS}
    for hypothesis in assessment.get("directionAssessments", {}).get(direction, []) or assessment.get("hypotheses") or []:
        if hypothesis.get("direction") and hypothesis.get("direction") != direction:
            continue
        dimension = hypothesis.get("relationDimension") or hypothesis.get("dimension")
        if dimension not in DIMENSIONS:
            continue
        status = hypothesis.get("status")
        mapped_status, _ = status_to_feature.get(status, ("UNKNOWN", None))
        # Explicit researchScore only; never coerce SUPPORTED→100 or UNKNOWN→0.
        value = hypothesis.get("researchScore")
        if mapped_status == "KNOWN" and value is None:
            mapped_status = "UNKNOWN"
        provenance = hypothesis.get("provenance") or "DETERMINISTIC_EVIDENCE_FEATURE"
        if provenance == "MODEL_INFERENCE_NOT_USER_EVIDENCE":
            provenance = "MODEL_INFERENCE_FEATURE"
        by_dim[dimension] = make_feature(
            feature_id=f"{pair_id}__{direction}__{dimension}",
            direction=direction,
            dimension=dimension,
            status=mapped_status,
            value=value,
            scope=hypothesis.get("hypothesisScope") or hypothesis.get("scope") or "PAIR_GENERAL",
            evidence_refs=list(hypothesis.get("subjectEvidenceRefs") or []) + list(hypothesis.get("counterpartEvidenceRefs") or []),
            source_snapshot_revision=snapshot_revision,
            source_assessment_digest=assessment_digest,
            provenance=provenance if provenance in PROVENANCES else "DETERMINISTIC_EVIDENCE_FEATURE",
            semantic_verification_status=hypothesis.get("semanticVerificationStatus") or "EVIDENCE_ENTAILMENT_UNVERIFIED",
            critical=bool(hypothesis.get("critical")),
        )
    rows = []
    for dimension in DIMENSIONS:
        if by_dim[dimension] is not None:
            rows.append(by_dim[dimension])
        else:
            rows.append(
                make_feature(
                    feature_id=f"{pair_id}__{direction}__{dimension}",
                    direction=direction,
                    dimension=dimension,
                    status="UNKNOWN",
                    value=None,
                    scope="PAIR_GENERAL",
                    evidence_refs=[],
                    source_snapshot_revision=snapshot_revision,
                    source_assessment_digest=assessment_digest,
                    provenance="DETERMINISTIC_EVIDENCE_FEATURE",
                    semantic_verification_status="MISSING_HYPOTHESIS",
                )
            )
    return rows


def feature_snapshot(pair_id: str, direction: str, features: list[dict], *, subject_user_id: str, counterpart_user_id: str, purpose: str) -> dict:
    body = {
        "featureSnapshotId": f"fs__{pair_id}__{direction}",
        "pairId": pair_id,
        "direction": direction,
        "subjectUserId": subject_user_id,
        "counterpartUserId": counterpart_user_id,
        "purpose": purpose,
        "features": features,
        "mappingVersion": MAPPING_VERSION,
        "synthetic": True,
        "usableAsTrainingData": False,
        "publishesMatch": False,
        "finalRecommendation": False,
    }
    body["featureSnapshotDigest"] = _digest({k: body[k] for k in body if k != "featureSnapshotDigest"})
    return body
