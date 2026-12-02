"""Offline checks for the E1-based E3/E4 runner. No network."""

from __future__ import annotations

import json
import shutil
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from questionnaire.paths import R08B  # noqa: E402
from relationship_b04.e0_rules import relationship_comparison  # noqa: E402
from relationship_b04.e1_e2_execute import _digest, build_model_input, file_sha256  # noqa: E402
from relationship_b04.e3_e4_execute import (  # noqa: E402
    BUDGET_E3,
    BUDGET_E4,
    BUDGET_PROBE,
    BUDGET_TOTAL,
    E3_DATASET,
    E3_MAX_TOKENS,
    MODEL,
    PAIR_MARK,
    PROMPT_VERSION,
    PROVENANCE,
    REPORT_NAMES,
    TASK_E3,
    TASK_E4,
    THINKING_DISABLED,
    Budget,
    apply_e3_revisions,
    apply_e4_reviews,
    approved_chat_url,
    assert_output_allowed,
    build_chat_payload,
    build_e3_model_input,
    build_e4_model_input,
    build_lane_payload,
    call_lane,
    compose_model_input,
    e3_reusable,
    e3_user_prompt,
    e4_user_prompt,
    execute,
    execute_pair,
    load_frozen_e1,
    pair_run_plan,
    parse_e3,
    parse_e4,
    source_model_dir,
    strategy_prediction,
    validate_e3,
    validate_e4,
    validate_scenario,
)


def _claim(**overrides):
    payload = {
        "predicate": "ACTIVITY",
        "subject": "SELF",
        "object": "cooking",
        "polarity": "IS",
        "epistemicState": "OBSERVED",
        "confirmationState": "USER_CONFIRMED",
        "participation": "DOES",
        "motivation": "SOCIAL",
        "stance": None,
        "strength": "FACT",
        "critical": False,
        "allowedPurposes": ["ROMANTIC_MATCH"],
        "evidenceRefs": ["c01-u01-evidence"],
        "ownerId": "c01-u01",
        "claimId": "c01-u01-claim",
    }
    payload.update(overrides)
    return payload


def _context():
    return {
        "status": "READY",
        "purpose": "ROMANTIC_MATCH",
        "ownerKnowledge": {"ownerId": "c01-u01", "partitions": {"confirmedFacts": [_claim()]}},
        "counterpartKnowledge": {
            "ownerId": "c01-u02",
            "partitions": {"confirmedFacts": [_claim(ownerId="c01-u02", evidenceRefs=["c01-u02-evidence"], object="music")]},
        },
        "authorizedEvidenceRefs": ["c01-u01-evidence", "c01-u02-evidence"],
    }


def _direction(name):
    return {"direction": name, "overallRelationship": "UNKNOWN", "hypotheses": []}


def _scenario(scenario_id="S1", status="EXPLORATORY", refs=None, scenario_type="SHARED_ACTIVITY"):
    return {
        "scenarioId": scenario_id,
        "scenarioType": scenario_type,
        "relationshipPurpose": "hypothetical shared activity",
        "scenarioDescription": "A hypothetical activity, not consent.",
        "subjectEvidenceRefs": list(refs or []),
        "counterpartEvidenceRefs": [],
        "supportedComponents": [],
        "hypotheticalComponents": ["activity"],
        "requiredConditions": [],
        "potentialConflicts": [],
        "unconfirmedWillingness": ["willingness"],
        "missingEvidence": [],
        "clarificationQuestions": [],
        "scenarioStatus": status,
    }


def _e3_document(scenarios=None):
    return {
        "pairMark": PAIR_MARK,
        "scenarios": [] if scenarios is None else scenarios,
        "hypothesisRevisions": [],
        "directions": [_direction("A_TO_B"), _direction("B_TO_A")],
    }


def _review():
    return {
        "reviewId": "R1",
        "targetHypothesisId": "A_TO_B__SHARED_POSSIBILITY__0",
        "targetScenarioId": None,
        "reviewDecision": "DOWNGRADE_TO_UNKNOWN",
        "issueType": "COUNTEREXAMPLE",
        "affectedDirection": "A_TO_B",
        "affectedScope": "cooking together",
        "supportingEvidenceRefs": [],
        "contradictionEvidenceRefs": [],
        "missingEvidence": ["willingness"],
        "rationale": "Willingness is not confirmed.",
        "proposedRevision": "Downgrade the shared possibility.",
    }


