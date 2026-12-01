"""L4-A representation and scope checks. These tests do not call a model."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from relationship_b04.l3_reconcile import _scope_c, inspect_consumption  # noqa: E402
from relationship_b04.representation_l4a import (  # noqa: E402
    RepresentationRejected,
    compile_documents,
    render_rep1,
)


class ScopeCTests(unittest.TestCase):
    def test_unchecked_fields_are_not_reported_as_zero(self):
        result = _scope_c({"a|ROMANTIC_MATCH": {"ranked": ["b"]}}, {("a", "ROMANTIC_MATCH"): ["b"]}, {})
        self.assertEqual(result["eligibilityViolations"], 0)
        self.assertEqual(result["crossPurpose"], "NOT_CHECKED")
        self.assertEqual(result["crossModelVectors"], "NOT_CHECKED")
        self.assertEqual(result["unauthorizedKnowledge"], "NOT_CHECKED")
        self.assertEqual(result["invalidVectors"], "NOT_CHECKED")

    def test_tampered_consumption_is_counted(self):
        clean = inspect_consumption([
            {"crossPurpose": False, "crossModel": False, "unauthorized": False, "vectorProblem": None},
        ])
        dirty = inspect_consumption([
            {"crossPurpose": True, "crossModel": True, "unauthorized": True, "vectorProblem": "MISSING_VECTOR"},
        ])
        self.assertEqual(clean["crossPurpose"], 0)
        self.assertEqual(dirty["crossPurpose"], 1)
        self.assertEqual(dirty["crossModelVectors"], 1)
        self.assertEqual(dirty["unauthorizedKnowledge"], 1)
        self.assertEqual(dirty["invalidVectors"], 1)
        owners = {"a|ROMANTIC_MATCH": {"5": {"ranked": ["c", "c"]}, "10": {"ranked": ["b"]}}}
        audited = _scope_c(owners, {("a", "ROMANTIC_MATCH"): ["b"]}, {}, consumption=[
            {"crossPurpose": True, "crossModel": False, "unauthorized": False, "vectorProblem": None},
        ])
        self.assertEqual(audited["eligibilityViolations"], 2)
        self.assertEqual(audited["duplicateCandidates"], 1)
        self.assertEqual(audited["crossPurpose"], 1)


class RepresentationTests(unittest.TestCase):
    def test_motivation_stays_with_its_activity(self):
        text = (
            "activity=guitar; participation=DOES; motivation=CRAFT\n"
            "activity=hiking; participation=ATTENDS; motivation=SOCIAL"
        )
        rendered = render_rep1("EXPERIENCE_DOCUMENT", text, [
            "c01-u01-ROMANTIC_MATCH-ACTIVITY-guitar-1",
            "c01-u01-ROMANTIC_MATCH-ACTIVITY-hiking-2",
        ])
        guitar = rendered["fragments"][0]["rendered"]
        hiking = rendered["fragments"][1]["rendered"]
        self.assertIn("吉他", guitar)
        self.assertIn("技艺", guitar)
        self.assertNotIn("社交", guitar)
        self.assertIn("徒步", hiking)
        self.assertIn("社交", hiking)
        self.assertNotIn("技艺", hiking)
        self.assertEqual(rendered["unsupportedFactCount"], 0)

    def test_soft_preference_is_not_upgraded(self):
        rendered = render_rep1("PREFERENCE_QUERY", "prefers=music; strength=SOFT", [
            "c01-u01-ROMANTIC_MATCH-PREFERS-music-5",
        ])
        self.assertIn("SOFT", rendered["renderedText"])
        self.assertIn("不升格", rendered["renderedText"])
        self.assertEqual(rendered["unconfirmedUpgrades"], 0)
        self.assertNotIn("喜欢", rendered["renderedText"])

    def test_conflicting_activity_fields_are_rejected(self):
        documents = [
            {
                "status": "READY",
                "text": "activity=guitar; participation=DOES",
                "projectionType": "PERSONA_DOCUMENT",
                "ownerId": "c01-u01",
                "purpose": "ROMANTIC_MATCH",
                "projectionDigest": "p",
                "textDigest": "t",
                "claimRefs": ["c01-u01-ROMANTIC_MATCH-ACTIVITY-guitar-1"],
                "evidenceRefs": [],
                "sourceDigest": "s",
            },
            {
                "status": "READY",
                "text": "activity=guitar; participation=ATTENDS; motivation=SOCIAL",
                "projectionType": "EXPERIENCE_DOCUMENT",
                "ownerId": "c01-u01",
                "purpose": "ROMANTIC_MATCH",
                "projectionDigest": "p2",
                "textDigest": "t2",
                "claimRefs": ["c01-u01-ROMANTIC_MATCH-ACTIVITY-guitar-1"],
                "evidenceRefs": [],
                "sourceDigest": "s",
            },
        ]
        with self.assertRaises(RepresentationRejected) as raised:
            compile_documents(documents)
        self.assertEqual(raised.exception.code, "ACTIVITY_FIELD_CONFLICT")
