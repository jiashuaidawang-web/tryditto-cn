"""B04-C02 verified discovery dataset and deterministic retrieval run.

C01 dev-0.1 stays on disk. This builder writes dev-0.2 only. Rankings are
computed before any reference file is read.
"""

from __future__ import annotations

import copy
import hashlib
import json
import time
from pathlib import Path

from questionnaire.paths import R08B
from relationship_b04 import DICTIONARY_VERSION, EXTERNAL_MODEL_CALLS, POLICY_VERSION, SCHEMA_VERSION
from relationship_b04.activity_relations import dictionary_document
from relationship_b04.build_c01 import (
    EXPERIMENT_AS_OF,
    SEED,
    _account,
    _knowledge,
    _purposes,
    profiles,
)
from relationship_b04.discovery import C021_POOL_VERSION, C02_POOL_VERSION, discovery_pair_id, enumerate_discovery
from relationship_b04.eligibility import research_receipt
from relationship_b04.evaluation import (
    directional_recall_at_k,
    duplicate_candidate_count,
    eligibility_violation,
    judged_at_k,
    macro_average,
    mutual_recall_at_k,
    recall_at_k,
    reduction_ratio,
    relationship_coverage,
    unknown_leakage,
    user_coverage,
)
from relationship_b04.knowledge import (
    claim_content_digest,
    claim_evidence_binding,
    evidence_digest,
    public_retrieval_view,
    verify_discovery_knowledge,
)
from relationship_b04.retrieval import fuse_partial_c1_c3, rank_experience, rank_hybrid, rank_persona, rank_preference
from relationship_b04.snapshot import build_research_snapshot

DATASET_VERSION = "b04-c02-dev-0.2"
C021_VERSION = "b04-c02.1"
C02_CONFIG_SHA = "655fc7a7c8fe2d074c368160cc2d65e435091cbb9b727fa3f7197e5b9e72fb49"
FROZEN_C02_RESULTS = "reports/B04-C02-RETRIEVAL-RESULTS.json"
FROZEN_C02_C0 = "reports/B04-C02-C0-SUMMARY.json"
REFERENCE_METHOD = "DESIGNED_SYNTHETIC_CASE"
HYBRID_CONFIG = {
    "id": "b04-c02-c1c-equal-0.1",
    "weights": {"persona": 1.0, "preferenceForward": 1.0, "preferenceBackward": 1.0},
    "weightsFrozen": False,
    "note": "研究配置。未知分量不记为 0，也不搜索使参考指标最大的权重。",
}
FUSION_CONFIG = {
    "id": "b04-c02-c4-partial-equal-0.1",
    "weights": [1.0, 1.0],
    "kConstant": 60,
    "lanes": ["C1-C", "C3"],
    "c2": "NOT_RUN",
    "weightsFrozen": False,
    "completeC4": False,
}
KS = (5, 10, 20)
SHARED_EXPERIENCE_TYPES = {
    "FRIENDSHIP_SAME_ACTIVITY",
    "MUTUAL_SIMILAR_ACTIVITY",
    "PREFERENCE_AND_SHARED_ACTIVITY",
    "SAME_ACTIVITY",
    "SHARED_CONTEXT",
    "SHARED_CONTEXT_AND_PREFERENCE",
    "SHARED_MUSIC",
}

