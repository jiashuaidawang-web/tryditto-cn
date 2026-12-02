"""E3/E4 runner for the frozen Hy4 Flash E1 cohort.

Variant is E1→E3→E4, labeled E3-E1-BASED and E4-E1-BASED. Chat calls go only to
TokenHub for hy4-flash. Frozen E1/E2 assets are read and then left untouched.
The historical E2→E3→E4 protocol is not executed.

The archive domestic report says Hy4 Flash thinking stayed at the service
default. The frozen request records and frozen-config.json show
thinking {"type": "disabled"} with label
DISABLED_FOR_CONTENT_UNDER_CLAUDE_COMPARABLE_MAX_TOKENS, temperature 0, and
E1 max_tokens 4096. E3 and E4 send that same disabled thinking and 4096 tokens.
"""

from __future__ import annotations

import json
import os
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from questionnaire.paths import R08B
from relationship_b04.e0_rules import comparison_status, relationship_comparison
from relationship_b04.e1_e2_domestic_execute import (
    APPROVED_HOST,
    DOMESTIC_DATASET,
    DOMESTIC_PROBE_MAX_TOKENS,
    ENDPOINT,
    IDENTITY_STATUS,
    KEY_ENV,
    KEY_FILE_ENV,
    MODELS_URL,
    MODEL_STOPS,
    PROBE_TEXT,
    PROVIDER,
    THINKING_DISABLED,
    THINKING_REQUEST_DISABLED,
    _fatal,
    _not_sent,
    _provider_cost,
    _usage,
    approved_chat_url,
    build_chat_payload,
    content_status,
    count_block,
    finish_reason,
    json_ability,
    key_file_path,
    list_models,
    load_token,
    metrics_from_rows,
    model_thinking_request,
    post_chat,
    progress,
    redact,
    response_structure,
    scrub_known_secret,
    split_message,
    temperature_unsupported,
    thinking_cannot_disable,
    thinking_observed,
)
from relationship_b04.e1_e2_execute import (
    AGGREGATION_VERSION,
    COHORT_ID,
    COHORT_PATH,
    DIMENSIONS,
    E0_RUN,
    E1_MAX_TOKENS,
    FOCUS_PAIRS,
    FORBIDDEN_KEYS,
    STATUSES,
    SYSTEM_PROMPT,
    TEMPERATURE,
    _USER_ID,
    _compact,
    _contains_forbidden,
    _digest,
    _dump,
    _hypothesis_shape,
    _load,
    _prediction,
    build_model_input,
    confusion,
    e0_rows,
    file_sha256,
    prepare_cohort,
    scrub_tree,
    strict_counts,
    validate_direction,
)

MODEL = "hy4-flash"
SOURCE_RUN = "b04-e1-e2-domestic-20261201T085423Z"
VARIANT_E3 = "E3-E1-BASED"
VARIANT_E4 = "E4-E1-BASED"
VARIANT_CHAIN = "E1→E3→E4"
TASK_E3 = "E3_SCENARIO_E1_BASED"
TASK_E4 = "E4_COUNTEREXAMPLE_E1_BASED"
PROVENANCE = "MODEL_INFERENCE_NOT_USER_EVIDENCE"
PAIR_MARK = "HYPOTHETICAL_SCENARIOS_ONLY"
PROMPT_VERSION = "b04-e3-e4-prompt-0.2"
SCHEMA_VERSION = "b04-e3-e4-output-0.2"
E3_MAX_TOKENS = E1_MAX_TOKENS
E4_MAX_TOKENS = E1_MAX_TOKENS
BUDGET_PROBE = 1
BUDGET_E3 = 24
BUDGET_E4 = 24
BUDGET_TOTAL = 49
MAX_SCENARIOS = 3
RUN_PREFIX = "b04-e3-e4-"
RUN_ID_ENV = "DITTO_E3E4_RUN_ID"
PRIOR_RUN_ENV = "DITTO_E3E4_PRIOR_RUN"
E3_DATASET = R08B / "datasets" / "b04-e3-e4"
CLAUDE_DATASET = R08B / "datasets" / "b04-e1-e2"
ARCHIVAL_PROTOCOL = "reports/B04-E1-E4-EXPERIMENT-PROTOCOL.md"
ARCHIVE_REPORT = "reports/B04-E1-E2-DOMESTIC-REPORT.md"
SCENARIO_TYPES = frozenset({
    "SHARED_ACTIVITY",
    "COMPLEMENTARY_ACTIVITY",
    "SHARED_INTEREST_EXPLORATION",
    "CONVERSATION_OPPORTUNITY",
    "PREFERENCE_ALIGNED_EXPERIENCE",
    "CONFLICT_RISK",
    "CLARIFICATION_ONLY",
})
SCENARIO_STATUSES = frozenset({"SUPPORTED_COMPONENTS", "EXPLORATORY", "BLOCKED", "UNRESOLVED"})
REVISION_CHANGES = frozenset({"KEEP", "ADD", "NARROW", "DOWNGRADE", "REMOVE"})
REVIEW_DECISIONS = frozenset({
    "KEEP",
    "ADD_CONDITION",
    "NARROW",
    "DOWNGRADE_TO_UNKNOWN",
    "MARK_CONFLICT",
    "MARK_NOT_APPLICABLE",
    "REMOVE_UNSUPPORTED",
    "NEEDS_CLARIFICATION",
})
AFFECTED_DIRECTIONS = frozenset({"A_TO_B", "B_TO_A", "BOTH"})
SCENARIO_FIELDS = (
    "scenarioId",
    "scenarioType",
    "relationshipPurpose",
    "scenarioDescription",
    "subjectEvidenceRefs",
    "counterpartEvidenceRefs",
    "supportedComponents",
    "hypotheticalComponents",
    "requiredConditions",
    "potentialConflicts",
    "unconfirmedWillingness",
    "missingEvidence",
    "clarificationQuestions",
    "scenarioStatus",
)
REVISION_FIELDS = (
    "originalHypothesisId",
    "change",
    "direction",
    "relationDimension",
    "hypothesisScope",
    "status",
    "subjectEvidenceRefs",
    "counterpartEvidenceRefs",
    "rationale",
    "missingEvidence",
    "contradictionEvidence",
)
REVIEW_FIELDS = (
    "reviewId",
    "targetHypothesisId",
    "targetScenarioId",
    "reviewDecision",
    "issueType",
    "affectedDirection",
    "affectedScope",
    "supportingEvidenceRefs",
    "contradictionEvidenceRefs",
    "missingEvidence",
    "rationale",
    "proposedRevision",
)
REPORT_NAMES = frozenset({
    "B04-E3-E4-EXPERIMENT-PROTOCOL.md",
    "B04-E3-SCENARIO-SIMULATION-REPORT.md",
    "B04-E4-COUNTEREXAMPLE-REVIEW-REPORT.md",
    "B04-E3-E4-COMPARISON.md",
    "B04-E3-E4-REVIEW-BOOK.md",
    "B04-E3-E4-COST-LATENCY.md",
    "B04-E3-E4-THINKING-CONFIG.md",
})
STRATEGIES = ("E0", "E1", "E2", "E1+E3", "E1+E3+E4")
SYSTEM_PROMPT_E3E4 = SYSTEM_PROMPT + """
本轮只做 E1 之后的有界场景推演或反例审查。变体是 E1→E3→E4，不是 E2→E3→E4。
frozenE1Hypotheses 的 provenance 是 MODEL_INFERENCE_NOT_USER_EVIDENCE。那是上一轮模型推断，不是新的用户证据，不能写成用户同意。
场景永远是假设。pairMark 必须是 HYPOTHETICAL_SCENARIOS_ONLY。场景存在、场景数量、SUPPORTED_COMPONENTS 都不等于关系 SUPPORTED，也不等于真实同意。
最多 3 个场景，可以是 0 个。证据编号只能使用输入中出现的编号。
信息不足时用 UNKNOWN、NOT_APPLICABLE、EXPLORATORY、UNRESOLVED 或 BLOCKED。不能因为缺少信息就写成 SUPPORTED。
不要重发完整的冻结 E1 假设列表。变化写在 hypothesisRevisions 或 reviews。directions 可以省略。
A 到 B 的判断不能复制成 B 到 A。只输出一个 JSON 对象，不要输出其他文字。"""


def _relative(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(R08B.resolve()))
    except ValueError:
        return str(path)


def source_model_dir() -> Path:
    return DOMESTIC_DATASET / "runs" / SOURCE_RUN / "models" / MODEL


def source_run_dir() -> Path:
    return DOMESTIC_DATASET / "runs" / SOURCE_RUN


def source_paths() -> dict[str, Path]:
    model_dir = source_model_dir()
    run_dir = source_run_dir()
    return {
        "e1-validated-assessments.json": model_dir / "e1-validated-assessments.json",
        "e2-validated-assessments.json": model_dir / "e2-validated-assessments.json",
        "frozen-config.json": model_dir / "frozen-config.json",
        "e1-raw-responses.json": model_dir / "e1-raw-responses.json",
        "e2-raw-responses.json": model_dir / "e2-raw-responses.json",
        "request-ledger.json": model_dir / "request-ledger.json",
        "model-input-manifest.json": run_dir / "model-input-manifest.json",
    }


def source_hashes() -> dict:
    rows = []
    for name, path in source_paths().items():
        if not path.is_file():
            raise RuntimeError("E1_FROZEN_MISSING")
        rows.append({"name": name, "path": _relative(path), "sha256": file_sha256(path), "bytes": path.stat().st_size})
    return {"sourceRun": SOURCE_RUN, "sourceModel": MODEL, "files": rows, "readOnly": True}


def assert_output_allowed(path: Path) -> Path:
    resolved = path.resolve()
    if "v5-engineering" in resolved.parts or "v5-engineering" in str(resolved):
        raise RuntimeError("REFUSING_V5_ENGINEERING_WRITE")
    for root in (CLAUDE_DATASET, DOMESTIC_DATASET):
        root_resolved = root.resolve()
        if resolved == root_resolved or root_resolved in resolved.parents:
            raise RuntimeError("REFUSING_E1_E2_DATASET_OVERWRITE")
    reports = (R08B / "reports").resolve()
    dataset = E3_DATASET.resolve()
    under_reports = resolved == reports or reports in resolved.parents
    under_dataset = resolved == dataset or dataset in resolved.parents
    if under_reports:
        if resolved.parent == reports and resolved.name not in REPORT_NAMES:
            raise RuntimeError("REFUSING_REPORT_OVERWRITE")
        return resolved
    if under_dataset:
        return resolved
    raise RuntimeError("REFUSING_OUTPUT_OUTSIDE_E3_E4")


def run_directory(run_id: str) -> Path:
    if not run_id.startswith(RUN_PREFIX):
        raise RuntimeError("REFUSING_FOREIGN_RUN_ID")
    if "b04-e1-e2" in run_id:
        raise RuntimeError("REFUSING_E1_E2_DATASET_OVERWRITE")
    return assert_output_allowed(E3_DATASET / "runs" / run_id)


def resolve_run_id(explicit: str | None = None, now: datetime | None = None) -> str:
    raw = explicit if explicit is not None else os.environ.get(RUN_ID_ENV, "")
    raw = str(raw).strip()
    if not raw:
        clock = now or datetime.now(timezone.utc)
        raw = RUN_PREFIX + clock.strftime("%Y%m%dT%H%M%SZ")
    elif raw.startswith("b04-e1-e2"):
        raise RuntimeError("REFUSING_E1_E2_DATASET_OVERWRITE")
    elif not raw.startswith(RUN_PREFIX):
        raw = RUN_PREFIX + raw
    run_directory(raw)
    return raw


def dump_doc(path: Path, payload: dict) -> None:
    assert_output_allowed(path)
    document = dict(payload)
    document["publishesMatch"] = False
    document["finalRecommendation"] = False
    document["effectiveRecommendation"] = False
    _dump(path, document)


def atomic_dump(path: Path, payload: dict) -> None:
    temporary = path.with_name(path.name + ".tmp")
    dump_doc(temporary, payload)
    os.replace(temporary, path)


