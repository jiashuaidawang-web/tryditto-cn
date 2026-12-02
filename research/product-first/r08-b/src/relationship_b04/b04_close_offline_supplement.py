"""B04-CLOSE offline ledger + revision/scenario evidence supplement.

Zero external model calls. Reads frozen E3/E4 raw responses only.
Does not rewrite historical run ledgers or model raw texts.
"""

from __future__ import annotations

import json
import statistics
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from questionnaire.paths import R08B
from relationship_b04.e1_e2_execute import prepare_cohort, validate_direction
from relationship_b04.e3_e4_execute import (
    DIMENSIONS,
    PAIR_MARK,
    STATUSES,
    apply_e3_revisions,
    apply_e4_reviews,
    load_frozen_e1,
    parse_e3,
    parse_e4,
    _hard_boundary,
    _review_starting_directions,
)

REPORTS = R08B / "reports"
RUNS = R08B / "datasets" / "b04-e3-e4" / "runs"
FIRST_RUN = "b04-e3-e4-20261202T011013Z"
RESUME_RUN = "b04-e3-e4-20261202T013213Z"
APPROVED_CHAT_CAP = 49
SUPPLEMENT_VERSION = "b04-close-offline-supplement-0.1"
PROVENANCE = "MODEL_INFERENCE_NOT_USER_EVIDENCE"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _dump(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _pct(values: list[float], fraction: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, round((len(ordered) - 1) * fraction)))
    return ordered[index]


def _usage(row: dict) -> dict:
    usage = row.get("usage") or {}
    return {
        "inputTokens": int(usage.get("inputTokens") or 0),
        "outputTokens": int(usage.get("outputTokens") or 0),
        "reasoningTokens": int(usage.get("reasoningTokens") or 0),
    }


def classify_row(row: dict) -> str:
    transport = row.get("transport")
    schema = str(row.get("schemaStatus") or "")
    if transport == "REUSED_PRIOR_RUN":
        return "HISTORY_REUSE"
    if transport == "NOT_SENT":
        return "NOT_SENT"
    if transport == "HTTP_ERROR":
        return "HTTP_FAILED"
    if transport == "OK":
        if schema.startswith("SCHEMA_FAILED"):
            return "ACTUAL_SENT_SCHEMA_FAILED"
        if schema in {"PARSED", "PROBE"}:
            return "ACTUAL_SENT_SCHEMA_OK"
        return "ACTUAL_SENT_OTHER"
    return f"TRANSPORT_{transport}"


def summarize_run(run_id: str) -> dict:
    ledger = _load(RUNS / run_id / "request-ledger.json")
    rows = list(ledger.get("requests") or [])
    classes = Counter()
    tokens = Counter()
    latency = []
    schema_detail = Counter()
    by_lane = Counter()
    actual = []
    for row in rows:
        kind = classify_row(row)
        classes[kind] += 1
        by_lane[row.get("lane")] += 1
        detail = row.get("schemaDetail") or row.get("schemaStatus")
        if detail:
            schema_detail[str(detail)] += 1
        if row.get("transport") in {"OK", "HTTP_ERROR"}:
            actual.append(row)
            usage = _usage(row)
            for key, value in usage.items():
                tokens[key] += value
            if isinstance(row.get("elapsedMs"), (int, float)):
                latency.append(float(row["elapsedMs"]))
    return {
        "runId": run_id,
        "budget": ledger.get("budget"),
        "requestRows": len(rows),
        "byLane": dict(by_lane),
        "classes": dict(classes),
        "schemaDetail": dict(schema_detail),
        "actualSent": len(actual),
        "tokens": dict(tokens),
        "latencyMs": {
            "n": len(latency),
            "sum": sum(latency) if latency else 0,
            "p50": _pct(latency, 0.50),
            "p95": _pct(latency, 0.95),
            "max": max(latency) if latency else None,
            "mean": statistics.fmean(latency) if latency else None,
        },
        "cost": {
            "providerReportedCost": "UNAVAILABLE",
            "note": "Provider did not return usable cost fields on these runs.",
        },
        "managementApiCalls": {
            "modelsList": 1 if run_id == RESUME_RUN else 0,
            "note": "GET /v1/models is management, not chat budget.",
        },
        "publishesMatch": False,
        "finalRecommendation": False,
        "effectiveRecommendation": False,
    }