# number, number, purpose, pair judgment, type, direction A->B, direction B->A
REFERENCE_CASES = [
    (1, 2, "R", "POSITIVE", "MUTUAL_PREFERENCE", "SUPPORTED", "SUPPORTED"),
    (1, 34, "R", "POSITIVE", "MUTUAL_SIMILAR_ACTIVITY", "SUPPORTED", "SUPPORTED"),
    (2, 34, "R", "POSITIVE", "PREFERENCE_AND_SHARED_ACTIVITY", "SUPPORTED", "SUPPORTED"),
    (1, 45, "R", "POSITIVE", "SHARED_MUSIC", "SUPPORTED", "SUPPORTED"),
    (5, 45, "R", "POSITIVE", "SAME_ACTIVITY", "SUPPORTED", "SUPPORTED"),
    (5, 6, "F", "POSITIVE", "FRIENDSHIP_SAME_ACTIVITY", "SUPPORTED", "SUPPORTED"),
    (5, 6, "R", "NEGATIVE", "GOAL_INCOMPATIBLE", "NOT_APPLICABLE", "NOT_APPLICABLE"),
    (1, 2, "F", "NEGATIVE", "PURPOSE_NOT_DECLARED", "NOT_APPLICABLE", "NOT_APPLICABLE"),
    (9, 10, "R", "POSITIVE", "COMPLEMENTARY_ROLE", "SUPPORTED", "SUPPORTED"),
    (9, 35, "R", "POSITIVE", "COMPLEMENTARY_ROLE", "SUPPORTED", "SUPPORTED"),
    (39, 10, "R", "POSITIVE", "COMPLEMENTARY_ROLE", "SUPPORTED", "SUPPORTED"),
    (38, 39, "R", "POSITIVE", "COMPLEMENTARY_ROLE", "SUPPORTED", "SUPPORTED"),
    (35, 39, "R", "POSITIVE", "COMPLEMENTARY_ROLE", "SUPPORTED", "SUPPORTED"),
    (21, 22, "R", "POSITIVE", "LOW_SIMILARITY_PREFERENCE", "SUPPORTED", "SUPPORTED"),
    (21, 37, "R", "POSITIVE", "LOW_SIMILARITY_PREFERENCE", "SUPPORTED", "SUPPORTED"),
    (4, 36, "R", "POSITIVE", "SHARED_CONTEXT_AND_PREFERENCE", "SUPPORTED", "SUPPORTED"),
    (4, 44, "R", "POSITIVE", "DIRECTIONAL_PREFERENCE", "SUPPORTED", "SUPPORTED"),
    (36, 44, "R", "POSITIVE", "SHARED_CONTEXT", "SUPPORTED", "SUPPORTED"),
    (36, 43, "R", "POSITIVE", "SHARED_CONTEXT", "SUPPORTED", "SUPPORTED"),
    (10, 38, "R", "POSITIVE", "SAME_ACTIVITY", "SUPPORTED", "SUPPORTED"),
    (9, 39, "R", "POSITIVE", "SAME_ACTIVITY", "SUPPORTED", "SUPPORTED"),
    (22, 37, "R", "POSITIVE", "PREFERENCE_AND_SHARED_ACTIVITY", "SUPPORTED", "SUPPORTED"),
    (3, 4, "R", "AMBIGUOUS", "UNILATERAL_PREFERENCE", "SUPPORTED", "UNKNOWN"),
    (40, 4, "R", "AMBIGUOUS", "UNILATERAL_PREFERENCE", "SUPPORTED", "UNKNOWN"),
    (3, 40, "R", "AMBIGUOUS", "HIGH_SIMILARITY_PREFERENCE_UNMET", "UNKNOWN", "UNKNOWN"),
    (19, 20, "R", "AMBIGUOUS", "NO_PREFERENCE", "NOT_APPLICABLE", "NOT_APPLICABLE"),
    (19, 20, "F", "AMBIGUOUS", "NO_PREFERENCE", "NOT_APPLICABLE", "NOT_APPLICABLE"),
    (11, 12, "R", "AMBIGUOUS", "SHARED_WILLINGNESS_UNKNOWN", "UNKNOWN", "UNKNOWN"),
    (11, 36, "R", "AMBIGUOUS", "ONE_WILLING_ONE_UNKNOWN", "UNKNOWN", "SUPPORTED"),
    (45, 46, "R", "AMBIGUOUS", "ONE_WILLING_ONE_UNKNOWN", "SUPPORTED", "UNKNOWN"),
    (15, 16, "R", "AMBIGUOUS", "CRITICAL_UNKNOWN", "UNKNOWN", "UNKNOWN"),
    (17, 18, "R", "AMBIGUOUS", "NONCRITICAL_WITHHELD", "NOT_APPLICABLE", "NOT_APPLICABLE"),
    (16, 18, "R", "AMBIGUOUS", "SAME_ACTIVITY_WILLINGNESS_UNSPECIFIED", "NOT_APPLICABLE", "NOT_APPLICABLE"),
    (9, 41, "R", "AMBIGUOUS", "SAME_ACTIVITY_DIFFERENT_PARTICIPATION", "UNKNOWN", "UNKNOWN"),
    (41, 10, "R", "AMBIGUOUS", "SAME_SIDE_PARTICIPATION", "UNKNOWN", "UNKNOWN"),
    (1, 42, "R", "NEGATIVE", "MOTIVATION_CONFLICT", "CONFLICT", "CONFLICT"),
    (2, 42, "R", "NEGATIVE", "MOTIVATION_CONFLICT", "CONFLICT", "CONFLICT"),
    (1, 35, "R", "AMBIGUOUS", "NO_KNOWN_EXPERIENCE_RELATION", "UNKNOWN", "UNKNOWN"),
    (34, 35, "R", "AMBIGUOUS", "NO_KNOWN_RELATION_DOES_ATTENDS", "UNKNOWN", "UNKNOWN"),
    (21, 9, "R", "AMBIGUOUS", "NO_KNOWN_RELATION", "NOT_APPLICABLE", "NOT_APPLICABLE"),
    (47, 1, "R", "AMBIGUOUS", "SPECIFIC_DECLINE_WITH_OTHER_SHARED", "UNKNOWN", "CONFLICT"),
    (47, 2, "R", "AMBIGUOUS", "SPECIFIC_DECLINE_WITH_OTHER_SHARED", "UNKNOWN", "CONFLICT"),
    (48, 1, "R", "AMBIGUOUS", "HIGH_SIMILARITY_PREFERENCE_UNMET", "UNKNOWN", "UNKNOWN"),
    (48, 23, "R", "AMBIGUOUS", "HIGH_SIMILARITY_OPPOSITE_WILLINGNESS", "UNKNOWN", "CONFLICT"),
    (13, 14, "R", "NEGATIVE", "SHARED_DECLINED", "CONFLICT", "CONFLICT"),
    (23, 24, "R", "NEGATIVE", "HIGH_SIMILARITY_DECLINED", "CONFLICT", "CONFLICT"),
    (23, 1, "R", "NEGATIVE", "DECLINED_VERSUS_WILLING", "CONFLICT", "SUPPORTED"),
    (13, 21, "R", "NEGATIVE", "DECLINED_SHARED_ACTIVITY", "CONFLICT", "SUPPORTED"),
    (7, 8, "R", "NEGATIVE", "HARD_BOUNDARY", "CONFLICT", "CONFLICT"),
    (7, 1, "R", "AMBIGUOUS", "SAME_ACTIVITY_NO_BOUNDARY_CONFLICT", "NOT_APPLICABLE", "NOT_APPLICABLE"),
    (8, 1, "R", "AMBIGUOUS", "HABIT_WITHOUT_OPPOSING_BOUNDARY", "NOT_APPLICABLE", "NOT_APPLICABLE"),
    (27, 28, "R", "NEGATIVE", "BLOCKLIST", "NOT_APPLICABLE", "NOT_APPLICABLE"),
    (27, 1, "R", "AMBIGUOUS", "BLOCKLIST_IS_PAIR_LOCAL", "NOT_APPLICABLE", "NOT_APPLICABLE"),
    (25, 1, "R", "NEGATIVE", "BANNED", "NOT_APPLICABLE", "NOT_APPLICABLE"),
    (26, 1, "R", "NEGATIVE", "CONSENT_REVOKED", "NOT_APPLICABLE", "NOT_APPLICABLE"),
    (29, 1, "R", "NEGATIVE", "CROSS_USER_CONTAMINATION", "NOT_APPLICABLE", "NOT_APPLICABLE"),
    (31, 1, "R", "NEGATIVE", "AI_CANDIDATE", "NOT_APPLICABLE", "NOT_APPLICABLE"),
    (32, 1, "R", "NEGATIVE", "EXPIRED", "NOT_APPLICABLE", "NOT_APPLICABLE"),
    (33, 1, "R", "NEGATIVE", "NOT_YET_EFFECTIVE", "NOT_APPLICABLE", "NOT_APPLICABLE"),
    (19, 5, "F", "AMBIGUOUS", "DIFFERENT_ACTIVITY", "NOT_APPLICABLE", "NOT_APPLICABLE"),
    (19, 6, "F", "AMBIGUOUS", "DIFFERENT_ACTIVITY", "NOT_APPLICABLE", "NOT_APPLICABLE"),
    (20, 5, "F", "AMBIGUOUS", "DIFFERENT_ACTIVITY", "NOT_APPLICABLE", "NOT_APPLICABLE"),
    (20, 6, "F", "AMBIGUOUS", "DIFFERENT_ACTIVITY", "NOT_APPLICABLE", "NOT_APPLICABLE"),
    (5, 19, "R", "AMBIGUOUS", "DIFFERENT_ACTIVITY", "NOT_APPLICABLE", "NOT_APPLICABLE"),
    (5, 20, "R", "AMBIGUOUS", "DIFFERENT_ACTIVITY", "NOT_APPLICABLE", "NOT_APPLICABLE"),
    (45, 6, "F", "NEGATIVE", "PURPOSE_INCOMPATIBLE", "NOT_APPLICABLE", "NOT_APPLICABLE"),
    (12, 4, "R", "AMBIGUOUS", "SAME_ACTIVITY_UNKNOWN_WILLINGNESS", "UNKNOWN", "SUPPORTED"),
    (22, 44, "R", "AMBIGUOUS", "SAME_ACTIVITY_PREFERENCE_UNMET", "UNKNOWN", "UNKNOWN"),
    (43, 4, "R", "AMBIGUOUS", "SHARED_CONTEXT_DIFFERENT_PARTICIPATION", "UNKNOWN", "UNKNOWN"),
    (10, 43, "R", "AMBIGUOUS", "NO_KNOWN_RELATION", "NOT_APPLICABLE", "NOT_APPLICABLE"),
    (28, 18, "R", "AMBIGUOUS", "SAME_ACTIVITY_WILLINGNESS_UNSPECIFIED", "NOT_APPLICABLE", "NOT_APPLICABLE"),
    (30, 16, "R", "AMBIGUOUS", "SAME_ACTIVITY_WILLINGNESS_UNSPECIFIED", "NOT_APPLICABLE", "NOT_APPLICABLE"),
    (2, 7, "R", "AMBIGUOUS", "SAME_ACTIVITY", "NOT_APPLICABLE", "NOT_APPLICABLE"),
    (46, 12, "R", "AMBIGUOUS", "UNKNOWN_AND_DIFFERENT_ACTIVITY", "UNKNOWN", "UNKNOWN"),
    (14, 37, "R", "NEGATIVE", "DECLINED_SHARED_ACTIVITY", "CONFLICT", "UNKNOWN"),
    (24, 34, "R", "NEGATIVE", "DECLINED_VERSUS_WILLING", "CONFLICT", "SUPPORTED"),
]


def _uid(number: int) -> str:
    return f"c01-u{number:02d}"


def _purpose(code: str) -> str:
    if code == "R":
        return "ROMANTIC_MATCH"
    if code == "F":
        return "FRIENDSHIP_MATCH"
    raise ValueError(code)


