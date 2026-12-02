"""Frozen B05-01 synthetic fixtures. Independent from b05-inputs manifest."""

from __future__ import annotations

import hashlib
import json
from copy import deepcopy

from decision_b05.constants import DIMENSIONS


def _digest(payload: dict) -> str:
    blob = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def _known(value: float, *, scope: str = "PAIR_GENERAL", critical: bool = False, provenance: str = "DESIGNED_SYNTHETIC_FEATURE") -> dict:
    return {
        "status": "KNOWN",
        "value": value,
        "scope": scope,
        "critical": critical,
        "provenance": provenance,
        "evidenceRefs": ["syn-ev-1"],
        "semanticVerificationStatus": "SYNTHETIC_DESIGNED",
    }


def _unknown(*, critical: bool = False, scope: str = "PAIR_GENERAL") -> dict:
    return {
        "status": "UNKNOWN",
        "value": None,
        "scope": scope,
        "critical": critical,
        "provenance": "DESIGNED_SYNTHETIC_FEATURE",
        "evidenceRefs": [],
        "semanticVerificationStatus": "SYNTHETIC_DESIGNED",
    }


def _na(*, scope: str = "PAIR_GENERAL") -> dict:
    return {
        "status": "NOT_APPLICABLE",
        "value": None,
        "scope": scope,
        "critical": False,
        "provenance": "DESIGNED_SYNTHETIC_FEATURE",
        "evidenceRefs": [],
        "semanticVerificationStatus": "SYNTHETIC_DESIGNED",
    }


def _conflict(*, scope: str = "ACTIVITY:games") -> dict:
    return {
        "status": "CONFLICT",
        "value": None,
        "scope": scope,
        "critical": True,
        "provenance": "DESIGNED_SYNTHETIC_FEATURE",
        "evidenceRefs": ["syn-ev-conflict"],
        "semanticVerificationStatus": "SYNTHETIC_DESIGNED",
    }


def _blocked() -> dict:
    return {
        "status": "BLOCKED",
        "value": None,
        "scope": "HARD_BOUNDARY",
        "critical": True,
        "provenance": "DESIGNED_SYNTHETIC_FEATURE",
        "evidenceRefs": ["syn-ev-boundary"],
        "semanticVerificationStatus": "SYNTHETIC_DESIGNED",
    }


def _all(value: float) -> dict:
    return {dim: _known(value) for dim in DIMENSIONS}


def _mix(**overrides) -> dict:
    base = _all(50.0)
    base.update(overrides)
    return base


def _receipt(
    *,
    pair_id: str,
    owner: str,
    candidate: str,
    purpose: str,
    snap_o: str = "snap-o-1",
    snap_c: str = "snap-c-1",
    hard_boundary: bool = False,
    revoked: bool = False,
    purpose_compatible: bool = True,
    valid_from: str = "2026-12-01T00:00:00Z",
    valid_to: str = "2026-12-31T23:59:59Z",
) -> dict:
    return {
        "receiptId": f"rcpt__{pair_id}",
        "ownerId": owner,
        "candidateId": candidate,
        "purpose": purpose,
        "snapshotRevisionOwner": snap_o,
        "snapshotRevisionCandidate": snap_c,
        "evidenceDigest": f"evd__{pair_id}",
        "validFrom": valid_from,
        "validTo": valid_to,
        "hardBoundaryConflict": hard_boundary,
        "authorizationRevoked": revoked,
        "purposeCompatible": purpose_compatible,
        "receiptBinding": f"{pair_id}::{snap_o}::{snap_c}",
        "researchSource": "B05-01-SYNTHETIC",
    }