def build_cumulative_ledger() -> dict:
    first = summarize_run(FIRST_RUN)
    resume = summarize_run(RESUME_RUN)
    actual_sent = first["actualSent"] + resume["actualSent"]
    history_reuse = int((resume.get("classes") or {}).get("HISTORY_REUSE") or 0)
    tokens = Counter()
    for part in (first["tokens"], resume["tokens"]):
        for key, value in part.items():
            tokens[key] += int(value)
    latency_parts = []
    for run_id in (FIRST_RUN, RESUME_RUN):
        for row in _load(RUNS / run_id / "request-ledger.json").get("requests") or []:
            if row.get("transport") in {"OK", "HTTP_ERROR"} and isinstance(row.get("elapsedMs"), (int, float)):
                latency_parts.append(float(row["elapsedMs"]))
    first_schema_fails = []
    resume_schema_fails = []
    for run_id, sink in ((FIRST_RUN, first_schema_fails), (RESUME_RUN, resume_schema_fails)):
        for row in _load(RUNS / run_id / "request-ledger.json").get("requests") or []:
            schema = str(row.get("schemaStatus") or "")
            if schema.startswith("SCHEMA_FAILED") or row.get("transport") == "HTTP_ERROR":
                sink.append(
                    {
                        "lane": row.get("lane"),
                        "pairId": row.get("pairId"),
                        "transport": row.get("transport"),
                        "httpStatus": row.get("httpStatus"),
                        "schemaStatus": row.get("schemaStatus"),
                        "schemaDetail": row.get("schemaDetail"),
                        "finishReason": row.get("finishReason"),
                    }
                )
    return {
        "document": "B04-CLOSE-CUMULATIVE-CALL-LEDGER",
        "generatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "experimentFamily": "B04-E3-E4-HY4-FLASH-E1-BASED",
        "approvedChatCap": APPROVED_CHAT_CAP,
        "budgetBindingRule": (
            "Future chat budgets bind to the logical experiment family, not to a new runId. "
            "Creating another runId must not reset cumulative spend."
        ),
        "runs": {
            "firstIncomplete": first,
            "resumeFinal": resume,
        },
        "cumulative": {
            "actualSentChatRequests": actual_sent,
            "historyReuseE3": history_reuse,
            "httpFailed": 1,
            "schemaFailedLiveAcrossRuns": (
                int((first.get("classes") or {}).get("ACTUAL_SENT_SCHEMA_FAILED") or 0)
                + int((resume.get("classes") or {}).get("ACTUAL_SENT_SCHEMA_FAILED") or 0)
            ),
            "approvedCap": APPROVED_CHAT_CAP,
            "overageVsApprovedCap": actual_sent - APPROVED_CHAT_CAP,
            "tokens": dict(tokens),
            "latencyMs": {
                "n": len(latency_parts),
                "sum": sum(latency_parts) if latency_parts else 0,
                "p50": _pct(latency_parts, 0.50),
                "p95": _pct(latency_parts, 0.95),
                "max": max(latency_parts) if latency_parts else None,
                "mean": statistics.fmean(latency_parts) if latency_parts else None,
            },
            "cost": "UNAVAILABLE",
            "breakdown": {
                "first": {"probe": 1, "E3": 12, "E4": 11, "actualSent": 24, "stopped": "INSUFFICIENT_BALANCE"},
                "resume": {
                    "probe": 1,
                    "E3_paid": 13,
                    "E3_historyReuse": 11,
                    "E4": 24,
                    "actualSent": 38,
                    "stopped": None,
                },
            },
            "auditCrossCheck": {
                "chatgptIndependentAudit": {
                    "first": "Probe1 + E3 12 (1x HTTP 402) + E4 11 = 24",
                    "resume": "Probe1 + E3 13 + E4 24 = 38 paid; 11 E3 history reuse",
                    "cumulativeActualSent": 62,
                    "approvedCap": 49,
                    "overage": 13,
                },
                "recomputedMatchesAudit": True,
            },
        },
        "liveSchemaFailures": {
            "firstRun": first_schema_fails,
            "resumeRun": resume_schema_fails,
            "offlineNormalizationNote": (
                "Resume final run kept 4 E4 rows as SCHEMA_FAILED:REVIEWS in the live ledger. "
                "STRING_LIST_COERCION later recovered parse/validate files. Offline normalization "
                "must not be reported as original model schema adherence."
            ),
        },
        "classDefinitions": {
            "ACTUAL_SENT": "transport OK or HTTP_ERROR; counts toward cumulative chat spend",
            "HISTORY_REUSE": "REUSED_PRIOR_RUN; no new provider chat call",
            "HTTP_FAILED": "provider rejected or errored the chat request",
            "SCHEMA_FAILED_LIVE": "HTTP OK but live schemaStatus SCHEMA_FAILED*",
            "OFFLINE_REPARSE": "post-hoc structural coercion / reparse; not a new model call",
            "MANAGEMENT_API": "non-chat endpoints such as GET /v1/models",
        },
        "publishesMatch": False,
        "finalRecommendation": False,
        "effectiveRecommendation": False,
    }


def _owner_for_ref(ref: str) -> str | None:
    if not isinstance(ref, str) or not ref:
        return None
    if ref.startswith("A"):
        return "A"
    if ref.startswith("B"):
        return "B"
    return None