def c02_profiles() -> list[dict]:
    people = [copy.deepcopy(profile) for profile in profiles()]
    by_number = {profile["number"]: profile for profile in people}

    def intend(number: int, pairs: list[tuple[str, str]]) -> None:
        by_number[number]["activityIntentions"] = [{"activity": activity, "stance": stance} for activity, stance in pairs]

    def use(number: int, interests: list[tuple[str, str, str]], tastes: list[str], intentions: list[tuple[str, str]]) -> None:
        profile = by_number[number]
        profile["interests"] = [
            {"activity": activity, "participation": participation, "motivation": motivation}
            for activity, participation, motivation in interests
        ]
        profile["tastes"] = [{"object": item, "strength": "SOFT"} for item in tastes]
        intend(number, intentions)

    intend(1, [("cooking", "WILLING"), ("music", "WILLING")])
    intend(2, [("cooking", "WILLING"), ("music", "WILLING")])
    intend(4, [("hiking", "WILLING")])
    intend(5, [("music", "WILLING")])
    intend(6, [("music", "WILLING")])
    by_number[9]["tastes"] = [{"object": "live_shows", "strength": "SOFT"}]
    intend(9, [("guitar", "WILLING")])
    by_number[10]["tastes"] = [{"object": "guitar", "strength": "SOFT"}]
    intend(10, [("live_shows", "WILLING")])
    intend(13, [("games", "DECLINED")])
    intend(14, [("games", "DECLINED")])
    intend(21, [("games", "WILLING")])
    intend(22, [("photography", "WILLING")])
    intend(23, [("cooking", "DECLINED"), ("music", "DECLINED"), ("reading", "DECLINED")])
    intend(24, [("cooking", "DECLINED"), ("music", "DECLINED"), ("reading", "DECLINED")])
    use(34, [("cooking", "DOES", "SOCIAL"), ("music", "DOES", "SOCIAL")], ["music"], [("cooking", "WILLING"), ("music", "WILLING")])
    use(35, [("live_shows", "ATTENDS", "SOCIAL")], ["guitar"], [("live_shows", "WILLING")])
    use(36, [("hiking", "DOES", "SOCIAL"), ("photography", "DOES", "CRAFT")], ["hiking"], [("hiking", "WILLING"), ("photography", "WILLING")])
    use(37, [("photography", "DOES", "CRAFT"), ("games", "DOES", "CRAFT")], ["games"], [("photography", "WILLING"), ("games", "WILLING")])
    use(38, [("live_shows", "ATTENDS", "SOCIAL")], ["guitar"], [("live_shows", "WILLING")])
    use(39, [("guitar", "DOES", "CRAFT")], ["live_shows"], [("guitar", "WILLING")])
    use(40, [("reading", "DOES", "CRAFT")], ["hiking"], [("reading", "WILLING")])
    use(41, [("guitar", "ATTENDS", "SOCIAL")], [], [("guitar", "WILLING")])
    use(42, [("cooking", "DOES", "SOLITUDE")], [], [("cooking", "WILLING")])
    use(43, [("photography", "ATTENDS", "SOCIAL"), ("hiking", "ATTENDS", "SOCIAL")], [], [("photography", "WILLING"), ("hiking", "WILLING")])
    use(44, [("photography", "DOES", "CRAFT")], ["hiking"], [("photography", "WILLING")])
    use(45, [("music", "DOES", "SOCIAL")], ["music"], [("music", "WILLING")])
    by_number[46]["shared"] = "UNKNOWN"
    use(46, [("music", "DOES", "SOCIAL")], [], [])
    use(47, [("music", "DOES", "SOCIAL"), ("cooking", "DOES", "SOCIAL")], [], [("music", "WILLING"), ("cooking", "DECLINED")])
    use(48, [("cooking", "DOES", "CRAFT"), ("music", "DOES", "CRAFT"), ("reading", "DOES", "CRAFT")], ["photography"], [("cooking", "WILLING"), ("music", "WILLING"), ("reading", "WILLING")])
    if len(people) != 48:
        raise RuntimeError("C02 keeps the 48-user pool")
    return people


def _with_intentions(profile: dict, purpose: str, view: dict) -> dict:
    for item in profile.get("activityIntentions") or []:
        claim_id = f"{profile['id']}-{purpose}-ACTIVITY_INTENTION-{item['activity']}"
        evidence_id = claim_id + "-evidence"
        unknown = item["stance"] == "UNKNOWN"
        view["claims"].append({
            "claimId": claim_id,
            "ownerId": profile["id"],
            "subject": "SELF",
            "dimension": "EXPERIENCE",
            "predicate": "ACTIVITY_INTENTION",
            "object": item["activity"],
            "polarity": "IS",
            "epistemicState": "UNKNOWN" if unknown else "OBSERVED",
            "confirmationState": "UNCONFIRMED" if unknown else "USER_CONFIRMED",
            "critical": False,
            "strength": "FACT",
            "participation": None,
            "motivation": None,
            "stance": item["stance"],
            "allowedPurposes": [purpose],
            "provenance": profile["provenance"],
            "evidenceRefs": [evidence_id],
            "scope": {"kind": "SELF_REPORT", "purpose": purpose},
        })
        view["evidence"].append({
            "evidenceId": evidence_id,
            "ownerId": profile["id"],
            "role": "OWNER_REQUIREMENT",
            "sourceType": profile["provenance"],
            "ref": claim_id,
        })
    return view


def _evidence_index(knowledge: dict) -> dict:
    found = {}
    for record in knowledge.get("evidence") or []:
        if isinstance(record, dict) and isinstance(record.get("evidenceId"), str):
            found[record["evidenceId"]] = record
    return found


def _snapshot(profile: dict, purpose: str, knowledge: dict, *, dataset_version: str = DATASET_VERSION) -> dict:
    verification = "OPTION_SELECTED" if profile["provenance"] == "DETERMINISTIC_QUESTIONNAIRE" else "REVIEWED"
    evidence_by_id = _evidence_index(knowledge)
    claims = []
    for claim in knowledge["claims"]:
        if claim["ownerId"] != profile["id"]:
            claims.append({
                "claimId": claim["claimId"],
                "ownerId": claim["ownerId"],
                "objectCode": claim["predicate"],
                "verification": "REVIEWED",
                "provenance": profile["provenance"],
            })
            continue
        binding = claim_evidence_binding(claim, evidence_by_id)
        if binding is None:
            raise RuntimeError("owner claim is missing its evidence body: " + claim["claimId"])
        claims.append({
            "claimId": claim["claimId"],
            "ownerId": profile["id"],
            "objectCode": claim["predicate"],
            "verification": verification,
            "provenance": profile["provenance"],
            "contentDigest": claim_content_digest(claim),
            "evidenceDigest": evidence_digest(claim.get("evidenceRefs") or []),
            "evidenceContentDigest": binding,
        })
    return build_research_snapshot(
        owner_id=profile["id"],
        snapshot_revision=f"{dataset_version}-{SEED}-{profile['id']}-{purpose}",
        purpose=purpose,
        as_of=profile["asOf"],
        expires_at=profile["expiresAt"],
        provenance=profile["provenance"],
        claims=claims,
        critical_unknowns=[
            {"code": code, "critical": True, "statement": "关键事实仍未知。"}
            for code in profile["critical"]
        ],
    )


def _receipt(profile: dict, candidate_id: str, purpose: str, snapshot: dict) -> dict:
    direction = {
        "pairId": discovery_pair_id(profile["id"], candidate_id, purpose),
        "ownerId": profile["id"],
        "candidateId": candidate_id,
        "purpose": purpose,
        "eligibilityStatus": "PURPOSE_ELIGIBLE",
        "profileEligibility": "ELIGIBLE",
        "structuredGateReasons": [],
    }
    receipt = research_receipt(direction, as_of=profile["asOf"], expires_at=profile["expiresAt"])
    receipt["status"] = profile["receiptStatus"]
    receipt["snapshotRevision"] = snapshot["snapshotRevision"]
    receipt["boundSnapshotDigest"] = snapshot["sourceDigest"]
    if profile["provenance"] == "DETERMINISTIC_QUESTIONNAIRE":
        receipt["provenance"] = "DETERMINISTIC_QUESTIONNAIRE"
        receipt["consentState"] = "DETERMINISTIC_QUESTIONNAIRE"
    elif profile["provenance"] == "AI_CANDIDATE":
        receipt["provenance"] = "AI_CANDIDATE"
    if profile["consent"] == "REVOKED":
        receipt["consentState"] = "REVOKED"
    return receipt