def _pair(
    case_id: str,
    owner: str,
    candidate: str,
    *,
    purpose: str = "ROMANTIC_MATCH",
    policy_a: str = "P1",
    policy_b: str = "P1",
    features_a: dict,
    features_b: dict,
    tags: list[str],
    hard_boundary: bool = False,
    revoked: bool = False,
    purpose_compatible: bool = True,
    valid_to: str = "2026-12-31T23:59:59Z",
    snap_o: str = "snap-o-1",
    snap_c: str = "snap-c-1",
    critical_unknowns: list[str] | None = None,
    wrong_direction: bool = False,
    cross_purpose: bool = False,
    formula_only: bool = False,
    ranking_group: str | None = None,
    expected_invariants: dict | None = None,
    assessment: dict | None = None,
) -> dict:
    pair_id = f"{owner}__{candidate}__{purpose}"
    assessment_digest = f"assess__{pair_id}"
    fixture = {
        "caseId": case_id,
        "pairId": pair_id,
        "ownerId": owner,
        "candidateId": candidate,
        "purpose": purpose,
        "policyA": policy_a,
        "policyB": policy_b,
        "featureSpecA": features_a,
        "featureSpecB": features_b,
        "assessmentDigest": assessment_digest,
        "snapshotRevisionOwner": snap_o,
        "snapshotRevisionCandidate": snap_c,
        "eligibilityReceipt": _receipt(
            pair_id=pair_id,
            owner=owner,
            candidate=candidate,
            purpose=purpose,
            snap_o=snap_o,
            snap_c=snap_c,
            hard_boundary=hard_boundary,
            revoked=revoked,
            purpose_compatible=purpose_compatible,
            valid_to=valid_to,
        ),
        "criticalUnknowns": critical_unknowns or [],
        "wrongDirection": wrong_direction,
        "crossPurposeFeatureLeak": cross_purpose,
        "formulaOnly": formula_only,
        "rankingGroup": ranking_group,
        "tags": tags,
        "expectedInvariants": expected_invariants or {},
        "synthetic": True,
        "usableAsTrainingData": False,
        "referenceClass": "DESIGNED_SYNTHETIC_RESEARCH_INPUT",
        "publishesMatch": False,
        "finalRecommendation": False,
    }
    if assessment is not None:
        fixture["endToEndAssessment"] = assessment
    fixture["fixtureDigest"] = _digest({k: fixture[k] for k in fixture if k != "fixtureDigest"})
    return fixture