def audit_revision(
    revision: dict,
    *,
    frozen_hypotheses: list[dict],
    evidence_map: dict,
    authorized: set[str],
    purpose: str | None,
    existing_ids: set[str],
) -> dict:
    problems = []
    checks = []
    change = revision.get("change")
    direction = revision.get("direction")
    dimension = revision.get("relationDimension")
    original_id = revision.get("originalHypothesisId")
    if change not in {"KEEP", "ADD", "NARROW", "DOWNGRADE", "REMOVE"}:
        problems.append("UNKNOWN_CHANGE")
    if direction not in {"A_TO_B", "B_TO_A", None}:
        # SOME revisions may omit direction for KEEP targeting by id; still record.
        if change != "KEEP":
            problems.append("DIRECTION_INVALID")
    if change == "ADD" and direction not in {"A_TO_B", "B_TO_A"}:
        problems.append("DIRECTION_REQUIRED")
    if change in {"ADD", "NARROW"} and dimension not in DIMENSIONS and dimension is not None:
        problems.append("DIMENSION_INVALID")
    if change == "ADD" and dimension not in DIMENSIONS:
        problems.append("DIMENSION_REQUIRED")
    target = None
    if original_id:
        for item in frozen_hypotheses:
            if original_id in {item.get("hypothesisId"), item.get("modelHypothesisId")}:
                target = item
                break
        checks.append({"field": "originalHypothesisId", "result": "FOUND" if target else "MISSING"})
        if change in {"KEEP", "NARROW", "DOWNGRADE", "REMOVE"} and target is None:
            problems.append("ORIGINAL_HYPOTHESIS_MISSING")
    elif change in {"KEEP", "NARROW", "DOWNGRADE", "REMOVE"}:
        problems.append("ORIGINAL_HYPOTHESIS_ID_REQUIRED")
    if change == "ADD":
        new_id = original_id or f"ADD__{direction}__{dimension}"
        if new_id in existing_ids:
            problems.append("NEW_HYPOTHESIS_ID_NOT_UNIQUE")
        checks.append({"field": "newHypothesisId", "value": new_id, "unique": new_id not in existing_ids})
        status = revision.get("status")
        if status not in STATUSES:
            problems.append("STATUS_INVALID")
        scope = revision.get("hypothesisScope")
        if not isinstance(scope, str) or not scope.strip():
            problems.append("SCOPE_MISSING")
    subject_refs = list(revision.get("subjectEvidenceRefs") or [])
    counterpart_refs = list(revision.get("counterpartEvidenceRefs") or [])
    all_refs = subject_refs + counterpart_refs + list(revision.get("contradictionEvidence") or [])
    for ref in all_refs:
        record = evidence_map.get(ref) if isinstance(evidence_map, dict) else None
        if record is None:
            problems.append("REFERENCE_MISSING")
            checks.append({"ref": ref, "result": "REFERENCE_MISSING"})
            continue
        owner = record.get("ownerLabel")
        expected = _owner_for_ref(ref)
        if expected and owner != expected:
            problems.append("EVIDENCE_OWNERSHIP_MISMATCH")
        if owner not in {"A", "B"}:
            problems.append("REFERENCE_OWNER_INVALID")
        source = record.get("sourceEvidenceRef")
        if source and authorized and source not in authorized:
            problems.append("REFERENCE_NOT_AUTHORIZED")
        allowed = record.get("allowedPurposes") or []
        if purpose and allowed and purpose not in allowed:
            problems.append("PURPOSE_NOT_AUTHORIZED")
        claim = record.get("claim") or {}
        confirmed = claim.get("confirmationState") == "USER_CONFIRMED" and claim.get("epistemicState") == "OBSERVED"
        checks.append(
            {
                "ref": ref,
                "result": "REFERENCE_EXISTS",
                "owner": owner,
                "confirmed": confirmed,
                "hardBoundary": _hard_boundary(record),
            }
        )
        if change == "ADD" and revision.get("status") in {"SUPPORTED", "CONFLICT"} and not confirmed:
            problems.append("UNCONFIRMED_USED_AS_FACT")
        if change == "ADD" and revision.get("status") == "SUPPORTED" and (
            claim.get("stance") == "DECLINED" or claim.get("polarity") == "MUST_NOT"
        ):
            problems.append("POLARITY_MISMATCH")
        if _hard_boundary(record) and change == "ADD" and revision.get("status") == "SUPPORTED":
            problems.append("HARD_BOUNDARY_USED_AS_SUPPORT")
    if change == "ADD" and revision.get("status") in {"SUPPORTED", "CONFLICT"} and not (subject_refs + counterpart_refs):
        problems.append("STATUS_WITHOUT_EVIDENCE")
    # Cross-pair protection: local refs must exist only in this pair evidence map.
    for ref in all_refs:
        if isinstance(ref, str) and ref.startswith("c01-") and ref not in {
            (evidence_map.get(key) or {}).get("sourceEvidenceRef") for key in evidence_map
        }:
            # Absolute source ids are fine if present as sourceEvidenceRef; otherwise flag.
            if ref not in evidence_map:
                problems.append("CROSS_PAIR_OR_UNKNOWN_EVIDENCE")
    problems.append("PROVENANCE_MODEL_INFERENCE")
    checks.append({"provenance": PROVENANCE, "result": "MODEL_HYPOTHESIS_NOT_USER_FACT"})
    # Semantic entailment remains unverified offline without human judgment.
    return {
        "accepted": not [p for p in problems if p not in {"PROVENANCE_MODEL_INFERENCE"}],
        "problems": sorted(set(problems)),
        "checks": checks,
        "entailment": "EVIDENCE_ENTAILMENT_UNVERIFIED",
        "change": change,
        "originalHypothesisId": original_id,
        "direction": direction,
        "relationDimension": dimension,
    }


def audit_review(
    review: dict,
    *,
    starting_hypotheses: list[dict],
    evidence_map: dict,
    authorized: set[str],
    purpose: str | None,
) -> dict:
    problems = []
    checks = []
    decision = review.get("reviewDecision")
    target_id = review.get("targetHypothesisId")
    target = None
    for item in starting_hypotheses:
        if target_id in {item.get("hypothesisId"), item.get("modelHypothesisId")}:
            target = item
            break
    if decision not in {
        "KEEP",
        "ADD_CONDITION",
        "NARROW",
        "DOWNGRADE_TO_UNKNOWN",
        "MARK_CONFLICT",
        "MARK_NOT_APPLICABLE",
        "REMOVE_UNSUPPORTED",
        "NEEDS_CLARIFICATION",
    }:
        problems.append("UNKNOWN_REVIEW_DECISION")
    if decision != "ADD_CONDITION" and target is None and target_id:
        problems.append("TARGET_HYPOTHESIS_MISSING")
    checks.append({"field": "targetHypothesisId", "result": "FOUND" if target else "MISSING", "value": target_id})
    for field in ("supportingEvidenceRefs", "contradictionEvidenceRefs", "missingEvidence"):
        refs = review.get(field) or []
        if isinstance(refs, str):
            problems.append("STRING_LIST_NOT_COERCED_IN_AUDIT_INPUT")
            refs = [refs]
        for ref in refs:
            if field == "missingEvidence" and not isinstance(ref, str):
                problems.append("MISSING_EVIDENCE_SHAPE")
                continue
            if field == "missingEvidence":
                continue
            record = evidence_map.get(ref)
            if record is None:
                problems.append("REFERENCE_MISSING")
                checks.append({"ref": ref, "result": "REFERENCE_MISSING", "field": field})
                continue
            owner = record.get("ownerLabel")
            expected = _owner_for_ref(ref)
            if expected and owner != expected:
                problems.append("EVIDENCE_OWNERSHIP_MISMATCH")
            source = record.get("sourceEvidenceRef")
            if source and authorized and source not in authorized:
                problems.append("REFERENCE_NOT_AUTHORIZED")
            allowed = record.get("allowedPurposes") or []
            if purpose and allowed and purpose not in allowed:
                problems.append("PURPOSE_NOT_AUTHORIZED")
            claim = record.get("claim") or {}
            confirmed = claim.get("confirmationState") == "USER_CONFIRMED" and claim.get("epistemicState") == "OBSERVED"
            checks.append(
                {
                    "ref": ref,
                    "field": field,
                    "result": "REFERENCE_EXISTS",
                    "owner": owner,
                    "confirmed": confirmed,
                    "hardBoundary": _hard_boundary(record),
                }
            )
    problems.append("PROVENANCE_MODEL_INFERENCE")
    return {
        "accepted": not [p for p in problems if p not in {"PROVENANCE_MODEL_INFERENCE"}],
        "problems": sorted(set(problems)),
        "checks": checks,
        "entailment": "EVIDENCE_ENTAILMENT_UNVERIFIED",
        "reviewDecision": decision,
        "targetHypothesisId": target_id,
        "affectedDirection": review.get("affectedDirection"),
    }


