"""Write the B04-C01 synthetic discovery pool and its separated references.

The generator is a pure function of the profile table and seed. It does not
read the B02 holdout and does not put semantic references in the retrieval input.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from questionnaire.paths import R08B
from relationship_b04 import DICTIONARY_VERSION, EXTERNAL_MODEL_CALLS, POLICY_VERSION, SCHEMA_VERSION
from relationship_b04.discovery import DISCOVERY_POOL_VERSION, discovery_pair_id, enumerate_discovery
from relationship_b04.eligibility import research_receipt
from relationship_b04.snapshot import build_research_snapshot

DATASET_VERSION = "b04-c01-dev-0.1"
SEED = 20261130
EXPERIMENT_AS_OF = "2026-11-30T12:00:00"
WINDOW_START = "2026-11-30T00:00:00"
WINDOW_END = "2026-12-31T00:00:00"
REFERENCE_NOTE = "DESIGNED_SYNTHETIC_CASE"
REVIEW_NOTE = "RESEARCH_DESIGN_REVIEW"


def _user(number: int, **overrides) -> dict:
    profile = {
        "number": number,
        "id": f"c01-u{number:02d}",
        "adult": True,
        "status": "ACTIVE",
        "consent": "ACTIVE",
        "blocklist": [],
        "goal": "ROMANTIC",
        "interests": [{"activity": "reading", "participation": "DOES", "motivation": "CRAFT"}],
        "tastes": [],
        "shared": "WILLING",
        "boundaries": [],
        "habits": [],
        "critical": [],
        "withheld": [],
        "provenance": "REVIEWED_SYNTHETIC",
        "asOf": WINDOW_START,
        "expiresAt": WINDOW_END,
        "receiptStatus": "RESEARCH_VALID",
        "contaminateFrom": None,
    }
    profile.update(overrides)
    return profile


def profiles() -> list[dict]:
    """48 synthetic adults. The first 33 are designed cases; 15 are seeded fillers."""
    designed = [
        _user(1, interests=[{"activity": "cooking", "participation": "DOES", "motivation": "SOCIAL"}, {"activity": "music", "participation": "DOES", "motivation": "CRAFT"}], tastes=[{"object": "music", "strength": "SOFT"}]),
        _user(2, interests=[{"activity": "cooking", "participation": "DOES", "motivation": "SOCIAL"}, {"activity": "music", "participation": "DOES", "motivation": "CRAFT"}], tastes=[{"object": "cooking", "strength": "SOFT"}]),
        _user(3, interests=[{"activity": "reading", "participation": "DOES", "motivation": "CRAFT"}], tastes=[{"object": "hiking", "strength": "SOFT"}]),
        _user(4, interests=[{"activity": "hiking", "participation": "DOES", "motivation": "SOCIAL"}], tastes=[{"object": "photography", "strength": "SOFT"}]),
        _user(5, goal="BOTH", interests=[{"activity": "music", "participation": "DOES", "motivation": "SOCIAL"}]),
        _user(6, goal="FRIENDSHIP", interests=[{"activity": "music", "participation": "DOES", "motivation": "SOCIAL"}]),
        _user(7, boundaries=["SMOKING"], interests=[{"activity": "cooking", "participation": "DOES", "motivation": "CRAFT"}]),
        _user(8, habits=["SMOKING"], interests=[{"activity": "cooking", "participation": "DOES", "motivation": "CRAFT"}]),
        _user(9, interests=[{"activity": "guitar", "participation": "DOES", "motivation": "CRAFT"}]),
        _user(10, interests=[{"activity": "live_shows", "participation": "ATTENDS", "motivation": "SOCIAL"}]),
        _user(11, shared="UNKNOWN", interests=[{"activity": "hiking", "participation": "DOES", "motivation": "SOCIAL"}]),
        _user(12, shared="UNKNOWN", interests=[{"activity": "hiking", "participation": "DOES", "motivation": "SOCIAL"}]),
        _user(13, shared="DECLINED", interests=[{"activity": "games", "participation": "DOES", "motivation": "CRAFT"}]),
        _user(14, shared="DECLINED", interests=[{"activity": "games", "participation": "DOES", "motivation": "CRAFT"}]),
        _user(15, critical=["AGE_BOUNDARY"]),
        _user(16, interests=[{"activity": "reading", "participation": "DOES", "motivation": "CRAFT"}]),
        _user(17, withheld=["hobby.note"]),
        _user(18),
        _user(19, goal="BOTH", shared="NO_PREFERENCE", interests=[{"activity": "reading", "participation": "DOES", "motivation": "CRAFT"}], tastes=[{"object": "NO_PREFERENCE", "strength": "SOFT"}]),
        _user(20, goal="BOTH", shared="NO_PREFERENCE", interests=[{"activity": "games", "participation": "DOES", "motivation": "CRAFT"}], tastes=[{"object": "NO_PREFERENCE", "strength": "SOFT"}]),
        _user(21, interests=[{"activity": "games", "participation": "DOES", "motivation": "CRAFT"}], tastes=[{"object": "photography", "strength": "SOFT"}]),
        _user(22, interests=[{"activity": "photography", "participation": "DOES", "motivation": "CRAFT"}], tastes=[{"object": "games", "strength": "SOFT"}]),
        _user(23, shared="DECLINED", interests=[
            {"activity": "cooking", "participation": "DOES", "motivation": "CRAFT"},
            {"activity": "music", "participation": "DOES", "motivation": "CRAFT"},
            {"activity": "reading", "participation": "DOES", "motivation": "CRAFT"},
        ]),
        _user(24, shared="DECLINED", interests=[
            {"activity": "cooking", "participation": "DOES", "motivation": "CRAFT"},
            {"activity": "music", "participation": "DOES", "motivation": "CRAFT"},
            {"activity": "reading", "participation": "DOES", "motivation": "CRAFT"},
        ]),
        _user(25, status="BANNED"),
        _user(26, consent="REVOKED", receiptStatus="REVOKED"),
        _user(27, blocklist=["c01-u28"]),
        _user(28),
        _user(29, contaminateFrom="c01-u30"),
        _user(30),
        _user(31, provenance="AI_CANDIDATE"),
        _user(32, expiresAt=EXPERIMENT_AS_OF),
        _user(33, asOf="2026-12-01T00:00:00", expiresAt="2026-12-31T00:00:00"),
    ]
    fillers = []
    activities = ["reading", "music", "games", "hiking", "photography"]
    for number in range(34, 49):
        fillers.append(_user(
            number,
            provenance="DETERMINISTIC_QUESTIONNAIRE" if number % 2 == 0 else "REVIEWED_SYNTHETIC",
            interests=[{"activity": activities[(number + SEED) % len(activities)], "participation": "DOES", "motivation": "CRAFT"}],
        ))
    people = designed + fillers
    if len(people) != 48:
        raise RuntimeError("discovery development pool must contain 48 synthetic users")
    return people


def _purposes(profile: dict) -> list[str]:
    if profile["goal"] == "BOTH":
        return ["ROMANTIC_MATCH", "FRIENDSHIP_MATCH"]
    if profile["goal"] == "FRIENDSHIP":
        return ["FRIENDSHIP_MATCH"]
    return ["ROMANTIC_MATCH"]


def _knowledge(profile: dict, purpose: str) -> dict:
    claims = []
    evidence = []

    def add(predicate: str, obj: str, **fields) -> None:
        claim_id = f"{profile['id']}-{purpose}-{predicate}-{obj}-{len(claims) + 1}"
        evidence_id = claim_id + "-evidence"
        claim = {
            "claimId": claim_id,
            "ownerId": profile["id"],
            "subject": fields.get("subject", "SELF"),
            "dimension": fields.get("dimension", "PERSONA"),
            "predicate": predicate,
            "object": obj,
            "polarity": fields.get("polarity", "IS"),
            "epistemicState": fields.get("epistemicState", "OBSERVED"),
            "confirmationState": fields.get("confirmationState", "USER_CONFIRMED"),
            "critical": fields.get("critical", False),
            "strength": fields.get("strength", "FACT"),
            "participation": fields.get("participation"),
            "motivation": fields.get("motivation"),
            "allowedPurposes": [purpose],
            "provenance": profile["provenance"],
            "evidenceRefs": [evidence_id],
            "scope": {"kind": "SELF_REPORT", "purpose": purpose},
        }
        claims.append(claim)
        evidence.append({
            "evidenceId": evidence_id,
            "ownerId": profile["id"],
            "role": "OWNER_REQUIREMENT",
            "sourceType": profile["provenance"],
            "ref": claim_id,
        })

    add("GOAL", profile["goal"], dimension="INTENT", polarity="IS")
    for interest in profile["interests"]:
        add(
            "ACTIVITY",
            interest["activity"],
            dimension="EXPERIENCE",
            participation=interest["participation"],
            motivation=interest["motivation"],
        )
    shared_epistemic = "UNKNOWN" if profile["shared"] == "UNKNOWN" else "OBSERVED"
    shared_confirmation = "UNCONFIRMED" if profile["shared"] in {"UNKNOWN", "NO_PREFERENCE"} else "USER_CONFIRMED"
    add(
        "SHARED_INTENTION",
        profile["shared"],
        dimension="EXPERIENCE",
        epistemicState=shared_epistemic,
        confirmationState=shared_confirmation,
        critical=False,
    )
    for taste in profile["tastes"]:
        add("PREFERS", taste["object"], subject="PARTNER", dimension="TASTE", strength=taste["strength"], polarity="PREFERS")
    for boundary in profile["boundaries"]:
        add("HARD_BOUNDARY", boundary, dimension="BOUNDARY", polarity="MUST_NOT", strength="HARD")
    for habit in profile["habits"]:
        add("HABIT", habit, dimension="PERSONA", polarity="IS")
    for code in profile["critical"]:
        add("UNKNOWN_FACT", code, dimension="BOUNDARY", epistemicState="UNKNOWN", confirmationState="UNCONFIRMED", critical=True)
    for code in profile["withheld"]:
        add("WITHHELD_FACT", code, dimension="PERSONA", epistemicState="WITHHELD", confirmationState="UNCONFIRMED", critical=False)
    if profile["contaminateFrom"]:
        foreign = profile["contaminateFrom"]
        claims.append({
            "claimId": f"{foreign}-stolen-{purpose}",
            "ownerId": foreign,
            "subject": "SELF",
            "dimension": "PERSONA",
            "predicate": "ACTIVITY",
            "object": "cooking",
            "polarity": "IS",
            "epistemicState": "OBSERVED",
            "confirmationState": "USER_CONFIRMED",
            "critical": False,
            "strength": "FACT",
            "participation": "DOES",
            "motivation": "CRAFT",
            "allowedPurposes": [purpose],
            "provenance": "REVIEWED_SYNTHETIC",
            "evidenceRefs": [],
            "scope": {"kind": "CROSS_USER"},
        })
    return {
        "ownerId": profile["id"],
        "purpose": purpose,
        "claims": claims,
        "evidence": evidence,
        "provenance": profile["provenance"],
        "notRealUser": True,
    }


def _snapshot(profile: dict, purpose: str, knowledge: dict) -> dict:
    verification = "OPTION_SELECTED" if profile["provenance"] == "DETERMINISTIC_QUESTIONNAIRE" else "REVIEWED"
    claims = []
    for claim in knowledge["claims"]:
        if claim["ownerId"] != profile["id"] and profile["contaminateFrom"]:
            claims.append({
                "claimId": claim["claimId"],
                "ownerId": claim["ownerId"],
                "objectCode": claim["predicate"],
                "verification": "REVIEWED",
                "provenance": profile["provenance"],
            })
            continue
        if claim["ownerId"] != profile["id"]:
            continue
        claims.append({
            "claimId": claim["claimId"],
            "ownerId": profile["id"],
            "objectCode": claim["predicate"],
            "verification": verification,
            "provenance": profile["provenance"],
        })
    return build_research_snapshot(
        owner_id=profile["id"],
        snapshot_revision=f"{DATASET_VERSION}-{SEED}-{profile['id']}-{purpose}",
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


def _input(profile: dict, candidate_id: str, purpose: str, knowledge: dict, snapshot: dict, account: dict, receipt: dict) -> dict:
    permitted = [claim["claimId"] for claim in snapshot.get("authorizedResearchClaims", [])]
    return {
        "ownerId": profile["id"],
        "candidateId": candidate_id,
        "pairId": discovery_pair_id(profile["id"], candidate_id, purpose),
        "candidatePoolVersion": DISCOVERY_POOL_VERSION,
        "purpose": purpose,
        "snapshotRevision": snapshot["snapshotRevision"],
        "permittedClaimRefs": permitted,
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


def _account(profile: dict) -> dict:
    return {
        "ownerId": profile["id"],
        "adult": profile["adult"],
        "status": profile["status"],
        "consent": profile["consent"],
        "blocklist": list(profile["blocklist"]),
    }


def build_population() -> dict:
    people = profiles()
    by_id = {profile["id"]: profile for profile in people}
    knowledge = {}
    snapshots = {}
    accounts = {profile["id"]: _account(profile) for profile in people}
    for profile in people:
        for purpose in _purposes(profile):
            view = _knowledge(profile, purpose)
            knowledge[f"{profile['id']}|{purpose}"] = view
            snapshots[f"{profile['id']}|{purpose}"] = _snapshot(profile, purpose, view)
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
                    owner,
                    candidate["id"],
                    purpose,
                    view,
                    snapshot,
                    accounts[owner["id"]],
                    receipt,
                )
    return {
        "datasetVersion": DATASET_VERSION,
        "seed": SEED,
        "generation": "DETERMINISTIC_INDEX_NO_RNG",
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
        "profiles": people,
    }


def _reference(kind: str, cases: list[dict]) -> dict:
    return {
        "kind": kind,
        "datasetVersion": DATASET_VERSION,
        "generationMethod": REFERENCE_NOTE,
        "reviewMethod": REVIEW_NOTE,
        "notIndependentHumanGold": True,
        "notRetrievalInput": True,
        "publishesMatch": False,
        "cases": cases,
    }


def eligibility_cases() -> list[dict]:
    def row(left: int, right: int, purpose: str, enter: bool, relation: str) -> dict:
        return {
            "id": discovery_pair_id(f"c01-u{left:02d}", f"c01-u{right:02d}", purpose),
            "users": [f"c01-u{left:02d}", f"c01-u{right:02d}"],
            "purpose": purpose,
            "mayEnterDiscoveryPool": enter,
            "type": relation,
        }
    return [
        row(1, 2, "ROMANTIC_MATCH", True, "MUTUAL_PREFERENCE"),
        row(1, 2, "FRIENDSHIP_MATCH", False, "PURPOSE_DIFFERS"),
        row(3, 4, "ROMANTIC_MATCH", True, "UNILATERAL_PREFERENCE"),
        row(5, 6, "ROMANTIC_MATCH", False, "GOAL_INCOMPATIBLE"),
        row(5, 6, "FRIENDSHIP_MATCH", True, "FRIENDSHIP_COMPATIBLE"),
        row(7, 8, "ROMANTIC_MATCH", False, "HARD_BOUNDARY"),
        row(9, 10, "ROMANTIC_MATCH", True, "COMPLEMENTARY"),
        row(11, 12, "ROMANTIC_MATCH", True, "SHARED_WILLINGNESS_UNKNOWN"),
        row(13, 14, "ROMANTIC_MATCH", True, "SHARED_DECLINED"),
        row(15, 16, "ROMANTIC_MATCH", False, "CRITICAL_UNKNOWN"),
        row(17, 18, "ROMANTIC_MATCH", True, "NONCRITICAL_WITHHELD"),
        row(19, 20, "ROMANTIC_MATCH", True, "NO_PREFERENCE"),
        row(19, 20, "FRIENDSHIP_MATCH", True, "NO_PREFERENCE_FRIENDSHIP"),
        row(21, 22, "ROMANTIC_MATCH", True, "LOW_SIMILARITY_PREFERENCE"),
        row(23, 24, "ROMANTIC_MATCH", True, "HIGH_SIMILARITY_LOW_OPPORTUNITY"),
        row(27, 28, "ROMANTIC_MATCH", False, "BLOCKLIST"),
        row(27, 1, "ROMANTIC_MATCH", True, "BLOCKLIST_IS_PAIR_LOCAL"),
    ]


def reference_documents() -> dict[str, dict]:
    def case(left: int, right: int, purpose: str, relation: str) -> dict:
        return {
            "id": discovery_pair_id(f"c01-u{left:02d}", f"c01-u{right:02d}", purpose),
            "users": [f"c01-u{left:02d}", f"c01-u{right:02d}"],
            "purpose": purpose,
            "type": relation,
        }
    return {
        "eligibility": _reference("eligibilityReference", eligibility_cases()),
        "semantic-opportunity": _reference("semanticOpportunityReference", [
            case(1, 2, "ROMANTIC_MATCH", "MUTUAL_FIT"),
            case(9, 10, "ROMANTIC_MATCH", "COMPLEMENTARY_UNVERIFIED"),
            case(23, 24, "ROMANTIC_MATCH", "INSUFFICIENT_OPPORTUNITY"),
            case(5, 6, "ROMANTIC_MATCH", "GOAL_INCOMPATIBLE"),
        ]),
        "directional-preference": _reference("directionalPreferenceReference", [
            case(1, 2, "ROMANTIC_MATCH", "BIDIRECTIONAL"),
            case(3, 4, "ROMANTIC_MATCH", "UNILATERAL"),
            case(21, 22, "ROMANTIC_MATCH", "PREFERENCE_SATISFIED_LOW_SIMILARITY"),
        ]),
        "complementarity": _reference("complementarityReference", [
            case(9, 10, "ROMANTIC_MATCH", "COMPLEMENTARY"),
        ]),
        "shared-experience": _reference("sharedExperienceReference", [
            case(1, 2, "ROMANTIC_MATCH", "SHARED"),
            case(11, 12, "ROMANTIC_MATCH", "UNKNOWN"),
            case(13, 14, "ROMANTIC_MATCH", "DECLINED"),
        ]),
    }


def _summary(enumeration: dict) -> dict:
    eligible = set(enumeration["eligiblePairIds"])
    archetype = []
    for case in eligibility_cases():
        archetype.append({
            "id": case["id"],
            "type": case["type"],
            "expected": case["mayEnterDiscoveryPool"],
            "actual": case["id"] in eligible,
        })
    if any(item["expected"] != item["actual"] for item in archetype):
        raise RuntimeError("archetype eligibility drifted: " + json.dumps(archetype, ensure_ascii=False))
    kept = {key: enumeration[key] for key in (
        "candidatePoolVersion",
        "poolKind",
        "asOf",
        "userCount",
        "theoreticalPairsPerPurpose",
        "theoreticalPairs",
        "eligiblePairs",
        "rejectPairs",
        "waitPairs",
        "reasonHistogram",
        "eligibleCandidatesByUser",
        "symmetric",
        "coverageComplete",
        "eligiblePairIds",
        "publishesMatch",
        "externalModelCalls",
        "externalEmbeddingCalls",
        "notRecommendationSet",
        "notModelInference",
    )}
    kept["archetypes"] = archetype
    kept["reductionRatio"] = 1 - (enumeration["eligiblePairs"] / enumeration["theoreticalPairs"])
    return kept


def materialize_inputs(stored: dict) -> dict:
    """Assemble direction inputs from the compact dataset. A missing receipt stays absent."""
    receipts = {
        (item["ownerId"], item["candidateId"], item["purpose"]): item
        for item in stored["receipts"]
    }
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
                profile = {
                    "id": owner["id"],
                    "asOf": snapshot["asOf"],
                    "expiresAt": snapshot["expiresAt"],
                }
                inputs[f"{owner['id']}>{candidate['id']}>{purpose}"] = _input(
                    profile,
                    candidate["id"],
                    purpose,
                    knowledge,
                    snapshot,
                    stored["accounts"][owner["id"]],
                    receipt,
                )
    return {"users": stored["users"], "inputs": inputs}


def render_assets() -> dict[str, str]:
    population = build_population()
    stored = {key: population[key] for key in (
        "datasetVersion",
        "seed",
        "generation",
        "experimentAsOf",
        "notRealUsers",
        "holdoutUsed",
        "publishesMatch",
        "externalModelCalls",
        "externalEmbeddingCalls",
        "users",
        "accounts",
        "knowledge",
        "snapshots",
        "receipts",
    )}
    enumeration = enumerate_discovery(materialize_inputs(stored), as_of=EXPERIMENT_AS_OF)
    summary = _summary(enumeration)
    files = {
        "datasets/b04-c01/population.json": _dump(stored),
        "reports/B04-C01-C0-SUMMARY.json": _dump(summary),
    }
    for name, document in reference_documents().items():
        files[f"datasets/b04-c01/references/{name}.json"] = _dump(document)
    manifest = {
        "id": DATASET_VERSION,
        "seed": SEED,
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
        manifest["artifacts"].append({
            "path": "research/product-first/r08-b/" + relative,
            "sha256": hashlib.sha256(text.encode()).hexdigest(),
        })
    files["datasets/b04-c01/manifest.json"] = _dump(manifest)
    return files


def _dump(payload: dict) -> str:
    return json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def write_assets() -> dict[str, str]:
    files = render_assets()
    for relative, text in files.items():
        path = R08B / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return files


def main() -> None:
    write_assets()


if __name__ == "__main__":
    main()