def build_frozen_fixtures() -> dict:
    """~24 pairs / 48 directions covering required B05-01 cases."""
    pairs = []

    # 1 bidirectional high
    pairs.append(
        _pair(
            "bi-high",
            "u01",
            "u02",
            features_a=_all(90),
            features_b=_all(88),
            tags=["bidirectional_high", "legal"],
        )
    )
    # 2 bidirectional low
    pairs.append(
        _pair(
            "bi-low",
            "u01",
            "u03",
            features_a=_all(20),
            features_b=_all(18),
            tags=["bidirectional_low", "legal"],
        )
    )
    # 3 bidirectional mid
    pairs.append(
        _pair(
            "bi-mid",
            "u01",
            "u04",
            features_a=_all(55),
            features_b=_all(58),
            tags=["bidirectional_mid", "legal"],
        )
    )
    # 4 one-sided high / imbalance 95 vs 30 style via features
    pairs.append(
        _pair(
            "one-sided-high",
            "u05",
            "u06",
            features_a=_all(95),
            features_b=_all(30),
            tags=["one_sided_high", "imbalance", "legal"],
            expected_invariants={"expectArithmeticGeGeometricGeHarmonicGeMin": True},
        )
    )
    # 5 known zero utility dimension
    pairs.append(
        _pair(
            "known-zero",
            "u07",
            "u08",
            features_a=_mix(PREFERENCE_SATISFACTION=_known(0.0)),
            features_b=_all(60),
            tags=["known_zero", "legal"],
            expected_invariants={"knownZeroIsNotUnknown": True},
        )
    )
    # 6 one side unknown
    pairs.append(
        _pair(
            "one-side-unknown",
            "u09",
            "u10",
            features_a=_all(70),
            features_b={dim: _unknown() for dim in DIMENSIONS},
            tags=["one_side_unknown"],
            critical_unknowns=["SIMILARITY"],
        )
    )
    # 7 both unknown
    pairs.append(
        _pair(
            "both-unknown",
            "u11",
            "u12",
            features_a={dim: _unknown() for dim in DIMENSIONS},
            features_b={dim: _unknown() for dim in DIMENSIONS},
            tags=["both_unknown"],
        )
    )
    # 8 partial unknown
    pairs.append(
        _pair(
            "partial-unknown",
            "u13",
            "u14",
            features_a=_mix(COMPATIBILITY=_unknown(critical=True), SHARED_POSSIBILITY=_unknown()),
            features_b=_all(65),
            tags=["partial_unknown"],
            critical_unknowns=["COMPATIBILITY"],
        )
    )
    # 9 all features unknown one direction already covered; add all-feature-unknown both with N/A none
    pairs.append(
        _pair(
            "all-features-unknown-a",
            "u15",
            "u16",
            features_a={dim: _unknown(critical=True) for dim in DIMENSIONS},
            features_b=_all(50),
            tags=["all_features_unknown"],
            critical_unknowns=list(DIMENSIONS),
        )
    )
    # 10 partial N/A
    pairs.append(
        _pair(
            "partial-na",
            "u17",
            "u18",
            purpose="FRIENDSHIP_MATCH",
            features_a=_mix(SHARED_POSSIBILITY=_na(scope="ROMANTIC_ONLY")),
            features_b=_mix(SHARED_POSSIBILITY=_na(scope="ROMANTIC_ONLY")),
            tags=["partial_not_applicable", "legal"],
        )
    )
    # 11 all N/A
    pairs.append(
        _pair(
            "all-na",
            "u19",
            "u20",
            features_a={dim: _na() for dim in DIMENSIONS},
            features_b={dim: _na() for dim in DIMENSIONS},
            tags=["all_not_applicable"],
        )
    )
    # 12 local conflict
    pairs.append(
        _pair(
            "local-conflict",
            "u21",
            "u22",
            features_a=_mix(COMPATIBILITY=_conflict()),
            features_b=_all(70),
            tags=["local_conflict"],
        )
    )
    # 13 hard boundary
    pairs.append(
        _pair(
            "hard-boundary",
            "u23",
            "u24",
            features_a=_all(99),
            features_b=_all(99),
            tags=["hard_boundary"],
            hard_boundary=True,
            expected_invariants={"noPolicyCanRescue": True},
        )
    )
    # 14 purpose incompatible
    pairs.append(
        _pair(
            "purpose-incompatible",
            "u25",
            "u26",
            features_a=_all(80),
            features_b=_all(80),
            tags=["purpose_incompatible"],
            purpose_compatible=False,
        )
    )
    # 15 authorization revoked
    pairs.append(
        _pair(
            "consent-revoked",
            "u27",
            "u28",
            features_a=_all(80),
            features_b=_all(80),
            tags=["authorization_revoked"],
            revoked=True,
        )
    )
    # 16 snapshot expired
    pairs.append(
        _pair(
            "snapshot-expired",
            "u29",
            "u30",
            features_a=_all(80),
            features_b=_all(80),
            tags=["snapshot_expired"],
            valid_to="2026-11-01T00:00:00Z",
        )
    )
    # 17 wrong direction
    pairs.append(
        _pair(
            "wrong-direction",
            "u31",
            "u32",
            features_a=_all(70),
            features_b=_all(70),
            tags=["wrong_direction"],
            wrong_direction=True,
        )
    )
    # 18 cross-purpose feature leak
    pairs.append(
        _pair(
            "cross-purpose",
            "u33",
            "u34",
            purpose="FRIENDSHIP_MATCH",
            features_a=_mix(PREFERENCE_SATISFACTION=_known(80, scope="ROMANTIC_ONLY")),
            features_b=_all(70),
            tags=["cross_purpose_feature"],
            cross_purpose=True,
        )
    )
    # 19-21 ranking group: same owner, three legal candidates, policy switch changes order
    # Distinct feature profiles so P1 (preference-heavy) vs P3 (complementarity/shared) reorder.
    pairs.append(
        _pair(
            "rank-cand-pref",
            "u40",
            "u41",
            policy_a="P1",
            policy_b="P2",
            features_a=_mix(
                SIMILARITY=_known(40),
                COMPLEMENTARITY=_known(30),
                PREFERENCE_SATISFACTION=_known(95),
                COMPATIBILITY=_known(50),
                SHARED_POSSIBILITY=_known(20),
            ),
            features_b=_all(60),
            tags=["ranking_group", "policy_diff", "legal"],
            ranking_group="u40-multi-candidate",
        )
    )
    pairs.append(
        _pair(
            "rank-cand-comp",
            "u40",
            "u42",
            policy_a="P1",
            policy_b="P3",
            features_a=_mix(
                SIMILARITY=_known(35),
                COMPLEMENTARITY=_known(95),
                PREFERENCE_SATISFACTION=_known(40),
                COMPATIBILITY=_known(55),
                SHARED_POSSIBILITY=_known(90),
            ),
            features_b=_all(60),
            tags=["ranking_group", "policy_diff", "legal"],
            ranking_group="u40-multi-candidate",
        )
    )
    pairs.append(
        _pair(
            "rank-cand-sim",
            "u40",
            "u43",
            policy_a="P1",
            policy_b="P4",
            features_a=_mix(
                SIMILARITY=_known(92),
                COMPLEMENTARITY=_known(40),
                PREFERENCE_SATISFACTION=_known(45),
                COMPATIBILITY=_known(70),
                SHARED_POSSIBILITY=_known(35),
            ),
            features_b=_all(60),
            tags=["ranking_group", "policy_diff", "legal"],
            ranking_group="u40-multi-candidate",
        )
    )
    # 22 stable-tie probe (identical utilities; ranking stability covered with u40 group + candidateId tie-break)
    pairs.append(
        _pair(
            "stable-tie",
            "u50",
            "u51",
            features_a=_all(70),
            features_b=_all(70),
            tags=["stable_tie", "legal"],
            expected_invariants={"stableSortOnTies": True},
        )
    )
    # 23 end-to-end assessment mapping case
    e2e_assessment = {
        "pairId": "u60__u61__ROMANTIC_MATCH",
        "purpose": "ROMANTIC_MATCH",
        "ownerId": "u60",
        "candidateId": "u61",
        "snapshotVersions": {"owner": "snap-o-e2e", "candidate": "snap-c-e2e"},
        "assessmentDigest": "assess__u60__u61__ROMANTIC_MATCH",
        "directionAssessments": {
            "A_TO_B": [
                {
                    "direction": "A_TO_B",
                    "relationDimension": dim,
                    "status": "SUPPORTED",
                    "researchScore": score,
                    "hypothesisScope": "PAIR_GENERAL",
                    "subjectEvidenceRefs": ["A1"],
                    "counterpartEvidenceRefs": ["B1"],
                    "provenance": "DETERMINISTIC_EVIDENCE_FEATURE",
                    "semanticVerificationStatus": "SYNTHETIC_DESIGNED",
                }
                for dim, score in zip(
                    DIMENSIONS,
                    [80, 70, 90, 75, 65],
                    strict=True,
                )
            ],
            "B_TO_A": [
                {
                    "direction": "B_TO_A",
                    "relationDimension": dim,
                    "status": "SUPPORTED",
                    "researchScore": score,
                    "hypothesisScope": "PAIR_GENERAL",
                    "subjectEvidenceRefs": ["B1"],
                    "counterpartEvidenceRefs": ["A1"],
                    "provenance": "DETERMINISTIC_EVIDENCE_FEATURE",
                    "semanticVerificationStatus": "SYNTHETIC_DESIGNED",
                }
                for dim, score in zip(
                    DIMENSIONS,
                    [78, 72, 85, 70, 60],
                    strict=True,
                )
            ],
        },
        "publishesMatch": False,
        "finalRecommendation": False,
    }
    pairs.append(
        _pair(
            "e2e-assessment",
            "u60",
            "u61",
            policy_a="P1",
            policy_b="P3",
            features_a=_all(0),  # overwritten by assessment mapping in execute
            features_b=_all(0),
            tags=["end_to_end", "assessment_mapping", "legal"],
            snap_o="snap-o-e2e",
            snap_c="snap-c-e2e",
            assessment=e2e_assessment,
        )
    )
    # 24 threshold borderline / mid-low for threshold analysis
    pairs.append(
        _pair(
            "threshold-border",
            "u70",
            "u71",
            features_a=_all(45),
            features_b=_all(45),
            tags=["threshold_border", "legal"],
        )
    )

    assert len(pairs) == 24
    document = {
        "document": "B05-01-FROZEN-FIXTURES",
        "version": "b05-01-fixtures-0.1",
        "pairCount": len(pairs),
        "directionCount": len(pairs) * 2,
        "inheritsB05InputsManifest": "datasets/b05-inputs/B05-FROZEN-RESEARCH-INPUT-MANIFEST.json",
        "manifestUnchanged": True,
        "synthetic": True,
        "usableAsTrainingData": False,
        "notRealRelationshipGold": True,
        "pairs": pairs,
        "coverageTags": sorted({tag for pair in pairs for tag in pair["tags"]}),
        "publishesMatch": False,
        "finalRecommendation": False,
    }
    document["fixturesDigest"] = _digest({k: document[k] for k in document if k != "fixturesDigest"})
    return document


def load_legacy_manifest_pointer() -> dict:
    return {
        "path": "datasets/b05-inputs/B05-FROZEN-RESEARCH-INPUT-MANIFEST.json",
        "status": "UNCHANGED_INPUT_CONTRACT",
        "note": "B05-01 uses independent fixtures; legacy manifest remains frozen.",
        "publishesMatch": False,
        "finalRecommendation": False,
    }


def clone_fixtures(document: dict) -> dict:
    return deepcopy(document)