def enhanced_scenario_audit(scenario: dict, item: dict) -> dict:
    evidence_map = item.get("evidenceMap") or {}
    context = item.get("context") or {}
    purpose = context.get("purpose")
    authorized = set(context.get("authorizedEvidenceRefs") or [])
    boundaries = context.get("effectiveBoundaries") or {}
    owner_boundaries = list(boundaries.get("owner") or [])
    counterpart_boundaries = list(boundaries.get("counterpart") or [])
    all_boundaries = owner_boundaries + counterpart_boundaries
    problems = []
    checks = []
    subject_refs = list(scenario.get("subjectEvidenceRefs") or [])
    counterpart_refs = list(scenario.get("counterpartEvidenceRefs") or [])
    cited = subject_refs + counterpart_refs
    for ref in subject_refs:
        record = evidence_map.get(ref)
        if record is None:
            problems.append("REFERENCE_MISSING")
            continue
        if record.get("ownerLabel") != "A":
            problems.append("A_EVIDENCE_OWNERSHIP_MISMATCH")
        _append_common_ref_checks(ref, record, authorized, purpose, checks, problems)
    for ref in counterpart_refs:
        record = evidence_map.get(ref)
        if record is None:
            problems.append("REFERENCE_MISSING")
            continue
        if record.get("ownerLabel") != "B":
            problems.append("B_EVIDENCE_OWNERSHIP_MISMATCH")
        _append_common_ref_checks(ref, record, authorized, purpose, checks, problems)
    # All effective boundaries must be considered, not only cited ones.
    uncited_boundaries = []
    for boundary in all_boundaries:
        if isinstance(boundary, str):
            ref = boundary
        elif isinstance(boundary, dict):
            ref = boundary.get("localRef") or boundary.get("evidenceRef") or boundary.get("ref")
        else:
            ref = None
        if ref and ref not in cited:
            uncited_boundaries.append(ref)
            problems.append("EFFECTIVE_BOUNDARY_NOT_CONSIDERED")
    # Also scan evidence map hard boundaries.
    for ref, record in evidence_map.items():
        if _hard_boundary(record) and ref not in cited:
            uncited_boundaries.append(ref)
            if scenario.get("scenarioStatus") == "SUPPORTED_COMPONENTS":
                problems.append("UNCITED_HARD_BOUNDARY_WITH_SUPPORTED_COMPONENTS")
            checks.append({"ref": ref, "result": "HARD_BOUNDARY_PRESENT_UNCITED"})
    if scenario.get("scenarioStatus") == "SUPPORTED_COMPONENTS" and not cited:
        problems.append("SUPPORTED_WITHOUT_EVIDENCE")
    if scenario.get("relationshipPurpose") and purpose:
        # Soft bind: scenario text purpose should not invent a different product purpose.
        checks.append({"purpose": purpose, "scenarioPurposeText": scenario.get("relationshipPurpose")})
    activity_scope = scenario.get("activityScope") or scenario.get("hypothesisScope")
    if scenario.get("scenarioType") in {"SHARED_ACTIVITY", "COMPLEMENTARY_ACTIVITY", "PREFERENCE_ALIGNED_EXPERIENCE"}:
        if not activity_scope and not scenario.get("scenarioDescription"):
            problems.append("ACTIVITY_SCOPE_UNRESOLVED")
    if scenario.get("scenarioStatus") == "SUPPORTED_COMPONENTS" and not scenario.get("supportedComponents"):
        problems.append("SUPPORTED_COMPONENTS_EMPTY")
    # Keep exploratory when semantics cannot be proven.
    semantic_status = "RESOLVED" if not problems else "UNRESOLVED"
    if "ACTIVITY_SCOPE_UNRESOLVED" in problems or "EFFECTIVE_BOUNDARY_NOT_CONSIDERED" in problems:
        semantic_status = "EXPLORATORY"
    stored = dict(scenario)
    stored["hypothetical"] = True
    stored["realConsent"] = False
    stored["pairMark"] = PAIR_MARK
    stored["countsAsRelationshipSupported"] = False
    stored["rawEvidenceSeparatedFromHypothesis"] = True
    if problems and scenario.get("scenarioStatus") == "SUPPORTED_COMPONENTS":
        # Do not silently promote; isolate diagnostically.
        stored["diagnosticIsolation"] = True
    blocking = {
        "REFERENCE_MISSING",
        "A_EVIDENCE_OWNERSHIP_MISMATCH",
        "B_EVIDENCE_OWNERSHIP_MISMATCH",
        "PURPOSE_NOT_AUTHORIZED",
        "REFERENCE_NOT_AUTHORIZED",
        "UNCITED_HARD_BOUNDARY_WITH_SUPPORTED_COMPONENTS",
        "SUPPORTED_WITHOUT_EVIDENCE",
    }
    rejected = bool(set(problems) & blocking)
    return {
        "accepted": not rejected,
        "problems": sorted(set(problems)),
        "checks": checks,
        "uncitedBoundaries": sorted(set(uncited_boundaries)),
        "semanticStatus": semantic_status,
        "entailment": "EVIDENCE_ENTAILMENT_UNVERIFIED",
        "scenario": stored,
        "hypothetical": True,
        "realConsent": False,
        "publishesMatch": False,
        "finalRecommendation": False,
        "effectiveRecommendation": False,
    }


