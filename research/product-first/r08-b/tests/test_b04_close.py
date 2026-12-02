"""Offline B04-CLOSE ledger and supplement checks. No network."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from relationship_b04.b04_close_offline_supplement import (  # noqa: E402
    APPROVED_CHAT_CAP,
    FIRST_RUN,
    RESUME_RUN,
    build_cumulative_ledger,
    run_offline_supplement,
)


class B04CloseOfflineTests(unittest.TestCase):
    def test_cumulative_ledger_matches_audit(self):
        ledger = build_cumulative_ledger()
        cum = ledger["cumulative"]
        self.assertEqual(cum["actualSentChatRequests"], 62)
        self.assertEqual(cum["approvedCap"], APPROVED_CHAT_CAP)
        self.assertEqual(cum["overageVsApprovedCap"], 13)
        self.assertEqual(cum["historyReuseE3"], 11)
        self.assertTrue(cum["auditCrossCheck"]["recomputedMatchesAudit"])
        self.assertEqual(cum["tokens"]["inputTokens"], 337167)
        self.assertEqual(cum["tokens"]["outputTokens"], 116467)
        self.assertFalse(ledger["publishesMatch"])
        self.assertFalse(ledger["finalRecommendation"])
        self.assertEqual(ledger["runs"]["firstIncomplete"]["runId"], FIRST_RUN)
        self.assertEqual(ledger["runs"]["resumeFinal"]["runId"], RESUME_RUN)

    def test_offline_supplement_preserves_history_and_distinguishes_schema(self):
        supplement = run_offline_supplement()
        self.assertEqual(supplement["externalModelCalls"], 0)
        self.assertEqual(supplement["pairCount"], 24)
        schema = supplement["schemaComparison"]["liveLedgerResume"]
        offline = supplement["schemaComparison"]["offlineReparseWithCurrentParser"]
        self.assertEqual(schema["e3Parsed"], 24)
        self.assertEqual(schema["e4Parsed"], 20)
        self.assertEqual(schema["e4Failed"], 4)
        self.assertEqual(offline["e4Parsed"], 24)
        self.assertTrue(offline["includesStringListCoercion"])
        preserved = supplement["historicalResultsPreserved"]
        self.assertEqual(preserved["E0"], "27/48")
        self.assertEqual(preserved["Hy4FlashE1"], "30/48")
        self.assertEqual(preserved["E1+E3"], "30/48")
        self.assertEqual(preserved["E1+E3+E4"], "30/48")
        self.assertEqual(supplement["unverifiedSemantics"], "EVIDENCE_ENTAILMENT_UNVERIFIED")
        self.assertGreaterEqual(supplement["scenarioEvidenceGate"].get("e3_rejected", 0), 1)
        self.assertFalse(supplement["publishesMatch"])
        self.assertFalse(supplement["finalRecommendation"])

    def test_close_artifacts_exist_and_forbid_publish(self):
        reports = ROOT / "reports"
        required = [
            "B04-CLOSE-RELATIONSHIP-INTELLIGENCE.md",
            "B04-CLOSE-EVIDENCE-MATRIX.md",
            "B04-CLOSE-E3-E4-OFFLINE-SUPPLEMENT.md",
            "B04-CLOSE-CUMULATIVE-CALL-LEDGER.json",
            "B04-CLOSE-ARCHITECTURE-DECISIONS.md",
            "B04-CLOSE-RELATIONSHIP-ASSESSMENT-CONTRACT.md",
            "B04-TO-B05-HANDOFF.md",
            "B05-DECISION-INPUT-CONTRACT.md",
            "B05-EXPERIMENT-PROTOCOL-DRAFT.md",
            "V5-MATCHING-FUNNEL-CONTRACT.md",
            "V5-MATCHING-LEARNING-DATASET-CONTRACT.md",
            "V5-FEEDBACK-EVENT-AND-LABEL-CONTRACT.md",
            "V5-LEARNING-FLYWHEEL-RESEARCH-ROADMAP.md",
        ]
        for name in required:
            path = reports / name
            self.assertTrue(path.exists(), name)
            text = path.read_text(encoding="utf-8")
            compact = text.replace("`", "").replace(" ", "").replace('"', "").replace(":", "=")
            self.assertIn("publishesMatch=false", compact, name)
            self.assertIn("finalRecommendation=false", compact, name)
        ledger = json.loads((reports / "B04-CLOSE-CUMULATIVE-CALL-LEDGER.json").read_text(encoding="utf-8"))
        self.assertEqual(ledger["cumulative"]["actualSentChatRequests"], 62)
        manifest = json.loads(
            (ROOT / "datasets" / "b05-inputs" / "B05-FROZEN-RESEARCH-INPUT-MANIFEST.json").read_text(encoding="utf-8")
        )
        self.assertFalse(manifest["usableAsTrainingData"])
        self.assertFalse(manifest["publishesMatch"])
        self.assertFalse(manifest["b05OptimizerExecuted"])


if __name__ == "__main__":
    unittest.main()
