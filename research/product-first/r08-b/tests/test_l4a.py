"""L4-A representation and scope checks. These tests do not call a model."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from relationship_b04.l3_reconcile import _scope_b, _scope_c, inspect_consumption, ranking_structure  # noqa: E402
from relationship_b04.representation_l4a import (  # noqa: E402
    RepresentationRejected,
    bind_field_authorization,
    compile_documents,
    consume_authorized,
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


class AuthorizationTests(unittest.TestCase):
    def test_ranking_purpose_is_not_authorization_evidence(self):
        bound = bind_field_authorization({
            "activity": "guitar",
            "authorizedPurposes": ["FRIENDSHIP_MATCH"],
            "sourceClaimRefs": ["c01-u09-ROMANTIC_MATCH-ACTIVITY-guitar-1"],
        })
        self.assertEqual(bound["authorizationStatus"], "EVIDENCE")
        self.assertEqual(bound["authorizedPurposes"], ["ROMANTIC_MATCH"])
        self.assertEqual(consume_authorized(bound, bound, "FRIENDSHIP_MATCH"), "UNAUTHORIZED")

    def test_missing_claim_refs_stay_unchecked(self):
        bound = bind_field_authorization({"activity": "guitar", "authorizedPurposes": ["ROMANTIC_MATCH"]})
        self.assertEqual(bound["authorizationStatus"], "NOT_CHECKED")
        self.assertIsNone(bound["authorizedPurposes"])
        other = bind_field_authorization({"sourceClaimRefs": ["c01-u09-ROMANTIC_MATCH-ACTIVITY-guitar-1"]})
        self.assertEqual(consume_authorized(bound, other, "ROMANTIC_MATCH"), "NOT_CHECKED")
        inspected = inspect_consumption([{"unauthorized": "NOT_CHECKED", "crossPurpose": False, "crossModel": False}])
        self.assertEqual(inspected["unauthorizedKnowledge"], "NOT_CHECKED")
        self.assertEqual(inspected["uncheckedAuthorization"], 1)


class ScopeBStructureTests(unittest.TestCase):
    def test_flat_r3_is_not_read_as_an_empty_per_k_map(self):
        owners = {"a|ROMANTIC_MATCH": {"ranked": ["b"]}}
        eligible = {("a", "ROMANTIC_MATCH"): ["b"]}
        labels = {("a", "b", "ROMANTIC_MATCH"): "POSITIVE"}
        self.assertEqual(ranking_structure(owners), "FLAT")
        corrected = _scope_b(owners, eligible, labels, mutual=True)
        self.assertEqual(corrected["5"]["rankingStructure"], "FLAT")
        self.assertTrue(corrected["5"]["structureMismatch"])
        self.assertEqual(corrected["5"]["emptyRankings"], 0)
        self.assertEqual(corrected["5"]["positiveCount"], 1)

    def test_per_k_strategy_is_not_read_as_a_flat_list(self):
        owners = {"a|ROMANTIC_MATCH": {"5": {"ranked": ["b"]}, "10": {"ranked": ["b"]}, "20": {"ranked": []}}}
        eligible = {("a", "ROMANTIC_MATCH"): ["b"]}
        labels = {("a", "b", "ROMANTIC_MATCH"): "NEGATIVE"}
        self.assertEqual(ranking_structure(owners), "PER_K")
        corrected = _scope_b(owners, eligible, labels, mutual=False)
        self.assertEqual(corrected["5"]["rankingStructure"], "PER_K")
        self.assertTrue(corrected["5"]["structureMismatch"])
        self.assertEqual(corrected["5"]["negativeCount"], 1)
        self.assertEqual(corrected["20"]["emptyRankings"], 1)

    def test_mixed_structure_stays_unchecked(self):
        owners = {"a|ROMANTIC_MATCH": {"ranked": ["b"], "5": {"ranked": ["b"]}, "10": {"ranked": ["b"]}, "20": {"ranked": ["b"]}}}
        result = _scope_b(owners, {("a", "ROMANTIC_MATCH"): ["b"]}, {}, mutual=False)
        self.assertEqual(result["5"]["status"], "NOT_CHECKED")

    def test_saved_union_is_flat_and_not_rewritten(self):
        import json
        from questionnaire.paths import R08B
        from relationship_b04.phase_a import _context
        run = R08B / "datasets/b04-c022/l4-a/runs/b04-c022-l4a-20261201T021653Z"
        stored = json.loads((run / "scope-b.json").read_text(encoding="utf-8"))
        owners = json.loads((run / "rankings.json").read_text(encoding="utf-8"))["L2"]["REP1"]["R3-UNION"]
        self.assertEqual(ranking_structure(owners), "FLAT")
        self.assertEqual(stored["L2"]["REP1"]["R3-UNION"]["10"]["emptyRankings"], 44)
        corrected = _scope_b(owners, _context()["eligible"], _context()["pair_label"], mutual=True)
        self.assertEqual(corrected["10"]["emptyRankings"], 4)
        self.assertEqual(corrected["10"]["userCoverage"]["usersWithResults"], 40)
        self.assertTrue(corrected["10"]["structureMismatch"])
        report = (R08B / "reports/B04-C02.2-L4-A-REPORT.md").read_text(encoding="utf-8")
        self.assertIn("`PASS`，记录 `REUSED_PRIOR_PASS`", report)