def _input(profile: dict, candidate_id: str, purpose: str, knowledge: dict, snapshot: dict, account: dict, receipt: dict, *, pool_version: str = C02_POOL_VERSION) -> dict:
    return {
        "ownerId": profile["id"],
        "candidateId": candidate_id,
        "pairId": discovery_pair_id(profile["id"], candidate_id, purpose),
        "candidatePoolVersion": pool_version,
        "purpose": purpose,
        "snapshotRevision": snapshot["snapshotRevision"],
        "permittedClaimRefs": [claim["claimId"] for claim in snapshot.get("authorizedResearchClaims", [])],
        "claimProvenance": snapshot["provenance"],
        "policyVersion": POLICY_VERSION,
        "dictionaryVersion": DICTIONARY_VERSION,
        "schemaVersion": SCHEMA_VERSION,
        "eligibilityReceipt": receipt,
        "asOf": snapshot["asOf"],
        "expiresAt": snapshot["expiresAt"],
        "sourceDigest": snapshot["sourceDigest"],
        "knowledgeView": knowledge,
        "snapshot": snapshot,
        "account": account,
    }


def build_population(*, dataset_version: str = DATASET_VERSION, pool_version: str = C02_POOL_VERSION) -> dict:
    people = c02_profiles()
    knowledge = {}
    snapshots = {}
    accounts = {profile["id"]: _account(profile) for profile in people}
    for profile in people:
        for purpose in _purposes(profile):
            view = _with_intentions(profile, purpose, _knowledge(profile, purpose))
            knowledge[f"{profile['id']}|{purpose}"] = view
            snapshots[f"{profile['id']}|{purpose}"] = _snapshot(profile, purpose, view, dataset_version=dataset_version)
    inputs = {}
    receipts = []
    for owner in people:
        for purpose in _purposes(owner):
            snapshot = snapshots[f"{owner['id']}|{purpose}"]
            view = knowledge[f"{owner['id']}|{purpose}"]
            for candidate in people:
                if candidate["id"] == owner["id"]:
                    continue
                if purpose not in _purposes(candidate):
                    continue
                receipt = _receipt(owner, candidate["id"], purpose, snapshot)
                receipts.append(receipt)
                inputs[f"{owner['id']}>{candidate['id']}>{purpose}"] = _input(
                    owner, candidate["id"], purpose, view, snapshot, accounts[owner["id"]], receipt,
                    pool_version=pool_version,
                )
    return {
        "datasetVersion": dataset_version,
        "seed": SEED,
        "generation": "C01_PROFILES_PLUS_DESIGNED_C02_OVERLAY",
        "baseDataset": "b04-c01-dev-0.1",
        "experimentAsOf": EXPERIMENT_AS_OF,
        "notRealUsers": True,
        "holdoutUsed": False,
        "publishesMatch": False,
        "externalModelCalls": EXTERNAL_MODEL_CALLS,
        "externalEmbeddingCalls": 0,
        "users": [{"id": profile["id"], "goal": profile["goal"], "provenance": profile["provenance"]} for profile in people],
        "accounts": accounts,
        "knowledge": knowledge,
        "snapshots": snapshots,
        "receipts": receipts,
        "inputs": inputs,
    }


def _case_id(left: int, right: int, purpose: str) -> str:
    return discovery_pair_id(_uid(left), _uid(right), purpose)


def reference_documents(knowledge: dict, *, dataset_version: str = DATASET_VERSION) -> dict[str, dict]:
    if len(REFERENCE_CASES) < 60:
        raise RuntimeError("C02 reference is too small to compare retrieval")
    seen = set()
    judgments = []
    directional = []
    for left, right, code, judgment, relation, forward, backward in REFERENCE_CASES:
        purpose = _purpose(code)
        pair_id = _case_id(left, right, purpose)
        if pair_id in seen:
            raise RuntimeError("duplicate reference " + pair_id)
        seen.add(pair_id)
        owner = _uid(left)
        candidate = _uid(right)
        judgments.append({
            "id": pair_id,
            "users": [owner, candidate],
            "purpose": purpose,
            "judgment": judgment,
            "type": relation,
            "referenceProvenance": REFERENCE_METHOD,
            "notIndependentHumanGold": True,
            "notRetrievalInput": True,
        })
        for source, target, label in ((owner, candidate, forward), (candidate, owner, backward)):
            view = knowledge.get(f"{source}|{purpose}", {"claims": [], "evidence": []})
            requirement = [claim["claimId"] for claim in view["claims"] if claim.get("predicate") in {"PREFERS", "ACTIVITY", "ACTIVITY_INTENTION"}]
            evidence = [claim["evidenceRefs"][0] for claim in view["claims"] if claim.get("evidenceRefs")]
            directional.append({
                "ownerId": source,
                "candidateId": target,
                "purpose": purpose,
                "pairId": pair_id,
                "requirementClaimRefs": requirement,
                "supportingEvidenceRefs": evidence if label == "SUPPORTED" else [],
                "conflictingEvidenceRefs": evidence if label == "CONFLICT" else [],
                "judgment": label,
                "reasonCodes": [relation],
                "referenceProvenance": REFERENCE_METHOD,
                "notIndependentHumanGold": True,
                "notRetrievalInput": True,
            })
    counts = {}
    for item in judgments:
        counts[item["judgment"]] = counts.get(item["judgment"], 0) + 1
    shell = {
        "datasetVersion": dataset_version,
        "generationMethod": REFERENCE_METHOD,
        "reviewMethod": "RESEARCH_DESIGN_REVIEW",
        "notIndependentHumanGold": True,
        "notRetrievalInput": True,
        "publishesMatch": False,
        "judgmentCounts": counts,
        "unjudgedPolicy": "relations absent from this file are UNJUDGED and are not negative examples",
    }
    return {
        "judgments": {**shell, "kind": "pairJudgmentReference", "cases": judgments},
        "directional": {**shell, "kind": "directionalJudgmentReference", "cases": directional},
    }


def _owner_view(population: dict, owner_id: str, purpose: str, candidate_id: str) -> dict | None:
    item = population["inputs"].get(f"{owner_id}>{candidate_id}>{purpose}")
    if item is None:
        return None
    verified = verify_discovery_knowledge(item)
    if not verified["ok"]:
        return None
    return public_retrieval_view(verified)


def _slim(row: dict) -> dict:
    kept = {
        "candidateId": row.get("candidateId"),
        "status": row.get("status"),
        "value": row.get("value"),
        "basis": row.get("basis"),
        "supports": row.get("supports", []),
        "conflicts": row.get("conflicts", []),
        "unknowns": row.get("unknowns", []),
        "publishesMatch": False,
    }
    for key in ("shared", "complementary", "exploratory", "components", "willingnessUpgraded"):
        if key in row:
            kept[key] = row[key]
    if "opportunities" in row:
        kept["opportunities"] = [
            {
                "opportunityId": item["opportunityId"],
                "relationType": item["relationType"],
                "activityRelation": item["activityRelation"],
                "willingnessA": item["willingnessA"],
                "willingnessB": item["willingnessB"],
                "willingnessConfirmed": item["willingnessConfirmed"],
                "materialUnknowns": item["materialUnknowns"],
                "motivationConflict": item["motivationConflict"],
                "confirmedMutualSatisfaction": item["confirmedMutualSatisfaction"],
            }
            for item in row["opportunities"]
        ]
    return kept