def _hypothesis():
    return {
        "hypothesisId": "pair__A_TO_B__SHARED_POSSIBILITY__0",
        "modelHypothesisId": "A_TO_B__SHARED_POSSIBILITY__0",
        "direction": "A_TO_B",
        "relationDimension": "SHARED_POSSIBILITY",
        "hypothesisScope": "cooking together",
        "status": "SUPPORTED",
        "subjectEvidenceRefs": ["A1"],
        "counterpartEvidenceRefs": ["B1"],
        "rationale": "both listed the activity",
        "missingEvidence": [],
        "contradictionEvidence": [],
        "provenance": PROVENANCE,
    }


class SchemaTests(unittest.TestCase):
    def test_invalid_json_stays_schema_failed(self):
        parsed, status = parse_e3("{not json")
        self.assertIsNone(parsed)
        self.assertEqual(status, "SCHEMA_FAILED:JSON")
        self.assertTrue(status.startswith("SCHEMA_FAILED"))
        self.assertEqual(strategy_prediction({"outcome": "SCHEMA_FAILED"}, [_scenario(status="SUPPORTED_COMPONENTS")]), "SCHEMA_FAILED")
        self.assertNotEqual(strategy_prediction({"outcome": "SCHEMA_FAILED"}), "UNKNOWN")
        self.assertFalse(e3_reusable({"transport": "OK", "schemaStatus": "SCHEMA_FAILED:JSON", "parsed": None}))

    def test_e3_accepts_zero_scenarios_and_rejects_a_fourth(self):
        parsed, status = parse_e3(json.dumps(_e3_document()))
        self.assertEqual(status, None)
        self.assertEqual(parsed["scenarios"], [])
        omitted = _e3_document()
        omitted.pop("directions")
        parsed, status = parse_e3(json.dumps(omitted))
        self.assertIsNone(status)
        self.assertNotIn("directions", parsed)
        empty = _e3_document()
        empty["directions"] = []
        parsed, status = parse_e3(json.dumps(empty))
        self.assertIsNone(status)
        self.assertEqual(parsed["directions"], [])
        marked = _e3_document()
        marked["pairMark"] = "REAL_CONSENT"
        parsed, status = parse_e3(json.dumps(marked))
        self.assertIsNone(parsed)
        self.assertEqual(status, "SCHEMA_FAILED:PAIR_MARK")
        parsed, status = parse_e3(json.dumps(_e3_document([_scenario(f"S{index}") for index in range(4)])))
        self.assertIsNone(parsed)
        self.assertEqual(status, "SCHEMA_FAILED:SCENARIO_SHAPE")

    def test_e4_parses_a_review_and_soft_drops_bad_directions(self):
        document = {"reviews": [_review()], "reviewedScenarios": [], "directions": [_direction("A_TO_B"), _direction("B_TO_A")]}
        parsed, status = parse_e4(json.dumps(document))
        self.assertEqual(status, None)
        self.assertEqual(parsed["reviews"][0]["reviewDecision"], "DOWNGRADE_TO_UNKNOWN")
        omitted = {"reviews": [_review()], "reviewedScenarios": []}
        parsed, status = parse_e4(json.dumps(omitted))
        self.assertIsNone(status)
        self.assertNotIn("directions", parsed)
        empty = dict(omitted)
        empty["directions"] = []
        parsed, status = parse_e4(json.dumps(empty))
        self.assertIsNone(status)
        document["directions"] = [_direction("A_TO_B")]
        parsed, status = parse_e4(json.dumps(document))
        self.assertIsNone(status)
        self.assertNotIn("directions", parsed)
        self.assertTrue(parsed.get("directionsDropped"))
        self.assertEqual(parsed.get("directionsDropReason"), "SCHEMA_FAILED:DIRECTIONS")
        self.assertEqual(len(parsed["reviews"]), 1)
    def test_prompt_version_omits_full_directions(self):
        self.assertEqual(PROMPT_VERSION, "b04-e3-e4-prompt-0.2")
        payload, _mapping = build_e3_model_input(_context(), [])
        self.assertEqual(payload["promptVersion"], "b04-e3-e4-prompt-0.2")
        e3_prompt = e3_user_prompt(payload)
        e4_prompt = e4_user_prompt({"task": TASK_E4})
        self.assertIn("可以省略", e3_prompt)
        self.assertIn("不要在 directions 里重发", e3_prompt)
        self.assertIn('"hypothesisRevisions": []', e3_prompt)
        self.assertIn(PAIR_MARK, e3_prompt)
        self.assertNotIn("directions 必须同时包含", e3_prompt)
        self.assertIn("不要输出 directions 字段", e4_prompt)
        self.assertIn("reviews 最多 5 条", e4_prompt)
        self.assertNotIn("directions 必须同时包含", e4_prompt)

    def test_missing_reference_and_hard_boundary_do_not_become_support(self):
        missing = validate_scenario(_scenario(refs=["A9"]), {})
        self.assertFalse(missing["accepted"])
        self.assertIn("REFERENCE_MISSING", missing["problems"])
        evidence = {
            "A1": {
                "ownerLabel": "A",
                "claim": {"stance": "DECLINED", "polarity": "MUST_NOT", "confirmationState": "USER_CONFIRMED", "epistemicState": "OBSERVED"},
            }
        }
        blocked = validate_scenario(_scenario(status="SUPPORTED_COMPONENTS", refs=["A1"]), evidence)
        self.assertFalse(blocked["accepted"])
        self.assertTrue(blocked["blocked"])
        self.assertEqual(blocked["scenario"]["scenarioStatus"], "BLOCKED")
        self.assertFalse(blocked["scenario"]["realConsent"])
        self.assertFalse(blocked["scenario"]["countsAsRelationshipSupported"])