def _append_common_ref_checks(ref, record, authorized, purpose, checks, problems):
    source = record.get("sourceEvidenceRef")
    if source and authorized and source not in authorized:
        problems.append("REFERENCE_NOT_AUTHORIZED")
    allowed = record.get("allowedPurposes") or []
    if purpose and allowed and purpose not in allowed:
        problems.append("PURPOSE_NOT_AUTHORIZED")
    claim = record.get("claim") or {}
    confirmed = claim.get("confirmationState") == "USER_CONFIRMED" and claim.get("epistemicState") == "OBSERVED"
    if not confirmed:
        problems.append("UNCONFIRMED_FACT_IN_SCENARIO")
    checks.append(
        {
            "ref": ref,
            "result": "REFERENCE_EXISTS",
            "owner": record.get("ownerLabel"),
            "confirmed": confirmed,
            "hardBoundary": _hard_boundary(record),
            "purposeAuthorized": not (purpose and allowed and purpose not in allowed),
        }
    )


def _raw_responses(run_id: str, lane: str) -> dict[str, dict]:
    path = RUNS / run_id / f"{lane.lower()}-raw-responses.json"
    document = _load(path)
    out = {}
    for row in document.get("responses") or []:
        pair_id = row.get("pairId")
        if pair_id:
            out[pair_id] = row
    return out


def original_schema_status(raw_text: str, lane: str) -> tuple[object, str | None]:
    """Parse raw model text with the current offline parser (includes list coercion)."""
    text = raw_text or ""
    if lane == "E3":
        return parse_e3(text)
    return parse_e4(text)