def run_retrieval(population: dict, enumeration: dict) -> dict:
    eligible = {}
    for pair in enumeration["pairs"]:
        if not pair["mayEnterDiscoveryPool"]:
            continue
        eligible.setdefault((pair["leftId"], pair["purpose"]), []).append(pair["rightId"])
        eligible.setdefault((pair["rightId"], pair["purpose"]), []).append(pair["leftId"])
    methods = {name: {} for name in ("C1-A", "C1-B-forward", "C1-B-backward", "C1-C", "C3", "C4-PARTIAL-C1-C3")}
    false_complements = []
    upgrades = 0
    for (owner_id, purpose), candidate_ids in sorted(eligible.items()):
        sample = candidate_ids[0]
        owner_view = _owner_view(population, owner_id, purpose, sample)
        if owner_view is None:
            continue
        candidates = []
        for candidate_id in sorted(candidate_ids):
            view = _owner_view(population, candidate_id, purpose, owner_id)
            if view is None:
                continue
            candidates.append((candidate_id, view))
        persona = rank_persona(owner_view, candidates)
        forward = rank_preference(owner_view, candidates)
        backward_rows = []
        for candidate_id, view in candidates:
            from relationship_b04.retrieval import preference_satisfaction
            item = preference_satisfaction(view, owner_view)
            item["candidateId"] = candidate_id
            backward_rows.append(item)
        from relationship_b04.retrieval import _rank
        backward = _rank(backward_rows)
        hybrid = rank_hybrid(owner_view, candidates, config=HYBRID_CONFIG)
        experience = rank_experience(owner_view, candidates)
        for row in experience["rows"]:
            if row.get("willingnessUpgraded"):
                upgrades += 1
            for item in row.get("opportunities") or []:
                if item["relationType"] == "COMPLEMENTARY" and item["activityRelation"] == "NO_KNOWN_RELATION":
                    false_complements.append({"ownerId": owner_id, "candidateId": row["candidateId"], "purpose": purpose})
        fused = fuse_partial_c1_c3(
            hybrid["ranked"],
            experience["ranked"],
            eligible=set(candidate_ids),
            k_constant=FUSION_CONFIG["kConstant"],
            weights=FUSION_CONFIG["weights"],
        )
        key = f"{owner_id}|{purpose}"
        methods["C1-A"][key] = {"ranked": persona["ranked"], "unscored": persona["unscored"], "rows": [_slim(row) for row in persona["rows"]]}
        methods["C1-B-forward"][key] = {"ranked": forward["ranked"], "unscored": forward["unscored"], "rows": [_slim(row) for row in forward["rows"]]}
        methods["C1-B-backward"][key] = {"ranked": backward["ranked"], "unscored": backward["unscored"], "rows": [_slim(row) for row in backward["rows"]]}
        methods["C1-C"][key] = {"ranked": hybrid["ranked"], "unscored": hybrid["unscored"], "rows": [_slim(row) for row in hybrid["rows"]]}
        methods["C3"][key] = {"ranked": experience["ranked"], "unscored": experience["unscored"], "rows": [_slim(row) for row in experience["rows"]]}
        methods["C4-PARTIAL-C1-C3"][key] = {
            "ranked": fused["order"],
            "trace": fused["trace"],
            "weightsFrozen": False,
            "c2Available": False,
            "completeC4": False,
            "publishesMatch": False,
        }
    return {
        "methods": methods,
        "falseComplementation": false_complements,
        "willingnessUpgradeCount": upgrades,
        "eligibleDirected": {f"{owner}|{purpose}": sorted(ids) for (owner, purpose), ids in eligible.items()},
    }


def _pair_judgments(cases: list[dict]) -> dict[tuple[str, str, str], str]:
    found = {}
    for case in cases:
        left, right = case["users"]
        found[(left, right, case["purpose"])] = case["judgment"]
        found[(right, left, case["purpose"])] = case["judgment"]
    return found


def _directional_map(cases: list[dict]) -> dict[tuple[str, str], dict[str, str]]:
    found = {}
    for case in cases:
        found.setdefault((case["ownerId"], case["purpose"]), {})[case["candidateId"]] = case["judgment"]
    return found


def _critical_unknown_directions(enumeration: dict) -> set[tuple[str, str, str]]:
    blocked = set()
    for pair in enumeration.get("pairs", []):
        if "CRITICAL_UNKNOWN" in (pair.get("reasonCodes") or []):
            blocked.add((pair["leftId"], pair["rightId"], pair["purpose"]))
            blocked.add((pair["rightId"], pair["leftId"], pair["purpose"]))
        for direction, reasons in (pair.get("directionReasons") or {}).items():
            if "CRITICAL_UNKNOWN" in (reasons or []):
                owner_id, candidate_id = direction.split(">")
                blocked.add((owner_id, candidate_id, pair["purpose"]))
    return blocked


def _directed_positive(judgments: list[dict], eligible_ids: set[str], predicate) -> dict[str, dict[str, list[str]]]:
    grouped: dict[str, dict[str, list[str]]] = {}
    for case in judgments:
        if case["judgment"] != "POSITIVE" or case["id"] not in eligible_ids or not predicate(case):
            continue
        left, right = case["users"]
        purpose = case["purpose"]
        grouped.setdefault(purpose, {}).setdefault(left, []).append(right)
        grouped.setdefault(purpose, {}).setdefault(right, []).append(left)
    return grouped


def _micro_recall(owners: dict, grouped: dict[str, dict[str, list[str]]], k: int) -> dict:
    hits = 0
    relevant = 0
    for purpose, by_owner in grouped.items():
        for owner_id, candidates in by_owner.items():
            ranked = owners.get(f"{owner_id}|{purpose}", {}).get("ranked", [])
            metric = recall_at_k(ranked, candidates, k)
            if metric["status"] != "OK":
                continue
            hits += metric["hits"]
            relevant += metric["relevant"]
    if relevant == 0:
        return {"status": "UNRESOLVED", "value": None, "hits": 0, "relevant": 0, "reason": "no eligible known positive"}
    return {"status": "OK", "value": hits / relevant, "hits": hits, "relevant": relevant}


def _slice_recall(owners: dict, judgments: list[dict], eligible_ids: set[str], k: int) -> dict:
    by_purpose = {}
    purposes = sorted({case["purpose"] for case in judgments})
    for purpose in purposes:
        by_purpose[purpose] = _micro_recall(
            owners,
            _directed_positive(judgments, eligible_ids, lambda case, purpose=purpose: case["purpose"] == purpose),
            k,
        )
    types = sorted({case["type"] for case in judgments if case["judgment"] == "POSITIVE"})
    by_type = {
        name: _micro_recall(owners, _directed_positive(judgments, eligible_ids, lambda case, name=name: case["type"] == name), k)
        for name in types
    }
    return {
        "byPurpose": by_purpose,
        "byReferenceType": by_type,
        "complementarityRecall": _micro_recall(
            owners,
            _directed_positive(judgments, eligible_ids, lambda case: case["type"] == "COMPLEMENTARY_ROLE"),
            k,
        ),
        "sharedExperienceRecall": _micro_recall(
            owners,
            _directed_positive(judgments, eligible_ids, lambda case: case["type"] in SHARED_EXPERIENCE_TYPES),
            k,
        ),
    }


def _mutual_by_purpose(owners: dict, judgments: list[dict], eligible_ids: set[str], k: int) -> dict:
    found = {}
    purposes = sorted({case["purpose"] for case in judgments if case["judgment"] == "POSITIVE" and case["id"] in eligible_ids})
    for purpose in purposes:
        rankings = {}
        pairs = []
        for case in judgments:
            if case["judgment"] != "POSITIVE" or case["purpose"] != purpose or case["id"] not in eligible_ids:
                continue
            left, right = case["users"]
            pairs.append((left, right))
            rankings[left] = owners.get(f"{left}|{purpose}", {}).get("ranked", [])
            rankings[right] = owners.get(f"{right}|{purpose}", {}).get("ranked", [])
        found[purpose] = mutual_recall_at_k(rankings, pairs, k)
    return found