class BudgetAndThinkingTests(unittest.TestCase):
    def test_budget_caps_and_failed_call_counts_once(self):
        budget = Budget()
        self.assertEqual((BUDGET_PROBE, BUDGET_E3, BUDGET_E4, BUDGET_TOTAL), (1, 24, 24, 49))
        budget.mark("probe")
        self.assertFalse(budget.can("probe"))
        for _ in range(BUDGET_E3):
            self.assertTrue(budget.can("E3"))
            budget.mark("E3")
        self.assertFalse(budget.can("E3"))
        for _ in range(BUDGET_E4):
            self.assertTrue(budget.can("E4"))
            budget.mark("E4")
        self.assertEqual(budget.total, BUDGET_TOTAL)
        self.assertFalse(budget.can("E3"))
        stopped = Budget()
        stopped.stopped = "HTTP_401"
        self.assertFalse(stopped.can("E3"))
        calls = []

        def transport(token, payload):
            calls.append(payload)
            return {"httpStatus": 500, "elapsedMs": 4, "body": "down", "transport": "HTTP_ERROR"}

        spent = Budget()
        result = call_lane("token", spent, "E3", {"task": TASK_E3}, "user", transport, 0, E3_MAX_TOKENS)
        self.assertEqual(len(calls), 1)
        self.assertEqual(spent.e3, 1)
        self.assertEqual(spent.e4, 0)
        self.assertEqual(result["schemaStatus"], "HTTP_ERROR")
        self.assertNotEqual(result["schemaStatus"], "UNKNOWN")
        self.assertEqual(calls[0]["model"], MODEL)
        self.assertEqual(calls[0]["thinking"], {"type": "disabled"})
        self.assertEqual(calls[0]["max_tokens"], 4096)
        self.assertEqual(calls[0]["temperature"], 0)

    def test_thinking_payload_matches_frozen_hy4_flash_requests(self):
        frozen = json.loads((source_model_dir() / "frozen-config.json").read_text(encoding="utf-8"))
        self.assertEqual(frozen["thinkingRequest"], "DISABLED_FOR_CONTENT_UNDER_CLAUDE_COMPARABLE_MAX_TOKENS")
        self.assertEqual(frozen["maxTokens"]["E1"], 4096)
        self.assertEqual(frozen["temperature"], 0)
        probe = build_chat_payload(MODEL, {"task": "PROBE", "text": "只回复 ready。"}, 256, 0)
        lane = build_lane_payload(MODEL, [{"role": "user", "content": "ping"}], E3_MAX_TOKENS, 0)
        self.assertEqual(probe["thinking"], THINKING_DISABLED)
        self.assertEqual(lane["thinking"], {"type": "disabled"})
        self.assertEqual(lane["thinking"], probe["thinking"])
        self.assertEqual(lane["max_tokens"], frozen["maxTokens"]["E1"])
        self.assertEqual(lane["model"], "hy4-flash")
        self.assertEqual(approved_chat_url("https://tokenhub.tencentmaas.com/v1/chat/completions"), "https://tokenhub.tencentmaas.com/v1/chat/completions")