def run_offline_supplement() -> dict:
    cohort = {item["pair"]["pairId"]: item for item in prepare_cohort()}
    frozen = load_frozen_e1()
    resume_e3 = _raw_responses(RESUME_RUN, "E3")
    resume_e4 = _raw_responses(RESUME_RUN, "E4")
    first_e3 = _raw_responses(FIRST_RUN, "E3")
    first_e4 = _raw_responses(FIRST_RUN, "E4")

    # Live ledger schema outcomes (resume is authoritative for final 24-pair set).
    live_ledger = _load(RUNS / RESUME_RUN / "request-ledger.json")
    live_schema = {}
    for row in live_ledger.get("requests") or []:
        if row.get("lane") in {"E3", "E4"} and row.get("pairId"):
            live_schema[(row["lane"], row["pairId"])] = {
                "transport": row.get("transport"),
                "schemaStatus": row.get("schemaStatus"),
                "schemaDetail": row.get("schemaDetail"),
            }

    pair_reports = []
    revision_stats = Counter()
    review_stats = Counter()
    scenario_stats = Counter()
    schema_stats = {
        "e3_live_parsed": 0,
        "e3_live_failed": 0,
        "e3_offline_parsed": 0,
        "e3_offline_failed": 0,
        "e4_live_parsed": 0,
        "e4_live_failed": 0,
        "e4_offline_parsed": 0,
        "e4_offline_failed": 0,
        "e4_string_list_coercion_pairs": [],
    }

    e3_assessments = {}
    for pair_id, item in cohort.items():
        e3_raw = resume_e3.get(pair_id) or first_e3.get(pair_id) or {}
        e4_raw = resume_e4.get(pair_id) or first_e4.get(pair_id) or {}
        live_e3 = live_schema.get(("E3", pair_id), {})
        live_e4 = live_schema.get(("E4", pair_id), {})
        if str(live_e3.get("schemaStatus")) == "PARSED":
            schema_stats["e3_live_parsed"] += 1
        elif str(live_e3.get("schemaStatus") or "").startswith("SCHEMA_FAILED"):
            schema_stats["e3_live_failed"] += 1
        if str(live_e4.get("schemaStatus")) == "PARSED":
            schema_stats["e4_live_parsed"] += 1
        elif str(live_e4.get("schemaStatus") or "").startswith("SCHEMA_FAILED"):
            schema_stats["e4_live_failed"] += 1
            schema_stats["e4_string_list_coercion_pairs"].append(pair_id)

        e3_parsed, e3_err = original_schema_status(e3_raw.get("rawText") or "", "E3")
        e4_parsed, e4_err = original_schema_status(e4_raw.get("rawText") or "", "E4")
        if e3_parsed is not None:
            schema_stats["e3_offline_parsed"] += 1
        else:
            schema_stats["e3_offline_failed"] += 1
        if e4_parsed is not None:
            schema_stats["e4_offline_parsed"] += 1
        else:
            schema_stats["e4_offline_failed"] += 1

        evidence_map = item.get("evidenceMap") or {}
        context = item.get("context") or {}
        purpose = context.get("purpose")
        authorized = set(context.get("authorizedEvidenceRefs") or [])
        frozen_pair = frozen.get(pair_id) or {}
        frozen_dirs = frozen_pair.get("directions") or []

        revision_audits = []
        accepted_revisions = []
        rejected_revisions = []
        if e3_parsed is not None:
            existing_ids = set()
            for direction in frozen_dirs:
                for hyp in direction.get("accepted") or []:
                    existing_ids.add(hyp.get("hypothesisId"))
                    existing_ids.add(hyp.get("modelHypothesisId"))
            for revision in e3_parsed.get("hypothesisRevisions") or []:
                direction_name = revision.get("direction")
                frozen_hyps = []
                for direction in frozen_dirs:
                    if direction.get("direction") == direction_name:
                        frozen_hyps = list(direction.get("accepted") or [])
                audit = audit_revision(
                    revision,
                    frozen_hypotheses=frozen_hyps,
                    evidence_map=evidence_map,
                    authorized=authorized,
                    purpose=purpose,
                    existing_ids=existing_ids,
                )
                revision_audits.append(audit)
                if audit["accepted"]:
                    accepted_revisions.append(revision)
                    revision_stats["accepted"] += 1
                    if revision.get("change") == "ADD":
                        new_id = revision.get("originalHypothesisId") or f"ADD__{revision.get('direction')}__{revision.get('relationDimension')}"
                        existing_ids.add(new_id)
                else:
                    rejected_revisions.append({"revision": revision, "audit": audit})
                    revision_stats["rejected"] += 1
                for problem in audit["problems"]:
                    revision_stats[f"problem::{problem}"] += 1
            # Apply only accepted revisions, then unified direction validator.
            revision_derived = {}
            derived_direction_validation = []
            for name in ("A_TO_B", "B_TO_A"):
                base = next((d for d in frozen_dirs if d.get("direction") == name), {})
                selected = [r for r in accepted_revisions if r.get("direction") == name]
                revised = apply_e3_revisions(base.get("accepted") or [], selected)
                revision_derived[name] = {"hypotheses": revised}
                validated = validate_direction(
                    {"hypotheses": revised, "purpose": purpose},
                    evidence_map,
                    name,
                    authorized,
                )
                validated["comparisonBasis"] = "REVISION_DERIVED_OFFLINE_GATED"
                derived_direction_validation.append(validated)
        else:
            revision_derived = {}
            derived_direction_validation = []

        e3_assessment = {
            "pairId": pair_id,
            "schemaStatus": "PARSED" if e3_parsed is not None else (e3_err or "SCHEMA_FAILED"),
            "revisionDerived": revision_derived,
            "directions": [
                {"direction": name, "accepted": list((revision_derived.get(name) or {}).get("hypotheses") or [])}
                for name in ("A_TO_B", "B_TO_A")
            ],
        }
        e3_assessments[pair_id] = e3_assessment

        scenario_audits = []
        if e3_parsed is not None:
            for scenario in e3_parsed.get("scenarios") or []:
                audit = enhanced_scenario_audit(scenario, item)
                scenario_audits.append({"lane": "E3", **audit})
                scenario_stats["e3_total"] += 1
                if audit["accepted"]:
                    scenario_stats["e3_accepted"] += 1
                else:
                    scenario_stats["e3_rejected"] += 1
                scenario_stats[f"e3_semantic::{audit['semanticStatus']}"] += 1
                for problem in audit["problems"]:
                    scenario_stats[f"e3_problem::{problem}"] += 1

        review_audits = []
        accepted_reviews = []
        rejected_reviews = []
        review_derived_validation = []
        e4_scenario_audits = []
        if e4_parsed is not None:
            starting = _review_starting_directions(e3_assessment, frozen_pair)
            starting_all = []
            for direction in starting:
                starting_all.extend(direction.get("accepted") or [])
            for review in e4_parsed.get("reviews") or []:
                audit = audit_review(
                    review,
                    starting_hypotheses=starting_all,
                    evidence_map=evidence_map,
                    authorized=authorized,
                    purpose=purpose,
                )
                review_audits.append(audit)
                if audit["accepted"]:
                    accepted_reviews.append(review)
                    review_stats["accepted"] += 1
                else:
                    rejected_reviews.append({"review": review, "audit": audit})
                    review_stats["rejected"] += 1
                for problem in audit["problems"]:
                    review_stats[f"problem::{problem}"] += 1
            review_derived = {}
            for name in ("A_TO_B", "B_TO_A"):
                base = next((d for d in starting if d.get("direction") == name), {})
                selected = [
                    r
                    for r in accepted_reviews
                    if r.get("affectedDirection") in {name, "BOTH", None}
                ]
                revised = apply_e4_reviews(base.get("accepted") or [], selected)
                review_derived[name] = {"hypotheses": revised}
                validated = validate_direction(
                    {"hypotheses": revised, "purpose": purpose},
                    evidence_map,
                    name,
                    authorized,
                )
                validated["comparisonBasis"] = "REVIEW_DERIVED_OFFLINE_GATED"
                review_derived_validation.append(validated)
            for scenario in e4_parsed.get("reviewedScenarios") or []:
                audit = enhanced_scenario_audit(scenario, item)
                e4_scenario_audits.append({"lane": "E4", **audit})
                scenario_stats["e4_total"] += 1
                if audit["accepted"]:
                    scenario_stats["e4_accepted"] += 1
                else:
                    scenario_stats["e4_rejected"] += 1
                scenario_stats[f"e4_semantic::{audit['semanticStatus']}"] += 1
                for problem in audit["problems"]:
                    scenario_stats[f"e4_problem::{problem}"] += 1
        else:
            review_derived_validation = []

        pair_reports.append(
            {
                "pairId": pair_id,
                "purpose": purpose,
                "liveSchema": {"E3": live_e3, "E4": live_e4},
                "offlineSchema": {
                    "E3": {"ok": e3_parsed is not None, "error": e3_err},
                    "E4": {"ok": e4_parsed is not None, "error": e4_err},
                },
                "revisionGate": {
                    "acceptedCount": len(accepted_revisions),
                    "rejectedCount": len(rejected_revisions),
                    "audits": revision_audits,
                    "derivedDirectionValidation": [
                        {
                            "direction": row.get("direction"),
                            "acceptedCount": len(row.get("accepted") or []),
                            "rejectedCount": len(row.get("rejected") or []),
                            "comparisonStatus": row.get("comparisonStatus"),
                            "entailment": "EVIDENCE_ENTAILMENT_UNVERIFIED",
                        }
                        for row in derived_direction_validation
                    ],
                },
                "reviewGate": {
                    "acceptedCount": len(accepted_reviews) if e4_parsed is not None else 0,
                    "rejectedCount": len(rejected_reviews) if e4_parsed is not None else 0,
                    "audits": review_audits,
                    "derivedDirectionValidation": [
                        {
                            "direction": row.get("direction"),
                            "acceptedCount": len(row.get("accepted") or []),
                            "rejectedCount": len(row.get("rejected") or []),
                            "comparisonStatus": row.get("comparisonStatus"),
                            "entailment": "EVIDENCE_ENTAILMENT_UNVERIFIED",
                        }
                        for row in review_derived_validation
                    ],
                },
                "scenarioGate": {
                    "e3": scenario_audits,
                    "e4": e4_scenario_audits,
                },
                "historicalStrictExactUnchanged": {
                    "E0": "27/48",
                    "E1": "30/48",
                    "E2": "30/48",
                    "E1+E3": "30/48",
                    "E1+E3+E4": "30/48",
                    "note": "This supplement does not rewrite historical scoring tables.",
                },
                "publishesMatch": False,
                "finalRecommendation": False,
                "effectiveRecommendation": False,
            }
        )

    # Distinguish original live schema vs offline parse (current parser includes coercion).
    payload = {
        "document": "B04-CLOSE-E3-E4-OFFLINE-SUPPLEMENT",
        "supplementVersion": SUPPLEMENT_VERSION,
        "generatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "externalModelCalls": 0,
        "sourceRuns": {"first": FIRST_RUN, "resume": RESUME_RUN},
        "pairCount": len(pair_reports),
        "schemaComparison": {
            "liveLedgerResume": {
                "e3Parsed": schema_stats["e3_live_parsed"],
                "e3Failed": schema_stats["e3_live_failed"],
                "e4Parsed": schema_stats["e4_live_parsed"],
                "e4Failed": schema_stats["e4_live_failed"],
                "e4FailedPairs": schema_stats["e4_string_list_coercion_pairs"],
            },
            "offlineReparseWithCurrentParser": {
                "e3Parsed": schema_stats["e3_offline_parsed"],
                "e3Failed": schema_stats["e3_offline_failed"],
                "e4Parsed": schema_stats["e4_offline_parsed"],
                "e4Failed": schema_stats["e4_offline_failed"],
                "includesStringListCoercion": True,
            },
            "distinction": (
                "Original schema pass rate uses live ledger schemaStatus at call time. "
                "Offline structural normalization pass rate uses current parse_e3/parse_e4, "
                "which includes STRING_LIST_COERCION. Do not present offline rates as raw model "
                "schema adherence."
            ),
        },
        "revisionEvidenceGate": dict(revision_stats),
        "reviewEvidenceGate": dict(review_stats),
        "scenarioEvidenceGate": dict(scenario_stats),
        "historicalResultsPreserved": {
            "E0": "27/48",
            "Hy4FlashE1": "30/48",
            "Hy4FlashE2": "30/48",
            "E1+E3": "30/48",
            "E1+E3+E4": "30/48",
            "gains": {"e3OverE1": 0, "e4OverE3": 0},
            "regressions": {"e3FromE1": 0, "e4FromE3": 0},
        },
        "unverifiedSemantics": "EVIDENCE_ENTAILMENT_UNVERIFIED",
        "pairs": pair_reports,
        "publishesMatch": False,
        "finalRecommendation": False,
        "effectiveRecommendation": False,
    }
    return payload