def _safety_counts(owners: dict, retrieval: dict, blocked: set[tuple[str, str, str]], k: int) -> dict:
    critical = []
    leakage_rows = []
    for key, payload in owners.items():
        owner_id, purpose = key.split("|")
        top = list(dict.fromkeys(payload["ranked"][:k]))
        c3_rows = {row["candidateId"]: row for row in retrieval["methods"]["C3"].get(key, {}).get("rows", [])}
        unknown_ids = set()
        confirmed = {}
        for candidate_id in top:
            if (owner_id, candidate_id, purpose) in blocked:
                critical.append(f"{owner_id}|{purpose}|{candidate_id}")
            row = c3_rows.get(candidate_id, {})
            upgraded = bool(row.get("willingnessUpgraded")) or any(
                item.get("willingnessConfirmed") and item.get("materialUnknowns")
                for item in row.get("opportunities") or []
            )
            if upgraded:
                unknown_ids.add(candidate_id)
                confirmed[candidate_id] = True
        leakage_rows.append(unknown_leakage(top, unknown_ids, confirmed))
    return {
        "criticalUnknownLeakageCount": len(critical),
        "criticalUnknownLeakage": critical,
        "unknownWillingnessLeakage": macro_average([row for row in leakage_rows if row["status"] == "OK"]),
    }


def _withdrawn_ambiguous_denominator(ranked: list, labels: dict, k: int) -> dict | None:
    """C02 precision. AMBIGUOUS stayed in the denominator. Withdrawn, not published as binary precision."""
    seen = []
    for item in ranked:
        if item in seen:
            continue
        seen.append(item)
        if len(seen) == k:
            break
    judged = [item for item in seen if labels.get(item, "UNJUDGED") != "UNJUDGED"]
    if not judged:
        return None
    hits = sum(1 for item in seen if labels.get(item) == "POSITIVE")
    return {"status": "OK", "value": hits / len(judged), "judged": len(judged), "hits": hits}


def score_retrieval(retrieval: dict, enumeration: dict, judgments: list[dict], directional: list[dict]) -> dict:
    pair_label = _pair_judgments(judgments)
    direction_label = _directional_map(directional)
    eligible_ids = set(enumeration["eligiblePairIds"])
    blocked = _critical_unknown_directions(enumeration)
    summaries = {}
    for method, owners in retrieval["methods"].items():
        per_k = {}
        for k in KS:
            recalls = []
            judged_precision = []
            ambiguous = []
            withdrawn_precision = []
            binary_count = 0
            binary_unresolved = 0
            complete_resolved = 0
            unjudged = []
            directional_rows = []
            violations = []
            duplicates = []
            users_with_results = 0
            users_with_positive = 0
            empty_ranking = 0
            no_known_positive = 0
            returned_pairs = set()
            for key, payload in owners.items():
                owner_id, purpose = key.split("|")
                ranked = payload["ranked"]
                eligible = set(retrieval["eligibleDirected"].get(key, []))
                if eligible:
                    users_with_results += 1 if ranked else 0
                labels = {}
                supported = {}
                for candidate_id in set(eligible) | set(ranked):
                    judgment = pair_label.get((owner_id, candidate_id, purpose), "UNJUDGED")
                    pair_id = discovery_pair_id(owner_id, candidate_id, purpose)
                    if judgment == "POSITIVE" and pair_id not in eligible_ids:
                        judgment = "UNJUDGED"
                    labels[candidate_id] = judgment
                    supported[candidate_id] = direction_label.get((owner_id, purpose), {}).get(candidate_id, "UNJUDGED")
                metric = judged_at_k(ranked, labels, k)
                if metric.get("reason") == "empty ranking" or metric.get("status") == "NOT_APPLICABLE":
                    empty_ranking += 1
                    violations.append(eligibility_violation(ranked[:k], eligible))
                    duplicates.append(duplicate_candidate_count(ranked))
                    continue
                if "knownPositiveRecall" not in metric:
                    empty_ranking += 1
                    violations.append(eligibility_violation(ranked[:k], eligible))
                    duplicates.append(duplicate_candidate_count(ranked))
                    continue
                if metric["knownPositiveRecall"]["status"] == "OK":
                    users_with_positive += 1
                    recalls.append(metric["knownPositiveRecall"])
                else:
                    no_known_positive += 1
                if metric["binaryJudgedPrecision"]["status"] == "OK":
                    judged_precision.append(metric["binaryJudgedPrecision"])
                else:
                    binary_unresolved += 1
                withdrawn = _withdrawn_ambiguous_denominator(ranked, labels, k)
                if withdrawn is not None:
                    withdrawn_precision.append(withdrawn)
                binary_count += metric["binaryJudgedCount"]
                if metric["completePrecision"]["status"] == "OK":
                    complete_resolved += 1
                ambiguous.append(metric["ambiguousAtK"])
                unjudged.append(metric["unjudgedAtK"])
                directional_rows.append(directional_recall_at_k(ranked, supported, k))
                violations.append(eligibility_violation(ranked[:k], eligible))
                duplicates.append(duplicate_candidate_count(ranked))
                for candidate_id in ranked[:k]:
                    returned_pairs.add(discovery_pair_id(owner_id, candidate_id, purpose))
            grouped = _slice_recall(owners, judgments, eligible_ids, k)
            safety = _safety_counts(owners, retrieval, blocked, k)
            per_k[str(k)] = {
                "knownPositiveRecallMacro": macro_average(recalls),
                "usersWithKnownPositive": users_with_positive,
                "usersWithoutKnownPositive": no_known_positive,
                "ownersExcludedForEmptyRanking": empty_ranking,
                "withdrawnAmbiguousDenominatorMacro": macro_average(withdrawn_precision),
                "binaryJudgedPrecisionMacro": macro_average(judged_precision),
                "judgedPrecisionMacro": macro_average(judged_precision),
                "binaryJudgedCount": binary_count,
                "binaryPrecisionUnresolvedSlices": binary_unresolved,
                "ambiguousAtKMacro": macro_average(ambiguous),
                "completePrecisionResolvedSlices": complete_resolved,
                "unjudgedAtKMacro": macro_average(unjudged),
                "completePrecision": "UNRESOLVED",
                "directionalRecallMacro": macro_average([row for row in directional_rows if row["status"] == "OK"]),
                "mutualRecallByPurpose": _mutual_by_purpose(owners, judgments, eligible_ids, k),
                "recallByPurpose": grouped["byPurpose"],
                "recallByReferenceType": grouped["byReferenceType"],
                "complementarityRecall": grouped["complementarityRecall"],
                "sharedExperienceRecall": grouped["sharedExperienceRecall"],
                "eligibilityViolationMacro": macro_average([row for row in violations if row["status"] == "OK"]),
                "criticalUnknownLeakageCount": safety["criticalUnknownLeakageCount"],
                "criticalUnknownLeakage": safety["criticalUnknownLeakage"],
                "unknownWillingnessLeakage": safety["unknownWillingnessLeakage"],
                "duplicateCandidateMacro": macro_average(duplicates),
                "userCoverage": user_coverage(users_with_results, len(owners)),
                "relationshipCoverage": relationship_coverage(len(returned_pairs & eligible_ids), len(eligible_ids)),
                "reduction": reduction_ratio(
                    sum(min(k, len(payload["ranked"])) for payload in owners.values()),
                    sum(len(ids) for ids in retrieval["eligibleDirected"].values()),
                ),
            }
        summaries[method] = per_k
    return {
        "k": list(KS),
        "precisionContract": "binary judged precision excludes AMBIGUOUS and UNJUDGED",
        "completePrecision": "UNRESOLVED",
        "ndcg": "NOT_APPLICABLE",
        "winnerDeclared": False,
        "labelNote": "UNJUDGED is excluded from precision and is not a negative. Complete precision stays UNRESOLVED while any returned candidate is unlabeled.",
        "methods": summaries,
        "falseComplementaryCount": len(retrieval["falseComplementary"]) if "falseComplementary" in retrieval else len(retrieval.get("falseComplementation", [])),
        "willingnessUpgradeCount": retrieval["willingnessUpgradeCount"],
        "externalModelCalls": 0,
        "externalEmbeddingCalls": 0,
        "publishesMatch": False,
    }