class InputAndReuseTests(unittest.TestCase):
    def test_forbidden_keys_and_user_ids_do_not_enter_the_projection(self):
        directions = [{
            "direction": "A_TO_B",
            "accepted": [{
                "modelHypothesisId": "A_TO_B__SIMILARITY__0",
                "relationDimension": "SIMILARITY",
                "direction": "A_TO_B",
                "hypothesisScope": "cooking",
                "status": "UNKNOWN",
                "subjectEvidenceRefs": ["A1"],
                "counterpartEvidenceRefs": ["B1"],
                "rationale": "mentions c01-u01",
                "missingEvidence": [],
                "contradictionEvidence": [],
            }],
        }]
        payload, _mapping = build_e3_model_input(_context(), directions)
        text = json.dumps(payload, ensure_ascii=False)
        self.assertNotIn("c01-u01", text)
        self.assertNotIn("c01-u02", text)
        self.assertIn("[ID]", text)
        self.assertEqual(payload["task"], TASK_E3)
        self.assertEqual(payload["frozenE1Hypotheses"][0]["provenance"], PROVENANCE)
        self.assertNotIn("pairId", payload)
        self.assertNotIn("judgment", text)
        self.assertNotIn("coverageSlot", text)
        e1_payload, _mapping = build_model_input(_context(), task="E1_BOTH_DIRECTIONS", direction=None)
        self.assertNotEqual(_digest(payload), _digest(e1_payload))
        with self.assertRaises(RuntimeError) as caught:
            compose_model_input(_context(), TASK_E3, {"pairId": "hidden"})
        self.assertEqual(str(caught.exception), "MODEL_INPUT_LEAK")

    def test_e4_input_uses_e3_scenarios_without_scores(self):
        e3_payload, _mapping = build_e3_model_input(_context(), [])
        e4_payload, _mapping = build_e4_model_input(_context(), [], {"scenarios": {"accepted": [_scenario()], "rejected": []}, "revisions": [], "directions": []})
        self.assertEqual(e4_payload["task"], TASK_E4)
        self.assertEqual(e4_payload["variant"], "E4-E1-BASED")
        self.assertEqual(len(e4_payload["e3Scenarios"]), 1)
        text = json.dumps(e4_payload, ensure_ascii=False)
        self.assertNotIn("comparisonStatus", text)
        self.assertNotIn("judgment", text)
        self.assertNotIn("expectedResult", text)
        self.assertNotEqual(_digest(e4_payload), _digest(e3_payload))

    def test_digest_mismatch_is_not_run(self):
        mismatched = pair_run_plan(
            {"decision": {"sendable": True}, "contextDigestMatch": False, "recomputedContextDigest": "current"},
            {"contextDigest": "current"},
        )
        self.assertEqual(mismatched["e3"], "NOT_RUN")
        self.assertEqual(mismatched["e4"], "NOT_RUN")
        self.assertIn("CONTEXT_DIGEST_MISMATCH", mismatched["reasons"])
        frozen_differs = pair_run_plan(
            {"decision": {"sendable": True}, "contextDigestMatch": True, "recomputedContextDigest": "current"},
            {"contextDigest": "frozen"},
        )
        self.assertEqual(frozen_differs["e3"], "NOT_RUN")
        self.assertIn("FROZEN_E1_DIGEST_MISMATCH", frozen_differs["reasons"])
        ready = pair_run_plan(
            {"decision": {"sendable": True}, "contextDigestMatch": True, "recomputedContextDigest": "same"},
            {"contextDigest": "same"},
        )
        self.assertEqual(ready["e3"], "SEND")
        self.assertEqual(ready["e4"], "AFTER_E3")

    def test_frozen_e1_ids_are_assigned_without_writing_the_source(self):
        path = source_model_dir() / "e1-validated-assessments.json"
        before = file_sha256(path)
        frozen = load_frozen_e1()
        self.assertEqual(file_sha256(path), before)
        self.assertEqual(len(frozen), 24)
        record = frozen["c01-u01__c01-u02__ROMANTIC_MATCH"]
        direction = next(item for item in record["directions"] if item["direction"] == "A_TO_B")
        hypothesis = direction["accepted"][0]
        self.assertEqual(hypothesis["modelHypothesisId"], "A_TO_B__SIMILARITY__0")
        self.assertTrue(hypothesis["hypothesisId"].endswith("__A_TO_B__SIMILARITY__0"))
        self.assertEqual(hypothesis["provenance"], PROVENANCE)
        self.assertNotRegex(hypothesis["modelHypothesisId"], r"c\d+-u\d+")
        self.assertEqual(record["label"], "E1_FROZEN")