def write_text(path: Path, text: str) -> None:
    assert_output_allowed(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    cleaned = redact(text)
    path.write_text(cleaned if isinstance(cleaned, str) else text, encoding="utf-8")


def _scrub_text(value):
    if isinstance(value, str):
        return _USER_ID.sub("[ID]", value)
    if isinstance(value, list):
        return [_scrub_text(item) for item in value]
    if isinstance(value, dict):
        return {key: _scrub_text(item) for key, item in value.items()}
    return value


def _string_list(value) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def _coerce_string_list(value):
    """Structural only: null→[], bare string→[string]. Does not invent evidence text."""
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    return value


def _normalize_list_fields(item: dict, fields: tuple[str, ...]) -> dict:
    cleaned = dict(item)
    for field in fields:
        if field in cleaned:
            cleaned[field] = _coerce_string_list(cleaned.get(field))
    return cleaned


def _optional_id(value) -> bool:
    return value is None or isinstance(value, str)


class Budget:
    """Chat budget for one probe and the E3/E4 lanes. Failures count. No retry lane."""

    def __init__(self) -> None:
        self.probe = 0
        self.e3 = 0
        self.e4 = 0
        self.stopped = None

    @property
    def total(self) -> int:
        return self.probe + self.e3 + self.e4

    def can(self, lane: str) -> bool:
        if self.stopped or self.total >= BUDGET_TOTAL:
            return False
        if lane == "probe":
            return self.probe < BUDGET_PROBE
        if lane == "E3":
            return self.e3 < BUDGET_E3
        if lane == "E4":
            return self.e4 < BUDGET_E4
        return False

    def mark(self, lane: str) -> None:
        if lane == "probe":
            self.probe += 1
        elif lane == "E3":
            self.e3 += 1
        elif lane == "E4":
            self.e4 += 1
        else:
            raise RuntimeError("UNKNOWN_BUDGET_LANE")

    def view(self) -> dict:
        return {
            "probe": self.probe,
            "E3": self.e3,
            "E4": self.e4,
            "total": self.total,
            "cap": BUDGET_TOTAL,
            "probeCap": BUDGET_PROBE,
            "e3Cap": BUDGET_E3,
            "e4Cap": BUDGET_E4,
            "stopped": self.stopped,
            "failuresCountTowardCap": True,
            "retry": False,
            "modelSwap": False,
        }


def assign_direction(pair_id: str, direction: dict) -> dict:
    name = direction.get("direction")
    accepted = []
    for index, item in enumerate(direction.get("accepted") or []):
        assigned = dict(item)
        for key in ("subjectEvidenceRefs", "counterpartEvidenceRefs", "missingEvidence", "contradictionEvidence"):
            assigned[key] = list(item.get(key) or [])
        assigned["hypothesisId"] = f"{pair_id}__{name}__{item.get('relationDimension')}__{index}"
        assigned["modelHypothesisId"] = f"{name}__{item.get('relationDimension')}__{index}"
        assigned["provenance"] = PROVENANCE
        accepted.append(assigned)
    copied = dict(direction)
    copied["accepted"] = accepted
    copied["publishesMatch"] = False
    copied["finalRecommendation"] = False
    copied["effectiveRecommendation"] = False
    return copied


def load_frozen_e1() -> dict[str, dict]:
    paths = source_paths()
    assessments = _load(paths["e1-validated-assessments.json"])
    manifest = _load(paths["model-input-manifest.json"])
    digests = {item["pairId"]: item for item in manifest.get("inputs") or []}
    frozen = {}
    for record in assessments.get("assessments") or []:
        pair_id = record.get("pairId")
        if not pair_id:
            continue
        prior = digests.get(pair_id) or {}
        frozen[pair_id] = {
            "pairId": pair_id,
            "lane": "E1_FROZEN",
            "label": "E1_FROZEN",
            "sourceRun": SOURCE_RUN,
            "sourceModel": MODEL,
            "contextDigest": prior.get("contextDigest"),
            "e1ModelInputDigest": prior.get("modelInputDigest"),
            "sendClass": record.get("sendClass"),
            "directions": [assign_direction(pair_id, direction) for direction in record.get("directions") or []],
            "provenance": PROVENANCE,
            "publishesMatch": False,
            "finalRecommendation": False,
            "effectiveRecommendation": False,
        }
    return frozen


def load_frozen_e2() -> list[dict]:
    document = _load(source_paths()["e2-validated-assessments.json"])
    rows = []
    for record in document.get("assessments") or []:
        copied = dict(record)
        copied["lane"] = "E2_FROZEN_HISTORICAL"
        copied["historicalContrast"] = True
        copied["executedThisRound"] = False
        copied["publishesMatch"] = False
        copied["finalRecommendation"] = False
        copied["effectiveRecommendation"] = False
        rows.append(copied)
    return rows


def project_hypothesis(item: dict) -> dict:
    model_id = item.get("modelHypothesisId")
    if not isinstance(model_id, str) or not model_id or _USER_ID.search(model_id):
        raise RuntimeError("MODEL_INPUT_LEAK")
    return {
        "hypothesisId": model_id,
        "relationDimension": item.get("relationDimension"),
        "direction": item.get("direction"),
        "hypothesisScope": _scrub_text(item.get("hypothesisScope") or ""),
        "status": item.get("status"),
        "subjectEvidenceRefs": list(item.get("subjectEvidenceRefs") or []),
        "counterpartEvidenceRefs": list(item.get("counterpartEvidenceRefs") or []),
        "rationale": _scrub_text(item.get("rationale") or ""),
        "missingEvidence": _scrub_text(list(item.get("missingEvidence") or [])),
        "contradictionEvidence": _scrub_text(list(item.get("contradictionEvidence") or [])),
        "provenance": PROVENANCE,
    }


def project_frozen_hypotheses(directions: list[dict]) -> list[dict]:
    projected = []
    for direction in directions or []:
        for item in direction.get("accepted") or []:
            projected.append(project_hypothesis(item))
    return projected


def hypothesis_index(directions: list[dict]) -> dict[str, dict]:
    found = {}
    for direction in directions or []:
        for item in direction.get("accepted") or []:
            if item.get("hypothesisId"):
                found[item["hypothesisId"]] = item
            if item.get("modelHypothesisId"):
                found[item["modelHypothesisId"]] = item
    return found


def compose_model_input(context: dict, task: str, additions: dict) -> tuple[dict, dict]:
    payload, evidence_map = build_model_input(context, task=task, direction=None)
    payload["schemaVersion"] = SCHEMA_VERSION
    payload["promptVersion"] = PROMPT_VERSION
    for key, value in additions.items():
        payload[key] = value
    if FORBIDDEN_KEYS & set(payload) or _contains_forbidden(payload):
        raise RuntimeError("MODEL_INPUT_LEAK")
    return payload, evidence_map


def build_e3_model_input(context: dict, directions: list[dict]) -> tuple[dict, dict]:
    return compose_model_input(context, TASK_E3, {
        "variant": VARIANT_E3,
        "chain": VARIANT_CHAIN,
        "frozenE1Hypotheses": project_frozen_hypotheses(directions),
        "frozenE1Provenance": PROVENANCE,
        "hypotheticalOnly": True,
        "maxScenarios": MAX_SCENARIOS,
        "pairMark": PAIR_MARK,
    })


def _project_fields(item: dict, fields: tuple[str, ...]) -> dict:
    projected = {}
    for key in fields:
        value = item.get(key)
        if isinstance(value, str):
            value = _scrub_text(value)
        elif isinstance(value, list):
            value = _scrub_text(value)
        projected[key] = value
    return projected


def project_revisions(revisions: list[dict], lookup: dict[str, dict]) -> list[dict]:
    projected = []
    for revision in revisions or []:
        original = revision.get("originalHypothesisId")
        item = lookup.get(original) if isinstance(original, str) else None
        model_id = item.get("modelHypothesisId") if item else original
        if not isinstance(model_id, str) or _USER_ID.search(model_id):
            continue
        row = _project_fields(revision, REVISION_FIELDS)
        row["originalHypothesisId"] = model_id
        projected.append(row)
    return projected


def project_scenarios(scenarios: list[dict]) -> list[dict]:
    return [_project_fields(scenario, SCENARIO_FIELDS) for scenario in scenarios or []]


def build_e4_model_input(context: dict, directions: list[dict], e3_assessment: dict) -> tuple[dict, dict]:
    accepted = (e3_assessment.get("scenarios") or {}).get("accepted") or []
    revisions = e3_assessment.get("revisions") or []
    return compose_model_input(context, TASK_E4, {
        "variant": VARIANT_E4,
        "chain": VARIANT_CHAIN,
        "frozenE1Hypotheses": project_frozen_hypotheses(directions),
        "frozenE1Provenance": PROVENANCE,
        "e3Scenarios": project_scenarios(accepted),
        "e3HypothesisRevisions": project_revisions(revisions, hypothesis_index(directions)),
        "hypotheticalOnly": True,
        "maxScenarios": MAX_SCENARIOS,
        "pairMark": PAIR_MARK,
    })


def pair_run_plan(item: dict, frozen: dict | None) -> dict:
    reasons = []
    decision = item.get("decision") or {}
    if not decision.get("sendable"):
        reasons.append("NOT_SENDABLE")
    if item.get("contextDigestMatch") is False:
        reasons.append("CONTEXT_DIGEST_MISMATCH")
    frozen = frozen or {}
    frozen_digest = frozen.get("contextDigest")
    current = item.get("recomputedContextDigest")
    if not frozen_digest:
        reasons.append("E1_FROZEN_DIGEST_MISSING")
    elif current and frozen_digest != current:
        reasons.append("FROZEN_E1_DIGEST_MISMATCH")
    send_e3 = not reasons
    return {
        "e3": "SEND" if send_e3 else "NOT_RUN",
        "e4": "AFTER_E3" if send_e3 else "NOT_RUN",
        "reasons": reasons,
    }


def e3_reusable(result: dict | None) -> bool:
    if not result:
        return False
    return (
        result.get("transport") in {"OK", "REUSED_PRIOR_RUN"}
        and result.get("schemaStatus") == "PARSED"
        and isinstance(result.get("parsed"), dict)
    )


def load_prior_e3(prior_run_id: str | None) -> dict[str, dict]:
    """Load PARSED E3 raw responses from a previous incomplete run for digest-matched reuse.

    Ledger compaction drops `parsed`, so this rehydrates from `rawText` when needed.
    """
    if not prior_run_id:
        return {}
    path = run_directory(prior_run_id) / "e3-raw-responses.json"
    if not path.exists():
        return {}
    document = _load(path)
    rows = document.get("responses") if isinstance(document, dict) else document
    loaded = {}
    for item in rows or []:
        if not isinstance(item, dict):
            continue
        if item.get("schemaStatus") != "PARSED":
            continue
        restored = dict(item)
        parsed = restored.get("parsed")
        if not isinstance(parsed, dict):
            parsed, status = parse_e3(restored.get("rawText") or "")
            if status is not None or not isinstance(parsed, dict):
                continue
            restored["parsed"] = parsed
        pair_id = restored.get("pairId")
        if isinstance(pair_id, str) and pair_id:
            loaded[pair_id] = restored
    return loaded


def prior_e3_can_reuse(prior: dict | None, model_input: dict) -> bool:
    if not e3_reusable(prior):
        return False
    expected = _digest(model_input)
    recorded = prior.get("modelInputDigest")
    if recorded and recorded != expected:
        return False
    if prior.get("promptVersion") and prior.get("promptVersion") != PROMPT_VERSION:
        return False
    return True


def strategy_prediction(found: dict, scenarios: list | None = None) -> str:
    """Four-state score comes from revision- or review-derived hypotheses. Scenarios do not create SUPPORTED."""
    del scenarios
    return _prediction(found)


def _extract_json(text: str):
    if not isinstance(text, str) or not text.strip():
        return None
    body = text.strip()
    if body.startswith("```"):
        body = body.strip("`")
        newline = body.find("\n")
        body = body[newline + 1:] if newline >= 0 else body
    start = body.find("{")
    end = body.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        return json.loads(body[start:end + 1])
    except json.JSONDecodeError:
        return None


def _directions_ok(directions) -> bool:
    if not isinstance(directions, list):
        return False
    found = []
    for direction in directions:
        if not isinstance(direction, dict):
            return False
        name = direction.get("direction")
        if name not in {"A_TO_B", "B_TO_A"} or name in found:
            return False
        if direction.get("overallRelationship") not in STATUSES:
            return False
        hypotheses = direction.get("hypotheses")
        if not isinstance(hypotheses, list):
            return False
        for item in hypotheses:
            if not _hypothesis_shape(item) or item.get("direction") != name:
                return False
        found.append(name)
    return set(found) == {"A_TO_B", "B_TO_A"}


_SCENARIO_LIST_FIELDS = (
    "subjectEvidenceRefs",
    "counterpartEvidenceRefs",
    "supportedComponents",
    "hypotheticalComponents",
    "requiredConditions",
    "potentialConflicts",
    "unconfirmedWillingness",
    "missingEvidence",
    "clarificationQuestions",
)
_REVISION_LIST_FIELDS = (
    "subjectEvidenceRefs",
    "counterpartEvidenceRefs",
    "missingEvidence",
    "contradictionEvidence",
)
_REVIEW_LIST_FIELDS = (
    "supportingEvidenceRefs",
    "contradictionEvidenceRefs",
    "missingEvidence",
)


def scenario_shape(item: dict) -> bool:
    if not isinstance(item, dict):
        return False
    item = _normalize_list_fields(item, _SCENARIO_LIST_FIELDS)
    if not set(SCENARIO_FIELDS) <= set(item):
        return False
    if item.get("scenarioType") not in SCENARIO_TYPES or item.get("scenarioStatus") not in SCENARIO_STATUSES:
        return False
    if not isinstance(item.get("scenarioId"), str) or not item["scenarioId"].strip():
        return False
    if not isinstance(item.get("relationshipPurpose"), str) or not isinstance(item.get("scenarioDescription"), str):
        return False
    for key in _SCENARIO_LIST_FIELDS:
        if not _string_list(item.get(key)):
            return False
    return True


def revision_shape(item: dict) -> bool:
    if not isinstance(item, dict):
        return False
    item = _normalize_list_fields(item, _REVISION_LIST_FIELDS)
    if not set(REVISION_FIELDS) <= set(item):
        return False
    if item.get("change") not in REVISION_CHANGES:
        return False
    if item.get("direction") not in {"A_TO_B", "B_TO_A"}:
        return False
    if item.get("relationDimension") not in DIMENSIONS or item.get("status") not in STATUSES:
        return False
    if not isinstance(item.get("originalHypothesisId"), str) or not item["originalHypothesisId"].strip():
        return False
    if not isinstance(item.get("hypothesisScope"), str) or not item["hypothesisScope"].strip():
        return False
    if not isinstance(item.get("rationale"), str):
        return False
    for key in _REVISION_LIST_FIELDS:
        if not _string_list(item.get(key)):
            return False
    return True


def review_shape(item: dict) -> bool:
    if not isinstance(item, dict):
        return False
    item = _normalize_list_fields(item, _REVIEW_LIST_FIELDS)
    if not set(REVIEW_FIELDS) <= set(item):
        return False
    if item.get("reviewDecision") not in REVIEW_DECISIONS:
        return False
    if not isinstance(item.get("reviewId"), str) or not item["reviewId"].strip():
        return False
    if not _optional_id(item.get("targetHypothesisId")) or not _optional_id(item.get("targetScenarioId")):
        return False
    affected = item.get("affectedDirection")
    if affected is not None and affected not in AFFECTED_DIRECTIONS:
        return False
    for key in ("issueType", "affectedScope", "rationale", "proposedRevision"):
        if not isinstance(item.get(key), str):
            return False
    for key in _REVIEW_LIST_FIELDS:
        if not _string_list(item.get(key)):
            return False
    return True


def _unique(items: list[dict], key: str) -> bool:
    seen = []
    for item in items:
        value = item.get(key)
        if value in seen:
            return False
        seen.append(value)
    return True


def _soft_drop_optional_directions(parsed: dict) -> None:
    """Directions are optional audit payload. Malformed directions are dropped, not fatal.

    Scoring uses revision/review derivation against frozen E1. A bad optional
    directions block must not discard otherwise valid scenarios or reviews.
    """
    directions = parsed.get("directions")
    if directions is None or directions == []:
        return
    if _directions_ok(directions):
        return
    parsed["directionsDropped"] = True
    parsed["directionsDropReason"] = "SCHEMA_FAILED:DIRECTIONS"
    parsed.pop("directions", None)


def parse_e3(text: str) -> tuple[dict | None, str | None]:
    parsed = _extract_json(text)
    if not isinstance(parsed, dict):
        return None, "SCHEMA_FAILED:JSON"
    if parsed.get("pairMark") != PAIR_MARK:
        return None, "SCHEMA_FAILED:PAIR_MARK"
    scenarios = parsed.get("scenarios")
    revisions = parsed.get("hypothesisRevisions")
    if not isinstance(scenarios, list) or len(scenarios) > MAX_SCENARIOS:
        return None, "SCHEMA_FAILED:SCENARIO_SHAPE"
    if not isinstance(revisions, list):
        return None, "SCHEMA_FAILED:REVISIONS"
    parsed["scenarios"] = [_normalize_list_fields(item, _SCENARIO_LIST_FIELDS) if isinstance(item, dict) else item for item in scenarios]
    parsed["hypothesisRevisions"] = [_normalize_list_fields(item, _REVISION_LIST_FIELDS) if isinstance(item, dict) else item for item in revisions]
    if not all(scenario_shape(item) for item in parsed["scenarios"]) or not _unique(parsed["scenarios"], "scenarioId"):
        return None, "SCHEMA_FAILED:SCENARIO_SHAPE"
    if not all(revision_shape(item) for item in parsed["hypothesisRevisions"]):
        return None, "SCHEMA_FAILED:REVISIONS"
    _soft_drop_optional_directions(parsed)
    return parsed, None


def parse_e4(text: str) -> tuple[dict | None, str | None]:
    parsed = _extract_json(text)
    if not isinstance(parsed, dict):
        return None, "SCHEMA_FAILED:JSON"
    reviews = parsed.get("reviews")
    scenarios = parsed.get("reviewedScenarios")
    if not isinstance(reviews, list) or not isinstance(scenarios, list) or len(scenarios) > MAX_SCENARIOS:
        if not isinstance(reviews, list):
            return None, "SCHEMA_FAILED:REVIEWS"
        return None, "SCHEMA_FAILED:SCENARIO_SHAPE"
    parsed["reviews"] = [_normalize_list_fields(item, _REVIEW_LIST_FIELDS) if isinstance(item, dict) else item for item in reviews]
    parsed["reviewedScenarios"] = [_normalize_list_fields(item, _SCENARIO_LIST_FIELDS) if isinstance(item, dict) else item for item in scenarios]
    if not all(review_shape(item) for item in parsed["reviews"]) or not _unique(parsed["reviews"], "reviewId"):
        return None, "SCHEMA_FAILED:REVIEWS"
    if not all(scenario_shape(item) for item in parsed["reviewedScenarios"]) or not _unique(parsed["reviewedScenarios"], "scenarioId"):
        return None, "SCHEMA_FAILED:SCENARIO_SHAPE"
    _soft_drop_optional_directions(parsed)
    return parsed, None


def _hard_boundary(record: dict) -> bool:
    claim = record.get("claim") or {}
    return claim.get("stance") == "DECLINED" or claim.get("polarity") == "MUST_NOT"


def validate_scenario(scenario: dict, evidence_map: dict) -> dict:
    problems = []
    checks = []
    refs = list(scenario.get("subjectEvidenceRefs") or []) + list(scenario.get("counterpartEvidenceRefs") or [])
    boundary_refs = []
    for ref in refs:
        record = evidence_map.get(ref) if isinstance(evidence_map, dict) else None
        if record is None:
            problems.append("REFERENCE_MISSING")
            checks.append({"ref": ref, "result": "REFERENCE_MISSING"})
            continue
        checks.append({"ref": ref, "result": "REFERENCE_EXISTS", "owner": record.get("ownerLabel")})
        if _hard_boundary(record):
            boundary_refs.append(ref)
            checks.append({"ref": ref, "result": "HARD_BOUNDARY_PRESENT"})
    if boundary_refs and scenario.get("scenarioStatus") == "SUPPORTED_COMPONENTS":
        problems.append("HARD_BOUNDARY_VIOLATION")
    elif boundary_refs and scenario.get("scenarioStatus") != "BLOCKED" and scenario.get("scenarioType") != "CONFLICT_RISK":
        if not scenario.get("potentialConflicts"):
            problems.append("HARD_BOUNDARY_UNACKNOWLEDGED")
    if scenario.get("scenarioStatus") == "SUPPORTED_COMPONENTS" and not refs:
        problems.append("SUPPORTED_WITHOUT_EVIDENCE")
    stored = {key: scenario.get(key) for key in SCENARIO_FIELDS}
    stored["hypothetical"] = True
    stored["realConsent"] = False
    stored["pairMark"] = PAIR_MARK
    stored["countsAsRelationshipSupported"] = False
    blocked = "HARD_BOUNDARY_VIOLATION" in problems or "HARD_BOUNDARY_UNACKNOWLEDGED" in problems
    if blocked:
        stored["scenarioStatus"] = "BLOCKED"
        stored["blockedCheck"] = True
    return {
        "accepted": not problems,
        "blocked": blocked,
        "scenario": stored,
        "problems": sorted(set(problems)),
        "checks": checks,
        "publishesMatch": False,
        "finalRecommendation": False,
        "effectiveRecommendation": False,
    }


def split_scenarios(scenarios: list[dict], evidence_map: dict) -> dict:
    accepted = []
    rejected = []
    for scenario in scenarios or []:
        result = validate_scenario(scenario, evidence_map)
        if result["accepted"]:
            accepted.append(result["scenario"])
        else:
            rejected.append(result)
    return {"accepted": accepted, "rejected": rejected}


def _copy_hypothesis(item: dict) -> dict:
    copied = dict(item)
    for key in ("subjectEvidenceRefs", "counterpartEvidenceRefs", "missingEvidence", "contradictionEvidence"):
        copied[key] = list(item.get(key) or [])
    return copied


def _lookup_hypothesis(hypotheses: list[dict], token: str) -> dict | None:
    for item in hypotheses:
        if token and token in {item.get("hypothesisId"), item.get("modelHypothesisId")}:
            return item
    return None


def apply_e3_revisions(hypotheses: list[dict], revisions: list[dict]) -> list[dict]:
    rows = [_copy_hypothesis(item) for item in hypotheses or []]
    for revision in revisions or []:
        change = revision.get("change")
        target = _lookup_hypothesis(rows, revision.get("originalHypothesisId"))
        if change == "KEEP":
            continue
        if change == "REMOVE":
            if target is not None:
                rows = [item for item in rows if item is not target]
            continue
        if change == "ADD":
            status = revision.get("status")
            if status not in STATUSES or revision.get("direction") not in {"A_TO_B", "B_TO_A"}:
                continue
            if revision.get("relationDimension") not in DIMENSIONS:
                continue
            new_id = revision.get("originalHypothesisId") or f"ADD__{revision.get('direction')}__{revision.get('relationDimension')}__{len(rows)}"
            rows.append({
                "hypothesisId": new_id,
                "modelHypothesisId": new_id,
                "direction": revision.get("direction"),
                "relationDimension": revision.get("relationDimension"),
                "hypothesisScope": revision.get("hypothesisScope") or "",
                "status": status,
                "subjectEvidenceRefs": list(revision.get("subjectEvidenceRefs") or []),
                "counterpartEvidenceRefs": list(revision.get("counterpartEvidenceRefs") or []),
                "rationale": revision.get("rationale") or "",
                "missingEvidence": list(revision.get("missingEvidence") or []),
                "contradictionEvidence": list(revision.get("contradictionEvidence") or []),
                "provenance": PROVENANCE,
            })
            continue
        if target is None:
            continue
        if change == "NARROW":
            if isinstance(revision.get("hypothesisScope"), str) and revision["hypothesisScope"].strip():
                target["hypothesisScope"] = revision["hypothesisScope"]
            if revision.get("status") in STATUSES:
                target["status"] = revision["status"]
        elif change == "DOWNGRADE":
            target["status"] = revision.get("status") if revision.get("status") in {"CONFLICT", "UNKNOWN", "NOT_APPLICABLE"} else "UNKNOWN"
    return rows


def apply_e4_reviews(hypotheses: list[dict], reviews: list[dict]) -> list[dict]:
    rows = [_copy_hypothesis(item) for item in hypotheses or []]
    for review in reviews or []:
        decision = review.get("reviewDecision")
        target = _lookup_hypothesis(rows, review.get("targetHypothesisId"))
        if decision == "KEEP" or target is None and decision != "ADD_CONDITION":
            if decision != "ADD_CONDITION":
                continue
        if decision == "REMOVE_UNSUPPORTED":
            if target is not None:
                rows = [item for item in rows if item is not target]
            continue
        if target is None:
            continue
        if decision == "ADD_CONDITION":
            note = review.get("proposedRevision") or "ADD_CONDITION"
            target["missingEvidence"] = list(target.get("missingEvidence") or []) + [note]
        elif decision == "NARROW":
            scope = review.get("affectedScope") or review.get("proposedRevision")
            if isinstance(scope, str) and scope.strip():
                target["hypothesisScope"] = scope
        elif decision == "DOWNGRADE_TO_UNKNOWN":
            target["status"] = "UNKNOWN"
        elif decision == "MARK_CONFLICT":
            target["status"] = "CONFLICT"
        elif decision == "MARK_NOT_APPLICABLE":
            target["status"] = "NOT_APPLICABLE"
        elif decision == "NEEDS_CLARIFICATION":
            target["status"] = "UNKNOWN"
            target["missingEvidence"] = list(target.get("missingEvidence") or []) + ["NEEDS_CLARIFICATION"]
    return rows


def derived_comparison(hypotheses: list[dict]) -> str | None:
    usable = [
        item for item in hypotheses or []
        if item.get("relationDimension") in DIMENSIONS and item.get("status") in STATUSES
    ]
    if not usable:
        return None
    return relationship_comparison(usable)


def _direction_stub(name: str, outcome: str) -> dict:
    return {
        "direction": name,
        "outcome": outcome,
        "accepted": [],
        "rejected": [],
        "comparisonStatus": None,
        "publishesMatch": False,
        "finalRecommendation": False,
        "effectiveRecommendation": False,
    }


def _validate_directions(parsed: dict, evidence_map: dict, purpose: str, authorized: set[str]) -> list[dict]:
    by_name = {direction.get("direction"): direction for direction in parsed.get("directions") or []}
    validated = []
    for name in ("A_TO_B", "B_TO_A"):
        source = dict(by_name.get(name) or {"hypotheses": []})
        source["purpose"] = purpose
        result = validate_direction(source, evidence_map, name, authorized)
        result["outcome"] = "VALIDATED" if result.get("accepted") else "VALIDATION_EMPTY_OR_REJECTED"
        result["effectiveRecommendation"] = False
        validated.append(result)
    return validated


def _dimension_status(hypotheses: list[dict]) -> dict:
    present = {}
    for name in DIMENSIONS:
        items = [
            item for item in hypotheses or []
            if item.get("relationDimension") == name and item.get("status") in STATUSES
        ]
        if items:
            present[name] = comparison_status(items)
    return present


def _scoring_directions(audit: dict, basis: str) -> list[dict]:
    directions = []
    for name in ("A_TO_B", "B_TO_A"):
        entry = audit.get(name) or {}
        hypotheses = list(entry.get("hypotheses") or [])
        comparison = entry.get("comparisonStatus")
        if comparison is None:
            comparison = derived_comparison(hypotheses)
        directions.append({
            "direction": name,
            "accepted": hypotheses,
            "rejected": [],
            "audits": [],
            "dimensionStatus": _dimension_status(hypotheses),
            "comparisonStatus": comparison,
            "comparisonBasis": basis,
            "outcome": "VALIDATED" if hypotheses else "VALIDATION_EMPTY_OR_REJECTED",
            "modelOverallRelationship": None,
            "publishesMatch": False,
            "finalRecommendation": False,
            "effectiveRecommendation": False,
        })
    return directions


def _model_directions(parsed: dict, evidence_map: dict, purpose: str, authorized: set[str]) -> list[dict] | None:
    raw = parsed.get("directions")
    if not raw:
        return None
    return _validate_directions(parsed, evidence_map, purpose, authorized)


SCORING_NOTE_E3 = (
    "E1+E3 scores apply hypothesisRevisions onto frozen E1 accepted hypotheses. "
    "Model-emitted directions are stored as modelDirections for audit and are not the scoring input."
)
SCORING_NOTE_E4 = (
    "E1+E3+E4 scores apply reviews onto E3 revision-derived accepted hypotheses, "
    "or onto frozen E1 accepted hypotheses when E3 produced no derivation. "
    "Model-emitted directions are stored as modelDirections for audit and are not the scoring input."
)


def _revision_audit(frozen_directions: list[dict], revisions: list[dict], apply, *, review: bool = False) -> dict:
    by_name = {}
    for direction in frozen_directions or []:
        name = direction.get("direction")
        if name in {"A_TO_B", "B_TO_A"} and name not in by_name:
            by_name[name] = direction
    audit = {}
    for name in ("A_TO_B", "B_TO_A"):
        direction = by_name.get(name) or {}
        if review:
            selected = [item for item in revisions or [] if item.get("affectedDirection") in {name, "BOTH", None}]
        else:
            selected = [item for item in revisions or [] if item.get("direction") == name]
        revised = apply(direction.get("accepted") or [], selected)
        audit[name] = {"hypotheses": revised, "comparisonStatus": derived_comparison(revised)}
    return audit


def _review_starting_directions(e3_assessment: dict, frozen: dict) -> list[dict]:
    derived = (e3_assessment or {}).get("revisionDerived") or {}
    if any(isinstance(derived.get(name), dict) for name in ("A_TO_B", "B_TO_A")):
        return [
            {"direction": name, "accepted": list((derived.get(name) or {}).get("hypotheses") or [])}
            for name in ("A_TO_B", "B_TO_A")
        ]
    if (e3_assessment or {}).get("schemaStatus") == "PARSED":
        rows = []
        for item in (e3_assessment or {}).get("directions") or []:
            if item.get("direction") in {"A_TO_B", "B_TO_A"}:
                rows.append({"direction": item.get("direction"), "accepted": list(item.get("accepted") or [])})
        if rows:
            return rows
    return list((frozen or {}).get("directions") or [])


def validate_e3(item: dict, result: dict, frozen: dict) -> dict:
    pair_id = item["pair"]["pairId"]
    outcome = result.get("schemaStatus") or result.get("transport") or "NOT_RUN"
    base = {
        "pairId": pair_id,
        "lane": "E3",
        "variant": VARIANT_E3,
        "schemaStatus": outcome if result.get("transport") == "OK" else outcome,
        "sendClass": (item.get("decision") or {}).get("sendClass"),
        "revisions": [],
        "revisionDerived": {},
        "scenarios": {"accepted": [], "rejected": []},
        "publishesMatch": False,
        "finalRecommendation": False,
        "effectiveRecommendation": False,
    }
    if result.get("schemaDetail"):
        base["schemaDetail"] = result.get("schemaDetail")
    if result.get("schemaStatus") != "PARSED":
        base["schemaStatus"] = outcome
        base["directions"] = [_direction_stub(name, outcome) for name in ("A_TO_B", "B_TO_A")]
        return base
    parsed = result.get("parsed") or {}
    authorized = set((item.get("context") or {}).get("authorizedEvidenceRefs") or [])
    purpose = (item.get("context") or {}).get("purpose")
    revisions = list(parsed.get("hypothesisRevisions") or [])
    revision_derived = _revision_audit(frozen.get("directions") or [], revisions, apply_e3_revisions)
    base.update({
        "schemaStatus": "PARSED",
        "directions": _scoring_directions(revision_derived, "REVISION_DERIVED"),
        "modelDirections": _model_directions(parsed, item.get("evidenceMap") or {}, purpose, authorized),
        "scoringBasis": "REVISION_DERIVED",
        "scoringNote": SCORING_NOTE_E3,
        "scenarios": split_scenarios(parsed.get("scenarios") or [], item.get("evidenceMap") or {}),
        "revisions": revisions,
        "revisionDerived": revision_derived,
        "pairMark": PAIR_MARK,
    })
    return base


def validate_e4(item: dict, result: dict, frozen: dict, e3_assessment: dict) -> dict:
    pair_id = item["pair"]["pairId"]
    outcome = result.get("schemaStatus") or result.get("transport") or "NOT_RUN"
    base = {
        "pairId": pair_id,
        "lane": "E4",
        "variant": VARIANT_E4,
        "schemaStatus": outcome,
        "sendClass": (item.get("decision") or {}).get("sendClass"),
        "reviews": [],
        "reviewDerived": {},
        "scenarios": {"accepted": [], "rejected": []},
        "publishesMatch": False,
        "finalRecommendation": False,
        "effectiveRecommendation": False,
    }
    if result.get("schemaDetail"):
        base["schemaDetail"] = result.get("schemaDetail")
    if result.get("transport") == "NOT_SENT" or result.get("schemaStatus") == "NOT_RUN":
        base["schemaStatus"] = "NOT_RUN"
        base["reason"] = result.get("reason")
        base["directions"] = [_direction_stub(name, "NOT_RUN") for name in ("A_TO_B", "B_TO_A")]
        return base
    if result.get("schemaStatus") != "PARSED":
        base["directions"] = [_direction_stub(name, outcome) for name in ("A_TO_B", "B_TO_A")]
        return base
    parsed = result.get("parsed") or {}
    authorized = set((item.get("context") or {}).get("authorizedEvidenceRefs") or [])
    purpose = (item.get("context") or {}).get("purpose")
    reviews = list(parsed.get("reviews") or [])
    starting = _review_starting_directions(e3_assessment, frozen)
    review_derived = _revision_audit(starting, reviews, apply_e4_reviews, review=True)
    base.update({
        "schemaStatus": "PARSED",
        "directions": _scoring_directions(review_derived, "REVIEW_DERIVED"),
        "modelDirections": _model_directions(parsed, item.get("evidenceMap") or {}, purpose, authorized),
        "scoringBasis": "REVIEW_DERIVED",
        "scoringNote": SCORING_NOTE_E4,
        "scenarios": split_scenarios(parsed.get("reviewedScenarios") or [], item.get("evidenceMap") or {}),
        "reviews": reviews,
        "reviewDerived": review_derived,
    })
    return base


def not_sent(lane: str, reason: str) -> dict:
    result = _not_sent(lane, MODEL, reason)
    result["effectiveRecommendation"] = False
    result["variant"] = {"E3": VARIANT_E3, "E4": VARIANT_E4}.get(lane)
    result["parsed"] = None
    return result


def e3_user_prompt(payload: dict) -> str:
    example = {
        "pairMark": PAIR_MARK,
        "scenarios": [],
        "hypothesisRevisions": [],
    }
    return (
        "任务 E3_SCENARIO_E1_BASED。变体 E3-E1-BASED。链路是冻结 E1 之后的一次场景推演。\n"
        "不要使用 E2，不要输出参考答案，不要把场景写成真实同意或匹配发布。\n"
        "frozenE1Hypotheses 是 MODEL_INFERENCE_NOT_USER_EVIDENCE。不要在 directions 里重发完整的冻结 E1 假设列表。\n"
        "评分只使用 hypothesisRevisions。没有修订时 hypothesisRevisions 用空数组。程序会把修订应用到冻结 E1 假设上。\n"
        "directions 可以省略。如果输出 directions，只放发生变化的假设，每侧最多 4 条，不要复述未改动的 E1 假设。\n"
        "输出一个 JSON 对象。必填字段是 pairMark、scenarios、hypothesisRevisions。directions 可选。\n"
        "pairMark 固定为 HYPOTHETICAL_SCENARIOS_ONLY。scenarios 长度 0 到 3，可以是空数组。\n"
        "scenarioType 只能是 SHARED_ACTIVITY、COMPLEMENTARY_ACTIVITY、SHARED_INTEREST_EXPLORATION、"
        "CONVERSATION_OPPORTUNITY、PREFERENCE_ALIGNED_EXPERIENCE、CONFLICT_RISK、CLARIFICATION_ONLY。\n"
        "scenarioStatus 只能是 SUPPORTED_COMPONENTS、EXPLORATORY、BLOCKED、UNRESOLVED。\n"
        "每个 scenario 都要包含 scenarioId、scenarioType、relationshipPurpose、scenarioDescription、"
        "subjectEvidenceRefs、counterpartEvidenceRefs、supportedComponents、hypotheticalComponents、"
        "requiredConditions、potentialConflicts、unconfirmedWillingness、missingEvidence、"
        "clarificationQuestions、scenarioStatus。没有内容时用空数组。\n"
        "hypothesisRevisions[].change 只能是 KEEP、ADD、NARROW、DOWNGRADE、REMOVE。\n"
        "每条 revision 包含 originalHypothesisId、change、direction、relationDimension、hypothesisScope、status、"
        "subjectEvidenceRefs、counterpartEvidenceRefs、rationale、missingEvidence、contradictionEvidence。\n"
        "status 只能是 SUPPORTED、CONFLICT、UNKNOWN、NOT_APPLICABLE。\n"
        "关系是否成立只由修订后的假设决定。场景不是 SUPPORTED。SUPPORTED_COMPONENTS 也不是关系 SUPPORTED。\n"
        "最小合法例子（0 个场景、空修订都可以）：\n"
        + json.dumps(example, ensure_ascii=False)
        + "\n知识：\n"
        + json.dumps(payload, ensure_ascii=False, indent=2)
    )


def e4_user_prompt(payload: dict) -> str:
    return (
        "任务 E4_COUNTEREXAMPLE_E1_BASED。变体 E4-E1-BASED。审查冻结 E1 和已经通过结构检查的 E3 场景。\n"
        "输入没有 E3 评分、没有参考答案、没有 E2、没有其他模型。\n"
        "不要输出 directions 字段。评分只使用 reviews。程序会把审查应用到 E3 修订后的假设上。\n"
        "输出一个 JSON 对象。必填字段只有 reviews、reviewedScenarios。不要输出其他顶层字段。\n"
        "reviews 最多 5 条，可以是空数组。每条 rationale 和 proposedRevision 各不超过 80 个汉字。\n"
        "reviewedScenarios 最多 3 个；无修订时原样精简回传关键字段，不要扩写。\n"
        "reviewDecision 只能是 KEEP、ADD_CONDITION、NARROW、DOWNGRADE_TO_UNKNOWN、MARK_CONFLICT、"
        "MARK_NOT_APPLICABLE、REMOVE_UNSUPPORTED、NEEDS_CLARIFICATION。\n"
        "每条 review 包含 reviewId、targetHypothesisId、targetScenarioId、reviewDecision、issueType、"
        "affectedDirection、affectedScope、supportingEvidenceRefs、contradictionEvidenceRefs、"
        "missingEvidence、rationale、proposedRevision。target 可以是 null。affectedDirection 可以是 "
        "A_TO_B、B_TO_A、BOTH 或 null。\n"
        "reviewedScenarios 使用和 E3 相同的场景字段，最多 3 个，仍然是 HYPOTHETICAL_SCENARIOS_ONLY。\n"
        "反例审查不能把场景存在写成关系 SUPPORTED，也不能写成真实同意。\n"
        "知识：\n"
        + json.dumps(payload, ensure_ascii=False, indent=2)
    )


def build_lane_payload(model_id: str, messages: list[dict], max_tokens: int, temperature) -> dict:
    if model_id != MODEL:
        raise RuntimeError("MODEL_SWAP_REFUSED")
    payload = {"model": model_id, "max_tokens": max_tokens, "messages": messages}
    if temperature is not None:
        payload["temperature"] = temperature
    if not thinking_cannot_disable(model_id):
        payload["thinking"] = dict(THINKING_DISABLED)
    return payload


def call_lane(token: str, budget: Budget, lane: str, model_input: dict, user_text: str, transport, temperature, max_tokens: int) -> dict:
    request_label = model_thinking_request(MODEL)
    if not budget.can(lane):
        return not_sent(lane, budget.stopped or "BUDGET")
    budget.mark(lane)
    if model_input.get("task") == "PROBE":
        payload = build_chat_payload(MODEL, model_input, max_tokens, temperature)
    else:
        payload = build_lane_payload(
            MODEL,
            [
                {"role": "system", "content": SYSTEM_PROMPT_E3E4},
                {"role": "user", "content": user_text},
            ],
            max_tokens,
            temperature,
        )
    if payload.get("model") != MODEL:
        raise RuntimeError("MODEL_SWAP_REFUSED")
    try:
        response = transport(token, payload)
    except Exception as error:
        response = {"httpStatus": None, "elapsedMs": None, "body": redact(str(error)), "transport": "TRANSPORT_FAILED"}
    if not isinstance(response, dict):
        response = {"httpStatus": None, "elapsedMs": None, "body": "", "transport": "TRANSPORT_FAILED"}
    body = response.get("body") if isinstance(response.get("body"), dict) else {}
    content, reasoning = split_message(body)
    usage = _usage(body) if isinstance(body, dict) else {}
    observed = thinking_observed(usage, reasoning, request_label)
    status_of_content = content_status(content, usage)
    schema_detail = None
    if response.get("transport") != "OK":
        parsed = None
        schema_status = response.get("transport") or "TRANSPORT_FAILED"
    elif lane == "probe":
        parsed = None
        schema_status = "PROBE"
    elif not content.strip():
        parsed = None
        schema_status = status_of_content
    else:
        parser = parse_e3 if lane == "E3" else parse_e4
        parsed, schema_error = parser(content)
        if parsed is not None:
            schema_status = "PARSED"
        else:
            schema_detail = schema_error or "SCHEMA_FAILED"
            schema_status = "SCHEMA_FAILED"
    stop = _fatal(response.get("httpStatus"), response.get("body"), response.get("transport"))
    if stop and response.get("transport") != "OK" and stop in MODEL_STOPS:
        budget.stopped = stop
    return {
        "lane": lane,
        "httpStatus": response.get("httpStatus"),
        "elapsedMs": response.get("elapsedMs"),
        "transport": response.get("transport"),
        "modelRequested": MODEL,
        "modelReturned": body.get("model") if isinstance(body, dict) else None,
        "finishReason": finish_reason(body),
        "structure": response_structure(body),
        "jsonAbility": json_ability(content),
        "usage": usage,
        "providerReportedCost": _provider_cost(body) if isinstance(body, dict) else None,
        "rawText": content,
        "reasoningContent": reasoning,
        "contentStatus": status_of_content,
        "errorBody": response.get("body") if response.get("transport") != "OK" else None,
        "parsed": parsed,
        "schemaStatus": schema_status,
        "schemaDetail": schema_detail,
        "temperature": temperature,
        "maxTokens": max_tokens,
        "thinkingRequest": request_label,
        "thinking": observed,
        "fatalStop": budget.stopped,
        "identityStatus": IDENTITY_STATUS,
        "publishesMatch": False,
        "finalRecommendation": False,
        "effectiveRecommendation": False,
    }


def _blank_assessment(pair_id: str, lane: str, reason: str, send_class: str | None) -> dict:
    variant = VARIANT_E3 if lane == "E3" else VARIANT_E4
    return {
        "pairId": pair_id,
        "lane": lane,
        "variant": variant,
        "schemaStatus": "NOT_RUN",
        "reason": reason,
        "sendClass": send_class,
        "directions": [_direction_stub(name, "NOT_RUN") for name in ("A_TO_B", "B_TO_A")],
        "scenarios": {"accepted": [], "rejected": []},
        "revisions": [],
        "reviews": [],
        "publishesMatch": False,
        "finalRecommendation": False,
        "effectiveRecommendation": False,
    }


def execute_pair(item: dict, frozen: dict, token: str, budget: Budget, transport, temperature, on_paid=None, prior_e3: dict | None = None) -> dict:
    pair_id = item["pair"]["pairId"]
    send_class = (item.get("decision") or {}).get("sendClass")
    plan = pair_run_plan(item, frozen)
    if plan["e3"] != "SEND":
        reason = plan["reasons"][0] if plan["reasons"] else "NOT_RUN"
        return {
            "plan": plan,
            "e3Raw": not_sent("E3", reason),
            "e4Raw": not_sent("E4", reason),
            "e3Assessment": _blank_assessment(pair_id, "E3", reason, send_class),
            "e4Assessment": _blank_assessment(pair_id, "E4", reason, send_class),
        }
    try:
        model_input, evidence_map = build_e3_model_input(item["context"], frozen.get("directions") or [])
    except RuntimeError as error:
        reason = str(error)
        return {
            "plan": plan,
            "e3Raw": not_sent("E3", reason),
            "e4Raw": not_sent("E4", reason),
            "e3Assessment": _blank_assessment(pair_id, "E3", reason, send_class),
            "e4Assessment": _blank_assessment(pair_id, "E4", reason, send_class),
        }
    working = dict(item)
    working["evidenceMap"] = evidence_map
    if prior_e3_can_reuse(prior_e3, model_input):
        e3_raw = dict(prior_e3)
        e3_raw["pairId"] = pair_id
        e3_raw["transport"] = "REUSED_PRIOR_RUN"
        e3_raw["schemaStatus"] = "PARSED"
        e3_raw["modelInputDigest"] = _digest(model_input)
        e3_raw["promptVersion"] = PROMPT_VERSION
        e3_raw["reusedPrior"] = True
        e3_raw["usage"] = {}
        plan = {**plan, "e3": "REUSED_PRIOR", "reasons": list(plan.get("reasons") or []) + ["E3_REUSED_PRIOR_RUN"]}
    else:
        if budget.stopped or not budget.can("E3"):
            reason = budget.stopped or "BUDGET"
            return {
                "plan": plan,
                "e3Raw": not_sent("E3", reason),
                "e4Raw": not_sent("E4", reason),
                "e3Assessment": _blank_assessment(pair_id, "E3", reason, send_class),
                "e4Assessment": _blank_assessment(pair_id, "E4", reason, send_class),
            }
        e3_raw = call_lane(token, budget, "E3", model_input, e3_user_prompt(model_input), transport, temperature, E3_MAX_TOKENS)
        e3_raw["pairId"] = pair_id
        e3_raw["modelInputDigest"] = _digest(model_input)
        e3_raw["promptVersion"] = PROMPT_VERSION
        if on_paid is not None:
            on_paid(e3_raw)
    e3_assessment = validate_e3(working, e3_raw, frozen)
    if not e3_reusable(e3_raw) or budget.stopped:
        reason = budget.stopped or "E3_NOT_REUSABLE"
        e4_raw = not_sent("E4", reason)
        e4_raw["pairId"] = pair_id
        return {
            "plan": plan,
            "e3Raw": e3_raw,
            "e4Raw": e4_raw,
            "e3Assessment": e3_assessment,
            "e4Assessment": _blank_assessment(pair_id, "E4", reason, send_class),
            "e3ModelInputDigest": _digest(model_input),
        }
    if not budget.can("E4"):
        reason = budget.stopped or "BUDGET"
        e4_raw = not_sent("E4", reason)
        e4_raw["pairId"] = pair_id
        return {
            "plan": plan,
            "e3Raw": e3_raw,
            "e4Raw": e4_raw,
            "e3Assessment": e3_assessment,
            "e4Assessment": _blank_assessment(pair_id, "E4", reason, send_class),
            "e3ModelInputDigest": _digest(model_input),
        }
    try:
        e4_input, e4_map = build_e4_model_input(item["context"], frozen.get("directions") or [], e3_assessment)
    except RuntimeError as error:
        reason = str(error)
        e4_raw = not_sent("E4", reason)
        e4_raw["pairId"] = pair_id
        return {
            "plan": plan,
            "e3Raw": e3_raw,
            "e4Raw": e4_raw,
            "e3Assessment": e3_assessment,
            "e4Assessment": _blank_assessment(pair_id, "E4", reason, send_class),
            "e3ModelInputDigest": _digest(model_input),
        }
    working["evidenceMap"] = e4_map
    e4_raw = call_lane(token, budget, "E4", e4_input, e4_user_prompt(e4_input), transport, temperature, E4_MAX_TOKENS)
    e4_raw["pairId"] = pair_id
    e4_raw["modelInputDigest"] = _digest(e4_input)
    if on_paid is not None:
        on_paid(e4_raw)
    return {
        "plan": plan,
        "e3Raw": e3_raw,
        "e4Raw": e4_raw,
        "e3Assessment": e3_assessment,
        "e4Assessment": validate_e4(working, e4_raw, frozen, e3_assessment),
        "e3ModelInputDigest": _digest(model_input),
        "e4ModelInputDigest": _digest(e4_input),
    }


def _found_direction(record: dict | None, direction: str, outcome: str = "NOT_RUN") -> dict:
    if not record:
        return {"outcome": outcome}
    directions = record.get("directions")
    if isinstance(directions, list):
        return next((item for item in directions if item.get("direction") == direction), {"outcome": outcome})
    single = record.get("direction")
    if isinstance(single, dict) and single.get("direction") == direction:
        return single
    return {"outcome": outcome}


def build_strategy_rows(prepared, e0, frozen_e1, frozen_e2, e3_validated, e4_validated) -> dict:
    prepared_by_pair = {item["pair"]["pairId"]: item for item in prepared}
    e2_by_key = {}
    for record in frozen_e2:
        direction = record.get("direction") or {}
        e2_by_key[(record.get("pairId"), direction.get("direction"))] = record
    e3_by_pair = {item["pairId"]: item for item in e3_validated}
    e4_by_pair = {item["pairId"]: item for item in e4_validated}

    def one(strategy: str) -> list[dict]:
        rows = []
        for e0_row in e0:
            pair = prepared_by_pair[e0_row["pairId"]]
            owner = pair["context"].get("ownerKnowledge", {}).get("ownerId") if pair["context"].get("status") == "READY" else None
            direction = e0_row.get("direction") or ("A_TO_B" if owner and e0_row["ownerId"] == owner else "B_TO_A")
            scenarios = []
            if strategy == "E0":
                found = {"comparisonStatus": e0_row["predicted"] if e0_row["predicted"] in STATUSES else None, "accepted": [{"status": e0_row["predicted"]}] if e0_row["predicted"] in STATUSES else [], "outcome": e0_row["predicted"], "dimensionStatus": e0_row.get("dimensionStatus") or {}}
                predicted = e0_row["predicted"]
                dimensions = e0_row.get("dimensionStatus") or {}
                overall = None
                evidence_errors = 0
            elif strategy == "E1":
                found = _found_direction(frozen_e1.get(e0_row["pairId"]), direction)
                predicted = strategy_prediction(found, scenarios)
                dimensions = found.get("dimensionStatus") or {}
                overall = found.get("modelOverallRelationship")
                evidence_errors = len(found.get("rejected") or [])
            elif strategy == "E2":
                found = _found_direction(e2_by_key.get((e0_row["pairId"], direction)), direction)
                predicted = strategy_prediction(found, scenarios)
                dimensions = found.get("dimensionStatus") or {}
                overall = found.get("modelOverallRelationship")
                evidence_errors = len(found.get("rejected") or [])
            else:
                # validate_e3 / validate_e4 put revision-derived or review-derived directions here.
                record = e3_by_pair.get(e0_row["pairId"]) if strategy == "E1+E3" else e4_by_pair.get(e0_row["pairId"])
                scenarios = ((record or {}).get("scenarios") or {}).get("accepted") or []
                if not pair["decision"]["sendable"] and strategy != "E0":
                    found = {"outcome": "NOT_RUN"}
                else:
                    found = _found_direction(record, direction)
                predicted = strategy_prediction(found, scenarios)
                dimensions = found.get("dimensionStatus") or {}
                overall = found.get("modelOverallRelationship")
                evidence_errors = len(found.get("rejected") or [])
            rows.append({
                "pairId": e0_row["pairId"],
                "ownerId": e0_row["ownerId"],
                "candidateId": e0_row["candidateId"],
                "purpose": e0_row["purpose"],
                "direction": direction,
                "reference": e0_row["reference"],
                "predicted": predicted,
                "dimensionStatus": dimensions,
                "modelOverallRelationship": overall,
                "evidenceRejections": evidence_errors,
                "scenarioCount": len(scenarios),
                "sendClass": pair["decision"]["sendClass"],
                "strategy": strategy,
                "referenceLabel": "REFERENCE_RULE_OVERLAP",
                "scenarioCountedAsSupported": False,
                "publishesMatch": False,
                "finalRecommendation": False,
                "effectiveRecommendation": False,
            })
        return rows

    return {name: one(name) for name in STRATEGIES}


def incremental_analysis(strategy_rows: dict) -> dict:
    keyed = {name: {(row["pairId"], row["ownerId"], row["candidateId"]): row for row in rows} for name, rows in strategy_rows.items()}

    def changed(before: str, after: str, row_before: dict, row_after: dict) -> dict:
        return {
            "gain": row_after["predicted"] in STATUSES and row_before["predicted"] != row_before["reference"] and row_after["predicted"] == row_after["reference"],
            "regression": row_before["predicted"] == row_before["reference"] and row_after["predicted"] in STATUSES and row_after["predicted"] != row_after["reference"],
            "before": before,
            "after": after,
        }

    changes = []
    for key, e0 in keyed["E0"].items():
        e1 = keyed["E1"][key]
        e2 = keyed["E2"][key]
        e3 = keyed["E1+E3"][key]
        e4 = keyed["E1+E3+E4"][key]
        e3_vs_e1 = changed("E1", "E1+E3", e1, e3)
        e4_vs_e3 = changed("E1+E3", "E1+E3+E4", e3, e4)
        changes.append({
            "pairId": e0["pairId"],
            "ownerId": e0["ownerId"],
            "candidateId": e0["candidateId"],
            "direction": e0["direction"],
            "reference": e0["reference"],
            "sendClass": e0["sendClass"],
            "E0": e0["predicted"],
            "E1": e1["predicted"],
            "E2": e2["predicted"],
            "E1+E3": e3["predicted"],
            "E1+E3+E4": e4["predicted"],
            "e3GainOverE1": e3_vs_e1["gain"],
            "e3RegressionFromE1": e3_vs_e1["regression"],
            "e4GainOverE3": e4_vs_e3["gain"],
            "e4RegressionFromE3": e4_vs_e3["regression"],
            "e3NotCompared": e3["predicted"] not in STATUSES,
            "e4NotCompared": e4["predicted"] not in STATUSES,
        })

    def exact(name: str) -> int:
        return sum(1 for row in strategy_rows[name] if row["predicted"] == row["reference"])

    return {
        "changes": changes,
        "exact": {name: exact(name) for name in STRATEGIES} | {"denominator": len(strategy_rows["E0"])},
        "e3GainsOverE1": sum(item["e3GainOverE1"] for item in changes),
        "e3RegressionsFromE1": sum(item["e3RegressionFromE1"] for item in changes),
        "e4GainsOverE3": sum(item["e4GainOverE3"] for item in changes),
        "e4RegressionsFromE3": sum(item["e4RegressionFromE3"] for item in changes),
        "e2HistoricalContrastOnly": True,
        "e2ExecutedThisRound": False,
        "descriptiveOnly": True,
        "winnerDeclared": False,
        "scenarioExistenceIsNotSupported": True,
        "publishesMatch": False,
    }


def _count_values(rows: list[dict], key: str) -> dict:
    counts = Counter()
    for row in rows:
        value = row.get(key)
        if value:
            counts[str(value)] += 1
    return dict(counts)


def scenario_evaluation(e3_validated: list[dict], e4_validated: list[dict]) -> dict:
    def collect(records, lane):
        accepted = []
        rejected = []
        for record in records:
            for scenario in (record.get("scenarios") or {}).get("accepted") or []:
                accepted.append(scenario)
            for item in (record.get("scenarios") or {}).get("rejected") or []:
                rejected.append(item)
        return {
            "lane": lane,
            "accepted": len(accepted),
            "rejected": len(rejected),
            "byType": _count_values(accepted, "scenarioType"),
            "byStatus": _count_values(accepted, "scenarioStatus"),
            "blocked": sum(1 for item in rejected if item.get("blocked")),
        }
    return {
        "e3": collect(e3_validated, "E3"),
        "e4": collect(e4_validated, "E4"),
        "scenarioExistenceIsNotSupported": True,
        "supportedComponentsIsNotConsent": True,
        "realConsent": False,
        "publishesMatch": False,
    }


def counterexample_evaluation(e4_validated: list[dict]) -> dict:
    reviews = []
    for record in e4_validated:
        reviews.extend(record.get("reviews") or [])
    return {
        "reviews": len(reviews),
        "byDecision": _count_values(reviews, "reviewDecision"),
        "notRunPairs": sum(1 for record in e4_validated if record.get("schemaStatus") == "NOT_RUN"),
        "schemaFailedPairs": sum(1 for record in e4_validated if record.get("schemaStatus") == "SCHEMA_FAILED"),
        "publishesMatch": False,
    }


def evidence_validation(e3_validated: list[dict], e4_validated: list[dict]) -> dict:
    audits = []
    for record in list(e3_validated) + list(e4_validated):
        for direction in list(record.get("directions") or []) + list(record.get("modelDirections") or []):
            if direction.get("audits") or direction.get("rejected"):
                audits.append({
                    "pairId": record.get("pairId"),
                    "lane": record.get("lane"),
                    "direction": direction.get("direction"),
                    "outcome": direction.get("outcome"),
                    "comparisonStatus": direction.get("comparisonStatus"),
                    "audits": direction.get("audits") or [],
                    "rejected": direction.get("rejected") or [],
                })
        for rejected in (record.get("scenarios") or {}).get("rejected") or []:
            audits.append({
                "pairId": record.get("pairId"),
                "lane": record.get("lane"),
                "scenarioId": (rejected.get("scenario") or {}).get("scenarioId"),
                "problems": rejected.get("problems") or [],
                "checks": rejected.get("checks") or [],
            })
    return {
        "audits": audits,
        "entailment": "EVIDENCE_ENTAILMENT_UNVERIFIED",
        "scenarioExistenceIsNotSupported": True,
        "publishesMatch": False,
    }


def archive_thinking_sentence() -> str:
    path = R08B / ARCHIVE_REPORT
    if not path.is_file():
        return ""
    for line in path.read_text(encoding="utf-8").splitlines():
        if "服务默认" in line:
            return line.strip()
    return ""


def thinking_config_note() -> dict:
    frozen = _load(source_paths()["frozen-config.json"])
    return {
        "model": MODEL,
        "sourceRun": SOURCE_RUN,
        "historicalRequest": {
            "thinking": dict(THINKING_DISABLED),
            "thinkingRequest": frozen.get("thinkingRequest"),
            "temperature": frozen.get("temperature"),
            "e1MaxTokens": (frozen.get("maxTokens") or {}).get("E1"),
            "frozenConfigMatchesDisabledLabel": frozen.get("thinkingRequest") == THINKING_REQUEST_DISABLED,
        },
        "archiveReport": ARCHIVE_REPORT,
        "archiveSentence": archive_thinking_sentence(),
        "inconsistency": (
            "The archive domestic report says Hy4 Flash thinking stayed at the service default and was not forced off. "
            "Frozen-config.json and the E1 request records for this run label thinking "
            "DISABLED_FOR_CONTENT_UNDER_CLAUDE_COMPARABLE_MAX_TOKENS, and the sender attaches thinking "
            '{"type":"disabled"}. E3 and E4 follow the request records: thinking disabled, temperature 0, max_tokens 4096. '
            "The archive report was not rewritten."
        ),
        "e3e4": {
            "thinking": dict(THINKING_DISABLED),
            "thinkingRequest": model_thinking_request(MODEL),
            "temperature": TEMPERATURE,
            "maxTokens": E3_MAX_TOKENS,
            "probeMaxTokens": DOMESTIC_PROBE_MAX_TOKENS,
            "retry": False,
        },
        "publishesMatch": False,
    }


def _token_cost(records: list[dict]) -> tuple[dict, object]:
    totals = {"input": 0, "output": 0, "reasoning": 0}
    reported = []
    seen = False
    for item in records:
        usage = item.get("usage") or {}
        for key, name in (("inputTokens", "input"), ("outputTokens", "output"), ("reasoningTokens", "reasoning")):
            value = usage.get(key)
            if isinstance(value, int) and not isinstance(value, bool):
                totals[name] += value
                seen = True
        cost = item.get("providerReportedCost")
        if isinstance(cost, (int, float)) and not isinstance(cost, bool):
            reported.append(cost)
    if not seen:
        totals = {"input": None, "output": None, "reasoning": None}
    return totals, sum(reported) if reported else "unavailable"


def _latency(records: list[dict]) -> dict:
    from relationship_b04.e1_e2_execute import percentile

    latencies = [item["elapsedMs"] for item in records if isinstance(item.get("elapsedMs"), (int, float))]
    return {"p50": percentile(latencies, 0.50), "p95": percentile(latencies, 0.95), "callsWithLatency": len(latencies)}


def protocol_document(run_id: str, prepared: list[dict]) -> dict:
    sendable = sum(1 for item in prepared if item["decision"]["sendable"])
    return {
        "experiment": "B04-E3-E4",
        "runId": run_id,
        "approved": True,
        "approval": "Project owner approved this E1-based E3/E4 run.",
        "variantE3": VARIANT_E3,
        "variantE4": VARIANT_E4,
        "chain": VARIANT_CHAIN,
        "archivalProtocol": ARCHIVAL_PROTOCOL,
        "archivalChain": "E2→E3→E4",
        "archivalProtocolExecutedThisRound": False,
        "archivalNote": "The original E2→E3→E4 protocol remains archival and was not executed this round.",
        "model": MODEL,
        "provider": PROVIDER,
        "endpoint": approved_chat_url(ENDPOINT),
        "modelsUrl": MODELS_URL,
        "approvedHost": APPROVED_HOST,
        "identityStatus": IDENTITY_STATUS,
        "sourceE1Run": SOURCE_RUN,
        "sourceE1Model": MODEL,
        "modelsNotCalled": ["D02", "D03", "D04", "D05", "D06", "D07", "D08", "D09", "D10", "D11", "D12", "D13", "D14", "D15", "D16", "D17", "D18"],
        "claudeCalled": False,
        "keyFileCheck": key_file_path.__name__,
        "budget": {"probe": BUDGET_PROBE, "E3": BUDGET_E3, "E4": BUDGET_E4, "total": BUDGET_TOTAL},
        "failuresCount": True,
        "retry": False,
        "modelSwap": False,
        "sendablePairs": sendable,
        "cohortPairs": len(prepared),
        "thinking": dict(THINKING_DISABLED),
        "thinkingRequest": THINKING_REQUEST_DISABLED,
        "temperature": TEMPERATURE,
        "maxTokens": {"probe": DOMESTIC_PROBE_MAX_TOKENS, "E3": E3_MAX_TOKENS, "E4": E4_MAX_TOKENS},
        "publishesMatch": False,
        "finalRecommendation": False,
        "effectiveRecommendation": False,
    }


def render_protocol(summary: dict) -> str:
    protocol = summary["protocol"]
    lines = [
        "# B04-E3/E4 实验协议补充",
        "",
        f"runId：`{summary['runId']}`。批准：approved=true。项目负责人批准本轮 E1-based E3/E4。",
        f"本轮变体是 `{VARIANT_CHAIN}`，标签 `{VARIANT_E3}` / `{VARIANT_E4}`。模型只使用 `{MODEL}`，提供方 `{PROVIDER}`。",
        f"冻结来源是 `{SOURCE_RUN}` 的 hy4-flash E1。E2 只作为历史对照读入，本轮不调用 E2。",
        f"原协议 `{ARCHIVAL_PROTOCOL}` 的 E2→E3→E4 路径保持归档，本轮没有执行。",
        "D02 到 D18 不调用。不调用 Claude。失败计入预算，不重试，不换模型。",
        f"预算 probe {BUDGET_PROBE}、E3 {BUDGET_E3}、E4 {BUDGET_E4}，聊天硬上限 {BUDGET_TOTAL}。",
        "场景标记 HYPOTHETICAL_SCENARIOS_ONLY。SUPPORTED_COMPONENTS 不是真实同意，场景存在也不是关系 SUPPORTED。",
        "输出保持 publishesMatch=false，finalRecommendation=false，effectiveRecommendation=false。",
        "",
        "```",
        json.dumps({key: protocol[key] for key in ("approved", "chain", "variantE3", "variantE4", "archivalProtocolExecutedThisRound", "budget", "thinkingRequest")}, ensure_ascii=False, indent=2),
        "```",
        "",
    ]
    return "\n".join(lines)


def render_scenario_report(summary: dict) -> str:
    evaluation = summary["scenarioEvaluation"]
    lines = [
        "# B04-E3 场景推演",
        "",
        f"runId：`{summary['runId']}`。变体 `{VARIANT_E3}`。场景是假设，不进入真实记忆。",
        "关系四状态来自把 hypothesisRevisions 应用到冻结 E1 已接受假设。模型若输出 directions，只留作审计。场景条数和 SUPPORTED_COMPONENTS 都不是关系 SUPPORTED。",
        "",
        "```",
        json.dumps(evaluation["e3"], ensure_ascii=False, indent=2),
        "```",
        "",
        f"严格完全一致 E1+E3 {summary['incremental']['exact'].get('E1+E3')} / {summary['incremental']['exact'].get('denominator')}。",
        "这是 REFERENCE_RULE_OVERLAP，不是胜者。`publishesMatch=false`。",
        "",
    ]
    return "\n".join(lines)


def render_counterexample_report(summary: dict) -> str:
    lines = [
        "# B04-E4 反例审查",
        "",
        f"runId：`{summary['runId']}`。变体 `{VARIANT_E4}`。E3 没有形成可复用解析结果时，该对 E4 记 NOT_RUN，不发送。",
        "",
        "```",
        json.dumps(summary["counterexampleEvaluation"], ensure_ascii=False, indent=2),
        "```",
        "",
        "`publishesMatch=false`。`finalRecommendation=false`。`effectiveRecommendation=false`。",
        "",
    ]
    return "\n".join(lines)


def render_comparison(summary: dict) -> str:
    lines = [
        "# B04-E3/E4 对照",
        "",
        "E0、冻结 E1、历史 E2、E1+E3、E1+E3+E4 使用同一套严格四状态。法律候选和安全反例分开计数。",
        "E1+E3 的评分依据是 REVISION_DERIVED。E1+E3+E4 的评分依据是 REVIEW_DERIVED。",
        "E2 是历史对照，本轮没有重新调用。没有宣布胜者。",
        "",
        "| strategy | exact | directions |",
        "| --- | --- | --- |",
    ]
    for name in STRATEGIES:
        counts = summary["counts"][name]["all"]
        lines.append(f"| {name} | {counts.get('exact', 0)} | {counts.get('directions', 0)} |")
    lines.extend([
        "",
        "```",
        json.dumps({
            "exact": summary["incremental"]["exact"],
            "e3GainsOverE1": summary["incremental"]["e3GainsOverE1"],
            "e3RegressionsFromE1": summary["incremental"]["e3RegressionsFromE1"],
            "e4GainsOverE3": summary["incremental"]["e4GainsOverE3"],
            "e4RegressionsFromE3": summary["incremental"]["e4RegressionsFromE3"],
        }, ensure_ascii=False, indent=2),
        "```",
        "",
        "`publishesMatch=false`。",
        "",
    ])
    return "\n".join(lines)


def render_review_book(summary: dict) -> str:
    rows = {name: {(row["pairId"], row["direction"]): row for row in summary["strategyRows"][name]} for name in STRATEGIES}
    e3 = {item["pairId"]: item for item in summary["e3Validated"]}
    e4 = {item["pairId"]: item for item in summary["e4Validated"]}
    lines = [
        "# B04-E3/E4 审查册",
        "",
        f"runId：`{summary['runId']}`。开发样本 {len(summary['prepared'])} 对全部列出。重点样本：{', '.join(FOCUS_PAIRS)}。",
        "场景保持假设。评分不把场景存在记成 SUPPORTED。",
        "",
    ]
    seen = []
    for item in summary["prepared"]:
        pair_id = item["pair"]["pairId"]
        if pair_id in seen:
            continue
        seen.append(pair_id)
        lines.append(f"## {pair_id}")
        lines.append("")
        lines.append(f"sendClass `{item['decision']['sendClass']}`。contextDigestMatch `{item['contextDigestMatch']}`。")
        if pair_id in FOCUS_PAIRS:
            lines.append("重点样本。")
        for direction in ("A_TO_B", "B_TO_A"):
            view = {name: (rows[name].get((pair_id, direction)) or {}).get("predicted") for name in STRATEGIES}
            reference = (rows["E0"].get((pair_id, direction)) or {}).get("reference")
            lines.append(f"- {direction} reference `{reference}` predictions `{json.dumps(view, ensure_ascii=False)}`")
        e3_record = e3.get(pair_id) or {}
        e4_record = e4.get(pair_id) or {}
        accepted = (e3_record.get("scenarios") or {}).get("accepted") or []
        reviewed = (e4_record.get("scenarios") or {}).get("accepted") or []
        lines.append(f"E3 `{e3_record.get('schemaStatus')}` scenarios {len(accepted)}。E4 `{e4_record.get('schemaStatus')}` reviewed {len(reviewed)}。")
        for scenario in accepted:
            lines.append(f"- E3 {scenario.get('scenarioId')} {scenario.get('scenarioType')} {scenario.get('scenarioStatus')} hypothetical")
        for review in e4_record.get("reviews") or []:
            lines.append(f"- E4 {review.get('reviewId')} {review.get('reviewDecision')} {review.get('affectedDirection')}")
        lines.append("")
    lines.append("`publishesMatch=false`。`effectiveRecommendation=false`。")
    lines.append("")
    return "\n".join(lines)


def render_cost(summary: dict) -> str:
    lines = [
        "# B04-E3/E4 成本与延迟",
        "",
        f"聊天硬上限 {BUDGET_TOTAL}。probe {BUDGET_PROBE}，E3 {BUDGET_E3}，E4 {BUDGET_E4}。失败计入次数。没有重试。",
        "GET /v1/models 是管理调用，不计入聊天预算。没有账单字段时费用记 unavailable。",
        "",
        "```",
        json.dumps({
            "budget": summary["budget"],
            "managementCalls": summary["managementCalls"],
            "chatCalls": summary["budget"]["total"],
            "tokens": summary["tokens"],
            "cost": summary["cost"],
            "latency": summary["latency"],
        }, ensure_ascii=False, indent=2),
        "```",
        "",
        "`publishesMatch=false`。",
        "",
    ]
    return "\n".join(lines)


def render_thinking(summary: dict) -> str:
    note = summary["thinkingNote"]
    lines = [
        "# B04-E3/E4 thinking 配置",
        "",
        note["inconsistency"],
        "",
        f"归档报告原句：{note.get('archiveSentence') or '（没有读到原句）'}",
        "",
        "```",
        json.dumps(note["historicalRequest"], ensure_ascii=False, indent=2),
        "```",
        "",
        "```",
        json.dumps(note["e3e4"], ensure_ascii=False, indent=2),
        "```",
        "",
        "`publishesMatch=false`。",
        "",
    ]
    return "\n".join(lines)


def scrub_outputs(paths: list[Path], secret: str) -> None:
    for path in paths:
        if path.exists():
            scrub_tree(path)
    if not secret or len(secret) < 8:
        return
    files = []
    for path in paths:
        if path.is_file():
            files.append(path)
        elif path.is_dir():
            files.extend(item for item in path.rglob("*") if item.is_file())
    for file_path in files:
        if file_path.suffix not in {".json", ".md", ".txt"}:
            continue
        text = file_path.read_text(encoding="utf-8", errors="ignore")
        cleaned = scrub_known_secret(text, secret)
        if cleaned != text:
            file_path.write_text(cleaned, encoding="utf-8")


def write_run(destination: Path, summary: dict) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    dump_doc(destination / "experiment-protocol.json", summary["protocol"])
    dump_doc(destination / "frozen-cohort-reconciliation.json", summary["reconciliation"])
    dump_doc(destination / "source-e1-manifest.json", summary["sourceManifest"])
    dump_doc(destination / "model-registry.json", summary["registry"])
    dump_doc(destination / "prompt-manifest.json", {
        "promptVersion": PROMPT_VERSION,
        "schemaVersion": SCHEMA_VERSION,
        "aggregationVersion": AGGREGATION_VERSION,
        "system": SYSTEM_PROMPT_E3E4,
        "taskE3": TASK_E3,
        "taskE4": TASK_E4,
        "model": MODEL,
    })
    dump_doc(destination / "schema.json", {
        "schemaVersion": SCHEMA_VERSION,
        "pairMark": PAIR_MARK,
        "maxScenarios": MAX_SCENARIOS,
        "scenarioTypes": sorted(SCENARIO_TYPES),
        "scenarioStatuses": sorted(SCENARIO_STATUSES),
        "revisionChanges": sorted(REVISION_CHANGES),
        "reviewDecisions": sorted(REVIEW_DECISIONS),
        "statuses": list(STATUSES),
        "dimensions": list(DIMENSIONS),
        "directionsOptional": True,
        "scoringBasisE3": "REVISION_DERIVED",
        "scoringBasisE4": "REVIEW_DERIVED",
        "scenarioIsNotConsent": True,
        "scenarioExistenceIsNotSupported": True,
    })
    dump_doc(destination / "request-plan.json", summary["requestPlan"])
    dump_doc(destination / "request-ledger.json", {"requests": summary["ledger"], "budget": summary["budget"]})
    dump_doc(destination / "e3-raw-responses.json", {"responses": [_compact(item) for item in summary["e3Raw"]]})
    dump_doc(destination / "e4-raw-responses.json", {"responses": [_compact(item) for item in summary["e4Raw"]]})
    dump_doc(destination / "e3-parsed.json", {
        "responses": [{"pairId": item.get("pairId"), "schemaStatus": item.get("schemaStatus"), "parsed": item.get("parsed")} for item in summary["e3Raw"]],
    })
    dump_doc(destination / "e4-parsed.json", {
        "responses": [{"pairId": item.get("pairId"), "schemaStatus": item.get("schemaStatus"), "parsed": item.get("parsed")} for item in summary["e4Raw"]],
    })
    dump_doc(destination / "e3-validated-scenarios.json", {
        "scenarios": [
            {"pairId": record["pairId"], **scenario}
            for record in summary["e3Validated"]
            for scenario in (record.get("scenarios") or {}).get("accepted") or []
        ],
    })
    dump_doc(destination / "e4-reviewed-scenarios.json", {
        "scenarios": [
            {"pairId": record["pairId"], **scenario}
            for record in summary["e4Validated"]
            for scenario in (record.get("scenarios") or {}).get("accepted") or []
        ],
    })
    dump_doc(destination / "e3-validated-assessments.json", {"assessments": summary["e3Validated"]})
    dump_doc(destination / "e4-validated-assessments.json", {"assessments": summary["e4Validated"]})
    dump_doc(destination / "e3-rejected-output.json", {"rejected": summary["e3Rejected"]})
    dump_doc(destination / "e4-rejected-output.json", {"rejected": summary["e4Rejected"]})
    dump_doc(destination / "directional-confusion-matrices.json", summary["matrices"])
    dump_doc(destination / "scenario-evaluation.json", summary["scenarioEvaluation"])
    dump_doc(destination / "counterexample-evaluation.json", summary["counterexampleEvaluation"])
    dump_doc(destination / "incremental-analysis.json", summary["incremental"])
    dump_doc(destination / "evidence-validation.json", summary["evidence"])
    review_queue = summary["reviewQueue"]
    if isinstance(review_queue, list):
        review_queue = {"items": review_queue}
    dump_doc(destination / "review-queue.json", review_queue)
    dump_doc(destination / "thinking-config-note.json", summary["thinkingNote"])
    dump_doc(destination / "e1-frozen-assessments.json", {
        "label": "E1_FROZEN",
        "sourceRun": SOURCE_RUN,
        "sourceModel": MODEL,
        "idPattern": "{pairId}__{direction}__{relationDimension}__{index}",
        "modelFacingIdPattern": "{direction}__{relationDimension}__{index}",
        "assessments": summary["frozenE1List"],
        "overwritesSource": False,
    })
    dump_doc(destination / "manifest.json", summary["manifest"])


def write_reports(summary: dict) -> list[Path]:
    reports = R08B / "reports"
    mapping = {
        "B04-E3-E4-EXPERIMENT-PROTOCOL.md": render_protocol(summary),
        "B04-E3-SCENARIO-SIMULATION-REPORT.md": render_scenario_report(summary),
        "B04-E4-COUNTEREXAMPLE-REVIEW-REPORT.md": render_counterexample_report(summary),
        "B04-E3-E4-COMPARISON.md": render_comparison(summary),
        "B04-E3-E4-REVIEW-BOOK.md": render_review_book(summary),
        "B04-E3-E4-COST-LATENCY.md": render_cost(summary),
        "B04-E3-E4-THINKING-CONFIG.md": render_thinking(summary),
    }
    written = []
    for name, text in mapping.items():
        path = reports / name
        write_text(path, text)
        written.append(path)
    return written


def _rejected_rows(validated: list[dict], raw: list[dict]) -> list[dict]:
    rows = []
    raw_by_pair = {item.get("pairId"): item for item in raw}
    for record in validated:
        if record.get("schemaStatus") not in {"PARSED", None}:
            rows.append({
                "pairId": record.get("pairId"),
                "lane": record.get("lane"),
                "schemaStatus": record.get("schemaStatus"),
                "reason": record.get("reason"),
                "rewrittenToUnknown": False,
            })
        for direction in list(record.get("directions") or []) + list(record.get("modelDirections") or []):
            if direction.get("rejected"):
                rows.append({"pairId": record.get("pairId"), "lane": record.get("lane"), "direction": direction.get("direction"), "rejected": direction["rejected"]})
        for scenario in (record.get("scenarios") or {}).get("rejected") or []:
            rows.append({"pairId": record.get("pairId"), "lane": record.get("lane"), "scenario": scenario})
        companion = raw_by_pair.get(record.get("pairId"))
        if companion and companion.get("schemaStatus") == "SCHEMA_FAILED":
            rows.append({"pairId": record.get("pairId"), "lane": record.get("lane"), "schemaStatus": "SCHEMA_FAILED", "rawKept": True})
    return rows


def _matrices(strategy_rows: dict) -> dict:
    def pack(predicate) -> dict:
        return {name: confusion([row for row in rows if predicate(row)]) for name, rows in strategy_rows.items()}
    return {
        "all": pack(lambda row: True),
        "legalCandidate": pack(lambda row: row.get("sendClass") == "A_LEGAL_CANDIDATE"),
        "safetyCounterexample": pack(lambda row: row.get("sendClass") == "B_SAFETY_COUNTEREXAMPLE"),
    }


def _write_preface(destination: Path, protocol: dict, before_hashes: dict, budget: Budget) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    atomic_dump(destination / "experiment-protocol.json", protocol)
    atomic_dump(destination / "source-e1-manifest.json", {"before": before_hashes, "readOnly": True, "preface": True})
    atomic_dump(destination / "request-ledger.json", {"requests": [], "budget": budget.view(), "partial": True})
    atomic_dump(destination / "e3-raw-responses.json", {"responses": [], "partial": True})
    atomic_dump(destination / "e4-raw-responses.json", {"responses": [], "partial": True})


def _flush_ledgers(destination: Path, e3_raw: list, e4_raw: list, ledger: list, budget: Budget) -> None:
    atomic_dump(destination / "e3-raw-responses.json", {"responses": [_compact(item) for item in e3_raw], "partial": True})
    atomic_dump(destination / "e4-raw-responses.json", {"responses": [_compact(item) for item in e4_raw], "partial": True})
    atomic_dump(destination / "request-ledger.json", {"requests": list(ledger), "budget": budget.view(), "partial": True})


def _persist_call(destination: Path, raw: dict) -> None:
    lane = str(raw.get("lane") or "call")
    pair_id = str(raw.get("pairId") or lane)
    folder = {"E3": "e3-raw", "E4": "e4-raw", "probe": "probe-raw"}.get(lane, "calls")
    safe = pair_id.replace("/", "_").replace("\\", "_")
    atomic_dump(destination / folder / f"{safe}.json", {"response": _compact(raw), "partial": True, "lane": lane})


def _note_failed_partial(destination: Path, error: BaseException) -> None:
    write_text(
        destination / "failed-run-partial.txt",
        "\n".join([
            "failed-run-partial",
            f"{type(error).__name__}: {error}",
            "Raw responses written before this failure are kept.",
            "Per-call copies are under e3-raw/, e4-raw/, and probe-raw/.",
            "Do not treat this run as a finished comparison.",
            "",
        ]),
    )


def execute(*, transport=None, models_fetcher=None, token: str | None = None, run_id: str | None = None) -> dict:
    transport = transport or post_chat
    models_fetcher = models_fetcher or list_models
    supplied = token
    resolved = load_token() if supplied is None else supplied
    if not str(resolved or "").strip():
        progress({"status": "KEY_MISSING", "provider": PROVIDER, "keyEnv": KEY_ENV, "keyFileEnv": KEY_FILE_ENV})
        raise RuntimeError("KEY_MISSING")
    token = str(resolved).strip()
    selected_run = resolve_run_id(run_id)
    destination = run_directory(selected_run)
    before_hashes = source_hashes()
    cohort_hash_before = file_sha256(COHORT_PATH)
    prepared = prepare_cohort()
    frozen_e1 = load_frozen_e1()
    frozen_e2 = load_frozen_e2()
    prior_run_id = os.environ.get(PRIOR_RUN_ENV, "").strip() or None
    prior_e3 = load_prior_e3(prior_run_id)
    cohort_ids = {item["pair"]["pairId"] for item in prepared}
    e0 = e0_rows(cohort_ids)
    budget = Budget()
    protocol = protocol_document(selected_run, prepared)
    protocol["priorRunId"] = prior_run_id
    protocol["priorE3ReusableCandidates"] = len(prior_e3)
    _write_preface(destination, protocol, before_hashes, budget)
    progress({"priorRunId": prior_run_id, "priorE3Candidates": len(prior_e3)})
    try:
        listed = models_fetcher(token)
        management_calls = 1
        progress({"lane": "models", "http": listed.get("httpStatus"), "transport": listed.get("transport"), "stop": listed.get("stop")})
        temperature = TEMPERATURE
        model_ids = set(listed.get("modelIds") or [])
        if listed.get("stop"):
            budget.stopped = listed.get("stop")
        elif listed.get("transport") != "OK":
            budget.stopped = "MODELS_UNAVAILABLE"
        elif MODEL not in model_ids:
            budget.stopped = "MODEL_NOT_LISTED"
        probe_input = {"task": "PROBE", "requestedDirection": None, "text": PROBE_TEXT}
        probes = []
        if not budget.stopped:
            probe = call_lane(token, budget, "probe", probe_input, PROBE_TEXT, transport, temperature, DOMESTIC_PROBE_MAX_TOKENS)
            probe["pairId"] = "probe"
            probes.append(probe)
            _persist_call(destination, probe)
            progress({"lane": "probe", "model": MODEL, "http": probe.get("httpStatus"), "transport": probe.get("transport"), "thinking": probe.get("thinkingRequest")})
            if temperature_unsupported(probe.get("httpStatus"), probe.get("errorBody")):
                budget.stopped = "TEMPERATURE_UNSUPPORTED_NO_RETRY"
            elif probe.get("transport") != "OK":
                budget.stopped = budget.stopped or "PROBE_NOT_USABLE"
        e3_raw = []
        e4_raw = []
        e3_validated = []
        e4_validated = []
        plans = []
        ledger = [_compact(item) for item in probes]
        _flush_ledgers(destination, e3_raw, e4_raw, ledger, budget)
        for item in prepared:
            if budget.stopped and budget.stopped in MODEL_STOPS | {"PROBE_NOT_USABLE", "TEMPERATURE_UNSUPPORTED_NO_RETRY", "MODEL_NOT_LISTED", "MODELS_UNAVAILABLE"}:
                reason = budget.stopped
                pair_id = item["pair"]["pairId"]
                send_class = item["decision"]["sendClass"]
                e3_result = not_sent("E3", reason)
                e4_result = not_sent("E4", reason)
                e3_result["pairId"] = pair_id
                e4_result["pairId"] = pair_id
                e3_raw.append(e3_result)
                e4_raw.append(e4_result)
                e3_validated.append(_blank_assessment(pair_id, "E3", reason, send_class))
                e4_validated.append(_blank_assessment(pair_id, "E4", reason, send_class))
                plans.append({"pairId": pair_id, "e3": "NOT_RUN", "e4": "NOT_RUN", "reasons": [reason]})
                _flush_ledgers(destination, e3_raw, e4_raw, ledger, budget)
                continue
            outcome = execute_pair(
                item,
                frozen_e1.get(item["pair"]["pairId"]) or {},
                token,
                budget,
                transport,
                temperature,
                on_paid=lambda raw: _persist_call(destination, raw),
                prior_e3=prior_e3.get(item["pair"]["pairId"]),
            )
            e3_raw.append(outcome["e3Raw"])
            e4_raw.append(outcome["e4Raw"])
            e3_validated.append(outcome["e3Assessment"])
            e4_validated.append(outcome["e4Assessment"])
            plans.append({"pairId": item["pair"]["pairId"], **outcome["plan"]})
            if outcome["e3Raw"].get("transport") == "REUSED_PRIOR_RUN":
                ledger.append(_compact(outcome["e3Raw"]))
            elif outcome["e3Raw"].get("transport") not in {None, "NOT_SENT"}:
                ledger.append(_compact(outcome["e3Raw"]))
            if outcome["e4Raw"].get("transport") not in {None, "NOT_SENT"}:
                ledger.append(_compact(outcome["e4Raw"]))
            progress({
                "lane": "pair",
                "pairId": item["pair"]["pairId"],
                "e3": outcome["e3Raw"].get("schemaStatus"),
                "e3Transport": outcome["e3Raw"].get("transport"),
                "e4": outcome["e4Raw"].get("schemaStatus"),
                "budget": budget.total,
            })
            _flush_ledgers(destination, e3_raw, e4_raw, ledger, budget)
            if budget.stopped in MODEL_STOPS:
                continue
        strategy_rows = build_strategy_rows(prepared, e0, frozen_e1, frozen_e2, e3_validated, e4_validated)
        counts = {name: count_block(rows) for name, rows in strategy_rows.items()}
        metrics = {name: metrics_from_rows(strategy_rows[name]) for name in STRATEGIES}
        incremental = incremental_analysis(strategy_rows)
        tokens, cost = _token_cost(ledger)
        latency = _latency(ledger)
        after_hashes = source_hashes()
        cohort_hash_after = file_sha256(COHORT_PATH)
        reconciliation = {
            "cohortId": COHORT_ID,
            "cohortHashBefore": cohort_hash_before,
            "cohortHashAfter": cohort_hash_after,
            "cohortHashUnchanged": cohort_hash_before == cohort_hash_after,
            "e0Run": E0_RUN,
            "pairs": [
                {
                    "pairId": item["pair"]["pairId"],
                    "historicalContextDigest": item["historicalContextDigest"],
                    "recomputedContextDigest": item["recomputedContextDigest"],
                    "contextDigestMatch": item["contextDigestMatch"],
                    "frozenE1ContextDigest": (frozen_e1.get(item["pair"]["pairId"]) or {}).get("contextDigest"),
                    "frozenE1DigestMatch": (frozen_e1.get(item["pair"]["pairId"]) or {}).get("contextDigest") == item["recomputedContextDigest"],
                    "sendClass": item["decision"]["sendClass"],
                    "sendable": item["decision"]["sendable"],
                }
                for item in prepared
            ],
        }
        returned = sorted({item.get("modelReturned") for item in ledger if item.get("modelReturned")})
        registry = {
            "model": MODEL,
            "provider": PROVIDER,
            "endpoint": ENDPOINT,
            "identityStatus": IDENTITY_STATUS,
            "sourceRun": SOURCE_RUN,
            "modelReturned": returned,
            "listed": MODEL in model_ids,
            "codesCalled": ["D01"],
            "modelsNotCalled": protocol["modelsNotCalled"],
            "claudeCalled": False,
        }
        request_plan = {
            "model": MODEL,
            "chain": VARIANT_CHAIN,
            "order": [item["pair"]["pairId"] for item in prepared],
            "plans": plans,
            "budget": {"probe": BUDGET_PROBE, "E3": BUDGET_E3, "E4": BUDGET_E4, "total": BUDGET_TOTAL},
            "noRetry": True,
            "noModelSwap": True,
        }
        review_queue = {
            "pairs": [
                {
                    "pairId": item["pair"]["pairId"],
                    "focus": item["pair"]["pairId"] in FOCUS_PAIRS,
                    "sendClass": item["decision"]["sendClass"],
                    "e3": next((record.get("schemaStatus") for record in e3_validated if record.get("pairId") == item["pair"]["pairId"]), None),
                    "e4": next((record.get("schemaStatus") for record in e4_validated if record.get("pairId") == item["pair"]["pairId"]), None),
                }
                for item in prepared
            ],
        }
        manifest_files = [
            "experiment-protocol.json",
            "frozen-cohort-reconciliation.json",
            "source-e1-manifest.json",
            "model-registry.json",
            "prompt-manifest.json",
            "schema.json",
            "request-plan.json",
            "request-ledger.json",
            "e3-raw-responses.json",
            "e3-parsed.json",
            "e3-validated-scenarios.json",
            "e3-validated-assessments.json",
            "e3-rejected-output.json",
            "e4-raw-responses.json",
            "e4-parsed.json",
            "e4-reviewed-scenarios.json",
            "e4-validated-assessments.json",
            "e4-rejected-output.json",
            "directional-confusion-matrices.json",
            "scenario-evaluation.json",
            "counterexample-evaluation.json",
            "incremental-analysis.json",
            "evidence-validation.json",
            "review-queue.json",
            "manifest.json",
            "thinking-config-note.json",
            "e1-frozen-assessments.json",
        ]
        summary = {
            "runId": selected_run,
            "protocol": protocol,
            "reconciliation": reconciliation,
            "sourceManifest": {"before": before_hashes, "after": after_hashes, "unchanged": before_hashes == after_hashes},
            "registry": registry,
            "requestPlan": request_plan,
            "ledger": ledger,
            "budget": budget.view(),
            "e3Raw": e3_raw,
            "e4Raw": e4_raw,
            "e3Validated": e3_validated,
            "e4Validated": e4_validated,
            "e3Rejected": _rejected_rows(e3_validated, e3_raw),
            "e4Rejected": _rejected_rows(e4_validated, e4_raw),
            "strategyRows": strategy_rows,
            "counts": counts,
            "metrics": metrics,
            "incremental": incremental,
            "matrices": _matrices(strategy_rows),
            "scenarioEvaluation": scenario_evaluation(e3_validated, e4_validated),
            "counterexampleEvaluation": counterexample_evaluation(e4_validated),
            "evidence": evidence_validation(e3_validated, e4_validated),
            "reviewQueue": review_queue,
            "thinkingNote": thinking_config_note(),
            "frozenE1List": list(frozen_e1.values()),
            "prepared": prepared,
            "tokens": tokens,
            "cost": cost,
            "latency": latency,
            "managementCalls": management_calls,
            "manifest": {
                "runId": selected_run,
                "chain": VARIANT_CHAIN,
                "labels": [VARIANT_E3, VARIANT_E4],
                "model": MODEL,
                "sourceE1Run": SOURCE_RUN,
                "files": manifest_files,
                "reports": sorted(REPORT_NAMES),
                "externalModelCalls": budget.total,
                "sourceUnchanged": before_hashes == after_hashes,
                "cohortHashUnchanged": cohort_hash_before == cohort_hash_after,
                "winnerDeclared": False,
            },
        }
        write_run(destination, summary)
        report_paths = write_reports(summary)
        scrub_outputs([destination, *report_paths], token)
        ending = source_hashes()
        if ending != before_hashes or file_sha256(COHORT_PATH) != cohort_hash_before:
            raise RuntimeError("SOURCE_E1_CHANGED")
        summary["externalModelCalls"] = budget.total
        summary["destination"] = _relative(destination)
        return summary
    except Exception as error:
        try:
            _note_failed_partial(destination, error)
        except Exception:
            pass
        raise


def main() -> None:
    try:
        summary = execute()
    except RuntimeError as error:
        if str(error) == "KEY_MISSING":
            print("KEY_MISSING", flush=True)
            raise SystemExit(2)
        raise
    print(json.dumps({
        "runId": summary["runId"],
        "calls": summary["externalModelCalls"],
        "stopped": summary["budget"]["stopped"],
        "destination": summary["destination"],
        "sourceUnchanged": summary["manifest"]["sourceUnchanged"],
        "cohortHashUnchanged": summary["manifest"]["cohortHashUnchanged"],
    }, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