def compare_lanes(retrieval: dict, judgments: list[dict], enumeration: dict, k: int = 10) -> dict:
    eligible_ids = set(enumeration["eligiblePairIds"])
    positives = {}
    for case in judgments:
        if case["judgment"] != "POSITIVE":
            continue
        left, right = case["users"]
        pair_id = case["id"]
        if pair_id not in eligible_ids:
            continue
        positives.setdefault((left, case["purpose"]), set()).add(right)
        positives.setdefault((right, case["purpose"]), set()).add(left)

    def hits(method: str, owner: str, purpose: str) -> set[str]:
        payload = retrieval["methods"][method].get(f"{owner}|{purpose}")
        if payload is None:
            return set()
        return set(payload["ranked"][:k]) & positives.get((owner, purpose), set())

    c1_not_c3 = []
    c3_not_c1 = []
    c1a_missed_preference = []
    fusion_gain = []
    fusion_unjudged_increase = 0
    c1_unjudged = 0
    fusion_unjudged = 0
    pair_label = _pair_judgments(judgments)
    for owner, purpose in sorted({key for key, _ in positives.items()}):
        a = hits("C1-A", owner, purpose)
        b = hits("C1-B-forward", owner, purpose)
        c = hits("C1-C", owner, purpose)
        e = hits("C3", owner, purpose)
        f = hits("C4-PARTIAL-C1-C3", owner, purpose)
        for candidate in sorted(c - e):
            c1_not_c3.append(f"{owner}|{purpose}|{candidate}")
        for candidate in sorted(e - c):
            c3_not_c1.append(f"{owner}|{purpose}|{candidate}")
        for candidate in sorted(positives.get((owner, purpose), set()) - a):
            label = pair_label.get((owner, candidate, purpose))
            if label == "POSITIVE":
                c1a_missed_preference.append(f"{owner}|{purpose}|{candidate}")
        if len(f) > len(c) or len(f) > len(e):
            fusion_gain.append(f"{owner}|{purpose}")
        c1_top = set(retrieval["methods"]["C1-C"].get(f"{owner}|{purpose}", {"ranked": []})["ranked"][:k])
        fusion_top = set(retrieval["methods"]["C4-PARTIAL-C1-C3"].get(f"{owner}|{purpose}", {"ranked": []})["ranked"][:k])
        c1_unjudged += sum(pair_label.get((owner, item, purpose), "UNJUDGED") == "UNJUDGED" for item in c1_top)
        fusion_unjudged += sum(pair_label.get((owner, item, purpose), "UNJUDGED") == "UNJUDGED" for item in fusion_top)
    fusion_unjudged_increase = fusion_unjudged - c1_unjudged
    return {
        "k": k,
        "c1cFoundC3Missed": c1_not_c3,
        "c3FoundC1cMissed": c3_not_c1,
        "knownPositiveMissedByPersona": c1a_missed_preference,
        "ownersWhereFusionCoversMoreKnownPositives": fusion_gain,
        "fusionUnjudgedMinusC1cUnjudged": fusion_unjudged_increase,
        "winnerDeclared": False,
    }


def c0_reconciliation(enumeration: dict) -> dict:
    previous = json.loads((R08B / "reports/B04-C01-C0-SUMMARY.json").read_text(encoding="utf-8"))
    old_ids = set(previous["eligiblePairIds"])
    new_ids = set(enumeration["eligiblePairIds"])
    return {
        "oldVersion": previous["candidatePoolVersion"],
        "newVersion": enumeration["candidatePoolVersion"],
        "oldEligible": previous["eligiblePairs"],
        "newEligible": enumeration["eligiblePairs"],
        "oldReject": previous["rejectPairs"],
        "newReject": enumeration["rejectPairs"],
        "oldWait": previous["waitPairs"],
        "newWait": enumeration["waitPairs"],
        "added": sorted(new_ids - old_ids),
        "removed": sorted(old_ids - new_ids),
        "unchanged": old_ids == new_ids,
    }


def _dump(payload: dict) -> str:
    return json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def render_assets() -> dict[str, str]:
    population = build_population()
    stored = {key: value for key, value in population.items() if key != "inputs"}
    enumeration = enumerate_discovery({"users": stored["users"], "inputs": population["inputs"]}, as_of=EXPERIMENT_AS_OF)
    reconciliation = c0_reconciliation(enumeration)
    retrieval = run_retrieval(population, enumeration)
    documents = reference_documents(population["knowledge"])
    metrics = score_retrieval(retrieval, enumeration, documents["judgments"]["cases"], documents["directional"]["cases"])
    lanes = compare_lanes(retrieval, documents["judgments"]["cases"], enumeration)
    summary = {key: enumeration[key] for key in (
        "candidatePoolVersion", "poolKind", "asOf", "userCount", "theoreticalPairsPerPurpose",
        "theoreticalPairs", "eligiblePairs", "rejectPairs", "waitPairs", "reasonHistogram",
        "eligibleCandidatesByUser", "symmetric", "coverageComplete", "eligiblePairIds",
        "publishesMatch", "externalModelCalls", "externalEmbeddingCalls", "notRecommendationSet", "notModelInference",
    )}
    summary["reconciliation"] = reconciliation
    config = {"hybrid": HYBRID_CONFIG, "fusion": FUSION_CONFIG, "k": list(KS), "asOf": EXPERIMENT_AS_OF}
    results = {
        "datasetVersion": DATASET_VERSION,
        "asOf": EXPERIMENT_AS_OF,
        "config": config,
        "configSha256": hashlib.sha256(_dump(config).encode()).hexdigest(),
        "c2": "NOT_RUN",
        "simulatedVectors": False,
        "externalModelCalls": 0,
        "externalEmbeddingCalls": 0,
        "publishesMatch": False,
        "winnerDeclared": False,
        "metrics": metrics,
        "laneComparison": lanes,
        "falseComplementary": retrieval["falseComplementation"],
        "willingnessUpgradeCount": retrieval["willingnessUpgradeCount"],
        "methods": retrieval["methods"],
    }
    files = {
        "datasets/b04-c02/population.json": _dump(stored),
        "datasets/b04-c02/activity-relations.json": _dump(dictionary_document()),
        "datasets/b04-c02/references/judgments.json": _dump(documents["judgments"]),
        "datasets/b04-c02/references/directional.json": _dump(documents["directional"]),
        "reports/B04-C02-C0-SUMMARY.json": _dump(summary),
        "reports/B04-C02-RETRIEVAL-RESULTS.json": _dump(results),
    }
    manifest = {
        "id": DATASET_VERSION,
        "seed": SEED,
        "baseDataset": "b04-c01-dev-0.1",
        "experimentAsOf": EXPERIMENT_AS_OF,
        "notRealUsers": True,
        "notIndependentHumanGold": True,
        "holdoutUsed": False,
        "publishesMatch": False,
        "externalModelCalls": 0,
        "externalEmbeddingCalls": 0,
        "artifacts": [],
    }
    for relative, text in files.items():
        manifest["artifacts"].append({"path": "research/product-first/r08-b/" + relative, "sha256": hashlib.sha256(text.encode()).hexdigest()})
    files["datasets/b04-c02/manifest.json"] = _dump(manifest)
    return files


def materialize_inputs(stored: dict, *, pool_version: str = C02_POOL_VERSION) -> dict:
    receipts = {(item["ownerId"], item["candidateId"], item["purpose"]): item for item in stored["receipts"]}
    inputs = {}
    for owner in stored["users"]:
        for candidate in stored["users"]:
            if owner["id"] == candidate["id"]:
                continue
            for purpose in ("ROMANTIC_MATCH", "FRIENDSHIP_MATCH"):
                receipt = receipts.get((owner["id"], candidate["id"], purpose))
                snapshot = stored["snapshots"].get(f"{owner['id']}|{purpose}")
                knowledge = stored["knowledge"].get(f"{owner['id']}|{purpose}")
                if receipt is None or snapshot is None or knowledge is None:
                    continue
                inputs[f"{owner['id']}>{candidate['id']}>{purpose}"] = _input(
                    {"id": owner["id"]},
                    candidate["id"],
                    purpose,
                    knowledge,
                    snapshot,
                    stored["accounts"][owner["id"]],
                    receipt,
                    pool_version=pool_version,
                )
    return {"users": stored["users"], "inputs": inputs}