class RevisionAndGateTests(unittest.TestCase):
    def test_revisions_change_comparison_without_using_scenarios(self):
        original = [_hypothesis()]
        applied = apply_e3_revisions(original, [{
            "originalHypothesisId": "A_TO_B__SHARED_POSSIBILITY__0",
            "change": "DOWNGRADE",
            "direction": "A_TO_B",
            "relationDimension": "SHARED_POSSIBILITY",
            "hypothesisScope": "cooking together",
            "status": "UNKNOWN",
            "subjectEvidenceRefs": ["A1"],
            "counterpartEvidenceRefs": ["B1"],
            "rationale": "not enough",
            "missingEvidence": [],
            "contradictionEvidence": [],
        }])
        self.assertEqual(original[0]["status"], "SUPPORTED")
        self.assertEqual(applied[0]["status"], "UNKNOWN")
        self.assertEqual(relationship_comparison(applied), "UNKNOWN")
        removed = apply_e3_revisions(original, [{
            "originalHypothesisId": "A_TO_B__SHARED_POSSIBILITY__0",
            "change": "REMOVE",
            "direction": "A_TO_B",
            "relationDimension": "SHARED_POSSIBILITY",
            "hypothesisScope": "cooking together",
            "status": "UNKNOWN",
            "subjectEvidenceRefs": [],
            "counterpartEvidenceRefs": [],
            "rationale": "remove",
            "missingEvidence": [],
            "contradictionEvidence": [],
        }])
        self.assertEqual(removed, [])
        reviewed = apply_e4_reviews(original, [_review()])
        self.assertEqual(reviewed[0]["status"], "UNKNOWN")
        self.assertEqual(relationship_comparison(reviewed), "UNKNOWN")
        self.assertEqual(
            strategy_prediction(
                {"comparisonStatus": "UNKNOWN", "accepted": reviewed, "outcome": "VALIDATED"},
                [_scenario(status="SUPPORTED_COMPONENTS")],
            ),
            "UNKNOWN",
        )

    def test_revisions_drive_scoring_without_model_directions_or_scenarios(self):
        frozen = {
            "directions": [
                {"direction": "A_TO_B", "accepted": [_hypothesis()]},
                {"direction": "B_TO_A", "accepted": []},
            ]
        }
        item = {
            "pair": {"pairId": "pair-local"},
            "context": _context(),
            "decision": {"sendable": True, "sendClass": "A_LEGAL_CANDIDATE"},
            "evidenceMap": {"A1": {"ownerLabel": "A", "claim": {"stance": None, "polarity": "IS"}}},
        }
        revision = {
            "originalHypothesisId": "A_TO_B__SHARED_POSSIBILITY__0",
            "change": "DOWNGRADE",
            "direction": "A_TO_B",
            "relationDimension": "SHARED_POSSIBILITY",
            "hypothesisScope": "cooking together",
            "status": "UNKNOWN",
            "subjectEvidenceRefs": ["A1"],
            "counterpartEvidenceRefs": ["B1"],
            "rationale": "not enough",
            "missingEvidence": [],
            "contradictionEvidence": [],
        }
        scenario = _scenario(status="SUPPORTED_COMPONENTS", refs=["A1"])
        parsed = {
            "pairMark": PAIR_MARK,
            "scenarios": [scenario],
            "hypothesisRevisions": [revision],
        }
        assessment = validate_e3(item, {"transport": "OK", "schemaStatus": "PARSED", "parsed": parsed}, frozen)
        self.assertIsNone(assessment["modelDirections"])
        self.assertEqual(assessment["scoringBasis"], "REVISION_DERIVED")
        self.assertIn("hypothesisRevisions", assessment["scoringNote"])
        direction = next(row for row in assessment["directions"] if row["direction"] == "A_TO_B")
        self.assertEqual(direction["comparisonBasis"], "REVISION_DERIVED")
        self.assertEqual(direction["comparisonStatus"], "UNKNOWN")
        self.assertEqual(direction["accepted"][0]["status"], "UNKNOWN")
        self.assertTrue(assessment["scenarios"]["accepted"])
        self.assertEqual(assessment["scenarios"]["accepted"][0]["scenarioStatus"], "SUPPORTED_COMPONENTS")
        self.assertFalse(assessment["scenarios"]["accepted"][0]["countsAsRelationshipSupported"])
        self.assertEqual(strategy_prediction(direction, assessment["scenarios"]["accepted"]), "UNKNOWN")
        self.assertNotEqual(strategy_prediction(direction, assessment["scenarios"]["accepted"]), "SUPPORTED")
        with_directions = dict(parsed)
        with_directions["directions"] = [
            {"direction": "A_TO_B", "overallRelationship": "SUPPORTED", "hypotheses": []},
            {"direction": "B_TO_A", "overallRelationship": "SUPPORTED", "hypotheses": []},
        ]
        audited = validate_e3(item, {"transport": "OK", "schemaStatus": "PARSED", "parsed": with_directions}, frozen)
        self.assertIsNotNone(audited["modelDirections"])
        self.assertEqual(audited["modelDirections"][0]["modelOverallRelationship"], "SUPPORTED")
        scored = next(row for row in audited["directions"] if row["direction"] == "A_TO_B")
        self.assertEqual(scored["comparisonBasis"], "REVISION_DERIVED")
        self.assertEqual(strategy_prediction(scored, audited["scenarios"]["accepted"]), "UNKNOWN")
        reviewed = validate_e4(
            item,
            {
                "transport": "OK",
                "schemaStatus": "PARSED",
                "parsed": {"reviews": [_review()], "reviewedScenarios": [scenario]},
            },
            frozen,
            assessment,
        )
        reviewed_direction = next(row for row in reviewed["directions"] if row["direction"] == "A_TO_B")
        self.assertEqual(reviewed["scoringBasis"], "REVIEW_DERIVED")
        self.assertIsNone(reviewed["modelDirections"])
        self.assertEqual(reviewed_direction["comparisonBasis"], "REVIEW_DERIVED")
        self.assertEqual(strategy_prediction(reviewed_direction, reviewed["scenarios"]["accepted"]), "UNKNOWN")
        from_frozen = validate_e4(
            item,
            {
                "transport": "OK",
                "schemaStatus": "PARSED",
                "parsed": {"reviews": [_review()], "reviewedScenarios": []},
            },
            frozen,
            {"schemaStatus": "NOT_RUN", "directions": [], "revisionDerived": {}},
        )
        fallback = next(row for row in from_frozen["directions"] if row["direction"] == "A_TO_B")
        self.assertEqual(fallback["comparisonBasis"], "REVIEW_DERIVED")
        self.assertEqual(fallback["accepted"][0]["status"], "UNKNOWN")

    def test_e4_is_not_sent_when_e3_schema_fails(self):
        self.assertFalse(e3_reusable({"transport": "OK", "schemaStatus": "SCHEMA_FAILED", "parsed": None}))
        calls = []

        def transport(token, payload):
            calls.append(payload["model"])
            return {
                "httpStatus": 200,
                "elapsedMs": 2,
                "body": {"choices": [{"message": {"content": "not json"}, "finish_reason": "stop"}], "usage": {}},
                "transport": "OK",
            }

        item = {
            "pair": {"pairId": "pair-local"},
            "context": _context(),
            "decision": {"sendable": True, "sendClass": "A_LEGAL_CANDIDATE"},
            "contextDigestMatch": True,
            "recomputedContextDigest": "same",
        }
        outcome = execute_pair(item, {"contextDigest": "same", "directions": []}, "token", Budget(), transport, 0)
        self.assertEqual(calls, ["hy4-flash"])
        self.assertEqual(outcome["e3Raw"]["schemaStatus"], "SCHEMA_FAILED")
        self.assertEqual(outcome["e3Raw"]["schemaDetail"], "SCHEMA_FAILED:JSON")
        self.assertEqual(outcome["e4Raw"]["transport"], "NOT_SENT")
        self.assertEqual(outcome["e4Raw"]["schemaStatus"], "NOT_RUN")
        self.assertEqual(outcome["e4Raw"]["reason"], "E3_NOT_REUSABLE")
        self.assertEqual(outcome["e4Assessment"]["schemaStatus"], "NOT_RUN")

    def test_missing_token_does_not_call_transport(self):
        def transport(token, payload):
            raise AssertionError("transport called")

        with self.assertRaises(RuntimeError) as caught:
            execute(token="", transport=transport, run_id="unit")
        self.assertEqual(str(caught.exception), "KEY_MISSING")