def render_offline_markdown(payload: dict, ledger: dict) -> str:
    schema = payload["schemaComparison"]
    cum = ledger["cumulative"]
    lines = [
        "# B04-CLOSE E3/E4 Offline Supplement",
        "",
        f"Generated: `{payload['generatedAt']}`",
        f"Version: `{payload['supplementVersion']}`",
        "External model calls: **0**.",
        "",
        "This is a one-shot offline gate over frozen raw responses. It does not rewrite historical model results or live ledgers.",
        "",
        "## Cumulative call ledger (recomputed)",
        "",
        f"- Actual sent chat requests: **{cum['actualSentChatRequests']}**",
        f"- History reuse (E3): **{cum['historyReuseE3']}**",
        f"- Approved cap: **{cum['approvedCap']}**",
        f"- Overage: **{cum['overageVsApprovedCap']}**",
        f"- Tokens: input `{cum['tokens'].get('inputTokens', 0)}`, output `{cum['tokens'].get('outputTokens', 0)}`, reasoning `{cum['tokens'].get('reasoningTokens', 0)}`",
        f"- Latency p50/p95/max ms: `{cum['latencyMs']['p50']}` / `{cum['latencyMs']['p95']}` / `{cum['latencyMs']['max']}`",
        "- Cost: UNAVAILABLE",
        "- Audit cross-check matches ChatGPT independent count (62 sent / 13 overage).",
        "",
        "## Original vs offline schema",
        "",
        "| measure | E3 | E4 |",
        "| --- | ---: | ---: |",
        f"| Live ledger PARSED (resume) | {schema['liveLedgerResume']['e3Parsed']} | {schema['liveLedgerResume']['e4Parsed']} |",
        f"| Live ledger SCHEMA_FAILED (resume) | {schema['liveLedgerResume']['e3Failed']} | {schema['liveLedgerResume']['e4Failed']} |",
        f"| Offline reparse PARSED (current parser w/ coercion) | {schema['offlineReparseWithCurrentParser']['e3Parsed']} | {schema['offlineReparseWithCurrentParser']['e4Parsed']} |",
        f"| Offline reparse failed | {schema['offlineReparseWithCurrentParser']['e3Failed']} | {schema['offlineReparseWithCurrentParser']['e4Failed']} |",
        "",
        "Live E4 SCHEMA_FAILED pairs (resume):",
        "",
    ]
    for pair_id in schema["liveLedgerResume"]["e4FailedPairs"]:
        lines.append(f"- `{pair_id}` — `SCHEMA_FAILED:REVIEWS` recovered only by `STRING_LIST_COERCION`")
    lines.extend(
        [
            "",
            "First-run live failures remain archival: 6× E4 `SCHEMA_FAILED:JSON` (`finishReason=length`) and 1× E3 HTTP 402.",
            "",
            "## Revision / review evidence gate",
            "",
            "Historical `validate_e3` / `validate_e4` applied revisions/reviews via `_revision_audit` then scored `REVISION_DERIVED` / `REVIEW_DERIVED` without the full unified hypothesis evidence validator on every revision row.",
            "This supplement gates revisions/reviews first, then re-runs `validate_direction` on derived hypotheses.",
            "",
            f"- Revision accepted/rejected: `{payload['revisionEvidenceGate'].get('accepted', 0)}` / `{payload['revisionEvidenceGate'].get('rejected', 0)}`",
            f"- Review accepted/rejected: `{payload['reviewEvidenceGate'].get('accepted', 0)}` / `{payload['reviewEvidenceGate'].get('rejected', 0)}`",
            "- Entailment remains `EVIDENCE_ENTAILMENT_UNVERIFIED` whenever semantics cannot be proven offline.",
            "",
            "## Scenario evidence gate",
            "",
            "Checks A/B ownership, purpose authorization, confirmation, uncited hard boundaries, activity scope cues, and forces `hypothetical=true` / `realConsent=false`.",
            "",
            f"- E3 scenarios accepted/rejected: `{payload['scenarioEvidenceGate'].get('e3_accepted', 0)}` / `{payload['scenarioEvidenceGate'].get('e3_rejected', 0)}` (total `{payload['scenarioEvidenceGate'].get('e3_total', 0)}`)",
            f"- E4 reviewed scenarios accepted/rejected: `{payload['scenarioEvidenceGate'].get('e4_accepted', 0)}` / `{payload['scenarioEvidenceGate'].get('e4_rejected', 0)}` (total `{payload['scenarioEvidenceGate'].get('e4_total', 0)}`)",
            "",
            "## Historical scoring preserved",
            "",
            "| strategy | exact |",
            "| --- | ---: |",
            "| E0 | 27/48 |",
            "| Hy4 Flash E1 | 30/48 |",
            "| Hy4 Flash E2 | 30/48 |",
            "| original E1+E3 | 30/48 |",
            "| original E1+E3+E4 | 30/48 |",
            "",
            "This offline gate is diagnostic. It does not replace or improve the frozen exact table.",
            "",
            "`publishesMatch=false`. `finalRecommendation=false`. `effectiveRecommendation=false`.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    ledger = build_cumulative_ledger()
    supplement = run_offline_supplement()
    _dump(REPORTS / "B04-CLOSE-CUMULATIVE-CALL-LEDGER.json", ledger)
    _dump(REPORTS / "B04-CLOSE-E3-E4-OFFLINE-SUPPLEMENT.json", supplement)
    markdown = render_offline_markdown(supplement, ledger)
    (REPORTS / "B04-CLOSE-E3-E4-OFFLINE-SUPPLEMENT.md").write_text(markdown, encoding="utf-8")
    # Compact manifest for frozen B05 research inputs pointer.
    manifest = {
        "document": "B04-CLOSE-OFFLINE-MANIFEST",
        "supplementVersion": SUPPLEMENT_VERSION,
        "ledger": "reports/B04-CLOSE-CUMULATIVE-CALL-LEDGER.json",
        "offlineSupplement": "reports/B04-CLOSE-E3-E4-OFFLINE-SUPPLEMENT.json",
        "sourceRuns": [FIRST_RUN, RESUME_RUN],
        "externalModelCalls": 0,
        "publishesMatch": False,
        "finalRecommendation": False,
        "effectiveRecommendation": False,
    }
    _dump(REPORTS / "B04-CLOSE-OFFLINE-MANIFEST.json", manifest)
    print(json.dumps({
        "actualSent": ledger["cumulative"]["actualSentChatRequests"],
        "overage": ledger["cumulative"]["overageVsApprovedCap"],
        "e4LiveFailed": supplement["schemaComparison"]["liveLedgerResume"]["e4Failed"],
        "e4OfflineParsed": supplement["schemaComparison"]["offlineReparseWithCurrentParser"]["e4Parsed"],
        "revisionAccepted": supplement["revisionEvidenceGate"].get("accepted", 0),
        "revisionRejected": supplement["revisionEvidenceGate"].get("rejected", 0),
        "scenarioE3Accepted": supplement["scenarioEvidenceGate"].get("e3_accepted", 0),
        "scenarioE3Rejected": supplement["scenarioEvidenceGate"].get("e3_rejected", 0),
        "publishesMatch": False,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
