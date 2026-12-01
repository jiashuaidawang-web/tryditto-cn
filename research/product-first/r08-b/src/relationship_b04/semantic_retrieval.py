"""Q0 semantic retrieval for B04-C02.2 L3.

Vectors are never invented here. Pair eligibility is not replaced by an
owner-level projection, and a reference label cannot change a rank.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

from questionnaire.paths import R08B
from relationship_b04.build_c02 import materialize_inputs
from relationship_b04.discovery import C021_POOL_VERSION, enumerate_discovery
from relationship_b04.embedding_openai_adapter import MODEL_REGISTRY
from relationship_b04.evaluation import end_to_end_known_positive_recall, judged_at_k, macro_average
from relationship_b04.semantic_projection import (
    FORMAL_SELECTOR_VERSION,
    KNOWLEDGE_VERSION,
    ProjectionRejected,
    project_documents,
    project_owner_knowledge,
)

EVALUATED_AT = "2026-11-30T12:00:00"
INSTRUCTION_MODE = "Q0"
BATCH_SIZE = 8
MAX_INPUT_TOKENS = 512
L3_MAX_REQUESTS = 12
L3_MAX_TEXTS = 64
L3_COMBINED_REQUESTS = 24
L3_COMBINED_TEXTS = 128
UNION_TRUNCATION = "MAX_PRESENT_SCORE_THEN_CANDIDATE_ID"
EVIDENCE_FILES = (
    "WINDOWS-EMBEDDING-DEPLOYMENT-EVIDENCE.md",
    "WINDOWS-EMBEDDING-MODEL-IDENTITY.json",
)
CONTINUITY_TEXT = "你好，这是一段测试文本。"


class RetrievalRejected(ValueError):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _digest(payload) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def text_digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def physical_key(record: dict) -> tuple:
    return (
        record.get("modelContentIdentity"),
        record.get("runtimeConfigurationDigest"),
        record.get("projectionType"),
        record.get("textDigest"),
        record.get("instructionMode"),
        record.get("tokenizerIdentity"),
        record.get("formalSelectorVersion"),
    )


def reuse_problems(logical: dict, physical: dict) -> list[str]:
    """Same text is not enough. The encoding input and the purpose must both match."""
    problems = []
    if logical.get("modelContentIdentity") != physical.get("modelContentIdentity"):
        problems.append("CROSS_MODEL_REUSE")
    if logical.get("runtimeConfigurationDigest") != physical.get("runtimeConfigurationDigest"):
        problems.append("RUNTIME_CONFIGURATION_CHANGED")
    if logical.get("instructionMode") != physical.get("instructionMode"):
        problems.append("INSTRUCTION_MODE_MISMATCH")
    if logical.get("tokenizerIdentity") != physical.get("tokenizerIdentity"):
        problems.append("TOKENIZER_MISMATCH")
    if logical.get("formalSelectorVersion") != physical.get("formalSelectorVersion"):
        problems.append("SELECTOR_VERSION_MISMATCH")
    if logical.get("projectionType") != physical.get("projectionType") or logical.get("textDigest") != physical.get("textDigest"):
        problems.append("INPUT_MISMATCH")
    purpose = logical.get("purpose")
    allowed = set(physical.get("authorizedPurposes") or [])
    if purpose not in allowed:
        problems.append("PURPOSE_NOT_AUTHORIZED")
    if physical.get("revoked") or physical.get("expired"):
        problems.append("STALE_AUTHORIZATION")
    return problems


def exact_rank(rows: list[dict]) -> list[dict]:
    """Sort scored rows. Labels and missing scores are not numeric inputs."""
    scored = []
    for row in rows:
        if row.get("status") != "SCORED":
            continue
        if "judgment" in row or "label" in row:
            raise RetrievalRejected("REFERENCE_LABEL_IN_RANKING")
        scored.append(row)
    scored.sort(key=lambda row: (-float(row["score"]), str(row["candidateId"])))
    ranked = []
    for index, row in enumerate(scored, start=1):
        copied = dict(row)
        copied["rank"] = index
        copied["publishesMatch"] = False
        ranked.append(copied)
    return ranked


def _directional_row(owner_id: str, candidate_id: str, purpose: str, query: dict | None, document: dict | None, score: float | None) -> dict:
    if query is None or query.get("status") != "READY":
        status = "EMPTY" if query is not None and query.get("status") == "EMPTY" else "NOT_APPLICABLE"
        score = None
    elif document is None or document.get("status") != "READY":
        status = "NOT_APPLICABLE"
        score = None
    else:
        status = "SCORED"
    return {
        "ownerId": owner_id,
        "candidateId": candidate_id,
        "purpose": purpose,
        "status": status,
        "score": score,
        "queryProjectionDigest": None if query is None else query.get("projectionDigest"),
        "candidateProjectionDigest": None if document is None else document.get("projectionDigest"),
        "publishesMatch": False,
    }


def preference_rows(owner_id: str, purpose: str, preference: dict | None, personas: dict[str, dict], scores: dict[str, float]) -> list[dict]:
    rows = []
    for candidate_id, persona in sorted(personas.items()):
        if candidate_id == owner_id:
            continue
        score = scores.get(candidate_id) if preference and preference.get("status") == "READY" and persona.get("status") == "READY" else None
        rows.append(_directional_row(owner_id, candidate_id, purpose, preference, persona, score))
    return rows


def union_rank(forward: list[dict], reverse: list[dict], *, k: int | None) -> dict:
    """Fixed truncation. An empty direction is absent, not a zero score."""
    by_candidate = {}
    for source, name in ((forward, "forward"), (reverse, "reverse")):
        for row in source:
            if row.get("status") != "SCORED":
                continue
            slot = by_candidate.setdefault(row["candidateId"], {"candidateId": row["candidateId"], "scores": {}})
            slot["scores"][name] = float(row["score"])
    untruncated = []
    for candidate_id, slot in by_candidate.items():
        present = list(slot["scores"].values())
        untruncated.append({
            "candidateId": candidate_id,
            "status": "SCORED",
            "score": max(present),
            "scoredDirections": len(present),
            "publishesMatch": False,
        })
    ranked = exact_rank(untruncated)
    truncated = ranked if k is None else ranked[:k]
    return {
        "truncation": UNION_TRUNCATION,
        "untruncatedSize": len(ranked),
        "budget": k,
        "ranked": truncated,
        "budgetExpanded": False,
        "publishesMatch": False,
    }


def intersection_rank(forward: list[dict], reverse: list[dict], *, k: int | None) -> dict:
    reverse_scores = {row["candidateId"]: float(row["score"]) for row in reverse if row.get("status") == "SCORED"}
    rows = []
    for row in forward:
        if row.get("status") != "SCORED" or row["candidateId"] not in reverse_scores:
            continue
        rows.append({
            "candidateId": row["candidateId"],
            "status": "SCORED",
            "score": min(float(row["score"]), reverse_scores[row["candidateId"]]),
            "publishesMatch": False,
        })
    ranked = exact_rank(rows)
    return {
        "untruncatedSize": len(ranked),
        "budget": k,
        "ranked": ranked if k is None else ranked[:k],
        "shortfall": max(0, (k or 0) - len(ranked)) if k is not None else 0,
        "padded": False,
        "publishesMatch": False,
    }


def dual_score_rank(forward: list[dict], reverse: list[dict], *, k: int | None) -> dict:
    """Mean of the two present scores. A missing direction is not filled with zero."""
    reverse_scores = {row["candidateId"]: float(row["score"]) for row in reverse if row.get("status") == "SCORED"}
    rows = []
    for row in forward:
        if row.get("status") != "SCORED" or row["candidateId"] not in reverse_scores:
            continue
        rows.append({
            "candidateId": row["candidateId"],
            "status": "SCORED",
            "score": (float(row["score"]) + reverse_scores[row["candidateId"]]) / 2,
            "publishesMatch": False,
        })
    ranked = exact_rank(rows)
    return {
        "untruncatedSize": len(ranked),
        "budget": k,
        "ranked": ranked if k is None else ranked[:k],
        "shortfall": max(0, (k or 0) - len(ranked)) if k is not None else 0,
        "padded": False,
        "zeroFilled": False,
        "publishesMatch": False,
    }


def mutual_top_k(forward: list[dict], reverse: list[dict], *, k: int) -> dict:
    """R3-LOCAL-DIRECTION-PREFIX-INTERSECTION.

    One owner's forward prefix intersected with that same owner's reverse prefix.
    This is not reciprocal owner Top-K.
    """
    forward_ids = [row["candidateId"] for row in exact_rank(forward)]
    reverse_ids = [row["candidateId"] for row in exact_rank(reverse)]
    reverse_prefix = set(reverse_ids[:k])
    forward_rank = {candidate_id: index for index, candidate_id in enumerate(forward_ids, start=1)}
    reverse_rank = {candidate_id: index for index, candidate_id in enumerate(reverse_ids, start=1)}
    chosen = [candidate_id for candidate_id in forward_ids[:k] if candidate_id in reverse_prefix]
    chosen.sort(key=lambda candidate_id: (max(forward_rank[candidate_id], reverse_rank[candidate_id]), candidate_id))
    ranked = [
        {
            "candidateId": candidate_id,
            "status": "SCORED",
            "score": None,
            "forwardRank": forward_rank[candidate_id],
            "reverseRank": reverse_rank[candidate_id],
            "rank": index,
            "publishesMatch": False,
        }
        for index, candidate_id in enumerate(chosen, start=1)
    ]
    return {
        "untruncatedSize": len(ranked),
        "budget": k,
        "ranked": ranked,
        "shortfall": max(0, k - len(ranked)),
        "padded": False,
        "definition": "R3-LOCAL-DIRECTION-PREFIX-INTERSECTION",
        "publishesMatch": False,
    }


def local_direction_prefix_intersection(forward: list[dict], reverse: list[dict], *, k: int) -> dict:
    """Named alias. The historical function and its stored rankings stay in place."""
    return mutual_top_k(forward, reverse, k=k)


def reciprocal_owner_top_k(rankings: dict[str, list[str]], *, k: int, purpose: str, base_strategy: str) -> dict:
    """A's base Top-K contains B and B's same base Top-K contains A.

    The result is still a discovery candidate. It is not confirmed mutual intent.
    """
    owners = {}
    for owner_id, ranked in rankings.items():
        rows = []
        for owner_rank, candidate_id in enumerate(ranked[:k], start=1):
            other = rankings.get(candidate_id) or []
            if owner_id not in other[:k]:
                continue
            rows.append({
                "candidateId": candidate_id,
                "ownerRank": owner_rank,
                "reciprocalRank": other.index(owner_id) + 1,
                "baseStrategy": base_strategy,
                "purpose": purpose,
                "k": k,
                "publishesMatch": False,
            })
        owners[owner_id] = rows
    return {
        "definition": "R3-RECIPROCAL-OWNER-TOP-K",
        "baseStrategy": base_strategy,
        "purpose": purpose,
        "k": k,
        "owners": owners,
        "confirmsMutualIntent": False,
        "publishesMatch": False,
    }


def assert_same_model(left: dict, right: dict) -> None:
    if left.get("modelContentIdentity") != right.get("modelContentIdentity") or not left.get("modelContentIdentity"):
        raise RetrievalRejected("CROSS_MODEL_COSINE_FORBIDDEN")
    if left.get("embeddingDimension") != right.get("embeddingDimension"):
        raise RetrievalRejected("DIMENSION_IS_NOT_COMPARABILITY")


def evidence_lookup(root: Path | None = None) -> dict:
    root = root or (R08B / "evidence" / "windows")
    found = {}
    for name in EVIDENCE_FILES:
        path = root / name
        if path.is_file():
            raw = path.read_bytes()
            found[name] = {"present": True, "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}
        else:
            found[name] = {"present": False, "sha256": None, "bytes": 0}
    return {
        "directory": str(root.relative_to(R08B) if root.is_relative_to(R08B) else root),
        "files": found,
        "complete": all(item["present"] for item in found.values()),
        "publishesMatch": False,
    }


def token_precheck_status(path: Path | None = None) -> str:
    """Read the committed tokenizer preflight. A missing file stays unverified."""
    path = path or (R08B / "reports" / "B04-C02.2-L3-TOKENIZER-PREFLIGHT.json")
    if not path.is_file():
        return "TOKENIZER_UNAVAILABLE"
    payload = json.loads(path.read_text(encoding="utf-8"))
    rows = payload.get("rows") or []
    limit = payload.get("limit")
    if payload.get("status") != "PASS" or payload.get("truncation") is not False or limit != MAX_INPUT_TOKENS or not rows:
        return "TOKEN_PREFLIGHT_FAILED"
    for row in rows:
        count = row.get("tokenCount")
        if (
            row.get("preflightStatus") != "PASS"
            or row.get("truncation") is not False
            or not isinstance(count, int)
            or count > limit
        ):
            return "TOKEN_PREFLIGHT_FAILED"
    return "WITHIN_LIMIT"


def send_block_reasons(*, evidence_complete: bool, key_present: bool, token_precheck: str) -> list[str]:
    reasons = []
    if not evidence_complete:
        reasons.append("EVIDENCE_FILES_MISSING")
    for slot, record in MODEL_REGISTRY.items():
        if record.get("researchIdentityGate") != "ACCEPTED_WITH_LIMITATIONS":
            reasons.append("IDENTITY_GATE_" + slot)
        if record.get("resolvedRevision") != "UNVERIFIED":
            reasons.append("RESOLVED_REVISION_OVERSTATED_" + slot)
    if not key_present:
        reasons.append("API_KEY_UNSET")
    if token_precheck != "WITHIN_LIMIT":
        reasons.append("TOKEN_LENGTH_UNVERIFIED")
    unique = []
    for reason in reasons:
        if reason not in unique:
            unique.append(reason)
    return unique


def _owner_input(stored: dict, owner_id: str, purpose: str) -> dict:
    snapshot = stored["snapshots"][f"{owner_id}|{purpose}"]
    knowledge = stored["knowledge"][f"{owner_id}|{purpose}"]
    return {
        "ownerId": owner_id,
        "purpose": purpose,
        "knowledgeVersion": KNOWLEDGE_VERSION,
        "snapshotRevision": snapshot["snapshotRevision"],
        "sourceDigest": snapshot["sourceDigest"],
        "permittedClaimRefs": [claim["claimId"] for claim in snapshot.get("authorizedResearchClaims") or []],
        "claimProvenance": snapshot["provenance"],
        "knowledgeView": knowledge,
        "snapshot": snapshot,
        "account": stored["accounts"][owner_id],
    }


def _ready_map(documents: dict) -> dict:
    ready = {}
    for key, docs in documents.items():
        ready[key] = {doc["projectionType"]: doc for doc in docs}
    return ready


def projection_coverage(eligible_directed: dict[tuple[str, str], list[str]], documents: dict) -> dict:
    ready = _ready_map(documents)
    missing = []
    covered = {"R1": 0, "R2_FORWARD": 0, "R2_REVERSE": 0, "R4": 0}
    total = 0
    for (owner_id, purpose), candidates in sorted(eligible_directed.items()):
        owner_docs = ready.get((owner_id, purpose), {})
        for candidate_id in candidates:
            total += 1
            candidate_docs = ready.get((candidate_id, purpose), {})
            reasons = []
            persona = owner_docs.get("PERSONA_DOCUMENT")
            other = candidate_docs.get("PERSONA_DOCUMENT")
            preference = owner_docs.get("PREFERENCE_QUERY")
            other_preference = candidate_docs.get("PREFERENCE_QUERY")
            experience = owner_docs.get("EXPERIENCE_DOCUMENT")
            other_experience = candidate_docs.get("EXPERIENCE_DOCUMENT")
            if persona and persona.get("status") == "READY" and other and other.get("status") == "READY":
                covered["R1"] += 1
            else:
                reasons.append("R1_PERSONA_MISSING")
            if preference and preference.get("status") == "READY" and other and other.get("status") == "READY":
                covered["R2_FORWARD"] += 1
            else:
                reasons.append("R2_FORWARD_MISSING")
            if other_preference and other_preference.get("status") == "READY" and persona and persona.get("status") == "READY":
                covered["R2_REVERSE"] += 1
            else:
                reasons.append("R2_REVERSE_MISSING")
            if experience and experience.get("status") == "READY" and other_experience and other_experience.get("status") == "READY":
                covered["R4"] += 1
            else:
                reasons.append("R4_EXPERIENCE_MISSING")
            if reasons:
                missing.append({
                    "ownerId": owner_id,
                    "candidateId": candidate_id,
                    "purpose": purpose,
                    "reasons": reasons,
                })
    return {"eligibleDirected": total, "covered": covered, "missing": missing, "publishesMatch": False}


def common_slice_recall(slices: list[dict], k: int) -> dict:
    """One definition for every strategy. Empty rankings with a positive count as zero."""
    end_to_end = []
    conditional = []
    no_positive = 0
    empty = 0
    for item in slices:
        judgments = item["judgments"]
        positives = [name for name, label in judgments.items() if label == "POSITIVE"]
        if not positives:
            no_positive += 1
            continue
        ended = end_to_end_known_positive_recall(item["ranked"], judgments, k)
        if ended.get("status") == "OK":
            end_to_end.append(ended)
        judged = judged_at_k(item["ranked"], judgments, k)
        if not item["ranked"]:
            empty += 1
            continue
        recall = judged.get("knownPositiveRecall")
        if isinstance(recall, dict) and recall.get("status") == "OK":
            conditional.append(recall)
    return {
        "k": k,
        "endToEndMacro": macro_average(end_to_end),
        "conditionalMacro": macro_average(conditional),
        "slicesWithKnownPositive": len(end_to_end),
        "slicesWithoutKnownPositive": no_positive,
        "emptyRankingsWithKnownPositive": empty,
        "publishesMatch": False,
    }


def _eligible_directed(enumeration: dict) -> dict[tuple[str, str], list[str]]:
    eligible = {}
    for pair in enumeration["pairs"]:
        if not pair["mayEnterDiscoveryPool"]:
            continue
        eligible.setdefault((pair["leftId"], pair["purpose"]), []).append(pair["rightId"])
        eligible.setdefault((pair["rightId"], pair["purpose"]), []).append(pair["leftId"])
    return {key: sorted(set(values)) for key, values in eligible.items()}


def pool_violations(rows: list[dict], allowed: set[str]) -> list[str]:
    """A projection cache cannot add a candidate the frozen pool excluded."""
    return sorted({row["candidateId"] for row in rows if row.get("candidateId") not in allowed})


def _first_direction_input(stored: dict, owner_id: str, purpose: str) -> dict | None:
    for receipt in stored["receipts"]:
        if receipt.get("ownerId") == owner_id and receipt.get("purpose") == purpose:
            owner = _owner_input(stored, owner_id, purpose)
            owner["candidateId"] = receipt.get("candidateId")
            owner["pairId"] = receipt.get("pairId")
            owner["eligibilityReceipt"] = receipt
            return owner
    return None


def one_receipt_comparison(stored: dict, owner_passed: set[tuple[str, str]]) -> dict:
    """Using one direction receipt must not decide every other direction."""
    both_pass = 0
    both_fail = 0
    owner_only = 0
    receipt_only = 0
    for key in stored["snapshots"]:
        owner_id, purpose = key.split("|")
        direction = _first_direction_input(stored, owner_id, purpose)
        direction_ok = False
        if direction is not None:
            try:
                project_documents(direction, evaluated_at=EVALUATED_AT)
                direction_ok = True
            except ProjectionRejected:
                direction_ok = False
        owner_ok = (owner_id, purpose) in owner_passed
        if owner_ok and direction_ok:
            both_pass += 1
        elif not owner_ok and not direction_ok:
            both_fail += 1
        elif owner_ok:
            owner_only += 1
        else:
            receipt_only += 1
    return {
        "bothPass": both_pass,
        "bothFail": both_fail,
        "ownerProjectionWithoutThatReceipt": owner_only,
        "receiptProjectionWithoutOwner": receipt_only,
        "eligibilityUnchanged": True,
        "publishesMatch": False,
    }


def _positive_slices(enumeration: dict, judgments: list[dict]) -> dict:
    eligible_ids = set(enumeration["eligiblePairIds"])
    owners = {}
    for case in judgments:
        if case.get("judgment") != "POSITIVE" or case.get("id") not in eligible_ids:
            continue
        users = case.get("users") or []
        if len(users) != 2:
            continue
        purpose = case["purpose"]
        for owner_id, candidate_id in (users, list(reversed(users))):
            owners.setdefault((owner_id, purpose), set()).add(candidate_id)
    return {
        "eligiblePositiveRelations": sum(1 for case in judgments if case.get("judgment") == "POSITIVE" and case.get("id") in eligible_ids),
        "ownerPurposeSlicesWithKnownPositive": len(owners),
        "publishesMatch": False,
    }


def build_offline_record(stored: dict, *, c0: dict, judgments: list[dict], evidence: dict, key_present: bool) -> dict:
    materialized = materialize_inputs(stored, pool_version=C021_POOL_VERSION)
    enumeration = enumerate_discovery(materialized, as_of=EVALUATED_AT)
    eligible_match = c0["eligiblePairIds"] == enumeration["eligiblePairIds"]
    documents = {}
    rejected = []
    for key, snapshot in sorted(stored["snapshots"].items()):
        owner_id, purpose = key.split("|")
        try:
            documents[(owner_id, purpose)] = project_owner_knowledge(_owner_input(stored, owner_id, purpose), evaluated_at=EVALUATED_AT)
        except ProjectionRejected as exc:
            rejected.append({"ownerId": owner_id, "purpose": purpose, "code": exc.code, "problems": exc.problems})
    ready_counts = {"PERSONA_DOCUMENT": 0, "PREFERENCE_QUERY": 0, "EXPERIENCE_DOCUMENT": 0}
    empty_counts = {"PERSONA_DOCUMENT": 0, "PREFERENCE_QUERY": 0, "EXPERIENCE_DOCUMENT": 0}
    unique = {}
    logical = []
    max_chars = 0
    for (owner_id, purpose), docs in documents.items():
        for doc in docs:
            kind = doc["projectionType"]
            if doc["status"] == "READY":
                ready_counts[kind] += 1
                digest = text_digest(doc["text"])
                max_chars = max(max_chars, len(doc["text"]))
                unique.setdefault((kind, digest), doc["text"])
                logical.append({
                    "ownerId": owner_id,
                    "purpose": purpose,
                    "projectionType": kind,
                    "snapshotRevision": doc["snapshotRevision"],
                    "knowledgeVersion": doc["knowledgeVersion"],
                    "claimRefs": doc["claimRefs"],
                    "evidenceRefs": doc["evidenceRefs"],
                    "templateVersion": doc["templateVersion"],
                    "formalSelectorVersion": doc["formalSelectorVersion"],
                    "selectorConfigDigest": doc["selectorConfigDigest"],
                    "evaluatedAt": doc["evaluatedAt"],
                    "text": doc["text"],
                    "textDigest": digest,
                    "projectionDigest": doc["projectionDigest"],
                    "sourceDigest": doc["sourceDigest"],
                    "status": doc["status"],
                    "charLength": len(doc["text"]),
                    "tokenCount": None,
                    "tokenPrecheck": "TOKENIZER_UNAVAILABLE",
                    "instructionMode": INSTRUCTION_MODE,
                    "publishesMatch": False,
                })
            else:
                empty_counts[kind] += 1
    directed = _eligible_directed(enumeration)
    coverage = projection_coverage(directed, documents)
    comparison = one_receipt_comparison(stored, set(documents))
    reference_counts = {}
    for case in judgments:
        reference_counts[case.get("judgment")] = reference_counts.get(case.get("judgment"), 0) + 1
    purpose_unique = {(row["purpose"], row["projectionType"], row["textDigest"]) for row in logical}
    precheck = token_precheck_status()
    for row in logical:
        row["tokenPrecheck"] = precheck
    outside = [
        row for row in coverage["missing"]
        if (row["ownerId"], row["purpose"]) not in directed or row["candidateId"] not in directed.get((row["ownerId"], row["purpose"]), [])
    ]
    per_model_texts = len(unique)
    plan = {}
    for slot, repeats in (("L1", 2), ("L2", 1)):
        formal_requests = (per_model_texts + BATCH_SIZE - 1) // BATCH_SIZE if per_model_texts else 0
        texts = per_model_texts + repeats
        requests = formal_requests + repeats
        plan[slot] = {
            "formalUniqueTexts": per_model_texts,
            "continuityRequests": repeats,
            "embeddingRequests": requests,
            "encodedTexts": texts,
            "withinBudget": requests <= L3_MAX_REQUESTS and texts <= L3_MAX_TEXTS,
        }
    combined_requests = sum(item["embeddingRequests"] for item in plan.values())
    combined_texts = sum(item["encodedTexts"] for item in plan.values())
    blocked = send_block_reasons(
        evidence_complete=evidence["complete"],
        key_present=key_present,
        token_precheck=precheck,
    )
    return {
        "evaluatedAt": EVALUATED_AT,
        "eligibleRecomputed": {
            "eligible": enumeration["eligiblePairs"],
            "reject": enumeration["rejectPairs"],
            "wait": enumeration["waitPairs"],
            "theoretical": enumeration["theoreticalPairs"],
            "matchesFrozenC0": eligible_match,
            "users": enumeration["userCount"],
            "snapshots": len(stored["snapshots"]),
        },
        "ownerProjection": {
            "passed": len(documents),
            "rejected": rejected,
            "ready": ready_counts,
            "empty": empty_counts,
            "logicalDocuments": len(logical),
            "uniqueTexts": {kind: sum(1 for name, _ in unique if name == kind) for kind in ready_counts},
            "uniqueTextTotal": per_model_texts,
            "uniqueByPurposeAndType": len(purpose_unique),
            "maxChars": max_chars,
            "tokenPrecheck": precheck,
            "templateVersion": "b04-c022-projection-0.1",
            "formalSelectorVersion": FORMAL_SELECTOR_VERSION,
            "templateChange": "UNCHANGED",
        },
        "oneReceiptComparison": comparison,
        "referenceCounts": reference_counts,
        "coverage": {
            "eligibleDirected": coverage["eligibleDirected"],
            "covered": coverage["covered"],
            "missingCount": len(coverage["missing"]),
            "outsideEligible": len(outside),
        },
        "positiveSlices": _positive_slices(enumeration, judgments),
        "requestPlan": {
            "status": "FROZEN_NOT_SENT",
            "batchSize": BATCH_SIZE,
            "serial": True,
            "instructionMode": INSTRUCTION_MODE,
            "perModel": plan,
            "combinedEmbeddingRequests": combined_requests,
            "combinedEncodedTexts": combined_texts,
            "withinCombinedBudget": combined_requests <= L3_COMBINED_REQUESTS and combined_texts <= L3_COMBINED_TEXTS,
            "sendBlockedReasons": blocked,
            "thirdPartyCloudModelRequests": 0,
            "publishesMatch": False,
        },
        "logical": logical,
        "uniqueTexts": [{"projectionType": kind, "textDigest": text_digest(text), "text": text, "charLength": len(text)} for (kind, _), text in sorted(unique.items())],
        "missing": coverage["missing"],
        "publishesMatch": False,
        "retrieval": "NOT_RUN",
        "simulatedVectors": False,
    }


def _dump(payload) -> str:
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def write_offline_assets(*, allow_overwrite: bool = False) -> dict:
    """Write the frozen offline record. This function does not open a socket."""
    root = R08B
    destination = root / "datasets/b04-c022/l3"
    if (destination / "manifest.json").is_file() and not allow_overwrite:
        raise RetrievalRejected("FROZEN_L3_ASSETS_REFUSE_OVERWRITE")
    stored = json.loads((root / "datasets/b04-c02.1/population.json").read_text(encoding="utf-8"))
    c0 = json.loads((root / "reports/B04-C02.1-C0-SUMMARY.json").read_text(encoding="utf-8"))
    judgments = json.loads((root / "datasets/b04-c02.1/references/judgments.json").read_text(encoding="utf-8"))["cases"]
    evidence = evidence_lookup(root / "evidence" / "windows")
    key_present = bool(os.environ.get("DITTO_L1_EMBEDDING_API_KEY") or os.environ.get("DITTO_L2_EMBEDDING_API_KEY"))
    record = build_offline_record(stored, c0=c0, judgments=judgments, evidence=evidence, key_present=key_present)
    destination.mkdir(parents=True, exist_ok=True)
    observed = json.loads((root / "evidence/windows/WINDOWS-EMBEDDING-MODEL-IDENTITY.json").read_text(encoding="utf-8")) if evidence["complete"] else None
    identity = {
        "evidenceFilesPresent": evidence["complete"],
        "lookup": evidence,
        "resolvedRevision": "UNVERIFIED",
        "contentIdentityStatus": "CONTENT_HASH_MATCHED" if observed else "NOT_ACCEPTED",
        "researchIdentityGate": "ACCEPTED_WITH_LIMITATIONS" if observed else "BLOCKED",
        "contentMatchesOfficialRevision": {
            "L1": None if not observed else observed["l1"]["contentMatchesOfficialRevision"],
            "L2": None if not observed else observed["l2"]["contentMatchesOfficialRevision"],
            "localRevisionPointer": False,
        },
        "truncationPolicyStatus": "UNVERIFIED",
        "historicalIdentitiesLeftUnchanged": ["B04-C02.2-L1.1-MODEL-IDENTITY.json", "B04-C02.2-L2.1-MODEL-IDENTITY.json"],
        "historicalVectorsReassigned": False,
        "keyRotationObserved": False,
        "limitations": [
            "LOCAL_REVISION_POINTER_ABSENT",
            "L1_GITATTRIBUTES_MISMATCH",
            "MODELSCOPE_CONFIGURATION_JSON_NOT_IN_OFFICIAL_TREE",
            "OVERLONG_TRUNCATION_NOT_EXERCISED",
            "LIVE_PROCESS_ENVIRONMENT_UNREAD",
            "TOKENIZER_LENGTH_PRECHECK_UNAVAILABLE",
            "API_KEY_NOT_ROTATED",
        ] if observed else ["EVIDENCE_FILES_MISSING"],
        "publishesMatch": False,
    }
    not_run = {
        "status": "NOT_RUN",
        "reason": record["requestPlan"]["sendBlockedReasons"],
        "vectors": [],
        "simulatedVectors": False,
        "thirdPartyCloudModelRequests": 0,
        "publishesMatch": False,
    }
    files = {
        "identity-evidence-manifest.json": identity,
        "projection-manifest.json": {
            "evaluatedAt": record["evaluatedAt"],
            "ownerProjection": record["ownerProjection"],
            "oneReceiptComparison": record["oneReceiptComparison"],
            "referenceCounts": record["referenceCounts"],
            "documents": record["logical"],
            "coverage": record["coverage"],
            "missing": record["missing"],
            "publishesMatch": False,
        },
        "request-plan.json": {
            **record["requestPlan"],
            "continuityText": CONTINUITY_TEXT,
            "batchesAreDigests": record["uniqueTexts"],
        },
        "qwen3-embeddings.json": {**not_run, "slot": "L1"},
        "bge-m3-embeddings.json": {**not_run, "slot": "L2"},
        "projection-vector-mapping.json": {
            "status": "NOT_ENCODED",
            "mappings": [
                {
                    "ownerId": row["ownerId"],
                    "purpose": row["purpose"],
                    "projectionType": row["projectionType"],
                    "textDigest": row["textDigest"],
                    "projectionDigest": row["projectionDigest"],
                    "instructionMode": row["instructionMode"],
                    "vectorStatus": "NOT_ENCODED",
                    "publishesMatch": False,
                }
                for row in record["logical"]
            ],
            "publishesMatch": False,
        },
        "rankings.json": {
            "status": "NOT_RUN",
            "strategies": [],
            "simulatedVectors": False,
            "publishesMatch": False,
        },
    }
    written = {}
    for name, payload in files.items():
        text = _dump(payload)
        (destination / name).write_text(text, encoding="utf-8")
        written[name] = hashlib.sha256(text.encode("utf-8")).hexdigest()
    manifest = {
        "status": "OFFLINE_FROZEN_NOT_SENT",
        "retrieval": "NOT_RUN",
        "eligibleMatchesFrozenC0": record["eligibleRecomputed"]["matchesFrozenC0"],
        "files": written,
        "publishesMatch": False,
        "simulatedVectors": False,
    }
    manifest_text = _dump(manifest)
    (destination / "manifest.json").write_text(manifest_text, encoding="utf-8")
    return {
        "eligible": record["eligibleRecomputed"],
        "owner": record["ownerProjection"],
        "coverage": record["coverage"],
        "oneReceipt": record["oneReceiptComparison"],
        "references": record["referenceCounts"],
        "positiveSlices": record["positiveSlices"],
        "plan": record["requestPlan"],
    }


if __name__ == "__main__":
    print(json.dumps(write_offline_assets(), ensure_ascii=False, indent=2))