class OutputGuardTests(unittest.TestCase):
    def test_refuses_e1_e2_and_archival_report_paths(self):
        refused = (
            R08B / "datasets" / "b04-e1-e2" / "runs" / "example.json",
            R08B / "datasets" / "b04-e1-e2-domestic" / "runs" / SOURCE_RUN_NAME() / "models" / "hy4-flash" / "e1-validated-assessments.json",
            R08B / "reports" / "B04-E1-E2-REPORT.md",
            R08B / "reports" / "B04-E1-E4-EXPERIMENT-PROTOCOL.md",
            Path("/tmp/feature/v5-engineering/notes.md"),
        )
        for path in refused:
            with self.assertRaises(RuntimeError):
                assert_output_allowed(path)
        allowed_run = assert_output_allowed(R08B / "datasets" / "b04-e3-e4" / "runs" / "b04-e3-e4-unit" / "manifest.json")
        self.assertTrue(str(allowed_run).endswith("manifest.json"))
        allowed_report = assert_output_allowed(R08B / "reports" / "B04-E3-E4-COMPARISON.md")
        self.assertTrue(str(allowed_report).endswith("B04-E3-E4-COMPARISON.md"))


def SOURCE_RUN_NAME():
    from relationship_b04.e3_e4_execute import SOURCE_RUN
    return SOURCE_RUN