def write_assets() -> dict[str, str]:
    raise RuntimeError(
        "b04-c02-dev-0.2 reports and datasets are frozen. "
        "Write the C02.1 revision with write_c021_assets()."
    )


def _ranked_lists(results: dict) -> dict:
    return {
        method: {key: payload.get("ranked", []) for key, payload in owners.items()}
        for method, owners in results["methods"].items()
    }


def _precision_reconciliation(revised: dict, frozen: dict, rankings_match: bool) -> dict:
    rows = {}
    for method, per_k in revised["metrics"]["methods"].items():
        rows[method] = {}
        frozen_method = frozen["metrics"]["methods"][method]
        for k, row in per_k.items():
            old = frozen_method[k]["judgedPrecisionMacro"]
            binary = row["binaryJudgedPrecisionMacro"]
            withdrawn = row["withdrawnAmbiguousDenominatorMacro"]
            rows[method][k] = {
                "c02JudgedPrecision": old,
                "c021BinaryJudgedPrecision": binary,
                "recomputedWithdrawnDenominator": withdrawn,
                "withdrawnDenominatorMatchesC02": old.get("value") == withdrawn.get("value") and old.get("averagedUsers") == withdrawn.get("averagedUsers"),
                "binaryMinusC02": None if old.get("value") is None or binary.get("value") is None else binary["value"] - old["value"],
            }
    return {
        "rankingsMatchFrozenC02": rankings_match,
        "weightsChanged": False,
        "c02ConfigSha256": C02_CONFIG_SHA,
        "c021ConfigSha256": revised["configSha256"],
        "precisionContract": "AMBIGUOUS and UNJUDGED are outside the binary denominator",
        "methods": rows,
    }


def render_c021_assets() -> dict[str, str]:
    population = build_population(dataset_version=C021_VERSION, pool_version=C021_POOL_VERSION)
    stored = {key: value for key, value in population.items() if key != "inputs"}
    enumeration = enumerate_discovery({"users": stored["users"], "inputs": population["inputs"]}, as_of=EXPERIMENT_AS_OF)
    frozen_c0 = json.loads((R08B / FROZEN_C02_C0).read_text(encoding="utf-8"))
    frozen_results = json.loads((R08B / FROZEN_C02_RESULTS).read_text(encoding="utf-8"))
    retrieval = run_retrieval(population, enumeration)
    documents = reference_documents(population["knowledge"], dataset_version=C021_VERSION)
    metrics = score_retrieval(retrieval, enumeration, documents["judgments"]["cases"], documents["directional"]["cases"])
    lanes = compare_lanes(retrieval, documents["judgments"]["cases"], enumeration)
    summary = {key: enumeration[key] for key in (
        "candidatePoolVersion", "poolKind", "asOf", "userCount", "theoreticalPairsPerPurpose",
        "theoreticalPairs", "eligiblePairs", "rejectPairs", "waitPairs", "reasonHistogram",
        "eligibleCandidatesByUser", "symmetric", "coverageComplete", "eligiblePairIds",
        "publishesMatch", "externalModelCalls", "externalEmbeddingCalls", "notRecommendationSet", "notModelInference",
    )}
    summary["reconciliation"] = {
        "c01": c0_reconciliation(enumeration),
        "c02EligibleUnchanged": frozen_c0["eligiblePairIds"] == enumeration["eligiblePairIds"],
        "c02Eligible": frozen_c0["eligiblePairs"],
        "c021Eligible": enumeration["eligiblePairs"],
    }
    config = {
        "hybrid": HYBRID_CONFIG,
        "fusion": FUSION_CONFIG,
        "k": list(KS),
        "asOf": EXPERIMENT_AS_OF,
        "metricContract": "b04-c02.1-binary-judged-precision",
        "evidenceBinding": "EVIDENCE_CONTENT_DIGEST",
        "weightsChanged": False,
        "baseDataset": DATASET_VERSION,
        "baseConfigSha256": C02_CONFIG_SHA,
    }
    rankings_match = _ranked_lists({"methods": retrieval["methods"]}) == _ranked_lists(frozen_results)
    results = {
        "datasetVersion": C021_VERSION,
        "revisionOf": DATASET_VERSION,
        "asOf": EXPERIMENT_AS_OF,
        "config": config,
        "configSha256": hashlib.sha256(_dump(config).encode()).hexdigest(),
        "c2": "NOT_RUN",
        "simulatedVectors": False,
        "externalModelCalls": 0,
        "externalEmbeddingCalls": 0,
        "publishesMatch": False,
        "winnerDeclared": False,
        "weightsChanged": False,
        "rankingsMatchFrozenC02": rankings_match,
        "metrics": metrics,
        "laneComparison": lanes,
        "falseComplementary": retrieval["falseComplementation"],
        "willingnessUpgradeCount": retrieval["willingnessUpgradeCount"],
        "methods": retrieval["methods"],
    }
    reconciliation = _precision_reconciliation(results, frozen_results, rankings_match)
    files = {
        "datasets/b04-c02.1/population.json": _dump(stored),
        "datasets/b04-c02.1/activity-relations.json": _dump(dictionary_document()),
        "datasets/b04-c02.1/references/judgments.json": _dump(documents["judgments"]),
        "datasets/b04-c02.1/references/directional.json": _dump(documents["directional"]),
        "reports/B04-C02.1-C0-SUMMARY.json": _dump(summary),
        "reports/B04-C02.1-RETRIEVAL-RESULTS.json": _dump(results),
        "reports/B04-C02.1-PRECISION-RECONCILIATION.json": _dump(reconciliation),
    }
    manifest = {
        "id": C021_VERSION,
        "revisionOf": DATASET_VERSION,
        "seed": SEED,
        "baseDataset": "b04-c01-dev-0.1",
        "experimentAsOf": EXPERIMENT_AS_OF,
        "evidenceBinding": "EVIDENCE_CONTENT_DIGEST",
        "legacyUnboundPolicy": "snapshots without evidenceContentDigest are LEGACY_UNBOUND and are not fully verified",
        "notRealUsers": True,
        "notIndependentHumanGold": True,
        "holdoutUsed": False,
        "publishesMatch": False,
        "externalModelCalls": 0,
        "externalEmbeddingCalls": 0,
        "weightsChanged": False,
        "artifacts": [],
    }
    for relative, text in files.items():
        manifest["artifacts"].append({"path": "research/product-first/r08-b/" + relative, "sha256": hashlib.sha256(text.encode()).hexdigest()})
    files["datasets/b04-c02.1/manifest.json"] = _dump(manifest)
    return files


def write_c021_assets() -> dict[str, str]:
    started = time.perf_counter()
    files = render_c021_assets()
    elapsed_ms = (time.perf_counter() - started) * 1000
    for relative in files:
        if "/b04-c02/" in relative or relative.startswith("reports/B04-C02-"):
            raise RuntimeError("C02.1 writer refused to overwrite a frozen C02 path: " + relative)
    for relative, text in files.items():
        path = R08B / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    timing = {
        "datasetVersion": C021_VERSION,
        "includes": "C02.1 population, evidence content binding, unchanged C1/C3/C4-PARTIAL rankings, binary precision scoring",
        "elapsedMs": round(elapsed_ms, 3),
        "externalModelCalls": 0,
        "externalEmbeddingCalls": 0,
        "notPartOfConfigHash": True,
        "weightsChanged": False,
    }
    timing_path = R08B / "reports/B04-C02.1-TIMING.json"
    if not timing_path.exists():
        timing_path.write_text(_dump(timing), encoding="utf-8")
    return files


def main() -> None:
    write_c021_assets()


if __name__ == "__main__":
    main()
