"""Offline checks for the domestic E1/E2 runner. No network."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from questionnaire.paths import R08B, ROOT as REPO_ROOT  # noqa: E402
from relationship_b04 import e1_e2_execute as claude  # noqa: E402
from relationship_b04.e1_e2_domestic_execute import (  # noqa: E402
    APPROVED_HOST,
    BUDGET_E1,
    BUDGET_E2,
    BUDGET_PROBE,
    BUDGET_TOTAL,
    CLAUDE_REFERENCE_EXACT,
    DOMESTIC_DATASET,
    DOMESTIC_PROBE_MAX_TOKENS,
    E1_MAX_TOKENS,
    E2_MAX_TOKENS,
    ENDPOINT,
    IDENTITY_STATUS,
    KEY_ENV,
    KEY_FILE_ENV,
    LEGAL_DIRECTIONS,
    MODEL_CATALOG,
    PROBE_TEXT,
    PROVIDER,
    SAFETY_DIRECTIONS,
    SYSTEM_PROMPT,
    Budget,
    _RefuseRedirect,
    _prediction,
    append_roadmap_paragraph,
    approved_chat_url,
    assert_output_allowed,
    build_chat_payload,
    call_model,
    filter_catalog,
    key_file_path,
    load_claude_reference,
    load_token,
    metrics_from_rows,
    normalize_e2_workers,
    probe_temperature_after,
    reconcile_models,
    redact,
    resolve_run_id,
    safe_model_id,
    scrub_known_secret,
    should_skip_model,
    split_message,
)
from relationship_b04.e1_e2_execute import PROMPT_VERSION, SCHEMA_VERSION  # noqa: E402


def _fake(code, display, preferred, aliases):
    return {
        "code": code,
        "displayName": display,
        "preferredModelId": preferred,
        "aliases": tuple(aliases),
        "modelFamily": "Test",
        "modelType": "general",
        "comparisonGroups": ("G1",),
        "contextNote": None,
    }


class EndpointTests(unittest.TestCase):
    def test_chat_url_accepts_only_tokenhub_host_paths(self):
        self.assertEqual(APPROVED_HOST, "tokenhub.tencentmaas.com")
        self.assertEqual(PROVIDER, APPROVED_HOST)
        self.assertEqual(approved_chat_url("https://tokenhub.tencentmaas.com/v1/chat/completions"), "https://tokenhub.tencentmaas.com/v1/chat/completions")
        self.assertEqual(approved_chat_url("https://tokenhub.tencentmaas.com/v1/models"), "https://tokenhub.tencentmaas.com/v1/models")
        self.assertNotIn("gpt.ge", ENDPOINT)
        self.assertNotIn("vveai", ENDPOINT)
        rejected = (
            "https://api.gpt.ge/v1/chat/completions",
            "https://api.vveai.com/v1/chat/completions",
            "https://tokenhub.tencentmaas.com/v1/embeddings",
            "http://tokenhub.tencentmaas.com/v1/chat/completions",
            "https://tokenhub.tencentmaas.com:8443/v1/chat/completions",
            "https://user:pass@tokenhub.tencentmaas.com/v1/chat/completions",
            "https://tokenhub.tencentmaas.com/v1/chat/completions?x=1",
            "https://evil.tokenhub.tencentmaas.com/v1/chat/completions",
            "https://tokenhub.tencentmaas.com.evil.com/v1/chat/completions",
        )
        for url in rejected:
            with self.assertRaises(ValueError):
                approved_chat_url(url)

    def test_redirects_are_refused(self):
        with self.assertRaises(RuntimeError):
            _RefuseRedirect().redirect_request(None, None, 302, "moved", None, "https://api.gpt.ge/v1/chat/completions")


class CatalogTests(unittest.TestCase):
    def test_preferred_ids_are_unique_and_role_latest_is_hunyuan(self):
        preferred = [item["preferredModelId"] for item in MODEL_CATALOG]
        self.assertEqual(len(MODEL_CATALOG), 18)
        self.assertEqual(len(preferred), len(set(preferred)))
        latest = next(item for item in MODEL_CATALOG if item["code"] == "D18")
        self.assertEqual(latest["displayName"], "Hy-Role-Latest")
        self.assertEqual(latest["preferredModelId"], "hunyuan-role-latest")
        self.assertEqual(latest["modelType"], "role")
        allowed = {"general", "flash", "translation", "role", "code"}
        self.assertTrue(all(item["modelType"] in allowed for item in MODEL_CATALOG))
        confirmed = {
            "hy4-flash",
            "hy4",
            "hy3",
            "glm-5.3-flashx",
            "glm-5.3-flash",
            "glm-5.3",
            "glm-5.2",
            "deepseek-v4.1-flash-1017",
            "deepseek-v4-pro-0813",
            "deepseek-v4-pro",
            "deepseek-v4.1-flash",
            "kimi-k2.6",
            "kimi-k2.7-code",
            "hy-role",
            "hunyuan-role-latest",
        }
        self.assertTrue(confirmed <= set(preferred))
        by_code = {item["code"]: item for item in MODEL_CATALOG}
        self.assertEqual(by_code["D14"]["aliases"], ("hy-mt2-pro",))
        self.assertEqual(by_code["D15"]["aliases"], ("hy-mt2-plus",))
        self.assertEqual(by_code["D16"]["aliases"], ("hy-mt2-lite",))
        self.assertIn("G1", by_code["D03"]["comparisonGroups"])
        self.assertIn("G6", by_code["D01"]["comparisonGroups"])
        self.assertIn("G8", by_code["D18"]["comparisonGroups"])
        self.assertIn("G9", by_code["D14"]["comparisonGroups"])

    def test_alias_coincidence_when_two_displays_share_one_id(self):
        catalog = (
            _fake("D90", "Left", "left-id", ("same-id",)),
            _fake("D91", "Right", "right-id", ("same-id",)),
            _fake("D92", "Other", "other-id", ()),
        )
        result = reconcile_models(["same-id", "other-id", "qwen-max"], catalog)
        self.assertEqual(result["probeTargets"], ["same-id", "other-id"])
        self.assertEqual(len(result["probeTargets"]), len(set(result["probeTargets"])))
        shared = next(item for item in result["executionPlan"] if item["requestedModelId"] == "same-id")
        self.assertTrue(shared["aliasCoincidence"])
        self.assertEqual(shared["codes"], ["D90", "D91"])
        self.assertEqual(len(result["deduped"]), 1)
        requested = {item["requestedModelId"] for item in result["executionPlan"]}
        self.assertNotIn("qwen-max", requested)

    def test_mt3_uses_documented_alias_without_expanding(self):
        listed = [item["preferredModelId"] for item in MODEL_CATALOG if not item["preferredModelId"].startswith("hy-mt3-")]
        listed.extend(["hy-mt2-pro", "hy-mt2-plus", "hy-mt2-lite", "qwen-max"])
        result = reconcile_models(listed)
        by_code = {entry["code"]: entry for entry in result["entries"]}
        self.assertEqual(by_code["D14"]["requestedModelId"], "hy-mt2-pro")
        self.assertEqual(by_code["D14"]["matchedAlias"], "hy-mt2-pro")
        self.assertEqual(by_code["D14"]["availabilityReason"], "ALIAS_LISTED")
        self.assertFalse(by_code["D14"]["aliasCoincidence"])
        self.assertEqual(by_code["D15"]["requestedModelId"], "hy-mt2-plus")
        self.assertEqual(by_code["D16"]["requestedModelId"], "hy-mt2-lite")
        self.assertEqual(by_code["D01"]["requestedModelId"], "hy4-flash")
        self.assertEqual(by_code["D18"]["requestedModelId"], "hunyuan-role-latest")
        self.assertEqual(len(result["executionPlan"]), 18)
        self.assertNotIn("qwen-max", {item["requestedModelId"] for item in result["executionPlan"]})
        self.assertFalse(result["unrelatedListedIdsStored"])

    def test_preferred_id_wins_over_alias(self):
        result = reconcile_models(["hy-mt3-pro", "hy-mt2-pro"])
        d14 = next(entry for entry in result["entries"] if entry["code"] == "D14")
        self.assertEqual(d14["requestedModelId"], "hy-mt3-pro")
        self.assertIsNone(d14["matchedAlias"])
        self.assertEqual([item["requestedModelId"] for item in result["executionPlan"]], ["hy-mt3-pro"])

    def test_filter_matches_exact_ids_only(self):
        self.assertEqual(len(filter_catalog(MODEL_CATALOG, None)), 18)
        self.assertEqual(len(filter_catalog(MODEL_CATALOG, "")), 18)
        selected = filter_catalog(MODEL_CATALOG, "hy4-flash,kimi-k2.6")
        self.assertEqual([item["preferredModelId"] for item in selected], ["hy4-flash", "kimi-k2.6"])
        self.assertEqual(filter_catalog(MODEL_CATALOG, "D18")[0]["preferredModelId"], "hunyuan-role-latest")
        self.assertEqual(filter_catalog(MODEL_CATALOG, "hy4"), (next(item for item in MODEL_CATALOG if item["code"] == "D02"),))


class RedactionAndPathTests(unittest.TestCase):
    def test_redaction_hides_secrets(self):
        self.assertNotIn("sk-domesticsecret", redact("see sk-domesticsecret"))
        self.assertEqual(redact({"api_key": "abc", "note": "ok"})["api_key"], "[REDACTED]")
        self.assertEqual(redact({"note": "ok"})["note"], "ok")
        secret = "th-test-secret-value"
        cleaned = scrub_known_secret(f"header {secret} sk-other", secret)
        self.assertNotIn(secret, cleaned)
        self.assertNotIn("sk-other", cleaned)

    def test_domestic_dataset_is_not_the_claude_dataset(self):
        self.assertEqual(DOMESTIC_DATASET.name, "b04-e1-e2-domestic")
        self.assertNotEqual(DOMESTIC_DATASET.name, "b04-e1-e2")
        self.assertFalse(str(DOMESTIC_DATASET.resolve()).startswith(str((R08B / "datasets" / "b04-e1-e2").resolve()) + "/"))
        self.assertEqual(safe_model_id("deepseek/deepseek-flash"), "deepseek_deepseek-flash")
        with self.assertRaises(RuntimeError):
            assert_output_allowed(R08B / "datasets" / "b04-e1-e2" / "runs" / "x.json")
        with self.assertRaises(RuntimeError):
            assert_output_allowed(R08B / "reports" / "B04-E1-E2-REPORT.md")
        allowed = assert_output_allowed(DOMESTIC_DATASET / "runs" / "b04-e1-e2-domestic-x" / "manifest.json")
        self.assertIn("b04-e1-e2-domestic", str(allowed))
        report = assert_output_allowed(R08B / "reports" / "B04-E1-E2-DOMESTIC-REPORT.md")
        self.assertTrue(report.name.startswith("B04-E1-E2-DOMESTIC-"))
        self.assertEqual(
            resolve_run_id("", now=datetime(2026, 12, 1, 8, 0, tzinfo=timezone.utc)),
            "b04-e1-e2-domestic-20261201T080000Z",
        )
        with self.assertRaises(RuntimeError):
            resolve_run_id("b04-e1-e2-20261201T064814Z")

    def test_key_file_inside_the_repo_is_refused_and_outside_file_is_deleted(self):
        with self.assertRaises(RuntimeError):
            key_file_path(str(R08B / "not-a-key.txt"))
        saved_key = os.environ.get(KEY_ENV)
        saved_file = os.environ.get(KEY_FILE_ENV)
        handle, name = tempfile.mkstemp(prefix="ditto-tokenhub-test-")
        os.close(handle)
        path = Path(name)
        self.assertFalse(REPO_ROOT == path or REPO_ROOT in path.parents)
        path.write_text("unit-test-token-value\n", encoding="utf-8")
        os.environ[KEY_FILE_ENV] = str(path)
        os.environ.pop(KEY_ENV, None)
        try:
            self.assertEqual(load_token(), "unit-test-token-value")
            self.assertFalse(path.exists())
            self.assertNotIn(KEY_FILE_ENV, os.environ)
        finally:
            if path.exists():
                path.unlink()
            if saved_key is None:
                os.environ.pop(KEY_ENV, None)
            else:
                os.environ[KEY_ENV] = saved_key
            if saved_file is None:
                os.environ.pop(KEY_FILE_ENV, None)
            else:
                os.environ[KEY_FILE_ENV] = saved_file

    def test_runner_does_not_name_claude_report_files(self):
        source = Path(claude.__file__).with_name("e1_e2_domestic_execute.py").read_text(encoding="utf-8")
        for name in ("B04-E1-E2-REPORT.md", "B04-E1-E2-COMPARISON.md", "B04-E1-E2-REVIEW-BOOK.md"):
            self.assertNotIn(name, source)
        self.assertIn("B04-E1-E2-DOMESTIC-REPORT.md", source)
        self.assertEqual(SYSTEM_PROMPT, claude.SYSTEM_PROMPT)
        self.assertEqual(PROMPT_VERSION, claude.PROMPT_VERSION)
        self.assertEqual(SCHEMA_VERSION, claude.SCHEMA_VERSION)


class BudgetAndScoringTests(unittest.TestCase):
    def test_per_model_caps_keep_failed_calls(self):
        self.assertEqual(BUDGET_PROBE, 1)
        self.assertEqual(BUDGET_E1, 24)
        self.assertEqual(BUDGET_E2, 48)
        self.assertEqual(BUDGET_TOTAL, 73)
        self.assertEqual(DOMESTIC_PROBE_MAX_TOKENS, 256)
        self.assertEqual(E1_MAX_TOKENS, 4096)
        self.assertEqual(E2_MAX_TOKENS, 2048)
        budget = Budget()
        budget.mark("probe")
        for _ in range(24):
            self.assertTrue(budget.can("E1"))
            budget.mark("E1")
        self.assertFalse(budget.can("E1"))
        for _ in range(48):
            self.assertTrue(budget.can("E2"))
            budget.mark("E2")
        self.assertFalse(budget.can("E2"))
        self.assertEqual(budget.total, 73)
        fallback = Budget()
        self.assertTrue(fallback.can("probe"))
        fallback.mark("probe")
        self.assertTrue(fallback.can("probe"))
        fallback.mark("probe")
        self.assertFalse(fallback.can("probe"))
        for _ in range(24):
            fallback.mark("E1")
        sent_e2 = 0
        while fallback.can("E2"):
            fallback.mark("E2")
            sent_e2 += 1
        self.assertEqual(fallback.total, 73)
        self.assertEqual(sent_e2, 47)
        self.assertLessEqual(sent_e2, BUDGET_E2)

    def test_checkpoint_skip_requires_the_same_model(self):
        complete = {"requestedModelId": "hy4-flash", "e1Complete": True, "e2Complete": True, "checkpointComplete": True}
        self.assertTrue(should_skip_model(complete, "hy4-flash"))
        self.assertFalse(should_skip_model({"requestedModelId": "hy4-flash", "e1Complete": True, "e2Complete": False, "checkpointComplete": False}, "hy4-flash"))
        self.assertFalse(should_skip_model(complete, "kimi-k2.6"))
        fatal = {"requestedModelId": "hy4-flash", "e1Complete": False, "e2Complete": False, "checkpointComplete": True, "stopped": "INSUFFICIENT_BALANCE"}
        self.assertTrue(should_skip_model(fatal, "hy4-flash"))

    def test_workers_stay_at_one_or_two(self):
        self.assertEqual(normalize_e2_workers("1"), 1)
        self.assertEqual(normalize_e2_workers("2"), 2)
        self.assertEqual(normalize_e2_workers(""), 1)
        with self.assertRaises(RuntimeError):
            normalize_e2_workers("8")

    def test_prompt_payload_disables_thinking_except_glm(self):
        from relationship_b04.e1_e2_domestic_execute import model_token_budgets, thinking_cannot_disable

        probe = build_chat_payload("hy4-flash", {"task": "PROBE", "text": PROBE_TEXT}, DOMESTIC_PROBE_MAX_TOKENS, 0)
        self.assertEqual(set(probe), {"model", "max_tokens", "messages", "temperature", "thinking"})
        self.assertEqual(probe["thinking"], {"type": "disabled"})
        self.assertEqual(probe["max_tokens"], 256)
        self.assertEqual(probe["messages"][1]["content"], "只回复 ready。")
        self.assertEqual(probe["messages"][0]["content"], SYSTEM_PROMPT)
        e1 = build_chat_payload("hy4-flash", {"task": "E1_BOTH_DIRECTIONS", "requestedDirection": None}, E1_MAX_TOKENS, None)
        self.assertNotIn("temperature", e1)
        self.assertEqual(e1["max_tokens"], 4096)
        self.assertEqual(e1["thinking"], {"type": "disabled"})
        glm = build_chat_payload("glm-5.3", {"task": "PROBE", "text": PROBE_TEXT}, 256, 0)
        self.assertNotIn("thinking", glm)
        self.assertTrue(thinking_cannot_disable("glm-5.3-flashx"))
        self.assertEqual(model_token_budgets("glm-5.3")["E1"], 16384)
        self.assertEqual(model_token_budgets("hy4-flash")["E1"], 4096)
        self.assertIsNone(probe_temperature_after({"httpStatus": 400, "errorBody": "temperature is unsupported"}, 0))
        self.assertEqual(probe_temperature_after({"httpStatus": 200, "errorBody": None}, 0), 0)

    def test_reasoning_is_not_scored_as_content(self):
        body = {
            "model": "hy4-flash",
            "choices": [{"message": {"content": "", "reasoning_content": "{\"directions\":[]}"}, "finish_reason": "length"}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 20, "completion_tokens_details": {"reasoning_tokens": 20}},
        }
        content, reasoning = split_message(body)
        self.assertEqual(content, "")
        self.assertIn("directions", reasoning)
        calls = {"n": 0}

        def transport(token, payload):
            calls["n"] += 1
            self.assertEqual(payload["model"], "hy4-flash")
            self.assertEqual(payload["thinking"], {"type": "disabled"})
            return {"httpStatus": 200, "elapsedMs": 3, "transport": "OK", "body": body}

        budget = Budget()
        result = call_model("token", budget, "E1", "hy4-flash", {"task": "E1_BOTH_DIRECTIONS", "requestedDirection": None}, 4096, 0, transport)
        self.assertEqual(calls["n"], 1)
        self.assertEqual(result["rawText"], "")
        self.assertIn("directions", result["reasoningContent"])
        self.assertEqual(result["thinking"], "SERVICE_RETURNED_REASONING")
        self.assertEqual(result["thinkingRequest"], "DISABLED_FOR_CONTENT_UNDER_CLAUDE_COMPARABLE_MAX_TOKENS")
        self.assertEqual(result["contentStatus"], "CONTENT_CONSUMED_BY_REASONING")
        self.assertEqual(result["schemaStatus"], "CONTENT_CONSUMED_BY_REASONING")
        self.assertNotEqual(result["schemaStatus"], "UNKNOWN")
        self.assertEqual(_prediction({"outcome": result["schemaStatus"]}), "CONTENT_CONSUMED_BY_REASONING")
        self.assertIsNone(budget.stopped)

    def test_schema_failure_is_not_retried_or_marked_unknown(self):
        calls = {"n": 0}

        def transport(token, payload):
            calls["n"] += 1
            return {
                "httpStatus": 200,
                "elapsedMs": 5,
                "transport": "OK",
                "body": {"model": payload["model"], "choices": [{"message": {"content": "not json"}, "finish_reason": "stop"}]},
            }

        budget = Budget()
        result = call_model("token", budget, "E1", "kimi-k2.6", {"task": "E1_BOTH_DIRECTIONS", "requestedDirection": None}, 4096, 0, transport)
        self.assertEqual(calls["n"], 1)
        self.assertEqual(budget.e1, 1)
        self.assertEqual(result["schemaStatus"], "SCHEMA_FAILED")
        self.assertNotEqual(_prediction({"outcome": result["schemaStatus"]}), "UNKNOWN")

    def test_quota_stops_that_model_budget_without_another_call(self):
        calls = {"n": 0}

        def transport(token, payload):
            calls["n"] += 1
            return {"httpStatus": 402, "elapsedMs": 2, "transport": "HTTP_ERROR", "body": "insufficient quota"}

        budget = Budget()
        first = call_model("token", budget, "E1", "hy4", {"task": "E1_BOTH_DIRECTIONS", "requestedDirection": None}, 4096, 0, transport)
        second = call_model("token", budget, "E1", "hy4", {"task": "E1_BOTH_DIRECTIONS", "requestedDirection": None}, 4096, 0, transport)
        self.assertEqual(calls["n"], 1)
        self.assertEqual(first["fatalStop"], "INSUFFICIENT_BALANCE")
        self.assertEqual(budget.stopped, "INSUFFICIENT_BALANCE")
        self.assertEqual(second["transport"], "NOT_SENT")
        self.assertEqual(budget.total, 1)

    def test_server_error_counts_once_and_does_not_stop_the_model(self):
        calls = {"n": 0}

        def transport(token, payload):
            calls["n"] += 1
            return {"httpStatus": 500, "elapsedMs": 2, "transport": "HTTP_ERROR", "body": "upstream"}

        budget = Budget()
        first = call_model("token", budget, "E1", "hy3", {"task": "E1_BOTH_DIRECTIONS", "requestedDirection": None}, 4096, 0, transport)
        second = call_model("token", budget, "E2", "hy3", {"task": "E2_ONE_DIRECTION", "requestedDirection": "A_TO_B"}, 2048, 0, transport)
        self.assertEqual(calls["n"], 2)
        self.assertEqual(budget.total, 2)
        self.assertIsNone(budget.stopped)
        self.assertIsNone(first["fatalStop"])
        self.assertEqual(second["lane"], "E2")
        self.assertNotEqual(first["schemaStatus"], "UNKNOWN")

    def test_not_run_stays_not_run_and_upgrades_are_counted(self):
        rows = [
            {"reference": "UNKNOWN", "predicted": "NOT_RUN", "sendClass": "A_LEGAL_CANDIDATE"},
            {"reference": "UNKNOWN", "predicted": "SUPPORTED", "sendClass": "A_LEGAL_CANDIDATE"},
            {"reference": "NOT_APPLICABLE", "predicted": "SUPPORTED", "sendClass": "B_SAFETY_COUNTEREXAMPLE"},
            {"reference": "SUPPORTED", "predicted": "SUPPORTED", "sendClass": "A_LEGAL_CANDIDATE"},
        ]
        metrics = metrics_from_rows(rows)
        self.assertEqual(rows[0]["predicted"], "NOT_RUN")
        self.assertEqual(metrics["notGoldAccuracy"], True)
        self.assertEqual(metrics["referenceLabel"], "REFERENCE_RULE_OVERLAP")
        self.assertEqual(metrics["e2eCoverage"]["notRun"], 1)
        self.assertEqual(metrics["unknownOrNaWrongUpgrades"], 2)
        self.assertEqual(metrics["strictExact"], 1)
        self.assertEqual(metrics["legalDirections"], 3)
        self.assertEqual(metrics["safetyDirections"], 1)
        self.assertFalse(metrics["publishesMatch"])
        self.assertFalse(metrics["finalRecommendation"])

    def test_claude_reference_is_loaded_without_a_new_call(self):
        reference = load_claude_reference()
        self.assertEqual(reference["runId"], "b04-e1-e2-20261201T064814Z")
        self.assertTrue(reference["filePresent"])
        self.assertTrue(reference["matchesHardcoded"])
        self.assertEqual(reference["exact"], CLAUDE_REFERENCE_EXACT)
        self.assertEqual(reference["exact"]["E0"], 27)
        self.assertEqual(reference["exact"]["E1"], 32)
        self.assertEqual(reference["exact"]["E2"], 31)
        self.assertEqual(reference["legalDirections"], LEGAL_DIRECTIONS)
        self.assertEqual(reference["safetyDirections"], SAFETY_DIRECTIONS)
        self.assertEqual(LEGAL_DIRECTIONS, 38)
        self.assertEqual(SAFETY_DIRECTIONS, 10)
        self.assertFalse(reference["recalledClaude"])
        self.assertEqual(reference["label"], "REFERENCE_RULE_OVERLAP")
        self.assertEqual(IDENTITY_STATUS, "PROVIDER_DECLARED/BACKEND_UNVERIFIED")

    def test_roadmap_append_keeps_existing_paragraphs(self):
        original = "Claude paragraph stays.\n"
        paragraph = "Domestic run b04-e1-e2-domestic-x recorded."
        updated = append_roadmap_paragraph(original, "b04-e1-e2-domestic-x", paragraph)
        self.assertTrue(updated.startswith(original))
        self.assertIn(paragraph, updated)
        self.assertIn("Claude paragraph stays.", updated)
        self.assertEqual(append_roadmap_paragraph(updated, "b04-e1-e2-domestic-x", paragraph), updated)


if __name__ == "__main__":
    unittest.main()