def _backup_reports():
    reports = R08B / "reports"
    saved = {}
    for name in REPORT_NAMES:
        path = reports / name
        saved[name] = path.read_bytes() if path.is_file() else None
    return saved


def _restore_reports(saved):
    reports = R08B / "reports"
    for name, payload in saved.items():
        path = reports / name
        if payload is None:
            if path.exists():
                path.unlink()
        else:
            path.write_bytes(payload)


def _models_ok(token):
    return {"httpStatus": 200, "transport": "OK", "modelIds": [MODEL], "stop": None}


def _offline_transport(payloads):
    def transport(token, payload):
        payloads.append(payload)
        user = payload["messages"][-1]["content"]
        if payload.get("max_tokens") == 256 or user.startswith("只回复"):
            content = "ready"
        elif user.startswith("任务 E4_"):
            content = json.dumps({"reviews": [], "reviewedScenarios": []}, ensure_ascii=False)
        else:
            content = json.dumps({
                "pairMark": PAIR_MARK,
                "scenarios": [],
                "hypothesisRevisions": [],
            }, ensure_ascii=False)
        return {
            "httpStatus": 200,
            "elapsedMs": 3,
            "body": {
                "model": MODEL,
                "choices": [{"message": {"content": content}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 20},
            },
            "transport": "OK",
        }
    return transport


class RunnerSmokeTests(unittest.TestCase):
    def test_execute_scores_revisions_and_keeps_metrics_one_argument(self):
        payloads = []
        saved = _backup_reports()
        run_id = "b04-e3-e4-metrics-smoke"
        destination = E3_DATASET / "runs" / run_id
        shutil.rmtree(destination, ignore_errors=True)
        try:
            summary = execute(
                token="unit-token",
                transport=_offline_transport(payloads),
                models_fetcher=_models_ok,
                run_id=run_id,
            )
            self.assertTrue(payloads)
            self.assertTrue(all(item["model"] == MODEL and item["max_tokens"] <= 4096 for item in payloads))
            self.assertIn("E1+E3", summary["metrics"])
            self.assertIsInstance(summary["metrics"]["E1+E3"]["strictExact"], int)
            self.assertIn("all", summary["counts"]["E1+E3"])
            parsed = [row for row in summary["e3Validated"] if row.get("schemaStatus") == "PARSED"]
            self.assertTrue(parsed)
            self.assertEqual(parsed[0]["scoringBasis"], "REVISION_DERIVED")
            self.assertIsNone(parsed[0]["modelDirections"])
            self.assertTrue(all(item.get("comparisonBasis") == "REVISION_DERIVED" for item in parsed[0]["directions"]))
            reviewed = [row for row in summary["e4Validated"] if row.get("schemaStatus") == "PARSED"]
            self.assertTrue(reviewed)
            self.assertEqual(reviewed[0]["scoringBasis"], "REVIEW_DERIVED")
            four = {"SUPPORTED", "CONFLICT", "UNKNOWN", "NOT_APPLICABLE"}
            rows = {name: {(row["pairId"], row["direction"]): row for row in summary["strategyRows"][name]} for name in ("E1", "E1+E3", "E1+E3+E4")}
            matched = 0
            for key, e1_row in rows["E1"].items():
                e3_row = rows["E1+E3"][key]
                e4_row = rows["E1+E3+E4"][key]
                if e3_row["predicted"] not in four:
                    continue
                self.assertEqual(e3_row["predicted"], e1_row["predicted"])
                self.assertEqual(e4_row["predicted"], e3_row["predicted"])
                self.assertFalse(e3_row["scenarioCountedAsSupported"])
                matched += 1
            self.assertGreater(matched, 0)
            self.assertTrue((destination / "e3-raw-responses.json").is_file())
            self.assertTrue((destination / "e4-raw-responses.json").is_file())
            self.assertTrue((destination / "request-ledger.json").is_file())
            self.assertTrue(any((destination / "e3-raw").glob("*.json")))
            self.assertFalse((destination / "failed-run-partial.txt").exists())
            raw = json.loads((destination / "e3-raw-responses.json").read_text(encoding="utf-8"))
            self.assertTrue(any(item.get("schemaStatus") == "PARSED" for item in raw["responses"]))
        finally:
            _restore_reports(saved)
            shutil.rmtree(destination, ignore_errors=True)

    def test_finalization_failure_keeps_raw_responses(self):
        import relationship_b04.e3_e4_execute as runner

        payloads = []
        saved = _backup_reports()
        run_id = "b04-e3-e4-crash-partial"
        destination = E3_DATASET / "runs" / run_id
        shutil.rmtree(destination, ignore_errors=True)
        original = runner.metrics_from_rows

        def boom(rows):
            raise TypeError("metrics_from_rows() takes 1 positional argument but 3 were given")

        runner.metrics_from_rows = boom
        try:
            with self.assertRaises(TypeError):
                execute(
                    token="unit-token",
                    transport=_offline_transport(payloads),
                    models_fetcher=_models_ok,
                    run_id=run_id,
                )
            note = (destination / "failed-run-partial.txt").read_text(encoding="utf-8")
            self.assertIn("failed-run-partial", note)
            self.assertTrue((destination / "experiment-protocol.json").is_file())
            raw = json.loads((destination / "e3-raw-responses.json").read_text(encoding="utf-8"))
            self.assertTrue(raw.get("partial"))
            self.assertTrue(any(item.get("rawText") for item in raw["responses"]))
            self.assertTrue(any((destination / "e3-raw").glob("*.json")))
            ledger = json.loads((destination / "request-ledger.json").read_text(encoding="utf-8"))
            self.assertTrue(ledger["requests"])
            self.assertTrue(payloads)
        finally:
            runner.metrics_from_rows = original
            _restore_reports(saved)
            shutil.rmtree(destination, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
